# Billing AI as a native Intercom Inbox app

You can use the billing agent **inside Intercom** like a built-in assistant (similar to Fin): when a teammate opens a conversation, a panel shows **category**, **suggested reply**, and a **Send to customer** button — all without leaving the Inbox.

---

## How it works

1. **Pin the app** to Conversation Details in your Intercom Inbox (one-time setup below).
2. **Open any billing conversation.** The app loads and shows:
   - **Category** (e.g. `A2/Remittance`, `B1/New tenant`)
   - **Suggested reply** (editable text) from the playbook + learning store
   - **Send to customer** — sends the reply in Intercom and saves it for learning
3. If a **rule** already ran (e.g. remittance → Slack + close), the app shows: *“This conversation was handled by automation.”*

No need to switch to the hosted app for these conversations unless you want the full queue view or assignment.

---

## What you need

- Your **billing agent** deployed and reachable on HTTPS (e.g. `https://your-app.railway.app` or `https://your-app.onrender.com`).
- **Intercom workspace** with Developer Hub access (admin).
- **Intercom API token** already configured for the agent (`INTERCOM_ACCESS_TOKEN`).

---

## 1. Create the app in Intercom

1. Go to [Intercom Developer Hub](https://app.intercom.com/a/apps/_/developer-hub) and click **New app**.
2. Name it (e.g. **Billing AI**), then open **Configure → Canvas Kit** in the sidebar.

---

## 2. Enable “Conversation details” for teammates

1. Under **Canvas Kit**, open **For teammates**.
2. Enable **Add to conversation details** (checkbox).
3. Set the two webhook URLs. Replace `https://YOUR-HOST` with your real app base URL (no trailing slash):

   | Flow        | URL |
   |------------|-----|
   | **Initialize** | `https://YOUR-HOST/intercom-canvas/initialize` |
   | **Submit**     | `https://YOUR-HOST/intercom-canvas/submit`     |

   Example: if your app is `https://billing-agent.railway.app`, use:
   - Initialize: `https://billing-agent.railway.app/intercom-canvas/initialize`
   - Submit: `https://billing-agent.railway.app/intercom-canvas/submit`

4. Save. Turn the toggle for this location **On**.

---

## 3. Pin the app in the Inbox

1. Open [Inbox](https://app.intercom.com/a/apps/_/inbox) and open any conversation (or create one from the Messenger).
2. In the right-hand **Conversation details** panel, click **Edit Apps** (or the apps/settings icon).
3. Find **Billing AI** (or whatever you named the app) and **pin** it so it appears in the sidebar.
4. When you open a conversation, the app will load and show category + draft + **Send to customer**.

---

## 4. Flow in practice

- **First time** you open a conversation that hasn’t been processed yet, the app will:
  - Call your backend with the conversation id
  - Run classification and (if no rule runs) draft generation
  - Create a pending ticket in the agent’s DB and show the draft in the Canvas

- **Send to customer** sends the (possibly edited) reply via the Intercom API and marks the ticket as completed and saves the reply for learning — same behavior as “Submit & send to Intercom” in the hosted app.

- **Rules** (e.g. remittance → Slack + close) still run when the conversation is first processed (e.g. by sync or when the app initializes). In that case the Canvas only shows that the conversation was handled by automation.

---

## 5. Optional: keep using the hosted app

- **Queue / assignment:** Use the hosted app for the full pending queue, filters, and assignment.
- **Intercom-only:** Use only the Inbox app to review draft, edit, and send from Intercom.
- **Hybrid:** Use the Inbox app for quick replies and the hosted app for bulk processing or when you want to assign or see all pending.

---

## Troubleshooting

| Issue | What to check |
|-------|----------------|
| App doesn’t load / “No conversation context” | Ensure the app is pinned to **Conversation details** and you have a conversation open. Initialize URL must be reachable (HTTPS). |
| “No billing ticket found” on Send | Conversation wasn’t processed yet. Open the conversation again so Initialize runs, or run **Intercom process** for that conversation from the hosted app first. |
| “Failed to send to Intercom” | Check `INTERCOM_ACCESS_TOKEN` and that the token can reply to conversations. |
| Draft is “No draft generated” | Classification may have failed or returned an empty body. Check app logs; ensure the conversation has a message body. |

---

## Technical note

The Inbox app uses [Intercom Canvas Kit](https://developers.intercom.com/docs/canvas-kit): Intercom sends **POST** requests to your Initialize and Submit URLs with a JSON body (e.g. `workspace_id`, `conversation`, `contact`, `admin`). Your app responds with a [Canvas](https://developers.intercom.com/docs/references/canvas-kit/responseobjects/canvas) JSON (components: text, textarea, button). No OAuth is required for this app — only your server must be reachable by Intercom’s servers.
