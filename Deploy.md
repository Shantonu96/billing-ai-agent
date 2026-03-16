# Deploy the Billing Agent so the team can use it from anywhere

This app is a **stateful web service** (FastAPI + SQLite). It needs a host that runs a long-lived process and can persist the database. The best options are **Railway** or **Render**. **Vercel** is built for serverless and static sites; using it here would require a different database and more refactoring (see “What about Vercel?” below).

---

## Option 1: Railway (recommended)

Railway runs your app 24/7, gives a public URL, and supports a **persistent volume** for SQLite so data survives restarts.

### Deploy from GitHub

1. **Push your project to GitHub** (if you haven’t already).
2. Go to [railway.app](https://railway.app) and sign in (e.g. with GitHub).
3. Click **New Project** → **Deploy from GitHub repo** and select your repo.
4. Railway will detect Python and use `requirements.txt`. Set the **start command** to:
   ```bash
   uvicorn agent.app:app --host 0.0.0.0 --port $PORT
   ```
   (Railway sets `$PORT`.)
5. In the project, open **Variables** and add your env vars (at least):
   - `OPENAI_API_KEY`
   - `INTERCOM_ACCESS_TOKEN`
   - `TEAM_MEMBERS` (e.g. `Ali,Jae,Sarah`)
   - Optionally: `INTERCOM_ADMIN_ID`, `SLACK_WEBHOOK_URL`, etc.
6. Under **Settings** → **Networking** → **Generate Domain** to get a public URL (e.g. `https://your-app.up.railway.app`).
7. **(Recommended)** Add a **volume** and mount it at `/app/data` (or the path where `data/billing_agent.db` lives) so the SQLite DB and `data/rules.json` persist across deploys. In Railway: **Your service** → **Variables** → **Volumes** → Add volume, mount path `data` (or the directory that contains `billing_agent.db`). Ensure the app writes the DB under that path (our default is `PROJECT_ROOT/data`; on Railway the project root is usually the repo root, so `data/` is correct).

### Deploy with Railway CLI

```bash
cd "/Users/aliahmadurrahman/Downloads/Automate billing"
railway login
railway init
railway up
```

Then set variables in the Railway dashboard and generate a domain.

---

## Option 2: Render

Render can run the same app. The **free tier** has an **ephemeral filesystem**: restarts can wipe SQLite. For production, use a **PostgreSQL** database on Render and point the app at it (that would require a small code change to use Postgres instead of SQLite).

### Deploy on Render

1. Push your project to GitHub.
2. Go to [render.com](https://render.com) → **New** → **Web Service**.
3. Connect the repo and set:
   - **Environment:** Python 3.
   - **Build command:** `pip install -r requirements.txt`
   - **Start command:** `uvicorn agent.app:app --host 0.0.0.0 --port $PORT`
4. Add **Environment Variables** in the dashboard (same as Railway: `OPENAI_API_KEY`, `INTERCOM_ACCESS_TOKEN`, `TEAM_MEMBERS`, etc.).
5. Create the service. Render will assign a URL like `https://billing-agent.onrender.com`.

**Persistence:** On the free tier, the disk is ephemeral. For a permanent queue and learning store, add a **PostgreSQL** database in Render and we can adapt the app to use it (or use a paid plan with persistent disk if available).

---

## What about Vercel?

**Vercel** is built for serverless functions and static sites. Our app today:

- Runs a **single long-lived process** (uvicorn).
- Uses **SQLite** (a file on disk), which does not persist on Vercel’s serverless workers.

To run this on Vercel you would need to:

1. Replace SQLite with a **serverless-friendly database** (e.g. Vercel Postgres, Turso, Supabase).
2. Expose the API as **Vercel serverless functions** (e.g. one function per route or a catch-all) and keep the same logic.
3. Serve the **static review UI** from Vercel (e.g. `web/index.html` and assets).

That’s a larger refactor. For “host somewhere and use from anywhere,” **Railway** (or Render with a DB) is the simpler path and works with the current code.

---

## After deployment: use from anywhere

1. Share the app URL with the billing team (e.g. `https://your-app.up.railway.app`).
2. Everyone opens that URL → same queue, same drafts, same learning store.
3. Set **TEAM_MEMBERS** so the “Assign to” dropdown and filters work.
4. **Intercom:** Set **INTERCOM_ACCESS_TOKEN** (and optional **INTERCOM_ADMIN_ID**) so the app can sync conversations, create drafts, and send replies. See [Connect_Intercom.md](Connect_Intercom.md).
5. Run **Process Intercom conversations** (from the UI or on a schedule) so new conversations get categorized and drafts; the team reviews in the app and uses **Submit & send to Intercom** to finalize and send. The agent keeps learning from every submitted reply.

---

## End-to-end flow (Intercom + hosted app)

1. **New conversation in Intercom**  
   You (or a cron) call “Process Intercom conversations.” The agent:
   - Fetches new conversations.
   - Classifies each (e.g. Invoice concern, Remittance, Cancellation).
   - For **remittance:** runs the rule (e.g. post to Slack and close).
   - For others: generates a **draft**, adds it to the **queue**, and posts the draft as an **internal note** in Intercom.

2. **Billing team reviews**  
   Team opens the **hosted app URL**, sees the pending queue, filters by Unassigned or by name, assigns tickets, edits drafts.

3. **Finalize and send**  
   For tickets that came from Intercom, they click **Submit & send to Intercom**. The app:
   - Sends the reply to the customer in Intercom.
   - Saves the reply in the learning store so future drafts in that category improve.

4. **Learning**  
   The agent uses every submitted reply (and any past conversations you synced) as examples when generating the next draft for the same category. No extra training step; it learns from the team’s input continuously.

---

## Checklist

| Step | Action |
|------|--------|
| 1 | Push project to GitHub. |
| 2 | Deploy to Railway (or Render) and set start command + env vars. |
| 3 | Generate a public domain and share the URL with the team. |
| 4 | Set `INTERCOM_ACCESS_TOKEN` (and optional `INTERCOM_ADMIN_ID`) so the app can read/write Intercom. |
| 5 | Set `TEAM_MEMBERS` for the assignment dropdown. |
| 6 | (Railway) Add a volume for `data/` so the DB and rules persist. |
| 7 | Run “Process Intercom conversations” from the app (or on a schedule) so new conversations get drafts; team reviews and uses “Submit & send to Intercom” to send and train the agent. |
