import json
import os
import smtplib
from datetime import date
from email.message import EmailMessage

import duckdb

from settings import DATABASE, DBT_FOLDER
from tracking import failed_today, save_sent, sent_today

GMAIL_SERVER = "smtp.gmail.com"


# Get the users, the jobs to send (per user, best first), and the number of bad rows
def read_tables():
    with duckdb.connect(str(DATABASE), read_only=True) as database:
        users = database.execute('select user_id, email from "user" order by user_id').fetchall()
        result = database.execute("select * from matches order by user_id, place")
        columns = [column[0] for column in result.description]
        jobs = [dict(zip(columns, row)) for row in result.fetchall()]
        bad_rows = sum(
            database.execute(f"select count(*) from {source}_bad_ads").fetchone()[0]
            for source in ["jobtech", "arbeitnow", "greenhouse"]
        )
    return users, jobs, bad_rows


# Names of the dbt tests that only gave a warning in the last build
def test_warnings():
    results = json.loads((DBT_FOLDER / "target" / "run_results.json").read_text())["results"]
    return [result["unique_id"].split(".")[2] for result in results if result["status"] == "warn"]


# One short block per job
def write_summary(jobs):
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
    return "\n".join(lines)


# Everything that went wrong. Only I get this, in its own email.
def write_problems(bad_rows, failed_sources=(), warnings=()):
    lines = []
    if failed_sources:
        lines.append(f"Could not fetch: {', '.join(failed_sources)}")
    if warnings:
        lines.append(f"Test warnings: {', '.join(warnings)}")
    lines.append(f"Bad rows so far: {bad_rows}")
    return "\n".join(lines)


# Send from my Gmail, with an app password (not my real password)
def send_email(to, text, subject="New jobs"):
    message = EmailMessage()
    message["From"] = os.environ["EMAIL"]
    message["To"] = to
    message["Subject"] = f"{subject} {date.today()}"
    message.set_content(text)
    with smtplib.SMTP_SSL(GMAIL_SERVER, 465, timeout=30) as server:
        server.login(os.environ["EMAIL"], os.environ["GMAIL_APP_PASSWORD"])
        server.send_message(message)


def notify():
    # One email per user with new jobs, and a report to me if something went wrong. Without a Gmail key, just print.
    users, jobs, bad_rows = read_tables()
    failed_sources, warnings = failed_today(), test_warnings()
    problems = write_problems(bad_rows, failed_sources, warnings)
    print(problems)
    failed = []
    for user_id, email in users:
        their_jobs = [job for job in jobs if job["user_id"] == user_id]
        text = write_summary(their_jobs)
        if "GMAIL_APP_PASSWORD" not in os.environ:
            print(f"--- {user_id}\n{text}")
        elif sent_today(user_id):
            print(f"Already sent to {user_id} today")  # so a retry never sends twice
        else:
            try:
                if their_jobs:
                    send_email(email, text)
                # Only after the email is sent: if it fails, the jobs come again.
                # Without jobs the file is empty, but it still says that today is done
                save_sent(user_id, their_jobs)
                print(f"Email sent to {user_id}" if their_jobs else f"No jobs for {user_id}, no email")
            except Exception as error:  # one broken address doesn't stop the others
                print(f"Email to {user_id} failed: {type(error).__name__}")  # no address: GitHub logs are public
                failed.append(user_id)
    # The report goes to my own Gmail (EMAIL), only on days with a problem
    if (failed_sources or warnings) and "GMAIL_APP_PASSWORD" in os.environ:
        try:
            send_email(os.environ["EMAIL"], problems, subject="Pipeline problems")
            print("Problem report sent")
        except Exception as error:
            print(f"Problem report failed: {type(error).__name__}")
            failed.append("problem report")
    if failed:
        raise RuntimeError(f"Email not sent to: {', '.join(failed)}")  # the task fails, a retry sends only these


if __name__ == "__main__":
    notify()
