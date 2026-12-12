"""Add demo ads + simulated shopper activity so the recommender has data to learn from.

    python init_db.py        # once, creates the favorites table etc. (safe to re-run)
    python seed_demo.py      # adds the ads and the fake shoppers (safe to re-run)
    python seed_demo.py --remove   # removes everything this script added

What it creates
  * 42 extra ads (is_seed = TRUE, so ads posted by real users still appear first).
  * 96 fake shoppers called demo-<persona>-<n>. Each persona has a taste
    (Android fans, Apple fans, gamers, students, fashion, home, parents, bargain
    hunters); a shopper views 4-7 ads in their taste, now and then something random,
    and sometimes saves one with the heart. The data is the same on every run.
"""
import random
import sys
from datetime import datetime, timedelta, timezone
from urllib.parse import quote_plus

from database import get_connection
from demo_images import photo_url

# category -> (background, text) colours of the placeholder image (same as seed.sql)
COLORS = {
    "Electronics": ("ccfbf1", "0f766e"),
    "Mobile Phones": ("e0f2fe", "0369a1"),
    "Fashion": ("ffe4e6", "be123c"),
    "Home & Furniture": ("fef3c7", "b45309"),
    "Baby Items": ("e0e7ff", "4338ca"),
}

LIKE_NEW, GOOD, FAIR = "Like New", "Good Condition", "Fair / Used"

# (title, price, category, governorate, condition, seller)
ADS = [
    # ---- Mobile Phones
    ("Samsung Galaxy S21 Ultra 256GB", 16500, "Mobile Phones", "Cairo", GOOD, "Mariam Adel"),
    ("Samsung Galaxy A54 128GB", 9800, "Mobile Phones", "Giza", LIKE_NEW, "Yara Sherif"),
    ("Samsung Galaxy Note 20 Ultra 256GB", 14200, "Mobile Phones", "Alexandria", GOOD, "Fady Nagy"),
    ("iPhone 14 Pro 256GB Deep Purple", 36500, "Mobile Phones", "Cairo", LIKE_NEW, "Maged Sobhy"),
    ("iPhone 11 64GB White", 10500, "Mobile Phones", "Dakahlia", FAIR, "Asmaa Refaat"),
    ("iPhone 13 128GB Midnight", 23500, "Mobile Phones", "Giza", LIKE_NEW, "Ramy Farouk"),
    ("Xiaomi Redmi Note 12 Pro 256GB", 7400, "Mobile Phones", "Sharqia", LIKE_NEW, "Doaa Mansour"),
    ("Xiaomi Poco X5 Pro 5G", 6900, "Mobile Phones", "Faiyum", GOOD, "Ibrahim Saad"),
    ("Oppo Reno 10 5G 256GB", 11200, "Mobile Phones", "Luxor", LIKE_NEW, "Hala Wagdy"),
    ("Huawei P40 Pro 256GB", 8900, "Mobile Phones", "Alexandria", GOOD, "Samer Lashin"),
    ("Realme 9 Pro+ 128GB", 5600, "Mobile Phones", "Cairo", GOOD, "Nermeen Abbas"),
    # ---- Electronics
    ("Sony PlayStation 4 Slim 1TB + 2 Controllers", 9500, "Electronics", "Cairo", GOOD, "Sherif Gamal"),
    ("PlayStation 5 DualSense Controller (White)", 1900, "Electronics", "Giza", LIKE_NEW, "Ahmed Fawzy"),
    ("Xbox One X 1TB + Game Pass", 10800, "Electronics", "Alexandria", GOOD, "Moaz Elshenawy"),
    ("Nintendo Switch Lite (Turquoise)", 6400, "Electronics", "Sharqia", LIKE_NEW, "Habiba Tawfik"),
    ("HP Pavilion 15 Laptop (Core i5, 8GB RAM, 512GB SSD)", 17500, "Electronics", "Cairo", GOOD, "Basma Hegazy"),
    ("Lenovo ThinkPad T14 (Ryzen 5, 16GB RAM)", 21000, "Electronics", "Giza", LIKE_NEW, "Tarek Ghoneim"),
    ("Asus ROG Strix G15 Gaming Laptop (RTX 3060)", 34500, "Electronics", "Alexandria", GOOD, "Yassin Kamel"),
    ("MacBook Pro 14-inch M1 Pro 512GB", 52000, "Electronics", "Cairo", LIKE_NEW, "Laila Soliman"),
    ("LG 50-inch 4K UHD Smart TV", 8800, "Electronics", "Dakahlia", GOOD, "Medhat Anis"),
    ("JBL Charge 5 Bluetooth Speaker", 3100, "Electronics", "Luxor", LIKE_NEW, "Aya Sabry"),
    ("Apple AirPods Pro 2nd Generation", 6200, "Electronics", "Cairo", LIKE_NEW, "Mona Zaher"),
    ("Nikon D3500 DSLR Camera with 18-55mm Lens", 11500, "Electronics", "Faiyum", GOOD, "Osama Fekry"),
    ("Samsung Galaxy Watch 5 44mm", 4900, "Electronics", "Sharqia", LIKE_NEW, "Dalia Ramzy"),
    # ---- Fashion
    ("Nike Air Force 1 White - Size 42", 2400, "Fashion", "Cairo", LIKE_NEW, "Hazem Ashour"),
    ("Puma RS-X Sneakers Size 44", 1500, "Fashion", "Giza", GOOD, "Nesma Gad"),
    ("Zara Wool Blend Coat Women Size M", 1250, "Fashion", "Alexandria", LIKE_NEW, "Rawan Hosny"),
    ("Levi's 501 Original Jeans Size 32", 700, "Fashion", "Dakahlia", GOOD, "Anas Mahran"),
    ("Ray-Ban Aviator Classic Sunglasses", 2300, "Fashion", "Luxor", LIKE_NEW, "Salah Eldin"),
    ("Adidas Originals Hoodie Size L", 650, "Fashion", "Sharqia", FAIR, "Farida Magdy"),
    # ---- Home & Furniture
    ("IKEA KALLAX Shelf Unit 4x4", 2100, "Home & Furniture", "Cairo", LIKE_NEW, "Gehad Ismail"),
    ("Toshiba Front Load Washing Machine 8kg", 9800, "Home & Furniture", "Giza", GOOD, "Atef Barakat"),
    ("LG Double Door Refrigerator 450L", 15500, "Home & Furniture", "Alexandria", GOOD, "Safaa Morsy"),
    ("Carrier Split Air Conditioner 1.5 HP", 12800, "Home & Furniture", "Cairo", LIKE_NEW, "Gamal Hegab"),
    ("3-Door Wooden Wardrobe", 5200, "Home & Furniture", "Faiyum", GOOD, "Nahed Zayed"),
    ("Persian Style Carpet 3x4 m", 1800, "Home & Furniture", "Luxor", GOOD, "Raafat Amin"),
    ("IKEA MALM Dresser 6 Drawers", 2900, "Home & Furniture", "Giza", LIKE_NEW, "Hoda Kandil"),
    # ---- Baby Items
    ("Chicco Polly High Chair", 1900, "Baby Items", "Cairo", LIKE_NEW, "Amira Fouad"),
    ("Fisher-Price Baby Swing & Rocker", 1400, "Baby Items", "Alexandria", GOOD, "Wessam Taha"),
    ("Graco Travel System Stroller + Car Seat", 4800, "Baby Items", "Giza", GOOD, "Shaimaa Lotfy"),
    ("Wooden Kids Toy Kitchen Set", 750, "Baby Items", "Dakahlia", FAIR, "Mahinour Said"),
    ("Baby Monitor with Camera", 1300, "Baby Items", "Sharqia", LIKE_NEW, "Eslam Barakat"),
]

# persona -> predicate(listing dict) deciding which ads that kind of shopper likes
PERSONAS = {
    "android": lambda l: (l["category"] == "Mobile Phones" and "iphone" not in l["t"]) or "galaxy watch" in l["t"],
    "apple": lambda l: any(w in l["t"] for w in ("iphone", "macbook", "airpods")),
    "gamer": lambda l: any(w in l["t"] for w in ("playstation", "xbox", "nintendo", "controller", "rog", " tv", "jbl")),
    "student": lambda l: any(w in l["t"] for w in ("laptop", "macbook", "thinkpad", "pavilion", "dell", "desk", "printer", "headphones")),
    "fashion": lambda l: l["category"] == "Fashion" or "watch" in l["t"],
    "home": lambda l: l["category"] == "Home & Furniture",
    "parent": lambda l: l["category"] == "Baby Items" or any(w in l["t"] for w in ("dresser", "wardrobe", "washing")),
    "budget": lambda l: l["price"] < 3000,
}
SHOPPERS_PER_PERSONA = 12


def image_url(title, category):
    real = photo_url(title)  # a real photo if demo_images.py has one for this ad
    if real:
        return real
    bg, fg = COLORS[category]
    return f"https://placehold.co/500x375/{bg}/{fg}.png?text={quote_plus(title)}"


def add_ads(cur, rng):
    cur.execute("SELECT title FROM listings")
    existing = {r["title"] for r in cur.fetchall()}
    added = 0
    for title, price, category, gov, condition, seller in ADS:
        if title in existing:
            continue
        posted = (datetime.now(timezone.utc) - timedelta(days=rng.randint(1, 30))).date()
        cur.execute(
            """INSERT INTO listings (title, price, category, governorate, condition,
                                     image, seller, date, views, is_seed)
               VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, TRUE)""",
            (title, price, category, gov, condition, image_url(title, category),
             seller, posted, rng.randint(15, 320)),
        )
        added += 1
    return added


def add_shoppers(cur, rng):
    cur.execute("SELECT 1 FROM listing_views WHERE visitor_id LIKE 'demo-%' LIMIT 1")
    if cur.fetchone():
        return None  # already there
    cur.execute("SELECT id, title, price, category FROM listings ORDER BY id")
    listings = [dict(r, t=r["title"].lower()) for r in cur.fetchall()]
    all_ids = [l["id"] for l in listings]
    now = datetime.now(timezone.utc)
    views = favs = 0
    for persona, likes in PERSONAS.items():
        pool = [l["id"] for l in listings if likes(l)]
        if len(pool) < 3:
            continue
        for n in range(1, SHOPPERS_PER_PERSONA + 1):
            visitor = f"demo-{persona}-{n}"
            picks = rng.sample(pool, min(len(pool), rng.randint(4, 7)))
            # now and then they wander off to something unrelated
            picks = [rng.choice(all_ids) if rng.random() < 0.15 else p for p in picks]
            picks = list(dict.fromkeys(picks))
            for lid in picks:
                when = now - timedelta(days=rng.random() * 14)
                cur.execute(
                    """INSERT INTO listing_views (visitor_id, listing_id, created_at)
                       VALUES (%s, %s, %s) ON CONFLICT DO NOTHING""",
                    (visitor, lid, when),
                )
                views += 1
            for lid in rng.sample(picks, min(len(picks), rng.choice([0, 1, 1, 2]))):
                cur.execute(
                    """INSERT INTO favorites (visitor_id, listing_id, created_at)
                       VALUES (%s, %s, %s) ON CONFLICT DO NOTHING""",
                    (visitor, lid, now - timedelta(days=rng.random() * 14)),
                )
                favs += 1
    return views, favs


def remove(cur):
    cur.execute("DELETE FROM favorites WHERE visitor_id LIKE 'demo-%'")
    cur.execute("DELETE FROM listing_views WHERE visitor_id LIKE 'demo-%'")
    cur.execute(
        "DELETE FROM listings WHERE is_seed AND title = ANY(%s)", ([a[0] for a in ADS],)
    )


def main():
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            if "--remove" in sys.argv:
                remove(cur)
                conn.commit()
                print("Demo ads and demo shoppers removed.")
                return
            rng = random.Random(7)  # fixed seed: same demo data on every run
            ads = add_ads(cur, rng)
            shoppers = add_shoppers(cur, rng)
        conn.commit()
        print(f"Added {ads} demo ads.")
        if shoppers is None:
            print("Demo shoppers already exist - nothing to add (use --remove to reset).")
        else:
            print(f"Added {shoppers[0]} demo views and {shoppers[1]} demo favorites.")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
