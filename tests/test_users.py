# The users' profiles: what fetch searches for
import tracking


# Titles of all users: each once, in lower case, without spaces around
def test_all_titles(monkeypatch):
    users = [
        {"user_id": "a", "job_titles": ["Data Engineer", "data analyst "]},
        {"user_id": "b", "job_titles": ["data engineer"]},
    ]
    monkeypatch.setattr(tracking, "load_users", lambda: users)
    assert tracking.all_titles() == ["data analyst", "data engineer"]


# No users yet -> search for "data engineer", as before
def test_no_users(monkeypatch):
    monkeypatch.setattr(tracking, "load_users", lambda: [])
    assert tracking.all_titles() == ["data engineer"]
