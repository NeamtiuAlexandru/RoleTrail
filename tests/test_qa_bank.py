from applications.qa_bank import save, search, Answer


def test_qa(conn, monkeypatch):
    monkeypatch.setattr("applications.qa_bank.encode", lambda q: [float(q=="start"),float(q!="start")] + [0.0]*382)
    save(conn, Answer(question_text="start", answer_text="June", category="availability"))
    assert search(conn, "start", "availability")[0].answer_text == "June"
    assert not search(conn, "start", "salary")
    assert not search(conn, "pay", "availability")
