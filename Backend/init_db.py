"""Create the tables and add the stations + sample parcels (safe to re-run)."""
import os

from database import get_connection

STATIONS = [
    ("st-nasr", "Nasr City Central Station Hub", "Cairo", "45 Abbas El Akkad St, Ground Floor", "Operational", 1),
    ("st-dokki", "Dokki Station Branch", "Giza", "12 El Tahrir Street, Dokki", "Operational", 2),
    ("st-smouha", "Smouha Hub Station", "Alexandria", "Victor Emanuel Square, Smouha", "Operational", 3),
    ("st-faiyum", "Faiyum City Center Partner Station", "Faiyum", "El Bosta Street, Near Faiyum Post Office", "Operational", 4),
    ("st-luxor", "Luxor Station Drop-Off", "Luxor", "Al Mahatta Street, Opposite Train Station", "Operational", 5),
    ("st-zagazig", "Zagazig University Hub", "Sharqia", "Al Galaa Street, Zagazig", "Operational", 6),
]

PARCELS = [
    ("SAHL-1001", "iPhone 13 Pro (128GB)", "In Transit", "Nasr City Station", "Smouha Alex Station", "Tomorrow", [
        ("Today, 10:15 AM", "Dropped off at Nasr City Station"),
        ("Today, 02:30 PM", "Escrow Payment Locked"),
        ("Today, 05:00 PM", "Dispatched via Regional Courier"),
    ]),
    ("SAHL-1002", "Sony PlayStation 5 Console", "Ready for Pickup", "Smouha Station", "Dokki Station", "Today", [
        ("Yesterday, 11:00 AM", "Dropped off at Smouha Station"),
        ("Yesterday, 01:20 PM", "Escrow Locked"),
        ("Today, 09:00 AM", "Arrived at Destination Station"),
        ("Today, 09:15 AM", "Ready for Buyer Inspection"),
    ]),
    ("SAHL-1003", "Dell XPS 15 Laptop", "Completed", "Cairo Station", "Giza Station", "Delivered", [
        ("Oct 28, 09:00 AM", "Dropped off at Station"),
        ("Oct 28, 04:00 PM", "Arrived at Station"),
        ("Oct 29, 02:00 PM", "Inspected & Collected by Buyer"),
        ("Oct 29, 02:05 PM", "Escrow Released to Seller"),
    ]),
]


def main():
    schema = os.path.join(os.path.dirname(os.path.abspath(__file__)), "schema.sql")
    with open(schema, encoding="utf-8") as f:
        sql = f.read()
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(sql)
            for s in STATIONS:
                cur.execute(
                    """INSERT INTO stations (id, name, governorate, address, status, sort_order)
                       VALUES (%s,%s,%s,%s,%s,%s) ON CONFLICT (id) DO NOTHING""", s)
            for code, item, status, origin, dest, eta, history in PARCELS:
                cur.execute(
                    """INSERT INTO parcels (barcode, item, status, origin, destination, estimated_delivery)
                       VALUES (%s,%s,%s,%s,%s,%s) ON CONFLICT (barcode) DO NOTHING""",
                    (code, item, status, origin, dest, eta))
                for pos, (t, step) in enumerate(history):
                    cur.execute(
                        """INSERT INTO parcel_history (barcode, position, step, event_time)
                           VALUES (%s,%s,%s,%s) ON CONFLICT DO NOTHING""", (code, pos, step, t))
        conn.commit()
    finally:
        conn.close()
    print("Database ready.")


if __name__ == "__main__":
    main()
