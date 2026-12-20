"""Database side of delivery: pick the stations of a parcel and describe the route as JSON."""
from database import fetch_all, fetch_one
import shipping

STATION_COLUMNS = "id, name, governorate, address"


def operational_stations():
    return fetch_all(
        f"SELECT {STATION_COLUMNS} FROM stations WHERE status = 'Operational' ORDER BY sort_order, name"
    )


def get_station(ref):
    """A station from its id or exact name, or None. Only stations that are open count."""
    ref = str(ref or "").strip()
    if not ref:
        return None
    return fetch_one(
        f"SELECT {STATION_COLUMNS} FROM stations WHERE status = 'Operational' AND (id = %s OR lower(name) = lower(%s))",
        (ref, ref),
    )


def find_origin_station(governorate):
    """The station where the seller drops the item: the one in the item's governorate,
    or the closest open station if that governorate has none."""
    stations = operational_stations()
    if not stations:
        return None
    gov = shipping.nearest_governorate(governorate, {s["governorate"] for s in stations})
    return next(s for s in stations if s["governorate"] == gov)


def plan_json(origin, destination, plan):
    """Route + travel time + fee + dates, ready to send to the browser."""
    return {
        "from": dict(origin),
        "to": dict(destination),
        "distance_km": plan["distance_km"],
        "transit_days": plan["transit_days"],
        "total_days": plan["total_days"],
        "shipping_fee": plan["shipping_fee"],
        "dropoff_by": plan["dropoff_by"].isoformat(),
        "dropoff_by_text": plan["dropoff_by_text"],
        "eta": plan["eta_date"].isoformat(),
        "eta_text": plan["eta_text"],
    }
