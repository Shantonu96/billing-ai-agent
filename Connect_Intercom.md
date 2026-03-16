# How to connect the Billing Agent to Intercom

Follow these steps to connect your project to your Intercom workspace so you can sync conversations, create drafts, and run rules (e.g. remittance → Slack and close).

---

## Step 1: Create an Intercom access token

1. **Log in to Intercom** and open your workspace (the one where billing conversations live).

2. **Go to Developer settings**
   - Click the **Settings** (gear) icon in the left sidebar.
   - Under **Workspace settings**, open **Developers** → **Developer hub**  
   - Or go directly to: [https://app.intercom.com/a/apps/_/developer-hub](https://app.intercom.com/a/apps/_/developer-hub)

3. **Create an access token**
   - In Developer hub, open **Authentication** or **API keys**.
   - Click **Create token** (or **New access token**).
   - Give it a name (e.g. `Billing AI Agent`).
   - **Scopes / permissions:** enable at least:
     - **Read** conversations (and conversation parts)
     - **Write** conversations (so the app can reply, add notes, and close)
   - If you see a list of APIs, enable:
     - **Conversations** – read and write
   - Create the token and **copy the token value** (it may look like `dG9rOm...` or similar).  
   - You won’t be able to see it again after you leave the page, so paste it somewhere safe (e.g. into `.env` in the next step).

---

## Step 2: Add the token to your project

1. **Open your project folder** and edit the **`.env`** file (create it from `.env.example` if it doesn’t exist).

2. **Set the token:**
   ```bash
   INTERCOM_ACCESS_TOKEN=dG9rOm...your_token_here
   ```
   Paste the token you copied; don’t add quotes unless your env loader requires them.

3. **Save the file.**

---

## Step 3 (optional): Set the admin for replies and closes

When the app **replies** to a conversation or **closes** it, Intercom records which admin did it. You can set that admin so it’s not “unknown”:

1. **Find your Admin ID**
   - In Intercom: **Settings** → **Team** → **Teammates** (or **Admins**).
   - Open your profile (or the teammate who should “own” bot replies).
   - The URL often looks like: `.../admins/1234567` — the number is the **Admin ID**.  
   - Or use the [Intercom API](https://developers.intercom.com/docs/references/2.0/rest-api/admins/) “List admins” and read the `id` from the response.

2. **Add it to `.env`:**
   ```bash
   INTERCOM_ADMIN_ID=1234567
   ```
   If you leave this blank, Intercom may still allow reply/close but might not attribute it to a specific admin.

---

## Step 4: Test the connection

From your project folder (with venv activated if you use one), run:

```bash
cd "/Users/aliahmadurrahman/Downloads/Automate billing"
source venv/bin/activate   # or venv\Scripts\activate on Windows
python -c "
from dotenv import load_dotenv
from pathlib import Path
load_dotenv(Path('.env'))
from agent.intercom_client import list_conversations
d = list_conversations(per_page=2)
print('Connected. Conversations in this page:', len(d.get('conversations', [])))
if d.get('conversations'):
    print('Latest conversation id:', d['conversations'][0].get('id'))
else:
    print('No conversations (or none yet). Connection OK.')
"
```

- If you see **"Connected. Conversations..."** and a count (or "No conversations"), the connection works.
- If you see **401** or **Unauthorized**, the token is wrong or expired — create a new token and update `.env`.
- If you see **403** or **Forbidden**, the token needs more permissions — add read/write for Conversations and try again.

---

## Step 5: Use it in the app

1. **Restart the app** if it’s already running (so it loads the new `.env`):
   ```bash
   uvicorn agent.app:app --reload --port 8000
   ```

2. **Sync existing conversations (learn from past replies)**  
   In the review UI, click **Sync Intercom (learn from existing)**.  
   Or call: `POST http://localhost:8000/api/intercom/sync` with body `{ "max_conversations": 500 }`.

3. **Process new conversations (drafts + rules)**  
   Click **Process Intercom conversations**, or call: `POST http://localhost:8000/api/intercom/run-pipeline` with body `{ "max_conversations": 20, "open_only": true }`.

4. **Remittance rule**  
   For conversations classified as Remittance (A2), the app will post to Slack and close the conversation automatically if you’ve set up Slack and the default rule (see [README_Agent.md](README_Agent.md)).

---

## Summary

| What you need | Where to get it | Where to put it |
|---------------|------------------|------------------|
| **Access token** | Intercom → Settings → Developers → Developer hub → Create token (Conversations read + write) | `.env` → `INTERCOM_ACCESS_TOKEN=...` |
| **Admin ID** (optional) | Intercom → Settings → Team → your profile URL or API “List admins” | `.env` → `INTERCOM_ADMIN_ID=...` |

After that, the Billing Agent can list conversations, read messages, add internal notes (drafts), reply, and close conversations using your Intercom workspace.
