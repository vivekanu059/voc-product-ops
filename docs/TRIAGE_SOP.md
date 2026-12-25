# Product Operations SOP: VoC Feedback Triage & Release Readiness

**Owner:** Product Operations  
**Stakeholders:** Product Management, Engineering, Customer Support, City/Delivery Ops  
**Cadence:** Real-time (P0 alerts) | Daily (SLA check) | Weekly (PM Backlog Sync)

---

## 1. End-to-End Triage Workflow

```mermaid
flowchart TD
    A["Raw VoC Ingestion<br/>(Play Store, Support Tickets, In-App NPS)"] --> B["Automated Triage Classifier<br/>(Category, Journey Stage, Severity P0-P3)"]
    B --> C{"Severity?"}
    C -->|"P0 Blocker"| D["Immediate Slack/Pager Alert<br/>Route to Eng On-Call (4h SLA)"]
    C -->|"P1 High"| E["Daily Ops Queue<br/>Route to Eng / Ops Lead (12h SLA)"]
    C -->|"P2 / P3"| F["Weekly Aggregation<br/>Cluster & Score via RICE"]
    D --> G{"Release Gate Check<br/>P0 Rate >= 1.0%?"}
    G -->|"Yes"| H["HOLD / BLOCK Rollout<br/>Freeze % at Beta"]
    G -->|"No"| I["Proceed to Phased Rollout"]
    F --> J["Weekly Product Ops Digest<br/>PM Sprint Prioritization"]
```

---

## 2. Severity & SLA Matrix

| Severity | Definition | Examples | First Response / Triage Owner | Resolution SLA |
| :--- | :--- | :--- | :--- | :--- |
| **P0 (Blocker)** | Core revenue/checkout/auth flow broken for multiple users | UPI checkout crash, app force-close on payment | Product Ops → Eng On-Call | **4 hours** |
| **P1 (High)** | Major friction, OTP failure, or missing/damaged order refund | OTP timeouts, hidden checkout fee complaints, missing items | Eng / Delivery Ops | **12 hours** |
| **P2 (Medium)** | Non-blocking UX friction or peak-hour delay | Coupon UX error, map pin drift, 40m peak delivery | Product / Ops | **24 hours** |
| **P3 (Low)** | Feature requests & minor enhancements | Scheduled delivery slots, saved shopping list | Product Management | **48 hours** (Backlog) |

---

## 3. Release Readiness Gate Policy
Before promoting any mobile release from **Beta (10–15% traffic)** to **100% General Availability**:
1. **P0 Blocker Rate** must remain **< 1.0%** of total release feedback.
2. **Critical Bug Rate (`P0 + P1 Bug/Crash`)** must remain **< 6.0%**.
3. **Zero unresolved P0 tickets** older than 4 hours.

If any gate fails, Product Ops issues an automatic **HOLD / BLOCKED** status and convenes a 15-minute triage call with the Release Engineering Lead and Checkout PM.

---

## 4. RACI Matrix

| Activity | Product Ops | Product Manager | Engineering | Support |
| :--- | :---: | :---: | :---: | :---: |
| VoC Ingestion & Clustering | **R / A** | I | I | C |
| P0 Escalation & Release Gate | **R / A** | C | **R** | I |
| RICE Scoring & Weekly Digest | **R / A** | **A** | C | C |
| Sprint Commitment & Fix | I | **A** | **R** | I |
