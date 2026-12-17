# Data Solution for Data Engineering Jobs in Sweden

## Intro

Every morning this pipeline collects new data engineering job ads, removes the ones that don't fit me, and sends me the best ones by email.

**The goal is to find jobs that fit me while they are still fresh, so I can apply fast.** So match and speed matter most. Coverage comes after them, because more sources also bring more jobs that don't fit.

I built it because job searching is repetitive and tricky:

- **Speed:** if I find a new job too late, my application is just one more grain of sand in the desert. I want to hear about new jobs while they are still fresh.
- **Match:** there are many jobs, all mixed together. I only want to read the few that fit me, best first. I'm also new to the field, so I need to find the junior positions. Next, I want to compare the skills in the ad text with mine (not built yet).
- **Coverage:** Sweden comes first, but I'm open to several countries, and also interested in some PhD positions. It's tiring to jump between more than 10 websites.
- **Analysis:** it will be helpful if I can know the trend of job market and track my application status.

## How it works

1. **Fetch:** get the ads published since yesterday from three sources, and save them in Azure:
    - [JobTech](https://jobsearch.api.jobtechdev.se), the open API of the Swedish employment agency
    - [Arbeitnow](https://www.arbeitnow.com), jobs in Europe
    - [Greenhouse](https://www.greenhouse.com), the job boards of 10 companies I chose
2. **Clean and filter:** each source has its own SQL files. Set aside incomplete ads, keep one row per ad, and remove the jobs that don't fit me.
3. **Choose:** give every new job a place. Swedish jobs come first, then intern and junior jobs, then the freshest.
4. **Send:** email the result.

![Diagram of the daily run: fetch, clean and filter, choose, send](docs/pipeline.svg)

| | Sweden | Abroad |
|---|---|---|
| **Removed** | Swedish required, senior, employers on my list [not4u](dbt/seeds/not4u.csv) | not in English, mentions German, senior, 3 or more years of experience |
| **In the email** | the best 10 | only fills up to 5, when Sweden has fewer |

**Why fetch everything every day?** My first idea was to ask the sources abroad only when Sweden has too few jobs. But fetching them takes a few seconds, so it's simpler to always fetch everything and let one SQL file choose. I can also change the rules later without losing ads.

## Tools, and why

| Tool | Why |
|---|---|
| **Azure Blob Storage** | Keeps the raw files. They are the source of truth, so if I change a rule, I can rebuild everything from the first day. It's also almost free with my student account. |
| **DuckDB** | BigQuery is the more common choice in companies, but my data is still small, so I don't need a cloud warehouse. The database is rebuilt from the raw files in every run. |
| **dbt** | Runs the SQL files in the right order and tests them. |
| **GitHub Actions** | Runs the pipeline every day for free. Airflow would give me more control, but it needs a computer that is always on. I plan to try it on my second laptop. |
| **Resend** | Sends the email without my email password. It's also free for this use. |

Each source has its own small tables, where one row is one ad, and they meet in one table at the end. So I can change the rules for one source without breaking the others. A star schema would not help yet, with only one question to answer.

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

**Later: LinkedIn job alerts.** LinkedIn can email me new jobs with my own filters. The idea is to read those emails and add the jobs here, without collecting anything from LinkedIn itself.

## Known limits

- **Level:** in Sweden it only comes from the title, so many ads are `unclear`.
- **German:** abroad, I remove every ad that mentions German, even if it says "German is not required".
- **Swedish:** if the employer left the language fields empty, a job that needs Swedish can still get through.
- **Same job in several cities:** it is shown once per city.
