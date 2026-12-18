from app import engine as e

sources = [{"ref":1,"text":"Profile"}, {"ref":2,"text":"Education\nMSc AI, Distinction\nBSc Engineering, GPA 4.0/4.0"}]


def run(monkeypatch,*answers):
    responses=iter(answers)
    monkeypatch.setattr(e,"_ask_model",lambda msgs,schema: '{"supported":true}' if schema and "supported" in schema["properties"] else next(responses))
    return e.validate_answer(e.generate("Which degrees and grades?",sources),sources)


def test_adds_source_reference(monkeypatch):
    assert run(monkeypatch,'{"answer":"MSc AI, Distinction and BSc Engineering, GPA 4.0/4.0","source":2}').endswith("[2]")


def test_retry_after_empty(monkeypatch):
    answer=run(monkeypatch,'{"answer":"","evidence":[]}', 'MSc AI Distinction and BSc Engineering GPA 4.0/4.0 [2]')
    assert "Distinction" in answer and "4.0/4.0 [2]" in answer


def test_no_evidence(monkeypatch):
    assert run(monkeypatch,'{"answer":"UNKNOWN","source":1}', 'UNKNOWN')==e.ABSTAIN


def test_bad_reference(monkeypatch):
    assert run(monkeypatch,'{"source":-1,"answer":"test"}','test [99]')==e.FORMAT_ERROR


def test_invented_number(monkeypatch):
    assert "3.5" not in run(monkeypatch,'{"answer":"GPA 3.5","source":2}', '{"evidence":[],"answer":""}')


import json
import pytest


@pytest.mark.parametrize("question,draft", [
    ("Why Oxford University?", "She chose Oxford University because of the course."),
    ("Describe her PhD research", "She studied AI."),
    ("Favourite programming language?", "Python"),
    ("How many employees did she manage?", "She managed infrastructure."),
    ("Which project and why?", "RAG Assistant"),
    ("What GPA?", "3.5"),
    ("What GPA?", "Relevant document lines: GPA"),
    ("What salary?", "Competitive"),
])
def test_unsupported(monkeypatch, question, draft):
    def stub(messages, schema):
        if schema is None: return draft+" [1]"
        return json.dumps({"answer":draft, "source":1, "supported":True})
    monkeypatch.setattr(e, "_ask_model", stub)
    assert e.generate(question, [{"ref":1,"text":"University of Lincoln MSc AI GPA 4.0 Python"}]) == e.CHECK_ERROR


def test_reviewer_veto(monkeypatch):
    def stub(messages, schema):
        if schema is None: return "Invented [1]"
        return json.dumps({"answer":"Invented", "source":1, "supported":False})
    monkeypatch.setattr(e, "_ask_model", stub)
    assert e.generate("Where?", sources) == e.CHECK_ERROR


def test_arabic(monkeypatch):
    monkeypatch.setattr(e,"_ask_model",lambda msgs,schema: '{"answer":"English","source":1}' if schema else "English [1]")
    assert e.validate_answer(e.generate("لخص السيرة", sources), sources)==e.CHECK_ERROR


def test_cloud_ranking():
    docs=[{"text":"Profile"},{"text":"Deployed to Azure using Docker"}]
    m=e.np.array([[1,0],[.9,.43]],dtype="float32")
    assert "Azure" in e.rank_sources(docs,m,m[:1],"Cloud deployment?",1)[0]["text"]


def test_explicit_count():
    doc = [{"ref":2,"text":"Co-author of two peer-reviewed publications."}]
    assert "two peer-reviewed publications” [2]" in e.generate("How many publications does she have?",doc)
