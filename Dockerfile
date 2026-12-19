# Airflow, plus the pipeline's own packages (dbt, DuckDB, ...) in a separate folder,
# so Airflow's packages and mine never fight over versions
FROM apache/airflow:3.4.1-python3.12

COPY --from=ghcr.io/astral-sh/uv:0.14 /uv /usr/local/bin/uv
COPY pyproject.toml uv.lock /tmp/pipeline/

USER root
RUN cd /tmp/pipeline \
    && UV_PROJECT_ENVIRONMENT=/opt/venv uv sync --frozen --no-dev --python /usr/local/bin/python
USER airflow
