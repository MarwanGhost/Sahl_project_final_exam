"""Delivery estimates between Sahl stations: how long it takes, what it costs, when it arrives.

Pure functions only (no database), so they are easy to test.

The model is deliberately simple and easy to explain to a customer:
  * The seller has 1 day to drop the item at the station in the item's governorate.
  * Then the parcel travels between the two stations. Travel time and fee depend on the
    distance between the two governorates (see DISTANCE_BANDS).
  * Arrival date = order date + drop-off day + travel days.
"""
import math
from datetime import date, datetime, timedelta, timezone

# (English name, Arabic name, latitude, longitude of the governorate capital)
GOVERNORATES = [
    ("Cairo", "القاهرة", 30.04, 31.24),
    ("Giza", "الجيزة", 30.01, 31.21),
    ("Alexandria", "الإسكندرية", 31.20, 29.92),
    ("Qalyubia", "القليوبية", 30.46, 31.18),
    ("Port Said", "بورسعيد", 31.27, 32.30),
    ("Suez", "السويس", 29.97, 32.55),
    ("Damietta", "دمياط", 31.42, 31.81),
    ("Dakahlia", "الدقهلية", 31.04, 31.38),
    ("Sharqia", "الشرقية", 30.59, 31.50),
    ("Gharbia", "الغربية", 30.79, 31.00),
    ("Monufia", "المنوفية", 30.56, 31.01),
    ("Kafr El Sheikh", "كفر الشيخ", 31.11, 30.94),
    ("Beheira", "البحيرة", 31.03, 30.47),
    ("Ismailia", "الإسماعيلية", 30.60, 32.27),
    ("Faiyum", "الفيوم", 29.31, 30.84),
    ("Beni Suef", "بني سويف", 29.07, 31.10),
    ("Minya", "المنيا", 28.11, 30.75),
    ("Assiut", "أسيوط", 27.18, 31.18),
    ("Sohag", "سوهاج", 26.56, 31.70),
    ("Qena", "قنا", 26.16, 32.72),
    ("Luxor", "الأقصر", 25.69, 32.64),
    ("Aswan", "أسوان", 24.09, 32.90),
    ("Red Sea", "البحر الأحمر", 27.26, 33.81),
    ("New Valley", "الوادي الجديد", 25.45, 30.55),
    ("Matrouh", "مطروح", 31.35, 27.24),
    ("North Sinai", "شمال سيناء", 31.13, 33.80),
    ("South Sinai", "جنوب سيناء", 28.24, 33.62),
]
GOVERNORATE_COORDS = {name: (lat, lon) for name, _ar, lat, lon in GOVERNORATES}

DROPOFF_DAYS = 1  # the seller has one day to bring the item to the origin station

# (max distance in km, travel days, shipping fee in EGP) - first band that fits is used
DISTANCE_BANDS = [
    (100, 1, 70),
    (250, 2, 100),
    (500, 3, 130),
    (900, 4, 160),
    (float("inf"), 5, 190),
]
SAME_GOVERNORATE = (1, 50)  # (travel days, fee) when both stations are in the same governorate

# Parcel status -> index of the timeline stage that is happening right now.
STATUS_STAGE = {
    "Awaiting Drop-off": 1,
    "In Transit": 2,
    "Ready for Pickup": 3,
    "Completed": 5,  # past the last stage: everything is done
}
NEW_PARCEL_STATUS = "Awaiting Drop-off"

# What the admin sets on an order -> what the customer sees on the parcel.
ORDER_TO_PARCEL_STATUS = {
    "Pending": "Awaiting Drop-off",
    "Confirmed": "Awaiting Drop-off",
    "Processing": "In Transit",
    "Shipped": "In Transit",
    "Delivered": "Completed",
    "Cancelled": "Cancelled",
}


def today_in_egypt():
    """Today's date in Egypt (the server clock is usually UTC, which can be a day behind at night)."""
    try:
        from zoneinfo import ZoneInfo
        return datetime.now(ZoneInfo("Africa/Cairo")).date()
    except Exception:
        return (datetime.now(timezone.utc) + timedelta(hours=2)).date()


def distance_km(gov_a, gov_b):
    """Straight-line distance between two governorate capitals (haversine), or None if unknown."""
    a, b = GOVERNORATE_COORDS.get(gov_a), GOVERNORATE_COORDS.get(gov_b)
    if not a or not b:
        return None
    lat1, lon1, lat2, lon2 = map(math.radians, (*a, *b))
    h = (math.sin((lat2 - lat1) / 2) ** 2
         + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2)
    return 6371 * 2 * math.asin(math.sqrt(h))


def route_estimate(from_gov, to_gov):
    """Travel days and shipping fee between two governorates."""
    if from_gov == to_gov:
        days, fee = SAME_GOVERNORATE
        return {"distance_km": 0, "transit_days": days, "shipping_fee": fee}
    km = distance_km(from_gov, to_gov)
    if km is None:  # unknown governorate: use the slowest, dearest band instead of guessing low
        _max_km, days, fee = DISTANCE_BANDS[-1]
        return {"distance_km": None, "transit_days": days, "shipping_fee": fee}
    for max_km, days, fee in DISTANCE_BANDS:
        if km <= max_km:
            return {"distance_km": round(km), "transit_days": days, "shipping_fee": fee}


def nearest_governorate(target, available):
    """The governorate in `available` closest to `target` (target itself if it is there)."""
    if target in available:
        return target
    ranked = sorted(available, key=lambda g: distance_km(target, g) if distance_km(target, g) is not None else 1e9)
    return ranked[0] if ranked else None


def short_date(d):
    return d.strftime("%a %d %b").replace(" 0", " ")  # "Thu 24 Dec"


def delivery_plan(from_gov, to_gov, ordered_on):
    """Everything the customer needs: travel time, fee, and the key dates."""
    est = route_estimate(from_gov, to_gov)
    dropoff_by = ordered_on + timedelta(days=DROPOFF_DAYS)
    eta = dropoff_by + timedelta(days=est["transit_days"])
    return {
        **est,
        "dropoff_by": dropoff_by,
        "eta_date": eta,
        "total_days": DROPOFF_DAYS + est["transit_days"],
        "dropoff_by_text": short_date(dropoff_by),
        "eta_text": short_date(eta),
    }


def build_timeline(parcel):
    """The journey as simple stages, each with a state (done / current / upcoming) and a date.

    `parcel` needs: status, origin_name, destination_name, ordered_at (date),
    dropoff_by (date), eta_date (date), transit_days. Returns [] if dates are missing.
    """
    if parcel.get("status") == "Cancelled":
        return []
    ordered, dropoff_by, eta = parcel.get("ordered_at"), parcel.get("dropoff_by"), parcel.get("eta_date")
    if not (ordered and dropoff_by and eta):
        return []
    days = parcel.get("transit_days") or 0
    origin, dest = parcel["origin_name"], parcel["destination_name"]
    stages = [
        ("Order placed", "Your payment is locked safely in escrow.", short_date(ordered)),
        ("Seller drops the item at the station", f"At {origin}. We check it and seal it.",
         f"by {short_date(dropoff_by)}"),
        ("On the way", f"{origin} \u2192 {dest}. Travel takes {days} day{'s' if days != 1 else ''}.",
         f"{short_date(dropoff_by)} \u2013 {short_date(eta)}"),
        ("Ready for pickup", f"Arrives at {dest}. We message you.", short_date(eta)),
        ("You inspect and collect", "Funds go to the seller only after you approve the item.", short_date(eta)),
    ]
    current = STATUS_STAGE.get(parcel.get("status"), 1)
    out = []
    for i, (title, desc, when) in enumerate(stages):
        state = "done" if i < current or i == 0 else ("current" if i == current else "upcoming")
        out.append({"title": title, "desc": desc, "date": when, "state": state})
    return out
