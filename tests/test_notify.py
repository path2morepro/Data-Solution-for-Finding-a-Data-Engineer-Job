import json
from datetime import datetime
from unittest.mock import Mock

import duckdb
import pytest

import notify


def job(title, city="Lund", deadline=datetime(2027, 1, 31), place=1):
    return {
        "title": title, "company": "Company", "city": city, "level": "junior",
        "published_at": datetime(2026, 12, 19), "deadline": deadline, "link": "https://link", "place": place,
    }


# C8: read the jobs from a small temporary database, best first, with 2 bad rows per source
def test_read_tables(monkeypatch, tmp_path):
    path = tmp_path / "test.duckdb"
    with duckdb.connect(str(path)) as database:
        database.execute("create table matches as select * from (values ('Second', 2), ('First', 1)) as t(title, place)")
        for source in ["jobtech", "arbeitnow", "greenhouse"]:
            database.execute(f"create table {source}_bad_ads as select * from range(2)")
            # Trace: from range(2) ? return the first 2 rows from bad_rows
    monkeypatch.setattr(notify, "DATABASE", path)  # notify.py now reads the temporary one
    jobs, bad_rows = notify.read_tables()
    assert jobs == [{"title": "First", "place": 1}, {"title": "Second", "place": 2}]
    assert bad_rows == 6


# C8: one job -> everything I need to apply
def test_one_job():
    summary = notify.write_summary([job("New job")], bad_rows=6)
    assert "1 new matching jobs" in summary
    assert "New job" in summary
    assert "Published 19 Dec | Apply by 31 Jan" in summary
    assert "Bad rows so far: 6" in summary


# C8: no jobs -> still a summary
def test_no_jobs():
    assert "No jobs today" in notify.write_summary([], bad_rows=0)


# C8: no city or deadline -> still readable
def test_missing_city_and_deadline():
    summary = notify.write_summary([job("New job", city=None, deadline=None)], bad_rows=0)
    assert "no city" in summary
    assert "No deadline" in summary
    assert "None" not in summary


# C8: the summary says what went wrong
def test_problems():
    summary = notify.write_summary([], 0, failed_sources=["JobTech"], warnings=["d3_few_bad_rows"])
    assert "Could not fetch: JobTech" in summary
    assert "Test warnings: d3_few_bad_rows" in summary


# Fake Resend and fake Azure: remember what they were asked to do
@pytest.fixture
def resend(monkeypatch):
    fake = Mock(return_value=Mock(ok=True))
    # Trace: notify->send_email->requests
    monkeypatch.setattr(notify.requests, "post", fake)
    monkeypatch.setattr(notify, "read_tables", lambda: ([job("New job")], 0))
    monkeypatch.setattr(notify, "failed_today", lambda: [])
    monkeypatch.setattr(notify, "test_warnings", lambda: [])
    return fake


@pytest.fixture
def save_sent(monkeypatch):
    fake = Mock()
    monkeypatch.setattr(notify, "save_sent", fake)
    return fake


# C9: key -> the summary is sent to me, and the jobs are saved as sent
def test_sends_email(resend, save_sent):
    notify.notify()
    email = resend.call_args.kwargs["json"]
    # Trace: get from conftest.py
    assert email["to"] == "me@example.com"
    assert "New job" in email["text"]
    save_sent.assert_called_once_with([job("New job")])


# C9: Resend error -> stops, and the jobs are not saved as sent
def test_email_error(resend, save_sent):
    resend.return_value = Mock(ok=False, text="invalid key")
    with pytest.raises(RuntimeError, match="invalid key"):
        notify.notify()
    assert not save_sent.called


# C9: no key -> prints, sends and saves nothing
def test_no_key(resend, save_sent, monkeypatch, capsys):
    monkeypatch.delenv("RESEND")
    notify.notify()
    assert "New job" in capsys.readouterr().out
    assert not resend.called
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
