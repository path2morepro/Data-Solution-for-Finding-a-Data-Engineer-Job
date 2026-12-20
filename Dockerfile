# Airflow, plus the pipeline's own packages (dbt, DuckDB, ...) in a separate folder,
# so Airflow's packages and mine never fight over versions.
# Two options, docker-compose.yml picks one with "target":

# Option A (now): only the packages. My code is mounted from the server's folder.
FROM apache/airflow:3.4.1-python3.12 AS mounted

COPY --from=ghcr.io/astral-sh/uv:0.14 /uv /usr/local/bin/uv
COPY pyproject.toml uv.lock /tmp/pipeline/

USER root
RUN cd /tmp/pipeline \
    && UV_PROJECT_ENVIRONMENT=/opt/venv uv sync --frozen --no-dev --python /usr/local/bin/python
USER airflow

# Option B (later), ship an image: my code and the DAG are inside the image, nothing is mounted.
# A new version = a new image. Keys are never copied in (.dockerignore), they come from env_file.
FROM mounted AS shipped
COPY --chown=airflow:root . /opt/pipeline
COPY --chown=airflow:root airflow/dags /opt/airflow/dags
