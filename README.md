# Job ads pipeline

Fetch → Clean → Label → Summary

**Run** (the first run also installs everything)

    uv run scripts/run.py

**Test the code**

    uv run pytest
    cd dbt && uv run --env-file ../.env dbt test --select test_type:unit

**Set up:** create a private Azure Blob Storage container called `raw`, and put its connection string in a `.env` file:

    AZURE_STORAGE_CONNECTION_STRING=...

The summary of new matching jobs is printed in the terminal, or emailed if `RESEND` and `EMAIL` are in `.env` too.

**Every morning** GitHub Actions runs the same command and emails the summary with Resend (see `.github/workflows/daily.yml`). It needs three repository secrets:

- `AZURE_STORAGE_CONNECTION_STRING`
- `RESEND`
- `EMAIL`
