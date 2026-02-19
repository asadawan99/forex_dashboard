# Cloud Deployment Guide (Render + GitHub Actions)

This guide will help you deploy your Forex Dashboard to the cloud for free (using Render.com) and automate the daily data fetching (using GitHub Actions).

## Prerequisites
1.  **GitHub Account**: [Sign up here](https://github.com/join).
2.  **Render Account**: [Sign up here](https://dashboard.render.com/register).
3.  **Supabase Project**: You already have this set up.

---

## Phase 1: Prepare Code for Cloud

We have already created the necessary files for you:
-   `Procfile`: Tells Render how to start the app.
-   `requirements.txt`: Lists all Python libraries (including `gunicorn` for production).
-   `.gitignore`: Prevents secret keys (`config.env`) from being uploaded publicly.
-   `fetch_daily.py`: The script that automation will run.
-   `.github/workflows/daily_fetch.yml`: The automation configuration.

### 1. Initialize Git Repository
Open your terminal in VS Code (Ctrl+`)` and run these commands one by one:

```bash
# 1. Initialize Git
git init

# 2. Add all files
git add .

# 3. Commit changes (run this even if 'git init' says initialized)
git commit -m "Initial commit for deployment"

# 4. Create a new repository on GitHub.com
# Go to https://github.com/new
# Name it "forex-dashboard"
# Make it PRIVATE (Important! To protect your intellectual property)
# Click "Create repository"

# 5. Link your local code to GitHub (Replace URL with your own)
git remote add origin https://github.com/YOUR_USERNAME/forex-dashboard.git
git branch -M main
git push -u origin main
```

---

## Phase 2: Deploy Web App to Render

1.  Go to your [Render Dashboard](https://dashboard.render.com/).
2.  Click **New +** -> **Web Service**.
3.  Connect your GitHub account and select the `forex-dashboard` repository.
4.  **Configure Service**:
    -   **Name**: `forex-dashboard` (or anything you like)
    -   **Region**: Closest to you (e.g., Ohio, Frankfurt).
    -   **Branch**: `main`
    -   **Runtime**: `Python 3`
    -   **Build Command**: `pip install -r requirements.txt`
    -   **Start Command**: `gunicorn "app:create_app()"` (Already set in Procfile, but good to confirm).
    -   **Plan**: Free
5.  **Environment Variables (CRITICAL)**:
    -   Scroll down to "Environment Variables".
    -   Open your local `config.env` file.
    -   Click "Add Environment Variable" for each key-value pair in `config.env`:
        -   `SUPABASE_URL`: ...
        -   `SUPABASE_KEY`: ...
        -   `DATABASE_URL`: ...
        -   `TWELVE_DATA_API_KEY`: ...
        -   `FLASK_ENV`: production
        -   `SECRET_KEY`: (Generate a random string or use the one in config.env)
6.  Click **Create Web Service**.

Render will now build and deploy your app. It may take a few minutes. Once done, you will get a URL.

---

## Phase 3: Automate Data Fetching (GitHub Actions)

We have already set up the workflow file (`.github/workflows/daily_fetch.yml`) to run every Saturday at 00:00 UTC (Friday evening US time).

### 1. Configure Secrets
For the automation to work, GitHub needs your database keys.

1.  Go to your GitHub Repository page.
2.  Click **Settings** -> **Secrets and variables** -> **Actions**.
3.  Click **New repository secret**.
4.  Add the following secrets (copy values from your `config.env`):
    -   `DATABASE_URL`
    -   `SUPABASE_URL`
    -   `SUPABASE_KEY`
    -   `TWELVE_DATA_API_KEY` (Required for Price Updates)
5.  Click **Add secret** for each.

### 2. Test Automation
1.  Go to the **Actions** tab in your repository.
2.  Select **Daily COT Fetch** on the left.
3.  Click **Run workflow** -> **Run workflow**.
4.  Wait for it to complete. Only green checkmarks mean success!

---

## Maintenance

-   **Updates**: To update your app, just Commit & Push changes to GitHub. Render will auto-deploy.
-   **Logs**: Check Render dashboard for web logs, and GitHub Actions tab for fetch logs.
