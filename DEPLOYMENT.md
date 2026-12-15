# Deploy SAHL to Vercel

## 1. Configure the database

In Vercel project settings, add:

- `DATABASE_URL`: the PostgreSQL connection URL

Do not upload `Backend/.env` or `Backend/env.txt` to GitHub or Vercel source files.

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
python init_db.py
```

Run `python init_db.py` manually after deployment to create missing tables and
category metadata, and seed the 30-products-per-category demo inventory. Do not
run it automatically during serverless cold starts.

## 4. Routes

- Marketplace: `/`
- API: `/api/health`
- Admin login: `/admin/login`
- Admin dashboard: `/admin/dashboard`

The deployment configuration is in `vercel.json`, and the Python serverless entrypoint is `api/index.py`.
