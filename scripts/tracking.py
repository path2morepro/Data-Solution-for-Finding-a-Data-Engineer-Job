# What the pipeline remembers between two runs. GitHub forgets everything, Azure doesn't.
import json
import re
from datetime import date, datetime

from azure.storage.blob import BlobClient, ContainerClient

from settings import AZURE_KEY, MAX_DAYS_BACK, TRACKING_CONTAINER


# How many days since the last good run? A good run leaves a file with the date in its name.
def days_back(container, folder=""):
    files = ContainerClient.from_connection_string(AZURE_KEY, container).list_blob_names()
    found = [re.match(folder + r"(\d{4}-\d{2}-\d{2})", file) for file in files]
    dates = [date.fromisoformat(match[1]) for match in found if match]

    # Today doesn't count, so a second run today looks back just as far as the first
    earlier = [day for day in dates if day < date.today()]
    if not earlier:
        return MAX_DAYS_BACK
    return min((date.today() - max(earlier)).days, MAX_DAYS_BACK)


# dbt can't read an empty folder, so there is always one empty file
def make_start_file():
    file = BlobClient.from_connection_string(AZURE_KEY, TRACKING_CONTAINER, "sent/start.json")
    file.upload_blob("[]", overwrite=True)


# Save the jobs of one email in a new file. Old files are never changed.
def save_sent(jobs):
    now = datetime.now()
    rows = [{"sent_at": now.isoformat(timespec="seconds"), **job} for job in jobs]
    file_name = f"sent/{now:%Y-%m-%dT%H%M%S}.json"
    file = BlobClient.from_connection_string(AZURE_KEY, TRACKING_CONTAINER, file_name)
    file.upload_blob(json.dumps(rows, default=str, ensure_ascii=False))  # str: JSON has no dates
    print(f"Saved {len(jobs)} sent jobs")
