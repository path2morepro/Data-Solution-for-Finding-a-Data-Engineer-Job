import json
from datetime import date

import pytest
import requests

import fetch


# Fake API answer
def api_answer(total, status=200):
    # build fake api answer by hand
    response = requests.Response()
    response.status_code = status
    response._content = json.dumps({"total": {"value": total}, "hits": []}).encode()
    # Trace: By default setting, it won't show up on the screen
    print(response)
    return response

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

    # Trace: this return will be used to assign storage variable
    return files


# C1: If all the code run normally, in the most cases it won't fail.
def test_saves_answer(monkeypatch, storage):
    answer = api_answer(total=3)
    # see if storage is assigned before fetch get called
    # run pytest -s tests/test_fetch.py::test_saves_answer
    print(storage)
    # Trace: Set the result of get as the created fake answer
    monkeypatch.setattr(requests, "get", lambda *args, **kwargs: answer)
    fetch.fetch()
    print(storage)
    assert storage == {f"{date.today()}.json": answer.content}


# C1: run twice -> still 1 file, with the newest answer
def test_run_twice(monkeypatch, storage):
    for total in [3, 5]:
        answer = api_answer(total)
        monkeypatch.setattr(requests, "get", lambda *args, **kwargs: answer)
        fetch.fetch()
    assert storage == {f"{date.today()}.json": answer.content}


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
