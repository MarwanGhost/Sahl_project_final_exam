"""Create the tables and add the stations + sample parcels (safe to re-run)."""
import os
import sys

# These scripts live in Backend/scripts but use the modules in Backend (database, config...)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from database import get_connection
from category_system import CATEGORY_SYSTEM, normalize_keywords
from werkzeug.security import generate_password_hash

STATIONS = [
    ("st-nasr", "Nasr City Central Station Hub", "Cairo", "45 Abbas El Akkad St, Ground Floor", "Operational", 1),
    ("st-dokki", "Dokki Station Branch", "Giza", "12 El Tahrir Street, Dokki", "Operational", 2),
    ("st-smouha", "Smouha Hub Station", "Alexandria", "Victor Emanuel Square, Smouha", "Operational", 3),
    ("st-faiyum", "Faiyum City Center Partner Station", "Faiyum", "El Bosta Street, Near Faiyum Post Office", "Operational", 4),
    ("st-luxor", "Luxor Station Drop-Off", "Luxor", "Al Mahatta Street, Opposite Train Station", "Operational", 5),
    ("st-zagazig", "Zagazig University Hub", "Sharqia", "Al Galaa Street, Zagazig", "Operational", 6),
<<<<<<< HEAD
=======
    # One station for every other governorate, so a parcel can start or end anywhere.
    # Addresses are demo data: replace them with the real station addresses.
    ("st-banha", "Banha Station", "Qalyubia", "Saad Zaghloul Street, Banha City Center", "Operational", 7),
    ("st-portsaid", "Port Said Station", "Port Said", "El Gomhoria Street, Port Said City Center", "Operational", 8),
    ("st-suez", "Suez Station", "Suez", "Port Tawfik Street, Suez City Center", "Operational", 9),
    ("st-damietta", "Damietta Station", "Damietta", "El Galaa Street, Damietta City Center", "Operational", 10),
    ("st-mansoura", "Mansoura Station", "Dakahlia", "El Gomhoria Street, Mansoura City Center", "Operational", 11),
    ("st-tanta", "Tanta Station", "Gharbia", "El Bahr Street, Tanta City Center", "Operational", 12),
    ("st-shebin", "Shebin El Kom Station", "Monufia", "Gamal Abdel Nasser Street, Shebin El Kom", "Operational", 13),
    ("st-kafrelsheikh", "Kafr El Sheikh Station", "Kafr El Sheikh", "Port Said Street, Kafr El Sheikh City Center", "Operational", 14),
    ("st-damanhur", "Damanhur Station", "Beheira", "El Gomhoria Street, Damanhur City Center", "Operational", 15),
    ("st-ismailia", "Ismailia Station", "Ismailia", "El Thalatheeni Street, Ismailia City Center", "Operational", 16),
    ("st-benisuef", "Beni Suef Station", "Beni Suef", "Sherif Street, Beni Suef City Center", "Operational", 17),
    ("st-minya", "Minya Station", "Minya", "Corniche El Nile Street, Minya City Center", "Operational", 18),
    ("st-assiut", "Assiut Station", "Assiut", "El Gomhoria Street, Assiut City Center", "Operational", 19),
    ("st-sohag", "Sohag Station", "Sohag", "El Gomhoria Street, Sohag City Center", "Operational", 20),
    ("st-qena", "Qena Station", "Qena", "El Gomhoria Street, Qena City Center", "Operational", 21),
    ("st-aswan", "Aswan Station", "Aswan", "Corniche El Nile Street, Aswan City Center", "Operational", 22),
    ("st-hurghada", "Hurghada Station", "Red Sea", "Sheraton Road, Hurghada", "Operational", 23),
    ("st-kharga", "Kharga Station", "New Valley", "El Gomhoria Street, Kharga City Center", "Operational", 24),
    ("st-marsamatruh", "Marsa Matrouh Station", "Matrouh", "Alexandria Street, Marsa Matrouh Center", "Operational", 25),
    ("st-arish", "El Arish Station", "North Sinai", "Tahrir Street, El Arish City Center", "Operational", 26),
    ("st-tor", "El Tor Station", "South Sinai", "Main Street, El Tor City Center", "Operational", 27),
>>>>>>> bf63dca (Initial commit)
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

<<<<<<< HEAD
=======
SAMPLE_ROUTES = [
    ("SAHL-1001", "st-nasr", "st-smouha", 1, 2, 100, 22500, "In Transit"),
    ("SAHL-1002", "st-smouha", "st-dokki", 3, 2, 100, 18000, "Ready for Pickup"),
    ("SAHL-1003", "st-nasr", "st-dokki", 5, 1, 70, 32000, "Completed"),
]

>>>>>>> bf63dca (Initial commit)

def main():
    schema = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "sql", "schema.sql")
    with open(schema, encoding="utf-8") as f:
        sql = f.read()
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(sql)
            # Every existing account gets its starting recommendation weights (CB 50% / CF 50%).
            # The id is built the same way as the app does: "u_" + first 32 chars of sha256(email).
            cur.execute(
                """INSERT INTO user_recommendation_weights (visitor_id)
                   SELECT 'u_' || substr(encode(sha256(convert_to(email, 'UTF8')), 'hex'), 1, 32) FROM users
                   ON CONFLICT (visitor_id) DO NOTHING"""
            )
            cur.execute(
                """UPDATE users SET role='admin' WHERE lower(email)=lower(%s)""",
                ("Adminmail@gmail.com",),
            )
            cur.execute(
                """UPDATE users SET role='seller'
                   WHERE email IN (SELECT DISTINCT seller_email FROM listings WHERE seller_email IS NOT NULL)"""
            )
            cur.execute(
                """INSERT INTO subscription_plans (name, price, duration_days, is_active) VALUES
                   ('Free',0,30,TRUE),
                   ('Basic',99,60,TRUE),
                   ('Premium',199,90,TRUE),
                   ('Business',399,180,TRUE)
                   ON CONFLICT (name) DO NOTHING"""
            )
            cur.execute(
                """INSERT INTO admin_users (username, password_hash, role)
                   VALUES (%s,%s,'admin')
                   ON CONFLICT (username) DO NOTHING""",
                ("admin", generate_password_hash("Admin@123")),
            )
            cur.execute(
                """INSERT INTO admin_users (username, password_hash, role)
                   SELECT email, password_hash, 'admin'
                   FROM users
                   WHERE lower(email) = lower(%s)
                   ON CONFLICT (username) DO UPDATE
                   SET password_hash = EXCLUDED.password_hash,
                       role = 'admin'""",
                ("Adminmail@gmail.com",),
            )
            cur.execute("SELECT email FROM users")
            for user in cur.fetchall():
                cur.execute(
                    """INSERT INTO seller_subscriptions (user_email, plan_name, started_at, expires_at)
                       VALUES (%s,'Free',CURRENT_DATE,CURRENT_DATE + 30)
                       ON CONFLICT (user_email) DO NOTHING""",
                    (user["email"],),
                )
            for pos, (name, definition) in enumerate(CATEGORY_SYSTEM.items(), start=1):
                cur.execute(
                    """INSERT INTO categories (name, icon, sort_order)
                       VALUES (%s,%s,%s)
                       ON CONFLICT (name) DO UPDATE SET icon=EXCLUDED.icon, sort_order=EXCLUDED.sort_order
                       RETURNING id""",
                    (name, definition["icon"], pos),
                )
                category_id = cur.fetchone()["id"]
                for sub_pos, (sub_name, suggested) in enumerate(definition["subcategories"].items(), start=1):
                    cur.execute(
                        """INSERT INTO subcategories (category_id, name, sort_order)
                           VALUES (%s,%s,%s)
                           ON CONFLICT (category_id, name) DO UPDATE SET sort_order=EXCLUDED.sort_order
                           RETURNING id""",
                        (category_id, sub_name, sub_pos),
                    )
                    subcategory_id = cur.fetchone()["id"]
                    for keyword in normalize_keywords(suggested):
                        cur.execute(
                            """INSERT INTO category_keywords (category_id, subcategory_id, keyword)
                               VALUES (%s,%s,%s) ON CONFLICT DO NOTHING""",
                            (category_id, subcategory_id, keyword),
                        )
                for keyword in normalize_keywords(definition["keywords"]):
                    cur.execute(
                        """INSERT INTO category_keywords (category_id, subcategory_id, keyword)
                           VALUES (%s,NULL,%s) ON CONFLICT DO NOTHING""",
                        (category_id, keyword),
                    )

            cur.execute(
                """UPDATE listings SET category = CASE category
                   WHEN 'Electronics' THEN 'Electronics & Computers'
                   WHEN 'Mobile Phones' THEN 'Phones & Tablets'
                   WHEN 'Fashion' THEN 'Fashion & Accessories'
                   WHEN 'Home & Furniture' THEN 'Home & Furniture'
                   WHEN 'Baby Items' THEN 'Baby & Kids'
                   ELSE category END
                   WHERE category IN ('Electronics','Mobile Phones','Fashion','Home & Furniture','Baby Items')"""
            )
            cur.execute("SELECT id, keywords FROM listings")
            for listing in cur.fetchall():
                cur.execute("DELETE FROM listing_keywords WHERE listing_id = %s", (listing["id"],))
                for keyword in normalize_keywords(str(listing["keywords"] or "").split(",")):
                    cur.execute(
                        "INSERT INTO listing_keywords (listing_id, keyword) VALUES (%s,%s) ON CONFLICT DO NOTHING",
                        (listing["id"], keyword),
                    )
            for s in STATIONS:
                cur.execute(
                    """INSERT INTO stations (id, name, governorate, address, status, sort_order)
<<<<<<< HEAD
                       VALUES (%s,%s,%s,%s,%s,%s) ON CONFLICT (id) DO NOTHING""", s)
=======
                       VALUES (%s,%s,%s,%s,%s,%s)
                       ON CONFLICT (id) DO UPDATE SET name=EXCLUDED.name, governorate=EXCLUDED.governorate,
                           address=EXCLUDED.address, status=EXCLUDED.status, sort_order=EXCLUDED.sort_order""", s)
>>>>>>> bf63dca (Initial commit)
            for code, item, status, origin, dest, eta, history in PARCELS:
                cur.execute(
                    """INSERT INTO parcels (barcode, item, status, origin, destination, estimated_delivery)
                       VALUES (%s,%s,%s,%s,%s,%s) ON CONFLICT (barcode) DO NOTHING""",
                    (code, item, status, origin, dest, eta))
                for pos, (t, step) in enumerate(history):
                    cur.execute(
                        """INSERT INTO parcel_history (barcode, position, step, event_time)
                           VALUES (%s,%s,%s,%s) ON CONFLICT DO NOTHING""", (code, pos, step, t))
<<<<<<< HEAD
=======
            # (code, from station, to station, days since the order, travel days, fee, price, status)
            for code, src, dst, ago, days, fee, price, status in SAMPLE_ROUTES:
                cur.execute(
                    """UPDATE parcels SET origin_station_id=%s, destination_station_id=%s, price=%s,
                              ordered_at=CURRENT_DATE - %s, dropoff_by=CURRENT_DATE - %s + 1,
                              eta_date=CURRENT_DATE - %s + 1 + %s, transit_days=%s, shipping_fee=%s, status=%s
                       WHERE barcode=%s""",
                    (src, dst, price, ago, ago, ago, days, days, fee, status, code))
>>>>>>> bf63dca (Initial commit)
        conn.commit()
    finally:
        conn.close()
    print("Database ready.")


if __name__ == "__main__":
    main()
