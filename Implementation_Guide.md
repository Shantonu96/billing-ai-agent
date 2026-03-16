# Step-by-step implementation guide: Billing AI Agent

Follow these steps in order to implement the agent in your system and verify each part.

---

## Step 1: Install dependencies

```bash
cd "/Users/aliahmadurrahman/Downloads/Automate billing"
python3 -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

**Check:** Run `python -c "import fastapi, openai, requests; print('OK')"` — no errors.

---

## Step 2: Configure environment

1. Copy the example env file:
   ```bash
   cp .env.example .env
   ```

2. Edit `.env` and set at minimum:
   - **OPENAI_API_KEY** — Required for classification and draft generation. Get from [platform.openai.com](https://platform.openai.com/api-keys).

**Check:** Run:
   ```bash
   python -c "
   from dotenv import load_dotenv
   from pathlib import Path
   load_dotenv(Path('.env'))
   import os
   print('OPENAI_API_KEY set:', bool(os.getenv('OPENAI_API_KEY')))
   "
   ```
   You should see `OPENAI_API_KEY set: True`.

---

## Step 3: Run the app and open the review UI

```bash
uvicorn agent.app:app --reload --host 0.0.0.0 --port 8000
```

1. Open **http://localhost:8000** in your browser.
2. You should see “Billing AI Agent – Review Queue” and a **Pending** list (may be empty).

**Check:** Stats show something like `Pending: 0 | Completed: 0`. No errors in the terminal.

---

## Step 4: Test classification and draft (no email/Intercom yet)

1. In the same project, open a new terminal and activate the venv, then run:
   ```bash
   python -c "
   from dotenv import load_dotenv
   from pathlib import Path
   load_dotenv(Path('.env'))
   from agent.classifier import classify
   from agent.draft_generator import generate_draft
   r = classify('Invoice question', 'Can you provide details of the charges?')
   print('Category:', r['bucket'], r['sub_type'], r['bucket_name'])
   d = generate_draft('Invoice question', 'Can you provide details of the charges?', r['bucket'], r['sub_type'], use_learning=False)
   print('Draft (first 150 chars):', d[:150] if d else '')
   "
   ```
2. You should see a category (e.g. A / A1) and a short draft.

**Check:** Classification and draft both run without errors.

---

## Step 5 (optional): Test email pipeline

Only if you use **Gmail** or **IMAP** for the billing inbox:

- **Gmail:** Add `data/credentials.json` from Google Cloud Console (Gmail API, OAuth), set `EMAIL_PROVIDER=gmail` in `.env`. First run will open a browser to log in and save a token.
- **IMAP:** Set `EMAIL_PROVIDER=imap`, `IMAP_HOST`, `IMAP_USER`, `IMAP_PASSWORD` in `.env`.

Then in the UI click **Fetch & draft new emails**. If there are new emails, they should appear in the pending list.

**Check:** Either new tickets appear or you see “No new emails” / no errors.

---

## Step 6: Connect Intercom

1. In [Intercom](https://app.intercom.com) go to **Settings → Developers → Developers hub → Create a new app** (or use existing).
2. Create an **Access token** with scope to read and write conversations.
3. In `.env` set:
   - **INTERCOM_ACCESS_TOKEN** = that token.
   - **INTERCOM_ADMIN_ID** = (optional) the admin ID that will send replies and close conversations (find in Intercom team settings or API).

**Check:** Run:
   ```bash
   python -c "
   from dotenv import load_dotenv
   from pathlib import Path
   load_dotenv(Path('.env'))
   from agent.intercom_client import list_conversations
   d = list_conversations(per_page=2)
   print('Intercom OK, conversations count:', len(d.get('conversations', [])))
   "
   ```
   You should see a number (or 0), not an auth error.

---

## Step 7: Sync existing Intercom conversations (learn your workflow)

1. In the review UI, click **Sync Intercom (learn from existing)**.
2. Or call the API:
   ```bash
   curl -X POST http://localhost:8000/api/intercom/sync \
     -H "Content-Type: application/json" \
     -d '{"max_conversations": 500, "open_only": false, "skip_already_synced": true}'
   ```
3. Wait for the request to finish. Response will include `synced` and `learned` counts.

**Check:** Response has `"status": "ok"` and `learned` > 0 if you have conversations with customer + agent replies. Then call **GET http://localhost:8000/api/stats** — `with_final_reply` (or similar) should increase.

---

## Step 8: Set up Slack (for remittance rule)

1. **Option A – Incoming Webhook**  
   In Slack: **Apps → Incoming Webhooks → Add to Slack**. Copy the webhook URL.  
   In `.env` set **SLACK_WEBHOOK_URL** = that URL.  
   (Good for posting the email body when there’s no attachment.)

2. **Option B – Bot token (for file uploads)**  
   In [api.slack.com/apps](https://api.slack.com/apps): create an app, add **Bot Token Scopes** `chat:write`, `files:write`, invite the app to your workspace, copy the **Bot User OAuth Token** (starts with `xoxb-`).  
   In `.env` set **SLACK_BOT_TOKEN** and **SLACK_CHANNEL_ID** (channel ID, e.g. from channel details in Slack).

**Check:** Run:
   ```bash
   python -c "
   from dotenv import load_dotenv
   from pathlib import Path
   load_dotenv(Path('.env'))
   from agent.slack_client import send_message
   ok = send_message('Billing agent test message')
   print('Slack send OK:', ok)
   "
   ```
   A test message should appear in the channel (or you’ll see `False` if config is missing).

---

## Step 9: Verify remittance rule and process Intercom

1. **Rules**  
   Open **data/rules.json**. You should see the default rule “Remittance: post to Slack and close” for category A / A2.

2. **Process conversations**  
   In the UI click **Process Intercom conversations**, or:
   ```bash
   curl -X POST http://localhost:8000/api/intercom/run-pipeline \
     -H "Content-Type: application/json" \
     -d '{"max_conversations": 20, "open_only": true}'
   ```

3. For a **remittance** conversation (A2):  
   - A message (or file) should appear in the Slack channel.  
   - The conversation should be closed in Intercom.  
4. For other conversations:  
   - A draft should appear in the **Pending** list and as an **internal note** in Intercom.

**Check:** Remittance conversations post to Slack and close; others get drafts in the queue and in Intercom.

---

## Solution paths and resolution notes (training new billing ops)

The agent can **suggest a solution path** (where to go and what to do) and learn from **resolution notes** so new billing ops know how to investigate and resolve similar issues.

### Solution paths

- **File:** `data/solution_paths.json` — one entry per category (bucket + sub_type) with a `label` and `steps` (each step: `tool` e.g. "Command Center", "Stripe", and `action`).
- **Example:** For "billed for 3 passes but we had 2" (C1/C2), the path might be: 1) Command Center → Audit log: when was the 3rd parker added or is it our error; 2) Stripe → match charge to invoice; 3) Resolution: remove duplicate and send revised invoice, or credit and explain.
- **Where it appears:** In the review UI (ticket detail) and in the Intercom Inbox app (Canvas) as "Suggested solution path". Edit `data/solution_paths.json` to add or change paths for your categories.

### Resolution notes

- When an agent **submits the final reply** (or "Submit & send to Intercom"), they can optionally add **Notes for future reference** — e.g. "Command Center audit showed 3rd parker added on 3/1; Stripe matched to invoice #INV-123; removed pass and sent revised invoice."
- Notes are stored on the ticket and **fed back into draft generation** for the same category so the AI can reference how similar cases were resolved.
- **UI:** Ticket detail has a "Notes for future reference" textarea; same in the Intercom Canvas app. Filling it in before submitting helps new ops and improves future draft suggestions.

---

## Step 10: End-to-end check

1. **Learning:** Submit a final reply from the review UI for one pending ticket. Check that **Stats** shows an increase in “with final reply” (or similar).
2. **New draft:** Process one more Intercom conversation (or email) in the same category. The new draft should reflect the style of the reply you submitted.
3. **Rules:** Optionally add another rule via **PUT /api/rules** and confirm it runs for the right category.

---

## Quick reference: API endpoints

| What you want to do           | Endpoint / action                          |
|------------------------------|--------------------------------------------|
| List pending tickets         | GET /api/pending                           |
| Submit final reply (learn)   | POST /api/ticket/{id}/submit               |
| Run email pipeline           | POST /api/run-pipeline                     |
| Sync Intercom (learn)        | POST /api/intercom/sync                    |
| Process Intercom             | POST /api/intercom/run-pipeline            |
| Process one conversation     | POST /api/intercom/process?conversation_id=|
| List/update rules            | GET /api/rules, PUT /api/rules             |
| Stats                        | GET /api/stats                             |

---

## Fill blank Column D (Support Request Type) in your CSV

To backfill **Support Request Type** (Column D) for rows that are currently blank:

1. From the project root with venv activated:
   ```bash
   python scripts/fill_column_d.py
   ```
2. Input: `Billing Inbound Raw Data - 03_13_26 - Summary.csv`  
   Output: `Billing Inbound Raw Data - Column D Filled.csv` (same structure, Column D filled using the classifier).
3. For **better accuracy**, set `OPENAI_API_KEY` in `.env` before running; otherwise the script uses keyword-based classification.
4. To get an **Excel file**: open the filled CSV in Excel and **Save As → .xlsx**, or install openpyxl and re-run (the script will then write a `.xlsx` next to the CSV):
   ```bash
   pip install openpyxl
   python scripts/fill_column_d.py
   ```

---

## Troubleshooting

- **“OPENAI_API_KEY not set”** — Ensure `.env` is in the project root and contains `OPENAI_API_KEY=sk-...`. Restart uvicorn after changing `.env`.
- **Intercom 401** — Token may be expired or missing scopes. Create a new token with read/write conversations.
- **Slack no message** — Confirm webhook URL or bot token and channel ID; check Slack app is invited to the channel.
- **No drafts / wrong category** — Run **Sync Intercom** again so more past replies are learned; check taxonomy in `agent/taxonomy.py` if you need to adjust categories.
