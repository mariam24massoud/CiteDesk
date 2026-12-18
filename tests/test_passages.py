from app import engine as e


def test_word_number(monkeypatch):
    responses = iter(['{"answer":"8 GPUs","source":1,"additional":0}', '{"supported":true}'])
    monkeypatch.setattr(e, "_ask_model", lambda *args: next(responses))
    assert e.generate("How many GPUs?", [{"ref":1,"text":"Training used eight GPUs."}])=="8 GPUs [1]"


def test_bad_format_does_not_claim_missing(monkeypatch):
    monkeypatch.setattr(e, "_ask_model", lambda *args: "broken")
    sources=[{"ref":1,"text":"Our experiment"}]
    assert e.validate_answer(e.generate("What is this?",sources),sources)==e.FORMAT_ERROR


def test_front_matter():
    chunks=[dict(text=text,chunk=i,page=i) for i,text in enumerate(
        ["Title and team","Abstract\nWe introduce an encoder.","Main contribution of related research."],1)]
    matrix=e.vectors([c["text"] for c in chunks],"preview")
    for question,expected in [("Who are the authors?",1),("What is the main contribution?",2)]:
        hits=e.rank_sources(chunks,matrix,e.vectors([question],"preview"),question,2)
        assert expected in [h["page"] for h in hits]
