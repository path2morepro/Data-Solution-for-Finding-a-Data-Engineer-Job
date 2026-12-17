from datetime import date, datetime, timedelta
from unittest.mock import Mock

import duckdb
import pytest

import notify

TODAY = date.today()
YESTERDAY = TODAY - timedelta(days=1)


# Small temporary database with the given jobs and 2 bad rows per source
def make_database(monkeypatch, folder, jobs):
    path = folder / "test.duckdb"
    with duckdb.connect(str(path)) as database:
        database.execute(
            """
            create table matches (
                title text, company text, city text, level text,
                deadline timestamp, link text, first_seen date, place int
            )
            """
        )
        for job in jobs:
            database.execute("insert into matches values (?, ?, ?, ?, ?, ?, ?, ?)", job)
            # Trace: from range(2) ? return the first 2 rows from bad_rows
        for source in ["jobtech", "arbeitnow", "greenhouse"]:
            database.execute(f"create table {source}_bad_ads as select * from range(2)")
    monkeypatch.setattr(notify, "DATABASE", path)  # notify.py now reads the temporary one


def job(title, first_seen=TODAY, city="Lund", deadline=datetime(2027, 1, 31), place=1):
    return [title, "Company", city, "junior", deadline, "https://link", first_seen, place]


# C8: only jobs first seen today are shown
def test_only_new_jobs(monkeypatch, tmp_path):
    make_database(monkeypatch, tmp_path, [job("New job"), job("Old job", first_seen=YESTERDAY)])
    summary = notify.write_summary()
    assert "1 new matching jobs" in summary
    assert "New job" in summary
    assert "Apply by 31 Jan" in summary
    assert "Old job" not in summary
    assert "Bad rows so far: 6" in summary


# C8: the best job comes first
def test_best_first(monkeypatch, tmp_path):
    make_database(monkeypatch, tmp_path, [job("Second", place=2), job("First", place=1)])
    summary = notify.write_summary()
    assert summary.index("First") < summary.index("Second")


# C8: no jobs -> still a summary
def test_no_jobs(monkeypatch, tmp_path):
    make_database(monkeypatch, tmp_path, [])
    assert "No jobs today" in notify.write_summary()


# C8: no city or deadline -> still readable
def test_missing_city_and_deadline(monkeypatch, tmp_path):
    make_database(monkeypatch, tmp_path, [job("New job", city=None, deadline=None)])
    summary = notify.write_summary()
    assert "no city" in summary
    assert "No deadline" in summary
    assert "None" not in summary


# Fake Resend: remembers what it was asked to send
@pytest.fixture
def resend(monkeypatch):
    fake = Mock(return_value=Mock(ok=True))
    # Trace: notify->send_email->requests
    monkeypatch.setattr(notify.requests, "post", fake)
    monkeypatch.setattr(notify, "write_summary", lambda: "my summary")
    return fake


# C9: key -> the summary is sent to me
def test_sends_email(resend):
    notify.notify()
    email = resend.call_args.kwargs["json"]
    # Trace: get from conftest.py
    assert email["to"] == "me@example.com"
    assert email["text"] == "my summary"


# C9: Resend error -> stops
def test_email_error(resend):
    resend.return_value = Mock(ok=False, text="invalid key")
    with pytest.raises(RuntimeError, match="invalid key"):
        notify.notify()


# C9: no key -> prints, sends nothing
def test_no_key(resend, monkeypatch, capsys):
    monkeypatch.delenv("RESEND")
    notify.notify()
    assert "my summary" in capsys.readouterr().out
    assert not resend.called
