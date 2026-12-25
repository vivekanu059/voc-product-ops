# Weekly Product Ops Digest — Release & VoC Report

**Prepared by:** Product Operations  
**Scope:** 5,200 multi-channel VoC records (`Play Store`, `Support Tickets`, `In-App NPS`) across `v4.1.0` – `v4.3.0-beta`

---

## 1. Executive Summary & Release Gate Decision
* **Action Required — HOLD `v4.3.0-beta` Rollout:** `v4.3.0-beta` triggered our **Release Readiness Gate** due to a spike in **UPI Checkout Crashes (`P0`)** on payment selection. Do **not** promote `v4.3.0-beta` to 100% until the Engineering hotfix is verified.
* **Top Non-Bug Friction:** **Hidden Checkout / Surge Fees (`P1`)** and **Peak-Hour Delivery Delays (`P2`)** remain the highest-volume drivers of negative ratings across all versions.
* **SLA Risk:** `P0` and `P1` support tickets show elevated SLA breaches compared to `P2/P3`, driven by engineering-dependent escalations.

---

## 2. Top RICE-Prioritized Recommendations for PM & Ops
*(Exact counts and RICE scores are computed dynamically in `pipeline/analytics.sql` and displayed in the Executive Dashboard.)*

1. **Hotfix UPI Checkout Crash (`P0` | Engineering | Effort: 1.0w)**
   * **Signal:** Concentrated spike in `v4.3.0-beta` causing immediate cart abandonment at payment.
   * **Action:** Freeze beta rollout, patch UPI intent/callback handling on Android 14, and verify P0 rate drops below `< 0.5%` before resuming rollout.
2. **Upfront Fee Transparency in Cart (`P1` | Product | Effort: 1.0w)**
   * **Signal:** High-volume `UX Friction` complaints about surprise handling/surge fees appearing only at the final payment step.
   * **Action:** Display estimated handling/surge fees on the Cart summary screen before checkout initiation; run a 50/50 A/B test tracking **Checkout Completion Rate** and **1-Star Fee Complaints**.
3. **Instant Self-Serve Refund for Missing Items (`P1` | Delivery Ops | Effort: 2.0w)**
   * **Signal:** Users report 15-minute bot loops for missing/damaged items, driving `P1` support SLA breaches.
   * **Action:** Enable automated instant wallet refunds for verified low-value missing items (`< Rs 250`) for `Plus` tier users.
