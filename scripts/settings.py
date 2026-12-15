from pathlib import Path

# What to search for
SEARCH_TEXT = "data engineer"

# Where things are saved
PROJECT_FOLDER = Path(__file__).parent.parent
DBT_FOLDER = PROJECT_FOLDER / "dbt"
RAW_FOLDER = PROJECT_FOLDER / "data" / "raw"
DATABASE = PROJECT_FOLDER / "data" / "jobs.duckdb"
