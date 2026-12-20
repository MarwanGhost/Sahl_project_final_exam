# Deploy SAHL to Vercel

## 1. Configure the database

In Vercel project settings, add:

- `DATABASE_URL`: the PostgreSQL connection URL

Never upload `Backend/.env` (or any file with passwords) to GitHub or Vercel source files.

## 2. Import the repository

In Vercel:

1. Import `Mo-AShe/Sahl_project_final_exam`.
2. Use the repository root as the project root.
3. Add `DATABASE_URL` to Production, Preview, and Development environments.
4. Deploy.

## 3. Initialize the database

Before the first deployment, initialize the database from a machine with the environment variable configured:

```bash
cd Backend
source .venv/bin/activate
python scripts/init_db.py
```

<<<<<<< HEAD
Run `python scripts/init_db.py` manually after deployment to create missing tables and
=======
**Run `python scripts/init_db.py` once before the new version goes live**: it adds the delivery columns to `parcels` and the stations for all 27 governorates (the new code needs both). Run `python scripts/init_db.py` manually after deployment to create missing tables and
>>>>>>> bf63dca (Initial commit)
category metadata. It no longer adds demo ads or demo shoppers (run
`python scripts/seed_demo.py` only if you want them; `python scripts/seed_demo.py --remove` deletes
them). Do not run it automatically during serverless cold starts.

## 4. Routes

- Marketplace: `/`
- API: `/api/health`
- Admin login: `/admin/login`
- Admin dashboard: `/admin/dashboard`

The deployment configuration is in `vercel.json`, and the Python serverless entrypoint is `api/index.py`.
