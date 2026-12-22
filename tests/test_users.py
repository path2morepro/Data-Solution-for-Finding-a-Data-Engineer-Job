# The users' profiles: what fetch searches for
import tracking


# Titles and skills of all users: each once, in lower case, without spaces around
def test_search_words(monkeypatch):
    users = [
        {"user_id": "a", "job_titles": ["Data Engineer", "data analyst "]},
        {"user_id": "b", "job_titles": ["data engineer"], "skills": ["CFD", "Data Engineer", ""]},
        {"user_id": "c", "job_titles": [], "skills": None},
    ]
    monkeypatch.setattr(tracking, "load_users", lambda: users)
    assert tracking.search_words() == ["cfd", "data analyst", "data engineer"]


# No users yet -> search for "data engineer", as before
def test_no_users(monkeypatch):
    monkeypatch.setattr(tracking, "load_users", lambda: [])
    assert tracking.search_words() == ["data engineer"]
