"""Check which ads have an uploaded photo in the database, and relink the ones showing a placeholder.

Run from the Backend folder (DATABASE_URL must be set, e.g. in Backend/.env):

    python repair_ad_photos.py

Step 1 only READS and prints a report. Step 2 (the repair) runs only if you type yes.

The repair changes one column, and only for ads that really have photo bytes stored:
    listings.image = '/api/listings/<id>/image'
It never touches the photo itself, ads without a stored photo, or any other table.
"""
import os
import sys

# make `database` importable whether this file sits in Backend/ or Backend/scripts/
here = os.path.dirname(os.path.abspath(__file__))
for p in (os.getcwd(), here, os.path.join(here, "..")):
    if os.path.exists(os.path.join(p, "database.py")):
        sys.path.insert(0, p)
        break
else:
    sys.exit("Run this from the Backend folder (the one that contains database.py).")
from database import get_connection  # noqa: E402

BROKEN = """(image_data IS NOT NULL AND length(image_data) > 0
             AND image IS DISTINCT FROM '/api/listings/' || id || '/image')"""

conn = get_connection()
try:
    with conn.cursor() as cur:
        cur.execute("""
            SELECT
              count(*)                                                        AS total,
              count(*) FILTER (WHERE image_data IS NOT NULL AND length(image_data) > 0) AS with_photo,
              count(*) FILTER (WHERE image LIKE '/api/listings/%%/image')       AS linked,
              count(*) FILTER (WHERE image LIKE 'https://placehold.co/%%')       AS placeholder,
              count(*) FILTER (WHERE """ + BROKEN + """)                        AS broken
            FROM listings""")
        r = cur.fetchone()
        print(f"Ads in total:                         {r['total']}")
        print(f"Ads with a photo stored in database:  {r['with_photo']}")
        print(f"Ads linked to that photo (correct):   {r['linked']}")
        print(f"Ads showing a placehold.co picture:   {r['placeholder']}")
        print(f"Ads with a stored photo but NOT linked: {r['broken']}   <- these can be repaired")

        cur.execute(f"""SELECT id, left(title, 40) AS title, left(image, 50) AS image
                        FROM listings WHERE {BROKEN} ORDER BY id LIMIT 30""")
        rows = cur.fetchall()
        for row in rows:
            print(f"   #{row['id']:<5} {row['title']:<42} currently -> {row['image']}")

        no_photo = r["placeholder"] - r["broken"]
        if no_photo > 0:
            print(f"\n{no_photo} placeholder ad(s) have NO photo stored in the database, so there is nothing to "
                  "relink for them (the upload never reached the database).")

        if r["broken"] == 0:
            print("\nNothing to repair.")
        elif input("\nType yes to relink these ads to their stored photos: ").strip().lower() == "yes":
            cur.execute(f"UPDATE listings SET image = '/api/listings/' || id || '/image' WHERE {BROKEN}")
            print("Relinked:", cur.rowcount)
            conn.commit()
        else:
            print("Cancelled, nothing changed.")
finally:
    conn.close()