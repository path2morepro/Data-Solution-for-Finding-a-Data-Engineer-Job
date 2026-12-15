# Job ads pipeline

Fetch → Clean → Label → Summary

**Run** (the first run also installs everything)

    uv run scripts/run.py

**Set up:** create a private Azure Blob Storage container called `raw`, and put its connection string in a `.env` file:

    AZURE_STORAGE_CONNECTION_STRING=...

The summary of new matching jobs is printed in the terminal.

**Every morning** GitHub Actions runs the same command and posts the summary as an issue (see `.github/workflows/daily.yml`). It needs the connection string as a repository secret called `AZURE_STORAGE_CONNECTION_STRING`.
