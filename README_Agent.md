# Billing Email AI Agent

Automated pipeline that **categorizes** incoming billing emails, **drafts replies** using your playbook and past replies, and **learns continuously** from the replies your team actually send.

## What it does

1. **Ingest** – Fetches new emails from your billing inbox (Gmail API or IMAP) **or** from **Intercom** (billing conversations).
2. **Classify** – Assigns each message to a bucket + sub-type from your [billing taxonomy](Billing_Issue_Type_Taxonomy.md) (LLM or keyword fallback). The agent can **add new categories** when an email doesn’t fit the initial set (see [Dynamic categories](#dynamic-categories) below).
3. **Draft** – Generates a reply draft using the [solutions playbook](Billing_Solutions_Playbook.md) and **past replies** (from your review queue or from **synced Intercom history**).
4. **Review** – Billing team sees the draft in the web queue (or in Intercom as an internal note), edits if needed, and submits the **final** reply.
5. **Learn** – The agent learns from every final reply you submit and from **existing Intercom conversations** you sync, so it improves over time.
6. **Rules** – For specific categories (e.g. **remittance**), you can define rules: e.g. post attachment or email body to a **Slack channel** and **close** the conversation automatically.

## Quick start

### 1. Install

```bash
cd "/Users/aliahmadurrahman/Downloads/Automate billing"
python3 -m venv venv
source venv/bin/activate   # or venv\Scripts\activate on Windows
pip install -r requirements.txt
```

### 2. Configure

- Copy `.env.example` to `.env`.
- Set `OPENAI_API_KEY` (required for classification and draft generation; without it you get keyword-only classify and a template draft).
- Configure email (optional if you use Intercom only):
  - **Gmail:** Set `EMAIL_PROVIDER=gmail` and add `data/credentials.json` from [Google Cloud Console](https://console.cloud.google.com/) (Gmail API, OAuth 2.0). On first run you’ll complete OAuth and a token will be saved.
  - **IMAP:** Set `EMAIL_PROVIDER=imap`, `IMAP_HOST`, `IMAP_USER`, `IMAP_PASSWORD`, and optionally `BILLING_INBOX`.
- **Intercom:** Set `INTERCOM_ACCESS_TOKEN` (and optionally `INTERCOM_ADMIN_ID` for reply/close). Sync existing conversations once to learn your workflow; then run the Intercom pipeline to process new ones.
- **Slack (for rules):** Set `SLACK_WEBHOOK_URL` and/or `SLACK_BOT_TOKEN` + `SLACK_CHANNEL_ID` so remittance (and other) rules can post to a channel and close the conversation.

### 3. Run

```bash
# Load .env (e.g. export $(cat .env | xargs) or use python-dotenv)
uvicorn agent.app:app --reload --host 0.0.0.0 --port 8000
```

Open **http://localhost:8000** to use the review queue. For **team use** (shared URL, assignment, deployment), see [Team_Usage.md](Team_Usage.md).

### 4. Use the review queue

- **Fetch & draft new emails** – Runs the pipeline (fetch → classify → draft) and appends new items to the pending list.
- Click a ticket to see the customer email and the **draft**. Edit the draft if needed.
- Click **Submit final reply & save for learning** – Saves your reply so it can be used as a few-shot example for that category next time.

## Dynamic categories

Besides the initial 7 buckets (A–G) and their sub-types, the **classifier can create new categories as it goes**. When the LLM decides an email doesn’t fit any existing category well, it returns a **custom label** (e.g. “Equipment malfunction”, “Valet billing dispute”). The agent persists that as a **custom category** under bucket G (e.g. `G3-equipment-malfunction`) and uses it for that ticket and for future ones. Custom categories are stored in the DB (`custom_categories` table), included in the category list sent to the classifier, and shown in the UI like any other category. You can list them via **GET /api/custom-categories** and all categories (static + custom) via **GET /api/categories**.

## How learning works

- Every time you **submit a final reply**, the agent stores: customer email, category, draft, and your final reply.
- When generating a new draft for the **same category**, it loads the last few completed replies (e.g. 3) and passes them to the LLM as examples (“we replied like this to similar emails”).
- No fine-tuning or separate training step is required; the model improves by seeing your real replies in the prompt. You can increase `LEARNING_FEW_SHOT_COUNT` in `.env` to use more examples per category.

## Project layout

| Path | Purpose |
|------|--------|
| `agent/config.py` | Paths, env (email, OpenAI, DB). |
| `agent/taxonomy.py` | Buckets and sub-types (A–G) for classification. |
| `agent/email_connector.py` | Fetch emails (Gmail API or IMAP). |
| `agent/classifier.py` | Classify into taxonomy (LLM or keywords). |
| `agent/playbook_loader.py` | Load playbook text for draft context. |
| `agent/draft_generator.py` | Generate draft (playbook + learned examples). |
| `agent/learning_store.py` | SQLite: pending tickets, final replies, learning examples. |
| `agent/pipeline.py` | Orchestrate: fetch email → classify → draft → add pending. |
| `agent/intercom_client.py` | Intercom API: list/get conversations, reply, close, get attachments. |
| `agent/intercom_sync.py` | Sync existing Intercom conversations into learning store. |
| `agent/intercom_pipeline.py` | Process Intercom conversations: rules or draft + internal note. |
| `agent/slack_client.py` | Slack: send message (webhook/bot), upload file for remittance. |
| `agent/rules_engine.py` | Load rules, match by category, run actions (Slack, close). |
| `agent/app.py` | FastAPI: pending, Intercom sync/pipeline, rules, stats. |
| `web/index.html` | Review UI: list pending, edit draft, submit final reply. |
| `data/billing_agent.db` | Created at runtime (SQLite DB). |
| `data/rules.json` | Automation rules (e.g. remittance → Slack + close). |

## Intercom integration

- **Learn from existing conversations** – Call `POST /api/intercom/sync` with body `{ "max_conversations": 500, "open_only": false, "skip_already_synced": true }`. The agent fetches Intercom conversations, pairs customer messages with agent replies, classifies each, and stores them as learning examples. Run this once (or periodically) to bootstrap from your current workflow.
- **Process new conversations** – Call `POST /api/intercom/run-pipeline` with body `{ "max_conversations": 20, "open_only": true }`. For each conversation it: classifies the latest message; if a **rule** matches (e.g. Remittance A2), runs actions (post to Slack, close); otherwise generates a draft, adds it to the review queue, and posts the draft as an **internal note** in Intercom for your team.
- **Single conversation** – `POST /api/intercom/process?conversation_id=<id>` to process one conversation.

## Rules (e.g. remittance → Slack and close)

- Rules are stored in `data/rules.json` (or path in `RULES_FILE`). Default rule: when category is **A / A2 (Remittance)**, post the conversation’s attachment (or email body if no attachment) to Slack and close the conversation.
- **GET /api/rules** – List current rules.
- **PUT /api/rules** – Body: `{ "rules": [ { "id", "name", "trigger": { "category_bucket": "A", "category_sub_type": "A2" }, "actions": [ { "type": "slack_remittance", "send_attachment": true, "send_body_if_no_attachment": true }, { "type": "intercom_close" } ] } ] }`. You can add more rules (e.g. other categories or different Slack channels) one by one.

## API

- `GET /api/pending` – List pending tickets.
- `GET /api/ticket/{id}` – Get one ticket (for review).
- `POST /api/ticket/{id}/submit` – Body: `{ "final_reply_body": "..." }`. Saves reply for learning.
- `POST /api/run-pipeline` – Body: `{ "max_emails": 10 }`. Fetch email, classify, draft, add to pending.
- `POST /api/intercom/sync` – Sync Intercom conversations into learning store.
- `POST /api/intercom/run-pipeline` – Process Intercom conversations (rules or draft).
- `POST /api/intercom/process?conversation_id=` – Process one conversation.
- `GET /api/rules` – List rules. `PUT /api/rules` – Update rules.
- `GET /api/stats` – Pending / completed / with-final-reply counts.

## Optional: run pipeline on a schedule

Run the pipeline periodically so new emails get drafts without opening the UI:

```bash
# Example: every 5 minutes (cron)
*/5 * * * * cd /path/to/Automate\ billing && . venv/bin/activate && python -c "
from agent.pipeline import run_pipeline
run_pipeline(max_emails=20)
"
```

Or call `POST /api/run-pipeline` from a scheduler (e.g. GitHub Actions, cron job, or internal tool).

## Taxonomy and playbook

- Categories and sub-types are defined in **Billing_Issue_Type_Taxonomy.md** and mirrored in `agent/taxonomy.py`.
- Reply guidance is in **Billing_Solutions_Playbook.md** and loaded by `playbook_loader.py` for the draft generator.

Updating the markdown files and (if needed) `taxonomy.py` keeps the agent aligned with your support ops.
