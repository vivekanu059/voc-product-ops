# PulseOps — VoC Feedback Triage & Release Readiness System

A **Product Operations** workflow that ingests multi-channel customer feedback (`Play Store`, `Support Tickets`, `In-App NPS`), classifies issues by **category, user journey stage, and severity (`P0`–`P3`)**, enforces **Release Readiness Gates**, and outputs a **RICE-prioritized PM backlog** + **Interactive Executive Dashboard**.

> **Live Dashboard:** Deploy the `dashboard/` folder on Vercel and add your URL here.  
> **Governance Docs:** [Triage & Release Readiness SOP](docs/TRIAGE_SOP.md) · [Weekly Product Ops Digest](docs/WEEKLY_VOC_DIGEST.md)

---

## Triage & Release Gate Workflow

*(GitHub renders this Mermaid diagram automatically.)*

```mermaid
flowchart TD
    A["Raw VoC Ingestion<br/>(Play Store, Support Tickets, In-App NPS)"] --> B["Automated Triage Classifier<br/>(Category, Journey Stage, Severity P0-P3)"]
    B --> C{"Severity?"}
    C -->|"P0 Blocker"| D["Immediate Alert<br/>Route to Eng On-Call (4h SLA)"]
    C -->|"P1 High"| E["Daily Ops Queue<br/>Route to Eng / Ops Lead (12h SLA)"]
    C -->|"P2 / P3"| F["Weekly Aggregation<br/>Cluster & Score via RICE"]
    D --> G{"Release Gate Check<br/>P0 Rate >= 1.0%?"}
    G -->|"Yes"| H["HOLD / BLOCK Rollout<br/>Freeze % at Beta"]
    G -->|"No"| I["Proceed to Phased Rollout"]
    F --> J["Weekly Product Ops Digest<br/>PM Sprint Prioritization"]
```

---

## Key Results (5,200 Triaged Records)
* **Release Gate Detection:** Automatically flagged **`v4.3.0-beta`** as **`HOLD / BLOCKED`** due to a `P0` UPI checkout crash spike exceeding the `1.0%` release threshold.
* **Actionable Triage:** Categorized `4,027` actionable issues across `Checkout & Payments`, `Post-Order & Delivery`, `Onboarding`, and `Search & Browse`.
* **SLA & RICE Governance:** Tracked `Free` vs `Plus` support SLA compliance (`74.2%` overall) and generated a team-owned RICE backlog (`pipeline/analytics.sql`).

---

## Repository Structure
```text
voc-product-ops/
├── pipeline/
│   ├── generate_dataset.py   # Generates 5,200 multi-channel VoC records
│   ├── triage.py             # Classifies category, journey stage, severity & SLA
│   ├── analytics.sql         # DuckDB views (Release Gates, Pain Points, SLA, RICE)
│   └── run_pipeline.py       # Orchestrates pipeline & exports dashboard JSON
├── docs/
│   ├── TRIAGE_SOP.md         # Full SOP, SLA matrix, Release Gate policy & RACI
│   └── WEEKLY_VOC_DIGEST.md  # Sample Weekly Product Ops Executive Memo
├── dashboard/
│   ├── index.html            # PulseOps interactive command center (Tailwind + Chart.js)
│   └── data/                 # Pre-computed ops_summary.json & voc_records.json
└── data/                     # Raw & triaged CSVs
```

---

## Quick Start (Local)
```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Run the full pipeline (generate -> triage -> DuckDB -> export JSON)
python pipeline/run_pipeline.py

# 3. Preview the dashboard locally
python -m http.server 8000 --directory dashboard
```
