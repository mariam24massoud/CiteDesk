"""Check a running instance with a temporary sample, never a user document."""
import os
import sys
import time
from pathlib import Path
import httpx

base = sys.argv[1] if len(sys.argv)>1 else "http://127.0.0.1:8001"
password = os.getenv("CITEDESK_PASSWORD")
auth = ("demo",password) if password else None
with httpx.Client(base_url=base, auth=auth,timeout=15) as c:
    for i in range(60):
        try:
            if c.get("/health").status_code == 200:
                break
        except httpx.TransportError:
            pass
        time.sleep(2)
    c.get("/").raise_for_status()
    sample = (Path(__file__).resolve().parents[1]/"app/static/handbook.txt").read_bytes()
    doc = c.post("/api/documents",data={"mode":"preview"},
                 files={"file":("sample.txt",sample)}).raise_for_status().json()
    key = doc["document_id"]
    try:
        out = c.post("/api/ask",json={"document_id":key,"question":"annual leave"}).raise_for_status().json()
        if not any("24 days" in s["text"] for s in out["sources"]):
            raise RuntimeError("Sample retrieval failed")
    finally:
        c.delete("/api/documents/"+key).raise_for_status()
    print("Upload, retrieval and deletion passed.")
    print("Model status:",c.get("/api/models").raise_for_status().json())
