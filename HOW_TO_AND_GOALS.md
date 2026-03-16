# How to Use This Project — and What We Set Out to Achieve

This document explains **what we were trying to achieve** with the billing automation work and **how to use** each part of the system.

---

## What we were trying to achieve

### 1. **Consistent categorization of billing issues**

- **Problem:** Billing tickets were manually tagged (e.g. in Column D of the export). Many rows had no category, and there was no single taxonomy for reporting and automation.
- **Goal:** Define a clear, repeatable set of billing issue types (buckets and sub-types) and use it everywhere: tagging, reporting, routing, and automation.
- **Outcome:** A **billing taxonomy** (7 buckets A–G and sub-types) plus mapping from your existing “Support Request Type” labels. New or unclassified tickets can be assigned a category automatically.

### 2. **Faster, consistent replies using a playbook**

- **Problem:** Replies were written from scratch each time; tone and accuracy varied.
- **Goal:** Capture how the team actually responds (from past tickets) and turn that into reusable guidance and drafts.
- **Outcome:** A **solutions playbook** (by category) and an **AI agent** that suggests reply drafts using that playbook and your own past replies.

### 3. **An agent that learns from your workflow**

- **Problem:** Generic templates don’t match how your team really writes or handles edge cases.
- **Goal:** Have the system learn from **existing** conversations (e.g. in Intercom) and from **every reply your team sends**, so drafts get closer to how you actually work.
- **Outcome:** **Learning store** that saves (customer message, category, draft, final reply). Drafts are generated using the playbook plus recent human-approved replies for that category (few-shot learning). You can **sync past Intercom conversations** once so the agent learns from history.

### 4. **Integration with Intercom and automation rules**

- **Problem:** Billing emails live in Intercom; some types (e.g. remittance) need a standard action (e.g. post to Slack and close) instead of a manual reply.
- **Goal:** Connect to Intercom (read conversations, add notes, close), and support **rules** so that for certain categories the system does specific actions (e.g. send remittance to a Slack channel and close the conversation).
- **Outcome:** **Intercom client** (list/get conversations, reply, close, attachments), **Slack client** (post message or file), and a **rules engine** (e.g. “if Remittance → post to Slack and close”). You can add more rules over time.

### 5. **Filling in missing categories in your data**

- **Problem:** Column D (Support Request Type) was blank for a large portion of the export.
- **Goal:** Use the taxonomy and classifier to assign a category to every row and produce a clean dataset for reporting and training.
- **Outcome:** A **script** that reads your CSV, runs the classifier on each row with blank Column D, and writes a new file with Column D filled. You get a full dataset (e.g. `Billing Inbound Raw Data - Column D Filled.csv`) and can open/save as Excel if needed.

---

## How to use what we built

### Taxonomy and playbook (no code required)

| Goal | What to use | How |
|------|-------------|-----|
| See the full category list and when to use each | **Billing_Issue_Type_Taxonomy.md** | Open the file; use the bucket/sub-type table and the “Current → Proposed” mapping. |
| See suggested reply text and steps per category | **Billing_Solutions_Playbook.md** | Open the file; use the tables by bucket (A–G) for wording and next steps. |
| Set up Intercom tags and saved replies from this taxonomy | **Intercom_Setup_Guide.md** | Create the listed tags and saved replies in Intercom; optionally add inbox rules for auto-tagging. |

---

### Billing AI agent (classify, draft, learn)

| Goal | What to use | How |
|------|-------------|-----|
| Run the agent locally and use the review queue | **README_Agent.md** + **Implementation_Guide.md** | 1) Install deps and set `.env` (at least `OPENAI_API_KEY`). 2) Run `uvicorn agent.app:app --reload --port 8000`. 3) Open http://localhost:8000. 4) Use “Fetch & draft new emails” or “Process Intercom conversations”; review drafts and submit final replies. |
| Implement and verify step by step | **Implementation_Guide.md** | Follow Steps 1–10: install, config, run app, test classify/draft, optional email, Intercom, sync, Slack, rules, end-to-end check. |
| Understand how learning works | **README_Agent.md** (section “How learning works”) | Submitting a final reply stores it; the next draft in that category uses recent stored replies as examples. Sync Intercom to bootstrap from existing conversations. |

---

### Intercom and Slack

| Goal | What to use | How |
|------|-------------|-----|
| Learn from existing Intercom conversations | Review UI or API | In the UI click **Sync Intercom (learn from existing)**. Or `POST /api/intercom/sync` with body `{ "max_conversations": 500, "open_only": false }`. |
| Process new Intercom conversations (drafts or rules) | Review UI or API | Click **Process Intercom conversations**. Or `POST /api/intercom/run-pipeline` with `{ "max_conversations": 20, "open_only": true }`. Remittance (A2) runs the rule (Slack + close); others get a draft and an internal note. |
| Change or add automation rules | **data/rules.json** or API | Edit `data/rules.json` (see existing “remittance” rule), or `GET /api/rules` and `PUT /api/rules` with `{ "rules": [ ... ] }`. |
| Point remittance to a specific Slack channel | **.env** or rule action | Set `SLACK_WEBHOOK_URL` and/or `SLACK_BOT_TOKEN` + `SLACK_CHANNEL_ID`. In a rule action you can add `channel_id` or `channel_webhook_url` to override. |

---

### Fill blank Column D (Support Request Type)

| Goal | What to use | How |
|------|-------------|-----|
| Fill all blank cells in Column D and get a new file | **scripts/fill_column_d.py** | From project root with venv activated: `python scripts/fill_column_d.py`. Reads the original Summary CSV, fills Column D using the classifier, writes **Billing Inbound Raw Data - Column D Filled.csv**. |
| Get an Excel version of the filled file | CSV + Excel, or script + openpyxl | Open `Billing Inbound Raw Data - Column D Filled.csv` in Excel and **Save As → .xlsx**. Or run `pip install openpyxl` and then `python scripts/fill_column_d.py` again; the script will also create a `.xlsx` if openpyxl is installed. |
| Better accuracy when filling | **.env** | Set `OPENAI_API_KEY` in `.env` before running the script so it uses the LLM classifier instead of keyword-only. |

---

## File map (what to open when)

| If you want to… | Open / use |
|------------------|------------|
| Understand goals and how-to in one place | **HOW_TO_AND_GOALS.md** (this file) |
| **Use this as a team** (shared URL, assignment, who does what) | **Team_Usage.md** |
| **Connect to Intercom** (token, admin ID, test) | **Connect_Intercom.md** |
| **Host online** (Railway, Render, use from anywhere) | **Deploy.md** |
| See the category taxonomy and mapping | **Billing_Issue_Type_Taxonomy.md** |
| See suggested replies and steps per category | **Billing_Solutions_Playbook.md** |
| Set up Intercom tags and saved replies | **Intercom_Setup_Guide.md** |
| Run the agent and use the review UI | **README_Agent.md** |
| Implement and verify the agent step by step | **Implementation_Guide.md** |
| Fill blank Column D in the CSV | Run **scripts/fill_column_d.py** (see Implementation_Guide or above) |
| Configure env vars | **.env** (copy from **.env.example**) |
| Add or edit automation rules | **data/rules.json** |

---

## Summary

We aimed to: **(1)** categorize all billing issues consistently, **(2)** draft replies from a playbook and your own past replies, **(3)** learn from existing and ongoing Intercom (and email) traffic, **(4)** automate specific flows (e.g. remittance → Slack and close), and **(5)** backfill missing categories in your export.  

Use the **taxonomy and playbook** for manual or Intercom workflows; use the **agent** (and **Implementation_Guide**) to run classify → draft → review → learn and rules; use the **fill_column_d** script to produce a complete CSV (and optionally Excel) with Column D filled.
