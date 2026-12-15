from datetime import date

import duckdb

from settings import DATABASE


def write_summary():
    # Get today's new matches
    with duckdb.connect(str(DATABASE), read_only=True) as database:
        jobs = database.execute(
            """
            select title, company, city, level, deadline, link
            from matches
            where first_seen = ?
            order by published_at desc
            """,
            [date.today()],
        ).fetchall()
        bad_rows = database.execute("select count(*) from bad_rows").fetchone()[0]

    # Write one short block per job
    lines = [f"{len(jobs)} new matching jobs", ""]
    for title, company, city, level, deadline, link in jobs:
        lines.append(title)
        lines.append(f"{company}, {city or 'no city'} | level: {level}")
        lines.append(f"Apply by {deadline:%d %b}" if deadline else "No deadline")
        lines.append(link)
        lines.append("")
    lines.append(f"Bad rows so far: {bad_rows}")
    return "\n".join(lines)


def notify():
    print(write_summary())


if __name__ == "__main__":
    notify()
