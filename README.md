# Data Solution for Data Engineering Jobs in Sweden

Every morning this pipeline collects new job ads and emails each user the best few for them. It started as a tool for my own job search, and now runs for a few users.

**The goal: find the right jobs while they're still fresh, and apply fast.** I built it because job searching is repetitive and tricky:

- **Speed:** if I find a job too late, my application is just one more grain of sand in the desert.
- **Match:** most jobs don't fit, and many ads hide what they need, like Swedish, citizenship or years of experience. So the pipeline reads the text.
- **Coverage:** Sweden jobs first, then a few other countries. Nobody wants to check 10 websites a day.
- **Analysis:** job market trends and application tracking. Not built yet.

## How it works

1. **Fetch** the new ads and save them in Azure. All users' titles and skills are searched together, so each ad is fetched once. The sources:
    - [JobTech](https://jobsearch.api.jobtechdev.se), the open API of the Swedish employment agency
    - [Arbeitnow](https://www.arbeitnow.com), jobs in Europe
    - [Greenhouse](https://www.greenhouse.com), the job boards of 10 companies I chose
2. **Clean:** drop broken and repeated ads, then read what each ad asks for: level, Swedish, citizenship, country.
3. **Filter and rank** for each user, and keep the best 5 they haven't seen.
4. **Send** one email per user. No new jobs, no email.

![Diagram of the daily run: fetch once for everyone, clean, filter and rank for each user, send one email per user](docs/pipeline.svg)

### Profiles

Each user is a small JSON file in private storage, never in this repo:

```json
{
  "user_id": "demo",
  "email": "demo@example.com",
  "job_titles": ["simulation", "beräkningsingenjör"],
  "skills": ["CFD", "Ansys", "ANSYS"],
  "levels": ["intern", "junior"],
  "swedish": false,
  "preferred_countries_outside_sweden": ["germany", "netherlands"]
}
```

### Rules

| | Sweden | Abroad |
|---|---|---|
| **Hidden for everyone** | remote | remote, not in English, mentions German, in the UK |
| **Hidden without Swedish** | needs Swedish, citizenship or a security check, or the employer is on [not4u](dbt/seeds/not4u.csv) | |
| **Hidden by the profile** | wrong level, or no title or skill fits | the same, or wrong country |
| **In the email** | first | only fills up to 5 |

- **Titles or skills:** a data engineer is called "data engineer", but a simulation job can be called "Thermal Systems Engineer". So one matching skill in the text is enough.
- **Order:** Sweden first, then title before skill, then level, then the freshest.
- **Does it work?** On 374 real ads, the filters catch 80–100% of the jobs they should hide, and almost never hide a good one. See the [short report](analysis/takeaways.md).
- **Why fetch everything?** I first wanted to ask abroad only when Sweden had too few jobs. But fetching takes seconds, so it's simpler to take it all and let SQL choose. I can also change a rule later without losing ads.

## When it runs

**Airflow** starts at 6:30 on my own server. It fetches the three sources at the same time, tries each 3 times, and goes on if at least one worked.

**GitHub Actions** is the backup at 8:00. It stops if Airflow already did the job. It can start hours late, so it's only the backup.

## When something fails

Azure is the memory: every good fetch and every finished user leaves a dated file. The next run sees how many days it missed and catches up, at most 3 days, because old jobs are worth less.

Users only get jobs. Problems go to me, in a separate email.

| What fails | What happens |
|---|---|
| One source | The run goes on without it, and catches up next time. |
| All sources | The run stops. |
| One user's email | The others still get theirs. A retry only sends the missing ones. |
| A small test, like an unknown country in a profile | Emails go out, and I get a warning. |
| An important test, like more than 5 jobs in an email | No emails. The next good run includes these days. |

## Tools, and why

| Tool | Why |
|---|---|
| **Azure Blob Storage** | Keeps raw files, profiles and sent jobs, all private. I can rebuild everything from the raw files when a rule changes. Almost free for students. |
| **DuckDB** | Companies often use BigQuery, but my data is small. No warehouse needed. |
| **dbt** | Runs the SQL in the right order and tests it. |
| **Airflow** | Starts on time, runs in parallel, retries, and shows every run on a web page. |
| **Docker** | Runs the same on my laptop and my server. Rootless, so it's safer. |
| **GitHub Actions** | Tests every push (CI), then updates my server (CD). |
| **Gmail** | Free, and it can send to anyone. |

Each source has its own small tables, and they meet in one table at the end. So changing one source doesn't break the others. A star schema wouldn't help yet, with only one question to answer.

## How I work with Claude Code

I built this with [Claude Code](https://claude.com/claude-code). It writes code and tests. I decide what gets built, and why.

1. **Start with a need.** Each idea gets a score for value and effort. High value and low effort go first.
2. **Discuss, then code.** I question its ideas, and it checks them on real ads. Matching on titles **or** skills came out of one of those discussions.
3. **Start small.** Try a rough version, then decide if it's worth more.
4. **Break it on purpose.** Every rule has a test, and Claude breaks the rule to see if the test notices.
5. **Read before pushing.** The `Trace:` comments are my own notes from reading the code. Only I push, and keys never go in the chat.

## Tests

| Type | Question | When |
|---|---|---|
| **Unit tests** (pytest, dbt) | Is my logic right? | On every push, with fake files and no keys |
| **Data tests** (dbt) | Is today's data healthy? | In every run |

![Every code unit (C) and data unit (D) with its tests. Drawn in stage 1, with one source](docs/tests.svg)

## CI/CD

I push to `main`, and the rest happens by itself:

1. **CI:** GitHub runs the unit tests on a clean machine. If one fails, it stops here.
2. **CD:** my server pulls the new code and rebuilds only what changed. The next morning run uses it.

- **How does GitHub reach my server?** It doesn't. The server is in a private network, so a GitHub runner on it asks for work. No port is open.
- **Who can deploy?** Only a push to `main` in this repo. Pull requests get tested, but never deployed.
- **What skips it?** Changes to the analysis report only. They don't touch the pipeline.
- **Next step: ship an image.** Now the containers read the code from a folder on the server, which is simple and fast. Later, the code goes inside the Docker image, so each version is one image and going back is easy. The Dockerfile is ready for both.

## Run it yourself

You need [uv](https://docs.astral.sh/uv/) and an Azure storage account with two private containers, `raw` and `tracking`.

1. Put the connection string in `.env`:

       AZURE_STORAGE_CONNECTION_STRING=...

2. Upload a profile like the one above to `users/` in `tracking`.
3. Run it:

       uv run scripts/run.py

The jobs are printed in the terminal. To get emails, add `EMAIL` and `GMAIL_APP_PASSWORD` (a Gmail app password) to `.env`. To run it daily on GitHub, add all three as repository secrets.

**Pick rare skills,** like "Ansys", not "Python": one is enough for a match. Spelling is exact, so "FEM" doesn't find *fem*, Swedish for five.

Run the tests, no keys needed:

    uv run pytest
    cd dbt && uv run dbt build --profiles-dir . --target ci --exclude "test_type:data"

### With Airflow

On a Linux server with [rootless Docker](https://docs.docker.com/engine/security/rootless/), clone the repo and add two more lines to `.env`: `AIRFLOW_PASSWORD` (your login) and `AIRFLOW_JWT_SECRET` (any long random text). Then:

    docker compose up -d --build

The web page is only open on the server itself. From another computer, open a tunnel, then go to http://localhost:8080 and log in as `admin`:

    ssh -L 8080:localhost:8080 my-server

The DAG starts paused, so unpause it there. It then runs the latest missed run right away.

For updates after every push, set up a GitHub runner: see the top of `.github/workflows/deploy.yml`.

## Next

- **Application tracking:** a user can say what happened to a job. I'm still designing it.
- **LinkedIn job alerts:** read the alert emails LinkedIn sends me, without collecting anything from LinkedIn itself.

## Known limits

- **Level:** vague ads stay `unclear`, and everyone gets them.
- **Swedish:** a few jobs that need it still get through, 8 of 130 in my test.
- **German:** abroad, any mention of German hides the ad, even "German is not required".
- **Broad search words:** more than 100 new ads for one word stops the JobTech fetch for everyone.
- **Several cities:** the same job is shown once per city.
