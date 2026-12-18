from app.sections import extract_answer, intent


def test_degree_with_dates_and_duplicate_overlap():
    masters = "MSc Computing (Merit) — Example University Sep 2022 – Sep 2023"
    bachelors = "BSc Maths (GPA: 3.7/4.0) — Test College Sep 2018 – Jul 2022"
    sources = [{"ref":1,"text":masters}, {"ref":2,"text":masters+"\n"+bachelors}]
    answer = extract_answer(intent("What is Jane's educational background?"),sources)
    assert answer.count(masters)==1
    assert bachelors+" [2]" in answer


def test_wrapped_skills():
    text = """MSc Computing — Example University Sep 2022 – Sep 2023
BSc Maths — Test College Sep 2018 – Jul 2022
Atlas RAG — Python | SQL
Machine Learning: Python, hyperparameter
optimisation.
Generative AI: Ollama,
Qwen2.5, LLM evaluation."""
    answer = extract_answer("summary",[{"ref":1,"text":text}])
    assert "hyperparameter optimisation" in answer and "Ollama, Qwen2.5" in answer
    assert len(answer.splitlines())==5
