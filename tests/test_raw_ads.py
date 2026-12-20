# C2 reads files, and dbt can only fake tables, so this SQL file is tested with pytest
import json
from pathlib import Path

import duckdb

SQL_FILE = Path(__file__).parent.parent / "dbt" / "models" / "swe" / "jobtech_raw_ads.sql"


# C2: a file with 2 ads -> 2 rows, and a missing city is just empty
def test_raw_ads(tmp_path):
    ads = [
        {"id": "1", "headline": "Data Engineer", "workplace_address": {"municipality": "Lund"}},
        {"id": "2", "headline": "ML Engineer"},
    ]
    (tmp_path / "2026-12-01.json").write_text(json.dumps({"hits": ads}))

    # Run the real SQL, but on my file instead of Azure
    sql = SQL_FILE.read_text().replace('{{ raw_path("raw/*.json") }}', f"{tmp_path}/*.json")
    rows = duckdb.sql(f"select ad_id, title, city from ({sql}\n)").fetchall()

    assert rows == [("1", "Data Engineer", "Lund"), ("2", "ML Engineer", None)]
