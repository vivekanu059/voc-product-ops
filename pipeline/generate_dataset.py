"""
Generate a realistic 5,200-record Voice of Customer (VoC) dataset
combining Play Store reviews, Support tickets, and In-App NPS responses
across 4 app releases (v4.1.0 -> v4.3.0-beta).

Includes an intentional P0 regression in v4.3.0-beta (UPI checkout crash)
to demonstrate Release Readiness Gate detection.
"""

import csv
import random
from datetime import datetime, timedelta
from pathlib import Path

SEED = 42
TOTAL_RECORDS = 5200

APP_VERSIONS = [
    ("v4.1.0", 0.25, datetime(2026, 11, 1), datetime(2026, 11, 20)),
    ("v4.2.0", 0.35, datetime(2026, 11, 21), datetime(2026, 12, 8)),
    ("v4.2.1", 0.25, datetime(2026, 12, 9), datetime(2026, 12, 18)),
    ("v4.3.0-beta", 0.15, datetime(2026, 12, 19), datetime(2026, 12, 25)),
]

CHANNELS = ["play_store", "support_ticket", "in_app_nps"]
CHANNEL_WEIGHTS = [0.55, 0.30, 0.15]

USER_TIERS = ["free", "plus"]
TIER_WEIGHTS = [0.72, 0.28]

CITIES = ["Bengaluru", "Mumbai", "Delhi NCR", "Hyderabad", "Pune"]

# Templates grouped by (theme, rating_range, base_weight)
FEEDBACK_TEMPLATES = [
    # Bugs / Crashes
    ("upi_crash", (1, 2), [
        "App crashes every time I select UPI at checkout. Lost my cart twice.",
        "Payment screen freezes after entering UPI PIN on Android 14.",
        "App force closes when trying to pay via PhonePe or GPay.",
        "Fatal error on checkout payment page, cannot place order at all.",
    ]),
    ("login_otp_bug", (1, 2), [
        "OTP never arrives during login, stuck on verification screen for 10 mins.",
        "Logged out randomly and SMS OTP keeps failing with server error.",
        "Cannot sign in after updating, OTP timeout error every time.",
    ]),
    ("app_lag", (2, 3), [
        "Search bar lags badly when scrolling through grocery items.",
        "App takes 15 seconds to load home screen on 4G.",
        "Cart page freezes for a few seconds whenever I change item quantity.",
    ]),
    # UX Friction
    ("hidden_fees", (1, 3), [
        "Handling fee and surge charge only appear at the very last checkout step. Feels deceptive.",
        "Why is there a surprise platform fee added after I apply a coupon?",
        "Checkout total jumped by Rs 35 due to hidden rain/handling fees.",
    ]),
    ("coupon_ux", (2, 3), [
        "Promo code says invalid without explaining minimum order value.",
        "Applied discount coupon disappeared after changing delivery address.",
        "Confusing coupon terms, wasted 5 minutes trying three codes that don't apply.",
    ]),
    ("address_pin", (2, 3), [
        "Map pin keeps jumping two streets away from my apartment gate.",
        "Hard to edit saved delivery instructions for security guard.",
    ]),
    # Delivery / Ops
    ("late_delivery", (1, 3), [
        "Promised 10-minute delivery took 42 minutes with zero status update.",
        "Order stuck on 'packing' for 25 minutes during evening peak hours.",
        "Rider waited at wrong gate and support did not respond in time.",
    ]),
    ("missing_item", (1, 2), [
        "Received order with 2 items missing and no instant refund option.",
        "Milk packet was leaked inside the bag and replacement took forever.",
        "Wrong item delivered, had to chat with bot for 15 minutes for a refund.",
    ]),
    # Feature Requests
    ("schedule_order", (3, 5), [
        "Please add scheduled morning delivery slots so I can order milk the night before.",
        "Would love a recurring daily subscription option for essentials.",
        "Feature request: let us schedule orders for a specific 1-hour window.",
    ]),
    ("dark_mode_list", (4, 5), [
        "Great app overall, please add a saved shopping list for weekly reorders.",
        "Love the speed, would be nice to split payment between wallet and UPI.",
    ]),
    # Positive
    ("positive", (4, 5), [
        "Super fast delivery in 9 minutes, fresh vegetables every time.",
        "Clean UI and smooth checkout, my go-to app for daily groceries.",
        "Support resolved my missing item refund in under 2 minutes. Great experience.",
        "Best quick-commerce app in Bengaluru, reliable even late at night.",
    ]),
]


def pick_version(rng: random.Random):
    r = rng.random()
    cum = 0.0
    for ver, w, start, end in APP_VERSIONS:
        cum += w
        if r <= cum:
            return ver, start, end
    return APP_VERSIONS[-1][0], APP_VERSIONS[-1][2], APP_VERSIONS[-1][3]


def pick_template(rng: random.Random, version: str):
    # Inject a realistic UPI checkout crash spike in v4.3.0-beta (~3.5% vs ~0.3% baseline)
    weights = {
        "upi_crash": 0.045 if version == "v4.3.0-beta" else 0.005,
        "login_otp_bug": 0.04,
        "app_lag": 0.07,
        "hidden_fees": 0.12,
        "coupon_ux": 0.08,
        "address_pin": 0.05,
        "late_delivery": 0.13,
        "missing_item": 0.08,
        "schedule_order": 0.07,
        "dark_mode_list": 0.05,
        "positive": 0.26 if version == "v4.3.0-beta" else 0.305,
    }
    themes = [t[0] for t in FEEDBACK_TEMPLATES]
    w_list = [weights[t] for t in themes]
    chosen_theme = rng.choices(themes, weights=w_list, k=1)[0]
    for theme, rating_range, texts in FEEDBACK_TEMPLATES:
        if theme == chosen_theme:
            return theme, rng.randint(*rating_range), rng.choice(texts)
    raise RuntimeError("Template not found")


def generate(output_path: Path):
    rng = random.Random(SEED)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    fieldnames = [
        "record_id",
        "created_at",
        "channel",
        "app_version",
        "user_tier",
        "city",
        "rating",
        "text",
        "first_response_hrs",
        "resolution_hrs",
    ]

    with output_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()

        for i in range(1, TOTAL_RECORDS + 1):
            ver, start_dt, end_dt = pick_version(rng)
            delta_sec = int((end_dt - start_dt).total_seconds())
            created_at = start_dt + timedelta(seconds=rng.randint(0, max(delta_sec, 1)))
            channel = rng.choices(CHANNELS, weights=CHANNEL_WEIGHTS, k=1)[0]
            tier = rng.choices(USER_TIERS, weights=TIER_WEIGHTS, k=1)[0]
            city = rng.choice(CITIES)
            theme, rating, text = pick_template(rng, ver)

            # Support tickets carry response & resolution times; Plus users get faster SLA
            if channel == "support_ticket":
                base_resp = 1.5 if tier == "plus" else 4.0
                first_resp = round(max(0.2, rng.gauss(base_resp, 1.5)), 2)
                if theme in ("upi_crash", "login_otp_bug"):
                    res_hrs = round(max(1.0, rng.gauss(9.5, 4.5)), 2)
                else:
                    res_hrs = round(max(0.5, rng.gauss(14.0, 7.0)), 2)
            else:
                first_resp = ""
                res_hrs = ""

            writer.writerow({
                "record_id": f"VOC-{i:05d}",
                "created_at": created_at.strftime("%Y-%m-%d %H:%M:%S"),
                "channel": channel,
                "app_version": ver,
                "user_tier": tier,
                "city": city,
                "rating": rating,
                "text": text,
                "first_response_hrs": first_resp,
                "resolution_hrs": res_hrs,
            })

    print(f"Generated {TOTAL_RECORDS} VoC records -> {output_path}")


if __name__ == "__main__":
    generate(Path(__file__).resolve().parent.parent / "data" / "voc_raw.csv")
