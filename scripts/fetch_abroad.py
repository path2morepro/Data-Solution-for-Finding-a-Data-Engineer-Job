import json
from datetime import date, datetime, timedelta

import requests
from azure.storage.blob import BlobClient
from settings import AZURE_KEY, RAW_CONTAINER, SEARCH_TEXT, ARBEITNOW_URL, GREENHOUSE_URL, COMPANIES

# These APIs can't search, so do it here: same words and same days as JobTech
def is_wanted(text, published):
    yesterday = date.today() - timedelta(days=1)
    return SEARCH_TEXT in text.lower() and published >= yesterday


# Save in Azure, in one folder per source
def save(source, ads):
    file_name = f"{source}/{date.today()}.json"
    file = BlobClient.from_connection_string(AZURE_KEY, RAW_CONTAINER, file_name)
    file.upload_blob(json.dumps({"hits": ads}), overwrite=True)
    # Trace: the print will show up in the log
    print(f"Fetched {len(ads)} ads from {source}")
    


def fetch_arbeitnow():
    # Read page by page, newest first, until a page has only old ads
    yesterday = date.today() - timedelta(days=1)
    ads = {}  # by id, because the same ad can be on two pages
    page = 1
    # Trace: set a upper limit to api request times manually
    # Trace: arbeitnow can only return one page for one call
    # Trace: so maybe 50 pages for upper limit
    while True:
        response = requests.get(ARBEITNOW_URL, params={"page": page}, timeout=30)
        response.raise_for_status()
        jobs = response.json()["data"]
        dates = [date.fromtimestamp(job["created_at"]) for job in jobs]

        for job, published in zip(jobs, dates):
            if is_wanted(job["title"] + job["description"], published):
                ads[job["slug"]] = job

        if not jobs or max(dates) < yesterday:
            break
        page += 1
    ads = list(ads.values())
    save("arbeitnow", ads)


def fetch_greenhouse():
    # One request per company
    ads = []
    for company in COMPANIES:
        response = requests.get(
            GREENHOUSE_URL.format(company=company), params={"content": "true"}, timeout=30
        )
        response.raise_for_status()
        for job in response.json()["jobs"]:
            published = datetime.fromisoformat(job["first_published"]).date()
            if is_wanted(job["title"] + job["content"], published):
                ads.append(job)
    save("greenhouse", ads)

if __name__ == "__main__":
    fetch_arbeitnow()
    fetch_greenhouse()
