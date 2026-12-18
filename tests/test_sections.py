from app import engine as e
import pytest

chunks = [{"text":text} for text in [
    "Profile", "Misc", "Other", "TRAINING",
    "TECHNICAL SKILLS\nProgramming & Software Engineering: SQL, Go.",
    "EDUCATION\nMSc Data Science (Merit) — Example University\nBSc Maths — Test College\nSELECTED PROJECTS\nAtlas RAG Assistant — Python | Ollama | FAISS",
    "PROFESSIONAL EXPERIENCE\nDeveloper — Company | Remote 2022 – 2024"]]


@pytest.mark.parametrize("question,expected",[
    ("What is Mariam's educational background?",["Example University","Test College","Merit"]),
    ("Which project is most relevant to a Generative AI Engineer position and why?",["Atlas","because","FAISS"]),
    ("- لخص السيرة الذاتية في خمس نقاط.",["ماجستير","Developer","SQL","Atlas","بكالوريوس"])])
def test_entries(question,expected):
    matrix=e.vectors([c["text"] for c in chunks],"preview")
    sources=e.rank_sources(chunks,matrix,e.vectors([question],"preview"),question,4)
    answer=e.validate_answer(e.generate(question,sources),sources)
    assert all(term in answer for term in expected)
    if "خمس" in question:
        assert len(answer.splitlines())==5


@pytest.mark.parametrize("question",["Describe her PhD research.","Why did she choose Oxford University?", "What is her favourite language?"])
def test_no_override(question):
    assert e.sections.intent(question) is None
