from fastapi.testclient import TestClient
from app import main,engine


def test_history(tmp_path,monkeypatch):
    client=TestClient(main.app)
    monkeypatch.setattr(main,"DB",tmp_path/"db")
    vectors=engine.vectors
    monkeypatch.setattr(engine,"vectors",lambda texts,mode,query=False:vectors(texts,"preview",query))
    monkeypatch.setattr(engine,"generate",lambda q,s:"Topic [1]")
    token=client.post("/api/documents",files={"file":("demo.txt",b"The model reads words together.")},data={"mode":"ai"}).json()["document_id"]
    def ask(q,p=None):
        return client.post("/api/ask",json=dict(document_id=token,question=q,previous=p)).json()
    prev=dict(document_id=token,topic="What is the Transformer architecture?",chunks=[1])
    replies=iter(["The model reads words together.",'{"supported":true}'])
    monkeypatch.setattr(engine,"_ask_model",lambda *args:next(replies))
    result=ask("What makes it different from RNNs?",prev)
    assert result["answer"].endswith("[1]")
    assert "Transformer" in result["topic"] and "RNNs" in result["topic"]
    prev["topic"]=result["topic"]
    replies=iter(["It reads words together.",'{"supported":true}'])
    monkeypatch.setattr(engine,"_ask_model",lambda *args:next(replies))
    out=ask("3. Explain that more simply.",prev)
    assert out["answer"]=="It reads words together. [1]" and out["sources"][0]["score"] is None
    assert not ask("explain more simply")["sources"]
    assert not ask("explain more simply",dict(prev,document_id="a"*48))["sources"]
    assert ask("How many GPUs?",prev)["topic"]=="How many GPUs?"


def test_numbered_and_explicit():
    from app.followup import resolve,Context,direct_request
    prev=Context(topic="Why is positional encoding necessary?",chunks=[3],document_id="a"*48)
    for prompt in ["5. Explain it in simple words.",r"5\. Explain it in simple words.","Explain that more simply"]:
        assert resolve(prompt,prev)==(prev.topic,True)
    q="Explain why is positional encoding necessary in simple words."
    assert resolve(q,prev)==(q,False)
    assert direct_request(q,q)
    assert resolve("4. Why is positional encoding necessary?",prev)==(prev.topic,False)
