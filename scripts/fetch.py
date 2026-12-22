import json
from datetime import date, timedelta

import requests
from azure.storage.blob import BlobClient

from settings import AZURE_KEY, RAW_CONTAINER, FORMEDLINGEN_URL
from tracking import days_back, search_words

MAX_ADS=100


def fetch():
    # Ask the API once per job title or skill, for ads published since the last good fetch, normally yesterday
    since = date.today() - timedelta(days=days_back(RAW_CONTAINER))
    ads = {}  # by id, because one ad can match two words
    for word in search_words():
        response = requests.get(
            FORMEDLINGEN_URL,
            params={
                "q": word,
                "published-after": f"{since}T00:00:00",
                "limit": MAX_ADS,
            },
            timeout=30,
        )
        response.raise_for_status()
        # Trace: Formedlingar will only return 10 ads as default
        total = response.json()["total"]["value"]
        if total > MAX_ADS:
            raise RuntimeError(f"{total} ads found for '{word}', but only {MAX_ADS} can be fetched")
        for ad in response.json()["hits"]:
            ads[ad["id"]] = ad

    # Save all ads of the day in one file in Azure, in the same shape as the API answer
    file_name = f"{date.today()}.json"
    file = BlobClient.from_connection_string(AZURE_KEY, RAW_CONTAINER, file_name)
    file.upload_blob(json.dumps({"hits": list(ads.values())}), overwrite=True)  # one file per day: a rerun replaces it
    print(f"Fetched {len(ads)} ads from JobTech")

if __name__ == "__main__":
    fetch()
