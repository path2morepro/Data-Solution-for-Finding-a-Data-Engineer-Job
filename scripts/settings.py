import os
from pathlib import Path

from dotenv import load_dotenv

# What to search for
SEARCH_TEXT = "data engineer"

# Where things are saved
PROJECT_FOLDER = Path(__file__).parent.parent
DBT_FOLDER = PROJECT_FOLDER / "dbt"
DATABASE = PROJECT_FOLDER / "data" / "jobs.duckdb"
SUMMARY = PROJECT_FOLDER / "data" / "summary.md"
DATABASE.parent.mkdir(exist_ok=True)

# Azure storage for the raw files
load_dotenv(PROJECT_FOLDER / ".env")  # on GitHub there is no .env, the key comes from GitHub Secrets
AZURE_KEY = os.environ["AZURE_STORAGE_CONNECTION_STRING"]
RAW_CONTAINER = "raw"
