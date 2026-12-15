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
    return response

# Trace: I feel like there are only functions and nothing call them or pass parameters
# Trace: how does this work?
# Answer: pytest calls them. It finds every function named test_* and runs it.
#   It also fills in the parameters by name: a test that asks for 'storage' gets
#   the result of the storage() fixture below. 'monkeypatch' is built into pytest.
# Fake Azure storage: a dictionary of file name -> content
@pytest.fixture
def storage(monkeypatch):
    files = {}

    class FakeBlobClient:
        def __init__(self, name):
            self.name = name
        # Trace: this is a function can initialize an instance but bro no code call this
        # Answer: fetch.py calls it: BlobClient.from_connection_string(AZURE_KEY, ...).
        #   Then cls(name) below creates the instance, and that runs __init__.
        @classmethod
        def from_connection_string(cls, key, container, name):
            return cls(name)

        def upload_blob(self, content, overwrite=False):
            if self.name in files and not overwrite:
                raise FileExistsError(self.name)
            files[self.name] = content
    # Trace: It seems like this call passing FakeBlobClient into fetch
    # Answer: Close: it replaces, not passes. The name BlobClient inside fetch.py now
    #   points to the fake class. pytest puts the real one back after each test.
    # Trace: so once test_* function gets called, this fake client will return as a parameter, another parameter is an empty
    # Answer: Almost: 'storage' is what this function returns, so it is the 'files'
    #   dictionary (empty at the start), not the fake client. The fake client goes into
    #   fetch.py and writes to that same dictionary. The other parameter, 'monkeypatch',
    #   is not empty: it is pytest's tool for replacing things.
    monkeypatch.setattr(fetch, "BlobClient", FakeBlobClient)  # fetch.py now uses the fake one
    return files


# C1: the answer is saved unchanged, in a file named after today
def test_saves_answer(monkeypatch, storage):
    answer = api_answer(total=3)
    # Trace: what about this one? why lambda? why *?
    # Answer: Same trick: requests.get now returns our fake answer.
    #   lambda = a small function without a name; this one always returns 'answer'.
    #   *args, **kwargs = accept any arguments, because fetch() passes a URL, params and timeout.
    monkeypatch.setattr(requests, "get", lambda *args, **kwargs: answer)
    fetch.fetch()
    # Trace: what are they comparing?  fake fetch vs fake fetch?
    # Answer: The fetch() is real, only the API and Azure around it are fake.
    #   Left: what fetch() saved. Right: what it should have saved
    #   (one file, named after today, with the API answer unchanged).
    # Trace: So it actually tests if fetch() runs normally meanwhile all the resources it used are fake
    # Answer: Yes, and also that it saves the right thing: the assert checks file name and content.
    # Trace: but what are we testing? we just test if it runs normally, not if it corrupts what will it do, right?
    # Trace: in the other words, we didn't define in which situation this code will crash.
    # Answer: Right for this test: it only covers the good case. The bad cases are
    #   test_api_error and test_too_many_ads below: there fetch() must stop and save nothing.
    # Trace: and also there is no any parameters in definition of fetch(), how client and api can be replaced, 
    # Trace: because what i think is: if we want to offer a fake client and api, we might need to pass fake variables into this function
    # Trace: but in fecth() function nothing can be passed 
    # Answer: Passing them in is a good way too (called 'dependency injection'), but not the only one.
    #   fetch() looks up the names 'BlobClient' and 'requests.get' each time it runs.
    #   monkeypatch changes what those names point to before we call fetch(),
    #   so it finds the fakes without any parameters.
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
        fetch.fetch()
    assert storage == {}


# C1: more than 100 ads -> stops, saves nothing
def test_too_many_ads(monkeypatch, storage):
    monkeypatch.setattr(requests, "get", lambda *args, **kwargs: api_answer(total=101))
    with pytest.raises(RuntimeError):
        fetch.fetch()
    assert storage == {}
