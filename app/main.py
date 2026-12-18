import re
import json
import os
import secrets
import sqlite3
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Literal

import httpx
import numpy as np
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import engine as rag, followup

app = FastAPI(title="CiteDesk", version="1.0")
STATIC = Path(__file__).parent / "static"
app.mount("/static", StaticFiles(directory=STATIC), name="static")
DB = Path(os.getenv("CITEDESK_DB", "data/documents.db"))
TTL = 86400


@contextmanager
def database():
    DB.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(DB, timeout=10)
    try:
        with con:
            con.execute("""CREATE TABLE IF NOT EXISTS docs (
                token TEXT PRIMARY KEY, name TEXT, mode TEXT, model TEXT,
                chunks TEXT, vectors BLOB, created INTEGER)""")
            con.execute("DELETE FROM docs WHERE created < ?", (time.time()-TTL,))
            yield con
    finally:
        con.close()


@app.get("/", include_in_schema=False)
def home():
    return FileResponse(STATIC / "index.html")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/api/models")
def models():
    try:
        resp = httpx.get(rag.HOST.rstrip("/")+"/api/tags", timeout=3)
        resp.raise_for_status()
        names = {m["name"] for m in resp.json()["models"]}
    except Exception:
        names = set()
    missing = [m for m in (rag.CHAT, rag.EMBED) if m not in names and m+":latest" not in names]
    return {"ready": not missing, "missing": missing, "chat": rag.CHAT, "embedding": rag.EMBED}


def model_error():
    return HTTPException(503, "Cannot run the local model. Check Ollama, model downloads and available memory.")


@app.post("/api/documents", status_code=201)
def upload(file: UploadFile = File(...), mode: Literal["preview","ai"] = Form("ai")):
    raw = file.file.read(5*1024*1024+1)
    if len(raw)>5*1024*1024:
        raise HTTPException(413, "Maximum file size is 5 MB.")
    name = (file.filename or "").replace(chr(92),"/").split("/")[-1][:200]
    try:
        chunks = rag.extract(name, raw)
    except UnicodeError:
        raise HTTPException(422, "Save your text file as UTF-8.")
    except ValueError as err:
        raise HTTPException(422, str(err)[:180])
    except Exception:
        raise HTTPException(422, "Cannot read this file. Check its format or remove password protection.")
    try:
        matrix = rag.vectors([c["text"] for c in chunks],mode)
    except Exception:
        raise model_error()
    token = secrets.token_hex(24)
    with database() as con:
        con.execute("INSERT INTO docs VALUES (?,?,?,?,?,?,?)",
                    (token,name,mode,rag.EMBED,json.dumps(chunks),matrix.tobytes(),time.time()))
    return {"document_id":token, "name":name, "mode":mode, "chunks":len(chunks)}


class Query(BaseModel):
    previous: followup.Context | None = None
    document_id: str = Field(pattern="^[a-f0-9]{48}$")
    question: str = Field(min_length=1,max_length=600)
    k: int = Field(default=4,ge=1,le=6)


@app.post("/api/ask")
def ask(q: Query):
    started = time.perf_counter()
    question = q.question.strip()
    if not question:
        raise HTTPException(422, "Ask a question first.")
    with database() as con:
        row = con.execute("SELECT mode,model,chunks,vectors FROM docs WHERE token=?",
                          (q.document_id,)).fetchone()
    if not row:
        raise HTTPException(404,"This document expired or was deleted. Upload it again.")
    mode, model, raw, blob = row
    if mode=="ai" and model!=rag.EMBED:
        raise HTTPException(409,"Embedding model changed. Please re-upload.")
    chunks = json.loads(raw)
    matrix = np.frombuffer(blob,dtype=np.float32).reshape(len(chunks),-1)
    previous = q.previous if q.previous and q.previous.document_id == q.document_id else None
    topic, simple = followup.resolve(question,previous) if mode=="ai" else (question,False)
    try:
        if simple:
            sources = followup.recover(chunks,previous,q.k) if previous else []
            answer = (followup.simplify(topic,sources,question) if sources else
                      "Which topic would you like me to explain? Ask a document question first.")
        else:
            query = rag.vectors([topic],mode,query=True)
            sources = (rag.rank_sources(chunks,matrix,query,topic,q.k) if mode=="ai"
                       else rag.retrieve(chunks,matrix,query,q.k))
            if mode=="preview":
                sources = [s for s in sources if s["score"]>0]
                answer = "Keyword matches below. Switch to AI mode and upload again for a generated answer." if sources else "No matching keywords."
            elif followup.direct_request(topic,question):
                # Use the previous evidence plus the best new matches for comparisons.
                if previous and re.search(r"\b(it|its|that method|this model)\b",question,re.I) and q.k>1 and previous.chunks:
                    old = followup.recover(chunks,previous,1)
                    if old and all(s["chunk"] != old[0]["chunk"] for s in sources):
                        sources = sources[:q.k-1]+[dict(old[0],ref=q.k)]
                answer = followup.simplify(topic,sources,question)
            else:
                answer = rag.validate_answer(rag.generate(topic,sources),sources)
    except Exception:
        raise model_error()
    return {"topic":topic,"answer":answer,"sources":sources,"mode":mode,
            "latency_ms":round(1000*(time.perf_counter()-started),1)}


@app.delete("/api/documents/{token}")
def remove(token: str):
    with database() as con:
        count = con.execute("DELETE FROM docs WHERE token=?",(token,)).rowcount
    return {"deleted":bool(count)}
