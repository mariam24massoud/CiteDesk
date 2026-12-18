import json
from pathlib import Path
import pytest
from app import engine as e


@pytest.mark.parametrize("question,value", [
    ("How many days of paid annual leave do full-time employees get?", "24"),
    ("What is the yearly training budget in euros?", "600"),
    ("Within how many days must travel expenses be submitted?", "14")
])
def test_handbook(question, value):
    chunks = e.extract("handbook.txt", Path("app/static/handbook.txt").read_bytes())
    m = e.vectors([c["text"] for c in chunks], "preview")
    sources = e.rank_sources(chunks,m,e.vectors([question],"preview"),question,2)
    answer = e.validate_answer(e.generate(question,sources),sources)
    assert value in answer
    assert any(answer.split("”")[0][1:] in s["text"] and f"[{s['ref']}]" in answer for s in sources)


def test_cloud():
    docs = [{"ref":2,"text":"Cloud project\n• Built an API and deployed it to Microsoft Azure\nContainer Apps."}]
    assert "Azure Container Apps" in e.generate("What experience does she have with cloud deployment?", docs)


def test_ambiguous():
    docs = [{"ref":1,"text":"Staff training budget is 120 euros. Staff training budget is 320 euros."}]
    assert not e._direct_quote("What is the staff training budget in euros?",docs)


def test_summary(monkeypatch):
    def stub(messages,schema):
        if "supported" in schema["properties"]:
            return '{"supported":true}'
        return json.dumps({"answer":"- تعلمت بايثون\n- درست الهندسة\n- عملت في التدريب\n- نشرت بحثاً\n- طورت تطبيقاً","source":1})
    monkeypatch.setattr(e,"_ask_model",stub)
    docs = [{"ref":1,"text":"Learned Python, studied engineering, trained others, published a paper and built an app."}]
    assert e.generate("خص السيرة الذاتية في خمس نقاط.",docs).count("- ")==5
