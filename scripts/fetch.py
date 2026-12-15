from datetime import date, timedelta

import requests
from azure.storage.blob import BlobClient

from settings import AZURE_KEY, RAW_CONTAINER, SEARCH_TEXT

API_URL = "https://jobsearch.api.jobtechdev.se/search"
MAX_ADS = 100


def fetch():
    # Ask the API for ads published since yesterday
    yesterday = date.today() - timedelta(days=1)
    response = requests.get(
        API_URL,
        params={
            "q": SEARCH_TEXT,
            "published-after": f"{yesterday}T00:00:00",
            "limit": MAX_ADS,
        },
        timeout=30,
    )
    response.raise_for_status()

    # Stop if the API has more ads than one request can return
    total = response.json()["total"]["value"]
    if total > MAX_ADS:
        raise RuntimeError(f"{total} ads found, but only {MAX_ADS} can be fetched")

    # Save the answer unchanged in Azure
    file_name = f"{date.today()}.json"
    file = BlobClient.from_connection_string(AZURE_KEY, RAW_CONTAINER, file_name)
    file.upload_blob(response.content, overwrite=True)  # one file per day, so a rerun replaces it
    print(f"Fetched {total} ads")


if __name__ == "__main__":
    fetch()
