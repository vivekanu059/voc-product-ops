"""
End-to-end Product Ops Pipeline Runner:
1. Generate 5,200 VoC records (data/voc_raw.csv)
2. Run Triage & Classification (data/voc_triaged.csv)
3. Load into DuckDB (data/voc_ops.duckdb) and execute analytics.sql
4. Export structured JSON for the Executive Dashboard (dashboard/data/ops_summary.json)
"""

import json
from pathlib import Path
import duckdb

from generate_dataset import generate
from triage import run_triage

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
DASHBOARD_DATA = ROOT / "dashboard" / "data" / "ops_summary.json"


def query_dicts(con: duckdb.DuckDBPyConnection, sql: str):
    rel = con.sql(sql)
    cols = rel.columns
    return [dict(zip(cols, row)) for row in rel.fetchall()]


def main():
    raw_csv = DATA_DIR / "voc_raw.csv"
    triaged_csv = DATA_DIR / "voc_triaged.csv"
    db_path = DATA_DIR / "voc_ops.duckdb"
    sql_path = Path(__file__).resolve().parent / "analytics.sql"

    # Step 1 & 2: Generate + Triage
    generate(raw_csv)
    run_triage(raw_csv, triaged_csv)

    # Step 3: Load DuckDB & run views
    if db_path.exists():
        db_path.unlink()
    con = duckdb.connect(str(db_path))

    con.execute(f"""
        CREATE TABLE voc_triaged AS
        SELECT
            record_id,
            CAST(created_at AS TIMESTAMP) AS created_at,
            channel,
            app_version,
            user_tier,
            city,
            CAST(rating AS INTEGER) AS rating,
            text,
            TRY_CAST(NULLIF(first_response_hrs, '') AS DOUBLE) AS first_response_hrs,
            TRY_CAST(NULLIF(resolution_hrs, '') AS DOUBLE) AS resolution_hrs,
            issue_cluster,
            category,
            journey_stage,
            severity,
            assigned_team,
            CAST(sla_target_hrs AS DOUBLE) AS sla_target_hrs,
            TRY_CAST(NULLIF(sla_breached, '') AS INTEGER) AS sla_breached
        FROM read_csv_auto('{triaged_csv.as_posix()}', all_varchar=True);
    """)

    con.execute(sql_path.read_text(encoding="utf-8"))

    # Step 4: Export KPIs + views for dashboard
    kpis = query_dicts(con, """
        SELECT
            COUNT(*) AS total_records,
            SUM(CASE WHEN category != 'Positive' THEN 1 ELSE 0 END) AS actionable_issues,
            SUM(CASE WHEN severity = 'P0' THEN 1 ELSE 0 END) AS total_p0,
            ROUND(AVG(rating), 2) AS overall_avg_rating,
            ROUND(100.0 * (1.0 - AVG(sla_breached)), 1) AS overall_sla_compliance_pct
        FROM voc_triaged
    """)[0]

    payload = {
        "kpis": kpis,
        "release_health": query_dicts(con, "SELECT * FROM v_release_health"),
        "pain_points": query_dicts(con, "SELECT * FROM v_pain_points"),
        "sla_compliance": query_dicts(con, "SELECT * FROM v_sla_compliance"),
        "weekly_trend": query_dicts(con, "SELECT * FROM v_weekly_trend"),
        "rice_backlog": query_dicts(con, "SELECT * FROM v_rice_backlog"),
        "sample_p0_tickets": query_dicts(con, """
            SELECT record_id, created_at::VARCHAR AS created_at, channel, app_version, city, text
            FROM voc_triaged
            WHERE severity = 'P0'
            ORDER BY created_at DESC
            LIMIT 8
        """),
    }

    DASHBOARD_DATA.parent.mkdir(parents=True, exist_ok=True)
    DASHBOARD_DATA.write_text(json.dumps(payload, indent=2, default=float), encoding="utf-8")

    # Export compact triaged records for live client-side filtering & ticket explorer
    records = query_dicts(con, """
        SELECT
            record_id AS id,
            STRFTIME(created_at, '%Y-%m-%d') AS dt,
            channel AS ch,
            app_version AS ver,
            user_tier AS tier,
            city,
            rating AS rat,
            text AS txt,
            resolution_hrs AS res,
            issue_cluster AS cl,
            category AS cat,
            journey_stage AS stg,
            severity AS sev,
            assigned_team AS team,
            sla_breached AS br
        FROM voc_triaged
        ORDER BY created_at DESC
    """)
    records_path = DASHBOARD_DATA.parent / "voc_records.json"
    records_path.write_text(json.dumps(records, default=float), encoding="utf-8")
    con.close()

    print(f"DuckDB saved -> {db_path}")
    print(f"Dashboard JSON exported -> {DASHBOARD_DATA} & {records_path}")
    print("KPI Summary:", json.dumps(kpis, indent=2))


if __name__ == "__main__":
    main()
