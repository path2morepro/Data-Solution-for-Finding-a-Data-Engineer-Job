import json
import smtplib
from datetime import datetime
from unittest.mock import Mock

import duckdb
import pytest

import notify


def job(title, user_id="me", city="Lund", deadline=datetime(2027, 1, 31), place=1):
    return {
        "user_id": user_id, "title": title, "company": "Company", "city": city, "level": "junior",
        "published_at": datetime(2026, 12, 19), "deadline": deadline, "link": "https://link", "place": place,
    }


# C8: read users and jobs from a small temporary database, per user and best first, with 2 bad rows per source
def test_read_tables(monkeypatch, tmp_path):
    path = tmp_path / "test.duckdb"
    with duckdb.connect(str(path)) as database:
        database.execute('''create table "user" as select * from (values ('b', 'b@example.com'), ('a', 'a@example.com')) as t(user_id, email)''')
        database.execute("create table matches as select * from (values ('b', 'B first', 1), ('a', 'A second', 2), ('a', 'A first', 1)) as t(user_id, title, place)")
        for source in ["jobtech", "arbeitnow", "greenhouse"]:
            database.execute(f"create table {source}_bad_ads as select * from range(2)")
            # Trace: from range(2) ? return the first 2 rows from bad_rows
    monkeypatch.setattr(notify, "DATABASE", path)  # notify.py now reads the temporary one
    users, jobs, bad_rows = notify.read_tables()
    assert users == [("a", "a@example.com"), ("b", "b@example.com")]
    assert [job["title"] for job in jobs] == ["A first", "A second", "B first"]
    assert bad_rows == 6


# C8: one job -> everything I need to apply
def test_one_job():
    summary = notify.write_summary([job("New job")])
    assert "1 new matching jobs" in summary
    assert "New job" in summary
    assert "Published 19 Dec | Apply by 31 Jan" in summary


# C8: no jobs -> still a summary, for the terminal
def test_no_jobs():
    assert "No jobs today" in notify.write_summary([])


# C8: no city or deadline -> still readable
def test_missing_city_and_deadline():
    summary = notify.write_summary([job("New job", city=None, deadline=None)])
    assert "no city" in summary
    assert "No deadline" in summary
    assert "None" not in summary


# C8: the problem report says what went wrong
def test_problems():
    problems = notify.write_problems(6, failed_sources=["JobTech"], warnings=["d3_few_bad_rows"])
    assert "Could not fetch: JobTech" in problems
    assert "Test warnings: d3_few_bad_rows" in problems
    assert "Bad rows so far: 6" in problems


# Fake Gmail, fake Azure and two users: me and a friend. My Gmail for the report is in conftest.py
@pytest.fixture
def gmail(monkeypatch):
    class FakeGmail:
        sent = []      # the messages it was asked to send
        broken = []    # addresses that fail
        def __init__(self, server, port, timeout): pass
        def __enter__(self): return self
        def __exit__(self, *args): pass
        def login(self, address, password): pass
        def send_message(self, message):
            if message["To"] in FakeGmail.broken:
                raise smtplib.SMTPRecipientsRefused({})
            FakeGmail.sent.append(message)

    monkeypatch.setattr(notify.smtplib, "SMTP_SSL", FakeGmail)
    users = [("friend", "friend@example.com"), ("me", "my.old.inbox@example.com")]
    jobs = [job("Friend's job", user_id="friend"), job("My job", user_id="me")]
    monkeypatch.setattr(notify, "read_tables", lambda: (users, jobs, 0))
    monkeypatch.setattr(notify, "failed_today", lambda: ["JobTech"])
    monkeypatch.setattr(notify, "test_warnings", lambda: [])
    monkeypatch.setattr(notify, "sent_today", lambda user_id: False)
    return FakeGmail


@pytest.fixture
def save_sent(monkeypatch):
    fake = Mock()
    monkeypatch.setattr(notify, "save_sent", fake)
    return fake


def emails(gmail):
    return {message["To"]: message.get_content() for message in gmail.sent}


# C9: one email per user with only their jobs, no problems in them. Each is saved as sent.
def test_one_email_per_user(gmail, save_sent):
    notify.notify()
    sent = emails(gmail)
    assert "Friend's job" in sent["friend@example.com"] and "My job" not in sent["friend@example.com"]
    assert "My job" in sent["my.old.inbox@example.com"] and "Friend's job" not in sent["my.old.inbox@example.com"]
    assert "Could not fetch" not in sent["friend@example.com"] + sent["my.old.inbox@example.com"]
    save_sent.assert_any_call("friend", [job("Friend's job", user_id="friend")])
    save_sent.assert_any_call("me", [job("My job", user_id="me")])


# C9: no jobs for one user -> no email to them, but the day is saved as done, so the backup doesn't run again
def test_no_jobs_no_email(gmail, save_sent, monkeypatch):
    users = [("friend", "friend@example.com"), ("me", "my.old.inbox@example.com")]
    monkeypatch.setattr(notify, "read_tables", lambda: (users, [job("My job", user_id="me")], 0))
    notify.notify()
    assert list(emails(gmail)) == ["my.old.inbox@example.com", "me@example.com"]  # my jobs, then the report
    save_sent.assert_any_call("friend", [])


# C9: a problem -> a report in its own email to my Gmail
def test_problem_report(gmail, save_sent):
    notify.notify()
    [report] = [message for message in gmail.sent if message["Subject"].startswith("Pipeline problems")]
    # Trace: get from conftest.py
    assert report["To"] == "me@example.com"
    assert "Could not fetch: JobTech" in report.get_content()


# C9: no problem -> no report
def test_no_problem_no_report(gmail, save_sent, monkeypatch):
    monkeypatch.setattr(notify, "failed_today", lambda: [])
    notify.notify()
    assert "me@example.com" not in emails(gmail)


# C9: one address fails -> the others still get theirs, the failed one isn't saved, and the task fails
def test_one_address_fails(gmail, save_sent):
    gmail.broken = ["friend@example.com"]
    with pytest.raises(RuntimeError, match="friend"):
        notify.notify()
    assert list(emails(gmail)) == ["my.old.inbox@example.com", "me@example.com"]  # my jobs, then the report
    save_sent.assert_called_once_with("me", [job("My job", user_id="me")])


# C9: a retry after a failure -> only users without today's email get one
def test_retry_sends_once(gmail, save_sent, monkeypatch):
    monkeypatch.setattr(notify, "sent_today", lambda user_id: user_id == "me")
    notify.notify()
    assert list(emails(gmail)) == ["friend@example.com", "me@example.com"]  # the friend, then the report


# C9: no key -> prints, sends and saves nothing
def test_no_key(gmail, save_sent, monkeypatch, capsys):
    monkeypatch.delenv("GMAIL_APP_PASSWORD")
    notify.notify()
    assert "My job" in capsys.readouterr().out
    assert not gmail.sent
    assert not save_sent.called


# C8: read the warnings from the last dbt build
def test_warnings(monkeypatch, tmp_path):
    (tmp_path / "target").mkdir()
    results = [
        {"unique_id": "test.jobs.d3_few_bad_rows", "status": "warn"},
        {"unique_id": "test.jobs.d1_todays_file_has_ads", "status": "pass"},
    ]
    (tmp_path / "target" / "run_results.json").write_text(json.dumps({"results": results}))
    monkeypatch.setattr(notify, "DBT_FOLDER", tmp_path)
    assert notify.test_warnings() == ["d3_few_bad_rows"]
