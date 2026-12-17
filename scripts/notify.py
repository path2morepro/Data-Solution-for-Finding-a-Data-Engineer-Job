import os
from datetime import date

import duckdb
import requests

from settings import DATABASE

EMAIL_API_URL = "https://api.resend.com/emails"


def write_summary():
    # Get today's new matches
    with duckdb.connect(str(DATABASE), read_only=True) as database:
        jobs = database.execute(
            """
            select title, company, city, level, deadline, link
            from matches
            where first_seen = ?
            order by place
            """,
            [date.today()],
        ).fetchall()
        bad_rows = sum(
            database.execute(f"select count(*) from {source}_bad_ads").fetchone()[0]
            for source in ["jobtech", "arbeitnow", "greenhouse"]
        )

    # Write one short block per job
    lines = [f"{len(jobs)} new matching jobs" if jobs else "No jobs today", ""]
    for title, company, city, level, deadline, link in jobs:
        lines.append(title)
        lines.append(f"{company}, {city or 'no city'} | level: {level}")
        lines.append(f"Apply by {deadline:%d %b}" if deadline else "No deadline")
        lines.append(link)
        lines.append("")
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
    summary = write_summary()
    if "RESEND" in os.environ:
        send_email(summary)
    else:
        print(summary)


if __name__ == "__main__":
    notify()
