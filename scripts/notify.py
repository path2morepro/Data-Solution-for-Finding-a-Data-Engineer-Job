import json
import os
from datetime import date

import duckdb
import requests

from settings import DATABASE, DBT_FOLDER
from tracking import failed_today, save_sent

EMAIL_API_URL = "https://api.resend.com/emails"


# Get the jobs to send, best first, and the number of bad rows
def read_tables():
    with duckdb.connect(str(DATABASE), read_only=True) as database:
        result = database.execute("select * from matches order by place")
        columns = [column[0] for column in result.description]
        jobs = [dict(zip(columns, row)) for row in result.fetchall()]
        bad_rows = sum(
            database.execute(f"select count(*) from {source}_bad_ads").fetchone()[0]
            for source in ["jobtech", "arbeitnow", "greenhouse"]
        )
    return jobs, bad_rows


# Names of the dbt tests that only gave a warning in the last build
def test_warnings():
    results = json.loads((DBT_FOLDER / "target" / "run_results.json").read_text())["results"]
    return [result["unique_id"].split(".")[2] for result in results if result["status"] == "warn"]


def write_summary(jobs, bad_rows, failed_sources=(), warnings=()):
    # Write one short block per job
    lines = [f"{len(jobs)} new matching jobs" if jobs else "No jobs today", ""]
    for job in jobs:
        deadline = job["deadline"]
        lines.append(job["title"])
        lines.append(f"{job['company']}, {job['city'] or 'no city'} | level: {job['level']}")
        lines.append(
            f"Published {job['published_at']:%d %b} | "
            + (f"Apply by {deadline:%d %b}" if deadline else "No deadline")
        )
        lines.append(job["link"])
        lines.append("")

    # Then everything that went wrong
    if failed_sources:
        lines.append(f"Could not fetch: {', '.join(failed_sources)}")
    if warnings:
        lines.append(f"Test warnings: {', '.join(warnings)}")
    lines.append(f"Bad rows so far: {bad_rows}")
    return "\n".join(lines)


def send_email(text):
    response = requests.post(
        EMAIL_API_URL,
        headers={"Authorization": f"Bearer {os.environ['RESEND']}"},
        json={
            "from": "Job pipeline <onboarding@resend.dev>",
            "to": os.environ["EMAIL"],
            "subject": f"New jobs {date.today()}",
            "text": text,
        },
        timeout=30,
    )
    if not response.ok:
        raise RuntimeError(f"Email not sent: {response.text}")
    print("Email sent")


def notify():
    # Sends an email if there is an email key, otherwise just prints
    jobs, bad_rows = read_tables()
    summary = write_summary(jobs, bad_rows, failed_today(), test_warnings())
    if "RESEND" in os.environ:
        send_email(summary)
        save_sent(jobs)  # only after the email is sent: if it fails, the jobs come again next time
    else:
        print(summary)


if __name__ == "__main__":
    notify()
