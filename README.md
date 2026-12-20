# Sahl Marketplace

A second-hand marketplace (Flask + PostgreSQL + plain HTML/JS) with an admin dashboard
and a recommendation system (content-based + user-based collaborative filtering).

## Project structure

```
Sahl_project_final_exam/
├── Backend/                  the Flask API
│   ├── main.py               starts the app and serves the Frontend
│   ├── routes/               one file per feature (listings, auth, admin, ...)
│   ├── recommender.py        the recommendation algorithm
<<<<<<< HEAD
=======
│   ├── shipping.py           the 27 governorates, delivery time / fee / arrival date (no database)
│   ├── delivery.py           picks the pickup and drop-off stations of a parcel
>>>>>>> bf63dca (Initial commit)
│   ├── database.py  config.py  utils.py  queries.py  auth.py  category_system.py
│   ├── sql/                  schema.sql (tables) and seed.sql (sample data)
│   ├── scripts/              run once by hand: init_db.py, seed_demo.py, update_images.py
│   ├── tests/                python -m unittest discover -s tests
│   └── .env.example          copy to .env and fill in DATABASE_URL
├── Frontend/
│   ├── index.html            the marketplace page
│   ├── admin/                admin login and dashboard pages
│   ├── js/                   app.js, admin_login.js, admin_dashboard.js
│   ├── css/                  styles.css, tailwind.css (generated)
│   └── tailwind/             Tailwind config + input (only needed to rebuild tailwind.css)
├── app.py  api/  vercel.json  pyproject.toml  requirements.txt     Vercel deployment (leave as is)
└── DEPLOYMENT.md             how to deploy
```

## Run it locally

```bash
pip install -r requirements.txt
cd Backend
cp .env.example .env              # then put your DATABASE_URL in .env
python scripts/init_db.py         # creates the tables (safe to re-run)
python main.py                    # http://127.0.0.1:5000
```

## Useful commands (run from `Backend`)

| Task | Command |
|---|---|
| Run the tests | `python -m unittest discover -s tests` |
| Add / remove demo ads and shoppers | `python scripts/seed_demo.py` / `python scripts/seed_demo.py --remove` |
| Repair broken product pictures | `python scripts/update_images.py` |

Rebuild `Frontend/css/tailwind.css` after changing the page styles (run from the project root):

```bash
npx tailwindcss@3.4.17 -c Frontend/tailwind/tailwind.config.js -i Frontend/tailwind/input.css -o Frontend/css/tailwind.css --minify
```

<<<<<<< HEAD
=======
## Delivery: how the route, time and fee are worked out

- Every governorate has one Sahl station (`STATIONS` in `scripts/init_db.py`; addresses are demo data, replace them with real ones).
- The seller drops the item at the station in the item's governorate. The buyer picks any station to collect it.
- Travel time and fee depend on the distance between the two governorates (`DISTANCE_BANDS` in `shipping.py`). Arrival date = order date + 1 day for the seller to drop off + travel days.
- The buyer sees the route, arrival date, total days and fee before paying (`GET /api/shipping/estimate`) and on the tracking page (`GET /api/track/<code>`). Each order gets a tracking code (`SAHL-10001`, ...). Signed-in buyers also see their own codes (`GET /api/my-parcels`).
- When an admin changes an order's status, the parcel's tracking status follows it.

>>>>>>> bf63dca (Initial commit)
Never commit `Backend/.env`: it holds your database password.
