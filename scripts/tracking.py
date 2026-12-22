# What the pipeline remembers between two runs. GitHub forgets everything, Azure doesn't.
import json
import re
from datetime import date, datetime

from azure.storage.blob import BlobClient, ContainerClient

from settings import AZURE_KEY, MAX_DAYS_BACK, RAW_CONTAINER, SEARCH_TEXT, TRACKING_CONTAINER

# Where each source saves its raw files
RAW_FOLDERS = {"JobTech": "", "Arbeitnow": "arbeitnow/", "Greenhouse": "greenhouse/"}


# A good run leaves a file with the date in its name. Which dates have one?
def file_dates(container, folder=""):
    files = ContainerClient.from_connection_string(AZURE_KEY, container).list_blob_names()
    found = [re.match(folder + r"(\d{4}-\d{2}-\d{2})", file) for file in files]
    return [date.fromisoformat(match[1]) for match in found if match]


# How many days since the last good run?
def days_back(container, folder=""):
    # Today doesn't count, so a second run today looks back just as far as the first
    earlier = [day for day in file_dates(container, folder) if day < date.today()]
    if not earlier:
        return MAX_DAYS_BACK
    return min((date.today() - max(earlier)).days, MAX_DAYS_BACK)


# Every user's profile: one file per user in tracking/users/
def load_users():
    container = ContainerClient.from_connection_string(AZURE_KEY, TRACKING_CONTAINER)
    names = container.list_blob_names(name_starts_with="users/")
    return [json.loads(container.download_blob(name).readall()) for name in names]


# The job titles and skills of all users together, each only once. Fetch searches for each of them.
def search_words():
    words = {word.strip().lower() for user in load_users()
             for word in user["job_titles"] + (user.get("skills") or [])}  # skills are optional
    return sorted(words - {""}) or [SEARCH_TEXT]  # no users yet: search as before


# Sources without a file from today
def failed_today():
    return [source for source, folder in RAW_FOLDERS.items() if date.today() not in file_dates(RAW_CONTAINER, folder)]


# Was today's email sent? To anyone, or to one user
def sent_today(user_id=None):
    files = ContainerClient.from_connection_string(AZURE_KEY, TRACKING_CONTAINER).list_blob_names()
    today = [file for file in files if file.startswith(f"sent/{date.today()}T")]
    return any(user_id is None or file.endswith(f"_{user_id}.json") for file in today)


# dbt can't read an empty folder, so there is always one empty file
def make_start_file():
    file = BlobClient.from_connection_string(AZURE_KEY, TRACKING_CONTAINER, "sent/start.json")
    file.upload_blob("[]", overwrite=True)


# Save the jobs of one user's email in a new file. Old files are never changed.
def save_sent(user_id, jobs):
    now = datetime.now()
    rows = [{"sent_at": now.isoformat(timespec="seconds"), **job} for job in jobs]
    file_name = f"sent/{now:%Y-%m-%dT%H%M%S}_{user_id}.json"
    file = BlobClient.from_connection_string(AZURE_KEY, TRACKING_CONTAINER, file_name)
    file.upload_blob(json.dumps(rows, default=str, ensure_ascii=False))  # str: JSON has no dates
    print(f"Saved {len(jobs)} sent jobs for {user_id}")
