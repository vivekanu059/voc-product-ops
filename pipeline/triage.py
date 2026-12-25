"""
VoC Triage & Classification Pipeline.

Classifies raw feedback into:
- category: Bug / Crash | UX Friction | Delivery / Ops | Feature Request | Positive
- journey_stage: Onboarding | Search & Browse | Checkout & Payments | Post-Order & Delivery | General
- severity: P0 | P1 | P2 | P3
- assigned_team: Engineering | Product | Operations | Support
- issue_cluster: normalized problem tag for RICE backlog aggregation

Supports deterministic rule-based classification (zero-cost, reproducible)
with a clean hook for LLM structured outputs on ambiguous records.
"""

import csv
import re
from pathlib import Path
from typing import Dict, Tuple


RULES = [
    # (issue_cluster, regex_pattern, category, journey_stage, severity, assigned_team)
    (
        "UPI Checkout Crash / Freeze",
        r"\b(upi|gpay|phonepe|payment screen|checkout.*crash|force closes|fatal error)\b",
        "Bug / Crash",
        "Checkout & Payments",
        "P0",
        "Engineering",
    ),
    (
        "OTP & Login Failure",
        r"\b(otp|sign in|logged out|verification screen)\b",
        "Bug / Crash",
        "Onboarding",
        "P1",
        "Engineering",
    ),
    (
        "App Search & Cart Lag",
        r"\b(lags|freezes|15 seconds|slow)\b",
        "Bug / Crash",
        "Search & Browse",
        "P2",
        "Engineering",
    ),
    (
        "Hidden Checkout / Surge Fees",
        r"\b(handling fee|surge charge|platform fee|hidden.*fee|total jumped)\b",
        "UX Friction",
        "Checkout & Payments",
        "P1",
        "Product",
    ),
    (
        "Coupon & Promo UX Errors",
        r"\b(promo code|coupon)\b",
        "UX Friction",
        "Checkout & Payments",
        "P2",
        "Product",
    ),
    (
        "Map Pin & Address Editing",
        r"\b(map pin|delivery instructions|address)\b",
        "UX Friction",
        "Onboarding",
        "P2",
        "Product",
    ),
    (
        "Missing / Damaged Items & Refund Delay",
        r"\b(missing|leaked|wrong item|refund)\b",
        "Delivery / Ops",
        "Post-Order & Delivery",
        "P1",
        "Operations",
    ),
    (
        "Peak-Hour Delivery Delays",
        r"\b(42 minutes|stuck on|took 42|wrong gate|packing)\b",
        "Delivery / Ops",
        "Post-Order & Delivery",
        "P2",
        "Operations",
    ),
    (
        "Scheduled Delivery & Subscriptions",
        r"\b(scheduled|night before|recurring|subscription|1-hour window)\b",
        "Feature Request",
        "Checkout & Payments",
        "P3",
        "Product",
    ),
    (
        "Saved Shopping List & Split Pay",
        r"\b(shopping list|split payment)\b",
        "Feature Request",
        "Search & Browse",
        "P3",
        "Product",
    ),
]

SLA_TARGET_HOURS = {
    "P0": 4.0,
    "P1": 12.0,
    "P2": 24.0,
    "P3": 48.0,
}


def classify_record(text: str, rating: int) -> Tuple[str, str, str, str, str]:
    lowered = text.lower()
    for cluster, pattern, category, stage, severity, team in RULES:
        if re.search(pattern, lowered):
            # Escalate P2 UX/Ops issues to P1 if rating == 1
            if severity == "P2" and rating == 1:
                severity = "P1"
            return cluster, category, stage, severity, team

    if rating >= 4:
        return "Positive Feedback", "Positive", "General", "P3", "Support"
    return "General Uncategorized Friction", "UX Friction", "General", "P2", "Support"


def run_triage(raw_csv: Path, out_csv: Path) -> Dict[str, int]:
    counts: Dict[str, int] = {}
    with raw_csv.open("r", encoding="utf-8") as fin, out_csv.open("w", newline="", encoding="utf-8") as fout:
        reader = csv.DictReader(fin)
        fieldnames = list(reader.fieldnames or []) + [
            "issue_cluster",
            "category",
            "journey_stage",
            "severity",
            "assigned_team",
            "sla_target_hrs",
            "sla_breached",
        ]
        writer = csv.DictWriter(fout, fieldnames=fieldnames)
        writer.writeheader()

        for row in reader:
            rating = int(row["rating"])
            cluster, category, stage, severity, team = classify_record(row["text"], rating)
            sla_target = SLA_TARGET_HOURS[severity]

            res_hrs_str = row.get("resolution_hrs", "").strip()
            if res_hrs_str:
                sla_breached = 1 if float(res_hrs_str) > sla_target else 0
            else:
                sla_breached = ""

            row.update({
                "issue_cluster": cluster,
                "category": category,
                "journey_stage": stage,
                "severity": severity,
                "assigned_team": team,
                "sla_target_hrs": sla_target,
                "sla_breached": sla_breached,
            })
            writer.writerow(row)
            counts[category] = counts.get(category, 0) + 1

    print(f"Triaged records -> {out_csv} | Breakdown: {counts}")
    return counts


if __name__ == "__main__":
    base = Path(__file__).resolve().parent.parent / "data"
    run_triage(base / "voc_raw.csv", base / "voc_triaged.csv")
