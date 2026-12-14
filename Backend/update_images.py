"""Fix the pictures of existing ads (see demo_images.py).

    python update_images.py

Only placehold.co and loremflickr.com pictures are changed, so photos from anywhere
else are never touched. Ads with no photo in demo_images.py get a labelled placeholder.
Safe to run again.
"""
from urllib.parse import quote_plus

from database import get_connection
from demo_images import photo_url


def main():
    conn = get_connection()
    changed = 0
    try:
        with conn.cursor() as cur:
            cur.execute(
                """SELECT id, title, image FROM listings
                   WHERE image LIKE 'https://placehold.co/%%'
                      OR image LIKE '%%://loremflickr.com/%%'"""
            )
            for row in cur.fetchall():
                new = photo_url(row["title"])
                if not new and "loremflickr.com" in row["image"]:
                    new = f"https://placehold.co/500x375.png?text={quote_plus(row['title'][:40])}"
                if new and new != row["image"]:
                    cur.execute("UPDATE listings SET image = %s WHERE id = %s", (new, row["id"]))
                    changed += cur.rowcount
        conn.commit()
    finally:
        conn.close()
    print(f"Updated {changed} ads.")


if __name__ == "__main__":
    main()
