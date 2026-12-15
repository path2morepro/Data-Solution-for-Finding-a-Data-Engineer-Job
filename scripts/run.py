import subprocess

from fetch import fetch
from notify import notify
from settings import DBT_FOLDER


def build_tables():
    # Run all SQL models and their tests
    subprocess.run(
        ["dbt", "build", "--profiles-dir", "."],
        cwd=DBT_FOLDER,
        check=True,  # stop here if a model or test fails, so no wrong summary is shown
    )


fetch()
build_tables()
notify()
