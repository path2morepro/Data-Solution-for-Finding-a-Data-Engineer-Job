from datetime import datetime, timedelta
from unittest.mock import Mock

import pytest
import requests

import fetch_abroad

NOW = datetime.now()
LAST_WEEK = NOW - timedelta(days=7)


# Remember what would be saved, instead of saving it in Azure

@pytest.fixture
def storage(monkeypatch):
    files = {}
    monkeypatch.setattr(fetch_abroad, "save", lambda source, ads: files.update({source: ads}))
    monkeypatch.setattr(fetch_abroad, "days_back", lambda container, folder: 1)  # the last fetch was yesterday
    monkeypatch.setattr(fetch_abroad.time, "sleep", lambda seconds: None)  # don't wait in tests
    monkeypatch.setattr(fetch_abroad, "search_words", lambda: ["data engineer"])  # one user, one title
    return files


# Arbeitnow: keep new data engineer ads once, and stop at the page with only old ads
def test_arbeitnow(monkeypatch, storage):
    def job(slug, title, published):
        return {"slug": slug, "title": title, "description": "", "created_at": published.timestamp()}

    pages = {  # "new" is on two pages
        1: [job("new", "Data Engineer", NOW), job("other", "Chef", NOW)],
        2: [job("new", "Data Engineer", NOW), job("page 2", "Data Engineer", NOW), job("old", "Data Engineer", LAST_WEEK)],
        3: [job("older", "Data Engineer", LAST_WEEK)],
    }
    monkeypatch.setattr(
        requests, "get", lambda url, params, timeout: Mock(json=lambda: {"data": pages[params["page"]]})
    )
    fetch_abroad.fetch_arbeitnow()
    assert [ad["slug"] for ad in storage["arbeitnow"]] == ["new", "page 2"]


# Greenhouse: ask every company, keep only new data engineer ads
def test_greenhouse(monkeypatch, storage):
    def job(title, published):
        return {"title": title, "content": "", "first_published": published.astimezone().isoformat()}

    jobs = [job("Data Engineer", NOW), job("Chef", NOW), job("Data Engineer", LAST_WEEK)]
    monkeypatch.setattr(requests, "get", lambda *args, **kwargs: Mock(json=lambda: {"jobs": jobs}))
    monkeypatch.setattr(fetch_abroad, "COMPANIES", ["a", "b"])
    fetch_abroad.fetch_greenhouse()
    assert len(storage["greenhouse"]) == 2


# Arbeitnow was down for 2 days -> also take the ads from those days
def test_looks_back(monkeypatch, storage):
    two_days_ago = NOW - timedelta(days=2)
    ad = {"slug": "missed", "title": "Data Engineer", "description": "", "created_at": two_days_ago.timestamp()}
    pages = {1: [ad], 2: []}
    monkeypatch.setattr(
        requests, "get", lambda url, params, timeout: Mock(json=lambda: {"data": pages[params["page"]]})
    )
    monkeypatch.setattr(fetch_abroad, "days_back", lambda container, folder: 3)
    fetch_abroad.fetch_arbeitnow()
    assert storage["arbeitnow"] == [ad]


# Two users: a job that fits either one of them is kept
def test_any_title(monkeypatch, storage):
    def job(title):
        return {"title": title, "content": "", "first_published": NOW.astimezone().isoformat()}

    jobs = [job("Data Engineer"), job("Data Analyst"), job("Chef")]
    monkeypatch.setattr(requests, "get", lambda *args, **kwargs: Mock(json=lambda: {"jobs": jobs}))
    monkeypatch.setattr(fetch_abroad, "COMPANIES", ["a"])
    monkeypatch.setattr(fetch_abroad, "search_words", lambda: ["data analyst", "data engineer"])
    fetch_abroad.fetch_greenhouse()
    assert [ad["title"] for ad in storage["greenhouse"]] == ["Data Engineer", "Data Analyst"]
