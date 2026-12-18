from app import engine as e
from app.excerpts import find


def test_numbered_question_and_wrapped_sentence():
    sources=[{"ref":2,"page":1,"text":"a previous fragment. We introduce a new architecture,\ncalled Comet, for joint classification. Other text"}]
    for q in ("1. What is the main contribution of this paper?", "What is the Comet architecture?"):
        assert e.generate(q,sources)=='“We introduce a new architecture, called Comet, for joint classification.” [2]'


def test_hardware():
    s=[{"ref":4,"text":"processing.\n4.3 Equipment and Training\nWe trained our models on one machine with 6 NVIDIA A100 GPUs."}]
    q="How many GPUs were used for training?"
    assert "6 NVIDIA A100 GPUs.” [4]" in e.generate(q,s)
    assert not find(q,s+[{"ref":1,"text":"Training used seven GPUs for the larger model."}])
    assert not find("How many GPUs were used for inference?",s)
    assert not find("Why did the authors use 80 GPUs?",s)


def test_recover_exact_uncited_text(monkeypatch):
    line="The orchard was planted at the end of spring."
    responses=iter(["{}",line,'{"supported":true}'])
    monkeypatch.setattr(e,"_ask_model",lambda *args:next(responses))
    assert e.generate("When was the orchard planted?",[{"ref":3,"text":line}])==line+" [3]"
