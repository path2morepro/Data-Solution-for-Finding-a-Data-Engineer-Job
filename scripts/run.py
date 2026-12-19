# Runs the pipeline. Airflow runs one step at a time, GitHub runs all steps at once.
#   run.py                  all steps
#   run.py backup           all steps, unless today's email was already sent
#   run.py fetch JobTech    one step: fetch JobTech, Arbeitnow or Greenhouse
#   run.py build            one step: build the tables
#   run.py notify           one step: send the email
import json
import subprocess
import sys
import time

from fetch import fetch
from fetch_abroad import fetch_arbeitnow, fetch_greenhouse
from notify import notify
from settings import DBT_FOLDER, TRACKING_CONTAINER
from tracking import days_back, make_start_file, sent_today

SOURCES = {"JobTech": fetch, "Arbeitnow": fetch_arbeitnow, "Greenhouse": fetch_greenhouse}


# Try one source up to 3 times. In Airflow, Airflow does this instead.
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


def fetch_all():
    results = [try_fetch(name, fetch_source) for name, fetch_source in SOURCES.items()]
    if not any(results):
        raise RuntimeError("All sources failed")


# Run all SQL models and their tests
def build_tables():
    make_start_file()
    days = days_back(TRACKING_CONTAINER, "sent/")  # days since the last email
    subprocess.run(
        ["dbt", "build", "--profiles-dir", ".", "--vars", json.dumps({"days_back": days})],
        cwd=DBT_FOLDER,
        check=True,  # stop here if a model or an important test fails, so no wrong email is sent
    )


def run_all():
    fetch_all()
    build_tables()
    notify()


if __name__ == "__main__":
    step = sys.argv[1:]
    if step == []:
        run_all()
    elif step == ["backup"]:
        if sent_today():
            print("Today's email was already sent")
        else:
            run_all()
    elif step[0] == "fetch":
        SOURCES[step[1]]()
    elif step == ["build"]:
        build_tables()
    elif step == ["notify"]:
        notify()
    else:
        sys.exit(f"Unknown step: {' '.join(step)}")
