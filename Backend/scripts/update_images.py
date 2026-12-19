"""Fix the pictures of existing ads (see demo_images.py).

    python scripts/update_images.py

Ads with a photo listed in demo_images.py get that photo. Ads whose picture is a random
or broken stock link (picsum.photos, loremflickr.com) get a clean placeholder showing the
product name instead, so a picture never shows the wrong product. Photos from anywhere
else (for example ones users uploaded) are never touched. Safe to run again.
"""
import os
import sys
from urllib.parse import quote_plus


# These scripts live in Backend/scripts but use the modules in Backend (database, config...)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from database import get_connection
from demo_images import photo_url
from seed_demo import COLORS   # placeholder colours per category

BAD_LINKS = "(image LIKE 'https://placehold.co/%%' OR image LIKE '%%://picsum.photos/%%' OR image LIKE '%%://loremflickr.com/%%')"


def main():
    conn = get_connection()
    changed = 0
    try:
        with conn.cursor() as cur:
            cur.execute(f"SELECT id, title, category, image FROM listings WHERE {BAD_LINKS}")
            for row in cur.fetchall():
                new = photo_url(row["title"])
                if not new and "placehold.co" not in row["image"]:
                    bg, fg = COLORS.get(row["category"], ("f1f5f9", "0f172a"))
                    new = f"https://placehold.co/500x375/{bg}/{fg}.png?text={quote_plus(row['title'][:40])}"
                if new and new != row["image"]:
                    cur.execute("UPDATE listings SET image = %s WHERE id = %s", (new, row["id"]))
                    changed += cur.rowcount
        conn.commit()
    finally:
        conn.close()
    print(f"Updated {changed} ads.")


if __name__ == "__main__":
    main()
