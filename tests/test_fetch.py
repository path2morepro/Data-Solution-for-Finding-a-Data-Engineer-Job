import json
from datetime import date, timedelta
from unittest.mock import Mock

import pytest
import requests

import fetch


# Fake API answer
def api_answer(total, status=200, hits=()):
    # build fake api answer by hand
    response = requests.Response()
    response.status_code = status
    response._content = json.dumps({"total": {"value": total}, "hits": list(hits)}).encode()
    # Trace: By default setting, it won't show up on the screen
    print(response)
    return response

# The ads in today's saved file
def saved_ads(storage):
    return json.loads(storage[f"{date.today()}.json"])["hits"]


@pytest.fixture
def storage(monkeypatch):
    files = {}

    class FakeBlobClient:
        def __init__(self, name):
            self.name = name
        @classmethod
        def from_connection_string(cls, key, container, name):
            return cls(name)

        def upload_blob(self, content, overwrite=False):
            if self.name in files and not overwrite:
                raise FileExistsError(self.name)
            files[self.name] = content
    # Trace: Everytime fetch calls BlobClient afterwards, it actually calls cls(name)
    # Trace: name probably means file_name in fetch() (today's date)
    monkeypatch.setattr(fetch, "BlobClient", FakeBlobClient)  # fetch.py now uses the fake one
    monkeypatch.setattr(fetch, "days_back", lambda container: 1)  # the last fetch was yesterday
    monkeypatch.setattr(fetch, "search_words", lambda: ["data engineer"])  # one user, one title

    # Trace: this return will be used to assign storage variable
    return files


# C1: If all the code run normally, in the most cases it won't fail.
def test_saves_answer(monkeypatch, storage):
    answer = api_answer(total=1, hits=[{"id": "1"}])
    # see if storage is assigned before fetch get called
    # run pytest -s tests/test_fetch.py::test_saves_answer
    print(storage)
    # Trace: Set the result of get as the created fake answer
    monkeypatch.setattr(requests, "get", lambda *args, **kwargs: answer)
    fetch.fetch()
    print(storage)
    assert saved_ads(storage) == [{"id": "1"}]


# C1: run twice -> still 1 file, with the newest answer
def test_run_twice(monkeypatch, storage):
    for ad_id in ["first", "second"]:
        answer = api_answer(total=1, hits=[{"id": ad_id}])
        monkeypatch.setattr(requests, "get", lambda *args, **kwargs: answer)
        fetch.fetch()
    assert list(storage) == [f"{date.today()}.json"]
    assert saved_ads(storage) == [{"id": "second"}]


# C1: the last fetch was 3 days ago -> ask for ads since then
def test_looks_back(monkeypatch, storage):
    get = Mock(return_value=api_answer(total=3))
    monkeypatch.setattr(requests, "get", get)
    monkeypatch.setattr(fetch, "days_back", lambda container: 3)
    fetch.fetch()
    three_days_ago = date.today() - timedelta(days=3)
    assert get.call_args.kwargs["params"]["published-after"] == f"{three_days_ago}T00:00:00"


# C1: API error -> stops, saves nothing
def test_api_error(monkeypatch, storage):
    monkeypatch.setattr(requests, "get", lambda *args, **kwargs: api_answer(total=3, status=500))
    with pytest.raises(requests.HTTPError):
        # Trace: it pass no api to fetch
        fetch.fetch()
    assert storage == {}


# C1: more than 100 ads -> stops, saves nothing
# Trace: too many job ads is actually a good thing, isn't it?
def test_too_many_ads(monkeypatch, storage):
    monkeypatch.setattr(requests, "get", lambda *args, **kwargs: api_answer(total=101))
    with pytest.raises(RuntimeError):
        fetch.fetch()
    assert storage == {}


# C1: two users' titles -> one request each, an ad found by both is saved once, and all ads are asked for
def test_two_titles(monkeypatch, storage):
    answers = {
        "data engineer": api_answer(total=2, hits=[{"id": "1"}, {"id": "2"}]),
        "data analyst": api_answer(total=2, hits=[{"id": "2"}, {"id": "3"}]),
    }
    get = Mock(side_effect=lambda url, params, timeout: answers[params["q"]])
    monkeypatch.setattr(requests, "get", get)
    monkeypatch.setattr(fetch, "search_words", lambda: ["data analyst", "data engineer"])
    fetch.fetch()
    assert sorted(ad["id"] for ad in saved_ads(storage)) == ["1", "2", "3"]
    assert get.call_args.kwargs["params"]["limit"] == 100  # the API gives only 10 without it
