# Deployment Options Guide: Hosting Nearhood

Since Nearhood is a Django application utilizing **PostGIS spatial database extensions**, deployment requires hosting both the Python web application and a PostGIS-enabled PostgreSQL instance. 

Here are the best cloud platforms and architectures to deploy this for your portfolio either completely free or at a very low cost.

---

## Recommended Architectures

### Option A: The "Always Free" Hybrid (Recommended)
Host the Django web app on **Google Cloud Run** (compute is free under the free tier) and connect it to a free cloud PostgreSQL database with PostGIS enabled on **Supabase** or **Neon**.

*   **Compute (Web)**: Google Cloud Run (Free Tier: 2 million requests/month).
*   **Database**: Supabase Free Tier (500MB PostgreSQL, includes PostGIS) or Neon.tech Free Tier.
*   **Total Cost**: **$0.00 / month** (Perfect for portfolios, no sleeping web services).

### Option B: Full Google Cloud Platform (GCP)
Run everything on Google Cloud using a Docker container.

*   **Compute (Web)**: Google Cloud Run (Serverless, scales to 0 when idle).
*   **Database**: 
    *   *Option B1 (Free)*: Run PostgreSQL + PostGIS inside a container on an **e2-micro VM Instance** on Google Compute Engine (part of the GCP Always Free Tier).
    *   *Option B2 (Paid)*: Google Cloud SQL (PostgreSQL, starting at ~$10/month, fully managed).
*   **Total Cost**: **$0.00** (using e2-micro VM) or **~$10/month** (using Cloud SQL).

---

## Step-by-Step Guide: Option A (The Free Hybrid)

This is the easiest, most reliable way to host your portfolio project.

### Step 1: Set Up the Database (Supabase)
1. Go to [Supabase](https://supabase.com) and create a free account.
2. Create a new project. Choose a region close to your target audience.
3. Once created, go to **Database Settings** -> **Connection Strings**.
4. Retrieve the URI connection string: `postgresql://postgres:[PASSWORD]@db.[PROJECT_REF].supabase.co:5432/postgres`.
5. Go to your database SQL editor in Supabase and run:
   ```sql
   CREATE EXTENSION postgis;
   ```

### Step 2: Prepare the Django Application for Cloud Run
Create a `Dockerfile` in the root of your project:

```dockerfile
FROM python:3.11-slim

# Install system dependencies (including GDAL/Proj for PostGIS)
RUN apt-get update && apt-get install -y \
    binutils \
    libproj-dev \
    gdal-bin \
    libpq-dev \
    gcc \
    && rm -rf /var/lib/apt/lists/*

ENV PYTHONUNBUFFERED=1
WORKDIR /app

COPY requirements.txt /app/
RUN pip install --no-cache-dir -r requirements.txt

COPY . /app/

# Port Cloud Run expects
EXPOSE 8080

CMD ["gunicorn", "--bind", "0.0.0.0:8080", "nearhood.wsgi:application"]
```

> [!NOTE]
> Make sure to add `gunicorn` to your `requirements.txt`.

### Step 3: Deploy to Google Cloud Run
1. Install the [Google Cloud CLI](https://cloud.google.com/sdk/docs/install) on your system.
2. Initialize and authenticate with GCP:
   ```bash
   gcloud init
   gcloud auth login
   ```
3. Build and deploy the project directly using Google Cloud Build & Cloud Run:
   ```bash
   gcloud run deploy nearhood \
     --source . \
     --region us-central1 \
     --allow-unauthenticated \
     --set-env-vars="DATABASE_URL=postgresql://postgres:[PASSWORD]@db.[PROJECT_REF].supabase.co:5432/postgres,DEBUG=False"
   ```
4. Cloud Run will build the Docker container and output a live HTTPS URL (e.g. `https://nearhood-xyz-uc.a.run.app`).

### Step 4: Run Migrations on the Live Database
To run migrations and collect static files, you can run a one-off task on Google Cloud Run or execute them locally pointing your `.env` to the Supabase database connection string temporarily:
```bash
python manage.py migrate
python manage.py collectstatic --noinput
```
