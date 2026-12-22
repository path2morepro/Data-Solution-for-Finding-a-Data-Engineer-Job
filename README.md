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

1. **Fetch:** get the ads published since the last good run, normally yesterday, from three sources, and save them in Azure:
    - [JobTech](https://jobsearch.api.jobtechdev.se), the open API of the Swedish employment agency
    - [Arbeitnow](https://www.arbeitnow.com), jobs in Europe
    - [Greenhouse](https://www.greenhouse.com), the job boards of 10 companies I chose
2. **Clean and filter:** each source has its own SQL files. Set aside incomplete ads, keep one row per ad, and remove the jobs that don't fit me.
3. **Choose:** take the new jobs I haven't been sent before and keep the best 5. Swedish jobs come first, then intern and junior jobs, then the freshest.
4. **Send:** email the result, then save the sent jobs in Azure.

![Diagram of the daily run: fetch, clean and filter, choose, send](docs/pipeline.svg)

| | Sweden | Abroad |
|---|---|---|
| **Removed** | Swedish required, senior, employers on my list [not4u](dbt/seeds/not4u.csv) | not in English, mentions German, senior, 3 or more years of experience |
| **In the email** | the best 5 | only fills up to 5, when Sweden has fewer |

**Why fetch everything every day?** My first idea was to ask the sources abroad only when Sweden has too few jobs. But fetching them takes a few seconds, so it's simpler to always fetch everything and let one SQL file choose. I can also change the rules later without losing ads.

## When it runs

**Airflow** starts the run at 6:30 every morning, on my own server in Docker. The three sources are fetched at the same time, and each one is tried 3 times. The tables are built when all three are done, if at least one worked.

**GitHub Actions** is the backup. It starts at 8:00, and stops right away if Airflow has already sent today's email. GitHub can start hours late, so it's not the main one.

## When something fails

Neither Airflow nor GitHub keeps the pipeline's history, so Azure is the memory. Each good fetch and each sent email leaves a file with the date in its name. The next run looks at the newest file to see how many days it missed.

| What fails | What happens |
|---|---|
| One source | Try 3 times, then go on without it. The email says which one failed, and the next run also asks that source for the missed days. |
| All sources | The run stops and shows as failed. |
| A small test, such as too many bad rows | The email is still sent, with a warning. |
| An important test, such as a senior job in the email | No email. The ads are already saved, so the next good email includes the missed days. |
| The email service | The jobs are not saved as sent, so they come again in the next email. |

It looks back at most 3 days, because old jobs are worth less to me than fresh ones.

## Tools, and why

| Tool | Why |
|---|---|
| **Azure Blob Storage** | Keeps the raw files and the jobs I was sent. The raw files are the source of truth, so if I change a rule, I can rebuild everything from the first day. It's also almost free with my student account. |
| **DuckDB** | BigQuery is the more common choice in companies, but my data is still small, so I don't need a cloud warehouse. The database is rebuilt from the raw files in every run. |
| **dbt** | Runs the SQL files in the right order and tests them. |
| **Airflow** | Starts the run on time, runs the sources in parallel, retries them, and shows every run on a web page. |
| **Docker** | Packs Airflow and my code, so they run the same on my laptop and on my server. Rootless, so the containers have no more power than my service account. |
| **GitHub Actions** | Runs the tests on every push (CI). Also the backup run: free, but it can start hours late. |
| **Gmail** | Sends one email to each user from my Gmail, with an app password instead of my real password. Free, and it can send to anyone. |

Each source has its own small tables, where one row is one ad, and they meet in one table at the end. So I can change the rules for one source without breaking the others. A star schema would not help yet, with only one question to answer.

## Tests

| Type | Question | When |
|---|---|---|
| **Unit tests** (pytest, dbt) | Is my logic right? Made-up input, known answer. | On every push, on GitHub, with fake files and no keys. SQL: also in every run. |
| **Data tests** (dbt) | Is today's data healthy? | In every run |

![Every code unit (C) and data unit (D) with its tests. Drawn in stage 1, with one source](docs/tests.svg)

Only code with green tests goes to my server. For now I update the server by hand: `git pull` there.

If an important test fails, no email is sent, so I never get wrong jobs. Small problems only give a warning in the email.

## Run it yourself

You need [uv](https://docs.astral.sh/uv/) and an Azure storage account with two private containers called `raw` and `tracking`. Put the connection string in a file called `.env`:

    AZURE_STORAGE_CONNECTION_STRING=...

Then run the pipeline. The first run also installs everything.

    uv run scripts/run.py

The summary is printed in the terminal. To send it by email, also add `EMAIL` (your Gmail address) and `GMAIL_APP_PASSWORD` (a Gmail app password) to `.env`. Each user's profile is a JSON file in `tracking/users/`. A job matches if its title fits one of the `job_titles`, or if the ad mentions one of the `skills`. Skills are optional, should be rare words like "Ansys", and are matched exactly as they are written.

To run it every day on GitHub, add the same three values as repository secrets. The schedule is in `.github/workflows/daily.yml`.

Run the tests:

    uv run pytest
    cd dbt && uv run --env-file ../.env dbt test --select test_type:unit

The dbt command needs the tables, so run the pipeline once first.

### With Airflow

On a Linux server with [rootless Docker](https://docs.docker.com/engine/security/rootless/), clone this repository, put the `.env` file in it, and add two more lines to `.env`: `AIRFLOW_PASSWORD` (your login) and `AIRFLOW_JWT_SECRET` (any long random text). Then:

    docker compose up -d --build

The web page is only open on the server itself. From another computer, open a tunnel and go to http://localhost:8080, user `admin`:

    ssh -L 8080:localhost:8080 my-server

The DAG is in `airflow/dags/job_pipeline.py`. It starts paused: unpause it on the web page. Airflow then also starts the most recent missed run right away.

## Next

**A service for many users.** Each user gets a profile, the filter uses it, and each user gets their own email with the best 5 jobs for them. After that, users can track what happened to their applications.

I score each idea by value (how much it helps) and effort (how much I need to learn), and start with high value and low effort.

**Later: LinkedIn job alerts.** LinkedIn can email me new jobs with my own filters. The idea is to read those emails and add the jobs here, without collecting anything from LinkedIn itself.

## Known limits

- **Level:** in Sweden it only comes from the title, so many ads are `unclear`.
- **German:** abroad, I remove every ad that mentions German, even if it says "German is not required".
- **Swedish:** if the employer left the language fields empty, a job that needs Swedish can still get through.
- **Same job in several cities:** it is shown once per city.
