import json
import subprocess
import time

from fetch import fetch
from fetch_abroad import fetch_arbeitnow, fetch_greenhouse
from notify import notify
from settings import DBT_FOLDER, TRACKING_CONTAINER
from tracking import days_back, make_start_file

SOURCES = {"JobTech": fetch, "Arbeitnow": fetch_arbeitnow, "Greenhouse": fetch_greenhouse}


# Try one source up to 3 times
def try_fetch(name, fetch_source):
    for attempt in [1, 2, 3]:
        try:
            fetch_source()
            return True
        except Exception as error:  # any error: the other sources must still run
            print(f"{name} failed, attempt {attempt}: {error}")
            if attempt < 3:
                time.sleep(20)
    return False


# Returns the names of the sources that failed
def fetch_all():
    failed = [name for name, fetch_source in SOURCES.items() if not try_fetch(name, fetch_source)]
    if len(failed) == len(SOURCES):
        raise RuntimeError("All sources failed")
    return failed


# Run all SQL models and their tests. Returns the names of the tests with a warning.
def build_tables():
    make_start_file()
    days = days_back(TRACKING_CONTAINER, "sent/")  # days since the last email
    subprocess.run(
        ["dbt", "build", "--profiles-dir", ".", "--vars", json.dumps({"days_back": days})],
        cwd=DBT_FOLDER,
        check=True,  # stop here if a model or an important test fails, so no wrong email is sent
    )
    results = json.loads((DBT_FOLDER / "target" / "run_results.json").read_text())["results"]
    return [result["unique_id"].split(".")[2] for result in results if result["status"] == "warn"]


if __name__ == "__main__":
    failed_sources = fetch_all()
    warnings = build_tables()
    notify(failed_sources, warnings)
