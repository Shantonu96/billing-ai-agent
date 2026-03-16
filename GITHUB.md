# Push this project to GitHub

Your local repo is ready (initial commit done). Follow these steps to create the remote repo and push.

## 1. Create the repo on GitHub

- Go to [github.com/new](https://github.com/new).
- **Repository name:** e.g. `billing-ai-agent` or `automate-billing`.
- **Description (optional):** e.g. `Billing email AI agent — classify, draft, learn, Intercom integration`.
- Choose **Public** (or Private).
- **Do not** add a README, .gitignore, or license (this project already has them).
- Click **Create repository**.

## 2. Add remote and push

In your terminal, from this project folder:

```bash
cd "/Users/aliahmadurrahman/Downloads/Automate billing"

# Replace YOUR_USERNAME and YOUR_REPO with your GitHub username and repo name
git remote add origin https://github.com/YOUR_USERNAME/YOUR_REPO.git

git branch -M main
git push -u origin main
```

If you use SSH:

```bash
git remote add origin git@github.com:YOUR_USERNAME/YOUR_REPO.git
git push -u origin main
```

## 3. (Optional) Add env secrets for deploy

If you deploy from GitHub (e.g. Railway or Render), add your secrets in the host’s dashboard (e.g. **Variables**), not in the repo. Keep `.env` out of version control (it’s in `.gitignore`).

## Note on CSV files

The two CSV files in the repo are included in the initial commit. If they are large or sensitive, remove them from tracking and add to `.gitignore`:

```bash
git rm --cached "Billing Inbound Raw Data - 03_13_26 - Summary.csv" "Billing Inbound Raw Data - Column D Filled.csv"
echo "*.csv" >> .gitignore
git add .gitignore && git commit -m "Stop tracking CSV data files"
```
