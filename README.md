# Data Solution for Data Engineering Jobs in Sweden

## Intro

Every morning this pipeline collects new data engineering job ads in Sweden, removes the ones that don't fit me, and sends me the rest by email.

I built it because job searching is repetitive and tricky:

- **Speed:** if I find a new job too late, my application is just one more grain of sand in the desert. I want to hear about new jobs while they are still fresh.
- **Match:** there are many jobs, all mixed together. I want to analyze the skills in the ad text and find the jobs that fit me best (not built yet). I'm also new to the field, so I need to find the junior positions.
- **Coverage:** I'm open to several countries, and also interested in some PhD positions. But it's tiring to jump between more than 10 websites.
- **Analysis:** it will be helpful if I can know the trend of job market and track my application status.

## How it works

1. **Fetch:** get the ads published since yesterday from the open [JobTech API](https://jobsearch.api.jobtechdev.se), and save the answer unchanged in Azure. More sources are on the way, but this is the cleanest one I have found so far.
2. **Tables:** build the tables with SQL. Set aside incomplete ads, keep one row per ad, label each ad (Swedish needed? which level?), and pick the ones that fit me.
3. **Notify:** email today's new matches.

![Diagram of the pipeline, with every code unit, data unit and test](docs/pipeline.svg)

## Tools, and why

| Tool | Why |
|---|---|
| **Azure Blob Storage** | Keeps the raw files. They are the source of truth, so if I change a rule, I can rebuild everything from the first day. It's also almost free with my student account. |
| **DuckDB** | BigQuery is the more common choice in companies, but my data is still small, so I don't need a cloud warehouse. The database is rebuilt from the raw files in every run. |
| **dbt** | Runs the SQL files in the right order and tests them. |
| **GitHub Actions** | Runs the pipeline every day for free. Airflow would give me more control, but it needs a computer that is always on. I plan to try it on my second laptop. |
| **Resend** | Sends the email without my email password. It's also free for this use. |

I keep one main table, where one row is one ad. A star schema would not help yet, with one source and one question to answer.

## Tests

| Type | Question | When |
|---|---|---|
| **Unit tests** (pytest, dbt) | Is my logic right? Made-up input, known answer. | Python: before I push. SQL: also in every run. |
| **Data tests** (dbt) | Is today's data healthy? | In every run |

If a test fails during a run, the run stops and no email is sent, so I never get a wrong summary.

## Run it yourself

You need [uv](https://docs.astral.sh/uv/) and an Azure storage account with a private container called `raw`. Put the connection string in a file called `.env`:

    AZURE_STORAGE_CONNECTION_STRING=...

Then run the pipeline. The first run also installs everything.

    uv run scripts/run.py

The summary is printed in the terminal. To get it by email, also add `RESEND` (a Resend API key) and `EMAIL` (your address) to `.env`.

To run it every day on GitHub, add the same three values as repository secrets. The schedule is in `.github/workflows/daily.yml`.

Run the tests:

    uv run pytest
    cd dbt && uv run --env-file ../.env dbt test --select test_type:unit

The dbt command needs the tables, so run the pipeline once first.

## Next

**Catch up after a missed day.** GitHub sometimes skips a scheduled run, and each run only asks for ads since yesterday, so a missed run can lose ads. The next version will fetch everything since the last successful run.

I score each idea by value (how much it helps) and effort (how much I need to learn), and start with high value and low effort. This one has the highest value and the lowest effort.

## Known limits

- **Level:** it only comes from the title, so many ads are `unclear`.
- **Swedish:** if the employer left the language fields empty, a job that needs Swedish can still get through.
- **One data source:** the cleaning logic is simple, because all ads come from one API.
