"""Add demo ads + simulated shopper activity so the recommender has data to learn from.

    python scripts/init_db.py        # once, creates the favorites table etc. (safe to re-run)
    python scripts/seed_demo.py      # adds the ads and the fake shoppers (safe to re-run)
    python scripts/seed_demo.py --remove   # removes everything this script added

What it creates
  * 240 extra ads - 30 in each category (is_seed = TRUE, so ads posted by real
    users still appear first).
  * 96 fake shoppers called demo-<persona>-<n>. Each persona has a taste
    (Android fans, Apple fans, gamers, students, fashion, home, parents, bargain
    hunters); a shopper views 4-7 ads in their taste, now and then something random,
    and sometimes saves one with the heart. The data is the same on every run.
"""
import os
import sys
import random
from datetime import datetime, timedelta, timezone
from urllib.parse import quote_plus


# These scripts live in Backend/scripts but use the modules in Backend (database, config...)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from database import get_connection
from demo_images import photo_url
from category_system import normalize_keywords

# category -> (background, text) colours of the placeholder image (same as seed.sql)
COLORS = {
    "Electronics & Computers": ("ccfbf1", "0f766e"),
    "Phones & Tablets": ("e0f2fe", "0369a1"),
    "Fashion & Accessories": ("ffe4e6", "be123c"),
    "Home & Furniture": ("fef3c7", "b45309"),
    "Baby & Kids": ("e0e7ff", "4338ca"),
    "Sports & Outdoors": ("dcfce7", "166534"),
    "Vehicles & Automotive": ("fee2e2", "991b1b"),
    "Books, Hobbies & Other": ("f3e8ff", "7e22ce"),
}

LIKE_NEW, GOOD, FAIR = "Like New", "Good Condition", "Fair / Used"

# (title, price, category, subcategory, governorate, condition, seller)
PRODUCT_TEMPLATES = {
    "Electronics & Computers": [
        ("Gaming Laptop", 24500), ("Business Laptop", 18000), ("Desktop Computer", 15000),
        ("Mechanical Keyboard", 2200), ("Wireless Mouse", 650), ("27-inch Monitor", 4800),
        ("Laser Printer", 3600), ("Noise-Cancelling Headphones", 5200), ("Bluetooth Speaker", 2800),
        ("Studio Microphone", 1900), ("DSLR Camera", 11500), ("Mirrorless Camera", 16500),
        ("Camera Lens", 7500), ("Camera Tripod", 1200), ("PlayStation 5 Console", 24000),
        ("Xbox Series S Console", 11500), ("Nintendo Switch Console", 10500), ("Wireless Controller", 1900),
        ("55-inch 4K Smart TV", 9500), ("Portable Projector", 6800), ("Streaming Receiver", 1800),
        ("USB-C Multiport Hub", 900), ("Fast Charger", 550), ("Power Bank", 850),
        ("Smart Watch", 4900), ("Smart Speaker", 2100), ("Fitness Tracker", 1600),
        ("Laptop Cooling Pad", 700), ("External SSD 1TB", 3200), ("Computer Webcam", 1400),
    ],
    "Phones & Tablets": [
        ("Samsung Galaxy Smartphone", 16500), ("Apple iPhone", 23500), ("Xiaomi Redmi Smartphone", 7400),
        ("Oppo Reno Smartphone", 11200), ("Huawei Smartphone", 8900), ("Realme Smartphone", 5600),
        ("Basic Nokia Phone", 900), ("Dual SIM Feature Phone", 650), ("Phone Protective Case", 300),
        ("Tempered Glass Screen Protector", 180), ("Phone Holder", 350), ("Wireless Charging Stand", 900),
        ("Fast Phone Charger", 550), ("Charging Cable", 250), ("Power Bank 20000mAh", 850),
        ("Wireless Earbuds", 2200), ("Apple AirPods", 6200), ("Bluetooth Handsfree", 700),
        ("Over-Ear Phone Headset", 1500), ("Phone Screen Replacement", 2500), ("Phone Battery", 900),
        ("Apple iPad", 18000), ("Android Tablet", 5200), ("Drawing Tablet", 4800),
        ("Tablet Keyboard", 1500), ("Advanced Smart Watch", 4900), ("Fitness Tracker Band", 1300),
        ("Phone Camera Lens", 750), ("Smartphone Selfie Stick", 450), ("Car Phone Mount", 600),
    ],
    "Fashion & Accessories": [
        ("Men's Casual Shirt", 650), ("Women's Blouse", 800), ("Men's Tailored Suit", 3500),
        ("Women's Abaya", 2200), ("Women's Dress", 1800), ("Kids School Uniform", 950),
        ("Nike Sneakers", 2400), ("Adidas Running Shoes", 1900), ("Leather Boots", 2800),
        ("Sandals", 700), ("Leather Handbag", 1100), ("Travel Backpack", 1400),
        ("Wallet", 450), ("Leather Belt", 550), ("Ray-Ban Sunglasses", 2300),
        ("Casio Wrist Watch", 2200), ("Silver Jewelry Set", 1800), ("Gold Necklace", 4200),
        ("Sports Tracksuit", 1200), ("Gym Shorts", 500), ("Running Activewear", 900),
        ("Traditional Galabeya", 850), ("Embroidered Kaftan", 1600), ("Hijab Set", 600),
        ("Winter Coat", 1250), ("Denim Jeans", 700), ("Hooded Sweatshirt", 650),
        ("Cotton T-Shirt", 400), ("Baseball Cap", 350), ("Fashion Sunglasses", 600),
    ],
    "Home & Furniture": [
        ("Three-Seat Sofa", 9000), ("Coffee Table", 2800), ("TV Unit", 4200), ("Bookshelf", 1800),
        ("Queen Bed", 6200), ("Double Wardrobe", 5200), ("Wooden Dresser", 2900), ("Mattress", 3900),
        ("Bedside Table", 1300), ("Dining Table Set", 6500), ("Dining Chair Set", 3400), ("Kitchen Buffet", 4600),
        ("Electric Oven", 9800), ("Microwave Oven", 4200), ("Blender", 1450), ("Coffee Maker", 2200),
        ("Cooking Pot Set", 1800), ("Front-Load Washing Machine", 9800), ("Double-Door Refrigerator", 15500),
        ("Split Air Conditioner", 12800), ("Vacuum Cleaner", 3200), ("Persian Carpet", 1800),
        ("Curtain Set", 900), ("Wall Art", 750), ("Floor Lamp", 1100), ("Chandelier", 2400),
        ("LED Ceiling Light", 600), ("Storage Cabinet", 2100), ("Tool Organizer", 850), ("Kitchen Rack", 1300),
    ],
    "Baby & Kids": [
        ("Baby Romper Set", 350), ("Infant Cotton Onesies", 500), ("Kids School Clothes", 950),
        ("Toddler Winter Jacket", 800), ("Baby Cot", 3200), ("Changing Table", 2800),
        ("Wooden Crib", 5200), ("Baby Stroller", 4800), ("Pram", 3900), ("Baby Car Seat", 1700),
        ("Baby Carrier", 1400), ("Baby High Chair", 1900), ("Milk Feeding Bottle", 300),
        ("Breast Pump", 2600), ("Baby Food Maker", 1800), ("Diaper Pack", 250),
        ("Baby Monitor", 1300), ("Baby Hygiene Kit", 450), ("Baby Skincare Set", 550),
        ("Educational Toy Set", 750), ("Soft Teddy Toy", 350), ("Wooden Play Kitchen", 750),
        ("Baby Safety Gate", 950), ("Cabinet Safety Locks", 250), ("Baby Bicycle Helmet", 600),
        ("Nursery Blanket", 500), ("Baby Bath Tub", 700), ("Nursery Storage Unit", 1800),
        ("Kids Study Desk", 2200), ("Children's Books Set", 400),
    ],
    "Sports & Outdoors": [
        ("Electric Treadmill", 18500), ("Adjustable Dumbbells", 2400), ("Weight Bench", 3200),
        ("Resistance Bands Set", 450), ("Football", 650), ("Basketball", 750), ("Tennis Racket", 1400),
        ("Football Goal Set", 3200), ("Mountain Bike", 8500), ("City Bicycle", 5200), ("Cycling Helmet", 900),
        ("Camping Tent", 2400), ("Sleeping Bag", 850), ("Portable Camp Stove", 1100),
        ("Hiking Backpack", 1600), ("Trekking Poles", 950), ("Binoculars", 2200),
        ("Running Shoes", 1700), ("Sports Jersey", 600), ("Tracksuit", 1200),
        ("Fitness Gloves", 350), ("Sports Bottle", 180), ("Football Gloves", 550),
        ("Yoga Mat", 700), ("Punching Bag", 2600), ("Skipping Rope", 250),
        ("Boxing Gloves", 1300), ("Swimming Goggles", 500), ("Outdoor Picnic Chair", 800),
        ("Portable Cooler", 1400),
    ],
    "Vehicles & Automotive": [
        ("Used Sedan", 280000), ("Used SUV", 550000), ("Used Hatchback", 210000),
        ("Motorcycle", 65000), ("Motor Scooter", 38000), ("Car Seat Covers", 850),
        ("Car Stereo", 2600), ("Dash Camera", 2200), ("Motorcycle Helmet", 1400),
        ("Motorcycle Riding Jacket", 1800), ("Engine Oil", 600), ("Air Filter", 350),
        ("Brake Pads", 1200), ("Car Tire", 3500), ("Alloy Wheel", 4500),
        ("Car Jack", 1100), ("Diagnostic Scanner", 2800), ("Air Compressor", 1900),
        ("Battery Charger", 1300), ("Car Battery", 3200), ("Windshield Wiper Set", 500),
        ("LED Headlight Bulbs", 900), ("Roof Rack", 2600), ("Car Cover", 1100),
        ("Motorcycle Exhaust", 3800), ("Motorcycle Tail Lights", 650), ("Fuel Pump", 1600),
        ("Car Floor Mats", 700), ("Wheel Alignment Tools", 4500), ("Car Tool Kit", 1500),
    ],
    "Books, Hobbies & Other": [
        ("English Novel", 250), ("Arabic Novel", 220), ("University Textbook", 600),
        ("Educational Magazine", 150), ("Comic Collection", 450), ("English Dictionary", 350),
        ("Online Course Materials", 500), ("Study Guide", 300), ("Acoustic Guitar", 2800),
        ("Digital Piano", 9500), ("Electronic Keyboard", 3600), ("Drum Set", 4800),
        ("Violin", 2200), ("Oil Paint Set", 650), ("Artist Brushes", 350),
        ("Drawing Canvas", 400), ("Sketchbook", 180), ("Collectible Coin Set", 900),
        ("Vintage Stamp Collection", 750), ("Antique Figurine", 1500), ("Notebook Set", 200),
        ("Ballpoint Pen Set", 180), ("Office Paper Pack", 150), ("Chess Set", 700),
        ("Board Game", 950), ("Jigsaw Puzzle", 450), ("Playing Card Set", 250),
        ("Painting Hobby Kit", 800), ("Craft Supplies Box", 600), ("Collectible Trading Cards", 1200),
    ],
}

GOVERNORATES = ["Cairo", "Giza", "Alexandria", "Dakahlia", "Sharqia", "Faiyum", "Luxor"]
SELLERS = [
    "Mariam Adel", "Yara Sherif", "Fady Nagy", "Maged Sobhy", "Asmaa Refaat",
    "Ramy Farouk", "Doaa Mansour", "Ibrahim Saad", "Hala Wagdy", "Samer Lashin",
]
SUBCATEGORIES = {
    "Electronics & Computers": ("Computers & Laptops", "Computer Accessories", "Audio Equipment", "Cameras & Photography", "Gaming", "TVs & Entertainment", "Electronic Accessories", "Smart Devices"),
    "Phones & Tablets": ("Smartphones", "Basic Phones", "Phone Accessories", "Charging Accessories", "Audio Accessories", "Mobile Components", "Tablets", "Wearables"),
    "Fashion & Accessories": ("Men's Clothing", "Women's Clothing", "Children's Clothing", "Shoes", "Bags", "Fashion Accessories", "Sportswear", "Traditional Clothing"),
    "Home & Furniture": ("Living Room Furniture", "Bedroom Furniture", "Dining Furniture", "Kitchen Appliances", "Home Appliances", "Home Decor", "Lighting", "Home Tools & Storage"),
    "Baby & Kids": ("Baby Clothing", "Children's Clothing", "Baby Furniture", "Baby Transportation", "Feeding Products", "Baby Care", "Baby Toys", "Safety Products"),
    "Sports & Outdoors": ("Fitness Equipment", "Sports Equipment", "Bicycles", "Camping Equipment", "Outdoor Equipment", "Sportswear", "Sports Accessories"),
    "Vehicles & Automotive": ("Cars", "Motorcycles", "Car Accessories", "Motorcycle Accessories", "Spare Parts", "Tires & Wheels", "Automotive Equipment"),
    "Books, Hobbies & Other": ("Books", "Educational Materials", "Musical Instruments", "Art Supplies", "Collectibles", "Stationery", "Board Games"),
}


def build_ads():
    ads = []
    for category, products in PRODUCT_TEMPLATES.items():
        subcategories = SUBCATEGORIES[category]
        for index, (title, price) in enumerate(products):
            subcategory = subcategories[index % len(subcategories)]
            condition = LIKE_NEW if index % 4 == 0 else GOOD if index % 4 < 3 else FAIR
            ads.append((
                title,
                price,
                category,
                subcategory,
                GOVERNORATES[index % len(GOVERNORATES)],
                condition,
                SELLERS[index % len(SELLERS)],
            ))
    return ads


ADS = build_ads()

# persona -> predicate(listing dict) deciding which ads that kind of shopper likes
PERSONAS = {
    "android": lambda l: (l["category"] == "Phones & Tablets" and "iphone" not in l["t"]) or "galaxy watch" in l["t"],
    "apple": lambda l: any(w in l["t"] for w in ("iphone", "macbook", "airpods")),
    "gamer": lambda l: any(w in l["t"] for w in ("playstation", "xbox", "nintendo", "controller", "rog", " tv", "jbl")),
    "student": lambda l: l["category"] in ("Electronics & Computers", "Books, Hobbies & Other") or any(w in l["t"] for w in ("laptop", "tablet", "desk", "printer", "headphones", "textbook")),
    "fashion": lambda l: l["category"] == "Fashion & Accessories" or "watch" in l["t"],
    "home": lambda l: l["category"] == "Home & Furniture",
    "parent": lambda l: l["category"] == "Baby & Kids" or any(w in l["t"] for w in ("dresser", "wardrobe", "washing")),
    "budget": lambda l: l["price"] < 3000,
}
SHOPPERS_PER_PERSONA = 12


def image_url(title, category):
    real = photo_url(title)
    if real:
        return real
    bg, fg = COLORS[category]
    return f"https://placehold.co/500x375/{bg}/{fg}.png?text={quote_plus(title)}"


def add_ads(cur, rng):
    seed_titles = [ad[0] for ad in ADS]
    cur.execute(
        """DELETE FROM listings duplicate
           USING (
             SELECT title, MIN(id) AS keep_id
             FROM listings
             WHERE is_seed=TRUE AND title = ANY(%s)
             GROUP BY title
             HAVING COUNT(*) > 1
           ) kept
           WHERE duplicate.is_seed=TRUE
             AND duplicate.title=kept.title
             AND duplicate.id<>kept.keep_id""",
        (seed_titles,),
    )
    cur.execute(
        """CREATE UNIQUE INDEX IF NOT EXISTS idx_listings_seed_title
           ON listings(title) WHERE is_seed=TRUE"""
    )
    cur.execute("SELECT title FROM listings")
    existing = {r["title"] for r in cur.fetchall()}
    added = 0
    for title, price, category, subcategory, gov, condition, seller in ADS:
        keywords = normalize_keywords([title, subcategory])
        image = image_url(title, category)
        if title in existing:
            cur.execute(
                """UPDATE listings
                   SET category=%s, subcategory=%s, governorate=%s, condition=%s,
                       keywords=%s, image=%s, seller=%s, is_seed=TRUE
                   WHERE is_seed=TRUE AND title=%s""",
                (category, subcategory, gov, condition, ", ".join(keywords),
                 image, seller, title),
            )
            cur.execute("SELECT id FROM listings WHERE title=%s", (title,))
            listing = cur.fetchone()
            if listing:
                cur.execute("DELETE FROM listing_keywords WHERE listing_id=%s", (listing["id"],))
                for keyword in keywords:
                    cur.execute(
                        "INSERT INTO listing_keywords (listing_id, keyword) VALUES (%s,%s) ON CONFLICT DO NOTHING",
                        (listing["id"], keyword),
                    )
            continue
        posted = (datetime.now(timezone.utc) - timedelta(days=rng.randint(1, 30))).date()
        cur.execute(
            """INSERT INTO listings (title, price, category, subcategory, governorate,
                                     condition, keywords, image, seller, date, views, is_seed)
               VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, TRUE)
               ON CONFLICT DO NOTHING""",
            (title, price, category, subcategory, gov, condition, ", ".join(keywords),
             image_url(title, category), seller, posted, rng.randint(15, 320)),
        )
        added += 1

    cur.execute("SELECT id, title, category FROM listings")
    for listing in cur.fetchall():
        title = str(listing["title"] or "")
        category = str(listing["category"] or "Home & Furniture")
        cur.execute(
            "UPDATE listings SET image=%s WHERE id=%s",
            (image_url(title, category), listing["id"]),
        )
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
