from datetime import date, timedelta

import requests
from azure.storage.blob import BlobClient

from settings import AZURE_KEY, RAW_CONTAINER, SEARCH_TEXT, FORMEDLINGEN_URL
from tracking import days_back

MAX_ADS=100


def fetch():
    # Ask the API for ads published since the last good fetch, normally yesterday
    since = date.today() - timedelta(days=days_back(RAW_CONTAINER))
    response = requests.get(
        FORMEDLINGEN_URL,
        params={
            "q": SEARCH_TEXT,
            "published-after": f"{since}T00:00:00",
        },
        timeout=30,
    )
    response.raise_for_status()
    # Trace: Formedlingar will only return 10 ads as default 
    total = response.json()["total"]["value"]
    if total > MAX_ADS:
        raise RuntimeError(f"{total} ads found, but only {MAX_ADS} can be fetched")

    # Save the answer unchanged in Azure
    file_name = f"{date.today()}.json"
    file = BlobClient.from_connection_string(AZURE_KEY, RAW_CONTAINER, file_name)
    file.upload_blob(response.content, overwrite=True)  # one file per day, so a rerun replaces it

if __name__ == "__main__":
    fetch()
