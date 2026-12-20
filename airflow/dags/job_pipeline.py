# Every morning: fetch from 3 sources at the same time, build the tables, send the email
from datetime import timedelta

import pendulum
from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import DAG

# The pipeline has its own Python packages in /opt/venv, see the Dockerfile
RUN = "cd /opt/pipeline && PATH=/opt/venv/bin:$PATH python scripts/run.py"

with DAG(
    dag_id="job_pipeline",
    schedule="30 6 * * *",  # 6:30 Swedish time, also in summer
    start_date=pendulum.datetime(2026, 12, 18, tz="Europe/Stockholm"),
    catchup=False,  # don't make up missed days: the pipeline looks back by itself
    max_active_runs=1,  # never two runs at once: they would send two emails
    default_args={"retries": 2, "retry_delay": timedelta(minutes=5)},
):
    fetches = [
        BashOperator(task_id=f"fetch_{source.lower()}", bash_command=f"{RUN} fetch {source}")
        for source in ["JobTech", "Arbeitnow", "Greenhouse"]
    ]
    build = BashOperator(
        task_id="build_tables",
        bash_command=f"{RUN} build",
        trigger_rule="all_done_min_one_success",  # wait for all fetches, go on if at least one worked
        retries=0,  # a failed test fails again, so don't retry
    )
    # Trace: after build, the data test should be performed here
    # Trace: if failed, we may need to have a simpe rollback mechanism 
    send = BashOperator(task_id="send_email", bash_command=f"{RUN} notify")

    fetches >> build >> send
