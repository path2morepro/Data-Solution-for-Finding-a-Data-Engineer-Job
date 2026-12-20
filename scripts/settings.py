import os
from pathlib import Path

from dotenv import load_dotenv



# What to search for
# Trace: This one should be looser, or kinda softmatch
SEARCH_TEXT = "data engineer"

# Where things are saved
PROJECT_FOLDER = Path(__file__).parent.parent
DBT_FOLDER = PROJECT_FOLDER / "dbt"
DATABASE = PROJECT_FOLDER / "data" / "jobs.duckdb"
DATABASE.parent.mkdir(exist_ok=True)

# Azure storage for the raw files
load_dotenv(PROJECT_FOLDER / ".env")  # on GitHub there is no .env, the key comes from GitHub Secrets
AZURE_KEY = os.environ["AZURE_STORAGE_CONNECTION_STRING"]
RAW_CONTAINER = "raw"            # ads from the websites
TRACKING_CONTAINER = "tracking"  # jobs I was sent

# After a failure, look back at most this many days
MAX_DAYS_BACK = 3

# APIs
FORMEDLINGEN_URL = "https://jobsearch.api.jobtechdev.se/search"
ARBEITNOW_URL = "https://www.arbeitnow.com/api/job-board-api"
GREENHOUSE_URL = "https://boards-api.greenhouse.io/v1/boards/{company}/jobs"

# Greenhouse has no list of all jobs, so I choose the companies
COMPANIES = [
    "adyen", "dataiku", "deliveroo", "flowtraders", "gocardless",
    "hellofresh", "monzo", "n26", "sumup", "traderepublicbank",
]

