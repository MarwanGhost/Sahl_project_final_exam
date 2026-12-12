"""Replace the placeholder pictures of existing ads with real photos (see demo_images.py).

    python update_images.py

Only ads whose picture is still a placehold.co placeholder are changed, so photos you
uploaded yourself are never touched. Safe to run again.
"""
from database import get_connection
from demo_images import PHOTO_BY_TITLE, photo_url


def main():
    conn = get_connection()
    changed = 0
    try:
        with conn.cursor() as cur:
            for title in PHOTO_BY_TITLE:
                cur.execute(
                    """UPDATE listings SET image = %s
                       WHERE title = %s AND image LIKE 'https://placehold.co/%%'""",
                    (photo_url(title), title),
                )
                changed += cur.rowcount
        conn.commit()
    finally:
        conn.close()
    print(f"Updated {changed} ads with real photos.")


if __name__ == "__main__":
    main()
