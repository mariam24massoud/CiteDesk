from io import BytesIO
from docx import Document
import pytest
from fastapi.testclient import TestClient
from app import main, engine

client = TestClient(main.app)


@pytest.fixture(autouse=True)
def isolated(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "DB", tmp_path/"test.db")


def upload(name="test.txt", data=b"Annual leave is 24 days.", mode="preview"):
    return client.post("/api/documents", files={"file":(name,data)}, data={"mode":mode})


def ask(doc, question="annual leave"):
    return client.post("/api/ask", json={"document_id":doc["document_id"],"question":question})


def test_preview_and_delete():
    doc=upload().json()
    assert "24 days" in ask(doc).json()["sources"][0]["text"]
    assert client.delete("/api/documents/"+doc["document_id"]).json()["deleted"]
    assert ask(doc).status_code==404


def test_rank():
    doc=upload(data=(main.STATIC/"handbook.txt").read_bytes()).json()
    assert "600 euros" in ask(doc,"training budget").json()["sources"][0]["text"]


def test_docx():
    data=BytesIO()
    file=Document()
    file.add_paragraph("Project Falcon")
    file.save(data)
    assert "Falcon" in ask(upload("doc.docx",data.getvalue()).json(),"Falcon").json()["sources"][0]["text"]


@pytest.mark.parametrize("name,data", [("x.exe",b"x"),("x.pdf",b"bad"),("x.txt",b" ")])
def test_bad_file(name,data):
    assert upload(name,data).status_code==422


def test_size():
    assert upload(data=b"x"*(5*1024*1024+1)).status_code==413


def test_blank_question():
    assert ask(upload().json(),"   ").status_code==422


def test_ai_flow_with_stubbed_models(monkeypatch):
    original=engine.vectors
    monkeypatch.setattr(engine,"vectors",lambda texts,mode,query=False:original(texts,"preview",query))
    monkeypatch.setattr(engine,"generate",lambda q,s:"24 days [1]")
    doc=upload(mode="ai").json()
    assert ask(doc).json()["answer"]=="24 days [1]"
    monkeypatch.setattr(engine,"generate",lambda q,s:"Invented [7]")
    assert ask(doc).json()["answer"]==engine.ABSTAIN


def test_missing_model(monkeypatch):
    def fail(*args):
        raise ConnectionError()
    monkeypatch.setattr(engine,"vectors",fail)
    assert upload(mode="ai").status_code==503
