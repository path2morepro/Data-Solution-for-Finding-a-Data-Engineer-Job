# C10: what happens after a failure
import json
from datetime import date, datetime, timedelta
from unittest.mock import Mock

import pytest

import run
import tracking


# A file name from some days ago
def file(days_ago, folder=""):
    return f"{folder}{date.today() - timedelta(days=days_ago)}.json"


@pytest.mark.parametrize("files, expected", [
    ([file(1), file(5)], 1),                  # normal day
    ([file(2)], 2),                           # missed one day
    ([file(9)], 3),                           # long gap: at most 3
    ([], 3),                                  # first run ever
    ([file(0), file(2)], 2),                  # second run today
    ([file(1, "arbeitnow/"), file(2)], 2),    # files from other folders don't count
])
def test_days_back(monkeypatch, files, expected):
    container = Mock(list_blob_names=lambda: files)
    monkeypatch.setattr(tracking.ContainerClient, "from_connection_string", lambda *args: container)
    assert tracking.days_back("raw") == expected


# An email with 1 job -> a new file with the user, that job and the time
def test_save_sent(monkeypatch):
    blob = Mock()
    monkeypatch.setattr(tracking.BlobClient, "from_connection_string", blob)
    tracking.save_sent("me", [{"ad_id": "1", "published_at": datetime(2026, 12, 19, 14)}])
    assert blob.call_args.args[2].startswith(f"sent/{date.today()}T")
    assert blob.call_args.args[2].endswith("_me.json")
    [row] = json.loads(blob.return_value.upload_blob.call_args.args[0])
    assert row["ad_id"] == "1"
    assert row["published_at"] == "2026-12-19 14:00:00"
    assert row["sent_at"].startswith(str(date.today()))


# One broken source -> the others still run, and I know which one failed
def test_one_source_fails(monkeypatch):
    broken, fine = Mock(side_effect=ConnectionError), Mock()
    monkeypatch.setattr(run, "SOURCES", {"A": broken, "B": fine})
    monkeypatch.setattr(run.time, "sleep", lambda seconds: None)
    run.fetch_all()
    assert broken.call_count == 3
    assert fine.call_count == 1


# All sources broken -> stop
def test_all_sources_fail(monkeypatch):
    monkeypatch.setattr(run, "SOURCES", {"A": Mock(side_effect=ConnectionError)})
    monkeypatch.setattr(run.time, "sleep", lambda seconds: None)
    with pytest.raises(RuntimeError, match="All sources failed"):
        run.fetch_all()


# The email says which sources have no file from today
def test_failed_today(monkeypatch):
    files = [file(0), file(1, "arbeitnow/"), file(0, "greenhouse/")]
    container = Mock(list_blob_names=lambda: files)
    monkeypatch.setattr(tracking.ContainerClient, "from_connection_string", lambda *args: container)
    assert tracking.failed_today() == ["Arbeitnow"]


# Backup run: skip if Airflow already sent today's email
@pytest.mark.parametrize("files, expected", [
    (["sent/start.json", file(1, "sent/").replace(".json", "T063000.json")], False),
    ([file(0, "sent/").replace(".json", "T063000.json")], True),
])
def test_sent_today(monkeypatch, files, expected):
    container = Mock(list_blob_names=lambda: files)
    monkeypatch.setattr(tracking.ContainerClient, "from_connection_string", lambda *args: container)
    assert tracking.sent_today() == expected


# A retry: was today's email already sent to this user?
@pytest.mark.parametrize("user_id, expected", [("me", True), ("friend", False), (None, True)])
def test_sent_today_to_user(monkeypatch, user_id, expected):
    files = [file(0, "sent/").replace(".json", "T063000_me.json"), file(1, "sent/").replace(".json", "T063000_friend.json")]
    container = Mock(list_blob_names=lambda: files)
    monkeypatch.setattr(tracking.ContainerClient, "from_connection_string", lambda *args: container)
    assert tracking.sent_today(user_id) == expected
