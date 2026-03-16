# Using the Billing Agent as a Team

This guide covers how to run the system so the **whole billing team** can use it, and how to work together in the queue.

---

## 1. Run it so everyone can access it

The app is a single shared queue: everyone uses the **same URL** and sees the **same pending tickets**. To make it available to the whole team:

### Option A: On a shared machine (e.g. office server or dev machine)

1. On the machine that will host the app, open a terminal and go to the project folder:
   ```bash
   cd "/Users/aliahmadurrahman/Downloads/Automate billing"
   source venv/bin/activate   # or venv\Scripts\activate on Windows
   ```
2. Start the app bound to all interfaces so others on the network can reach it:
   ```bash
   uvicorn agent.app:app --host 0.0.0.0 --port 8000
   ```
3. Find this machine’s IP (e.g. `192.168.1.50` on Mac/Linux: `ifconfig` or `ip addr`).
4. Share with the team: **http://&lt;IP&gt;:8000** (e.g. `http://192.168.1.50:8000`).  
   Everyone opens that URL in their browser to use the same queue.

### Option B: On an internal or cloud server

- Copy the project to the server (or clone from version control).
- Install dependencies, set `.env` (see [Implementation_Guide.md](Implementation_Guide.md)), then run:
  ```bash
  uvicorn agent.app:app --host 0.0.0.0 --port 8000
  ```
- Put the app behind a reverse proxy (e.g. Nginx) with HTTPS and optional auth (see “Restricting access” below).
- Share the URL (e.g. `https://billing-agent.yourcompany.internal`) with the team.

### Option C: Keep it running (recommended for a team)

- Use a process manager so the app restarts if it crashes and survives logouts:
  - **Linux:** `systemd` service or `supervisor`.
  - **Mac:** `launchd` or run in a `screen`/`tmux` session.
- Example systemd unit (save as `/etc/systemd/system/billing-agent.service`), then `systemctl enable --now billing-agent`:
  ```ini
  [Unit]
  Description=Billing AI Agent
  After=network.target

  [Service]
  Type=simple
  User=youruser
  WorkingDirectory=/path/to/Automate billing
  ExecStart=/path/to/venv/bin/uvicorn agent.app:app --host 0.0.0.0 --port 8000
  Restart=always
  RestartSec=5

  [Install]
  WantedBy=multi-user.target
  ```

---

## 2. Set the team list (for assignment)

So the “Assign to” dropdown shows your team members:

1. In the project folder, edit **.env** (or set the variable in the environment).
2. Add or edit:
   ```bash
   TEAM_MEMBERS=Ali,Jae,Sarah,Marie
   ```
   Use the exact names you want to see in the UI (comma-separated, no spaces unless you want them in the name).
3. Restart the app (stop uvicorn and start it again).

Everyone will then see **Show: All pending | Unassigned | Ali | Jae | Sarah | Marie** and can assign tickets to those names.

---

## 3. How the team uses the queue day to day

- **One shared queue**  
  Everyone opens the same link. Pending tickets are the same for all; no per-user login is required unless you add auth.

- **Claiming work (assignment)**  
  - Open a ticket from the list.  
  - Use **Assign to** → choose your name → **Save assignment**.  
  - Use the **Show** filter: **Unassigned** (pick up new work), or your name (see your tickets).

- **Editing and sending**  
  - Edit the draft if needed, then **Submit final reply & save for learning**.  
  - That reply is stored and used to improve future drafts for the same category.

- **Who runs “Fetch & draft” / “Process Intercom” / “Sync Intercom”**  
  - Any one person can run these (e.g. a lead or whoever manages the inbox).  
  - They only need to be run when you want new emails/conversations turned into drafts or when you want to sync Intercom again.  
  - Optionally run “Process Intercom” on a schedule (cron or a scheduler) so new conversations get drafts automatically.

- **Remittance and other rules**  
  - Remittance (and any rules you add) run when **Process Intercom** (or single-conversation process) runs.  
  - No need for everyone to run them; once per conversation is enough.

---

## 4. Restricting access (optional)

The app does not include login. To limit who can open the queue:

- **Reverse proxy auth**  
  Put the app behind Nginx (or similar) and add HTTP basic auth or use an SSO proxy. Only people who pass that auth can reach the app.

- **Network**  
  Run the app on a server that only the billing team can reach (e.g. internal VPN or office network).

- **Simple shared secret**  
  You could add a middleware that checks a header or query token (e.g. `?token=secret`); that would require a small code change. For most teams, reverse proxy auth or network restriction is enough.

---

## 5. Quick checklist for “whole team” use

| Step | Action |
|------|--------|
| 1 | Run the app with `--host 0.0.0.0` on a machine or server everyone can reach. |
| 2 | Set **TEAM_MEMBERS** in `.env` and restart the app. |
| 3 | Share the URL (e.g. `http://server:8000` or `https://billing-agent.internal`) with the team. |
| 4 | Tell the team: use **Assign to** to claim tickets, and **Show: Unassigned** to grab new ones. |
| 5 | (Optional) Run “Process Intercom” / “Fetch & draft” on a schedule or assign one person to run them. |
| 6 | (Optional) Put the app behind HTTPS and auth if you need to restrict access. |

For installation, env vars, and pipeline details, use [Implementation_Guide.md](Implementation_Guide.md) and [README_Agent.md](README_Agent.md).
