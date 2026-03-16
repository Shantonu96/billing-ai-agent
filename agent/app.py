"""FastAPI app: review queue, submit final reply, trigger pipeline, learning stats."""
from pathlib import Path
from typing import Optional

# Load .env from project root
try:
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).resolve().parent.parent / ".env")
except ImportError:
    pass

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from agent.canvas_kit import (
    build_canvas,
    build_error_canvas,
    get_draft_for_conversation,
    handle_canvas_submit,
)
from agent.config import TEAM_MEMBERS
from agent.learning_store import (
    get_custom_categories,
    get_pending,
    get_ticket,
    learning_stats,
    set_assigned_to,
    submit_final_reply,
)
from agent.intercom_client import reply_to_conversation
from agent.pipeline import run_pipeline
from agent.intercom_sync import sync_all_conversations
from agent.intercom_pipeline import process_conversation, run_intercom_pipeline
from agent.rules_engine import load_rules, save_rules
from agent.solution_paths_loader import get_solution_path

app = FastAPI(title="Billing Email AI Agent", version="1.0.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


class SubmitReplyRequest(BaseModel):
    final_reply_body: str
    resolution_notes: Optional[str] = None


class PipelineRequest(BaseModel):
    max_emails: Optional[int] = 10
    since_message_id: Optional[str] = None


class IntercomSyncRequest(BaseModel):
    max_conversations: Optional[int] = 500
    open_only: Optional[bool] = False
    skip_already_synced: Optional[bool] = True


class IntercomPipelineRequest(BaseModel):
    max_conversations: Optional[int] = 20
    open_only: Optional[bool] = True


@app.get("/api/pending")
def api_pending(limit: int = 50, assigned_to: Optional[str] = None):
    """List tickets pending review. Includes full category name for display."""
    from agent.taxonomy import get_sub_type, BUCKETS
    tickets = get_pending(limit=limit, assigned_to=assigned_to)
    for t in tickets:
        st = get_sub_type(t.get("category_bucket", ""), t.get("category_sub_type", ""))
        t["category_name"] = st["name"] if st else t.get("category_sub_type", "")
        t["bucket_name"] = BUCKETS.get(t.get("category_bucket", ""), "")
    return tickets


@app.get("/api/team-members")
def api_team_members():
    """List team member names for assignment (from TEAM_MEMBERS env)."""
    return {"team_members": TEAM_MEMBERS}


@app.get("/api/ticket/{ticket_id}")
def api_ticket(ticket_id: int):
    """Get single ticket for review. Includes solution_path for this category when available."""
    t = get_ticket(ticket_id)
    if not t:
        raise HTTPException(status_code=404, detail="Ticket not found")
    path = get_solution_path(t.get("category_bucket", ""), t.get("category_sub_type", ""))
    if path:
        t = dict(t)
        t["solution_path"] = path
    return t


class AssignRequest(BaseModel):
    assigned_to: Optional[str] = None


@app.patch("/api/ticket/{ticket_id}/assign")
def api_assign_ticket(ticket_id: int, body: AssignRequest):
    """Assign ticket to a team member (or clear: assigned_to null/empty)."""
    ok = set_assigned_to(ticket_id, body.assigned_to if body.assigned_to else None)
    if not ok:
        raise HTTPException(status_code=404, detail="Ticket not found or already completed")
    return {"status": "ok", "assigned_to": body.assigned_to}


@app.post("/api/ticket/{ticket_id}/submit")
def api_submit_reply(ticket_id: int, body: SubmitReplyRequest):
    """
    Submit the human-approved reply. This stores the final reply for learning:
    future drafts in the same category will use this as a few-shot example.
    """
    ok = submit_final_reply(
        ticket_id,
        body.final_reply_body.strip(),
        resolution_notes=body.resolution_notes.strip() if (body.resolution_notes and body.resolution_notes.strip()) else None,
    )
    if not ok:
        raise HTTPException(status_code=404, detail="Ticket not found or already completed")
    return {"status": "ok", "message": "Reply saved for learning"}


@app.post("/api/ticket/{ticket_id}/submit-and-send")
def api_submit_and_send_to_intercom(ticket_id: int, body: SubmitReplyRequest):
    """
    Submit the final reply, save it for learning, AND send it to the customer in Intercom
    (if this ticket came from Intercom). Use this so the team can finalize and send from one place.
    """
    t = get_ticket(ticket_id)
    if not t or t.get("status") != "pending":
        raise HTTPException(status_code=404, detail="Ticket not found or already completed")
    text = body.final_reply_body.strip()
    conv_id = t.get("intercom_conversation_id")
    if conv_id:
        try:
            reply_to_conversation(conv_id, text)
        except Exception as e:
            raise HTTPException(status_code=502, detail=f"Intercom send failed: {e}")
    ok = submit_final_reply(
        ticket_id,
        text,
        resolution_notes=body.resolution_notes.strip() if (body.resolution_notes and body.resolution_notes.strip()) else None,
    )
    if not ok:
        raise HTTPException(status_code=404, detail="Ticket not found or already completed")
    return {"status": "ok", "sent_to_intercom": bool(conv_id), "message": "Reply sent and saved for learning"}


@app.post("/api/run-pipeline")
def api_run_pipeline(req: PipelineRequest):
    """Fetch new emails, classify, generate drafts, and add to pending queue."""
    created = run_pipeline(
        max_emails=req.max_emails or 10,
        since_message_id=req.since_message_id,
    )
    return {"status": "ok", "created": len(created), "tickets": created}


@app.get("/api/stats")
def api_stats():
    """Learning stats: pending count, completed count, with final reply count."""
    return learning_stats()


# ---------- Classify untagged CSV rows → Excel download ----------
@app.get("/api/classify-csv")
def api_classify_csv():
    """
    Read the CSV, classify every row that has no manual category (Column D empty),
    fill in the predicted category, and return the full file as an Excel download.
    Rows that already have a manual category are kept as-is.
    """
    import csv
    import io
    from pathlib import Path
    from agent.classifier import classify

    csv_path = Path(__file__).resolve().parent.parent / "Billing Inbound Raw Data - 03_13_26 - Summary.csv"
    if not csv_path.exists():
        raise HTTPException(status_code=404, detail="CSV file not found on server.")

    try:
        import openpyxl
        from openpyxl.styles import PatternFill, Font
    except ImportError:
        raise HTTPException(status_code=500, detail="openpyxl not installed.")

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Classified"

    # Column highlight for AI-predicted rows
    ai_fill = PatternFill(start_color="FFF3CD", end_color="FFF3CD", fill_type="solid")  # light yellow
    ai_font = Font(italic=True)

    COL_TYPE = 3   # Column D (0-indexed)
    COL_SUBJ = 4   # Column E
    COL_BODY = 5   # Column F

    filled = 0
    row_num = 0

    with open(csv_path, "r", encoding="utf-8", errors="replace", newline="") as f:
        reader = csv.reader(f)
        for row in reader:
            row_num += 1
            is_ai_predicted = False

            if row_num > 2 and len(row) > COL_TYPE:
                current_type = (row[COL_TYPE] or "").strip()
                if not current_type:
                    subject = (row[COL_SUBJ] if len(row) > COL_SUBJ else "").strip()
                    body = (row[COL_BODY] if len(row) > COL_BODY else "").strip()
                    if subject or body:
                        try:
                            result = classify(subject, body[:3000])
                            # Use both sub_type name and code for clarity
                            from agent.taxonomy import get_sub_type
                            st = get_sub_type(result["bucket"], result["sub_type"])
                            label = f"[AI] {result['sub_type']} — {st['name'] if st else result['sub_type']}"
                            row[COL_TYPE] = label
                            filled += 1
                            is_ai_predicted = True
                        except Exception:
                            row[COL_TYPE] = "[AI] Unclassified"
                            is_ai_predicted = True

            excel_row = ws.max_row + 1
            for col_idx, val in enumerate(row, 1):
                cell = ws.cell(row=excel_row, column=col_idx, value=val)
                if is_ai_predicted:
                    cell.fill = ai_fill
                    if col_idx == COL_TYPE + 1:  # +1 because openpyxl is 1-indexed
                        cell.font = ai_font

    # Auto-width for readability
    for col in ws.columns:
        max_len = 0
        col_letter = col[0].column_letter
        for cell in col:
            try:
                if cell.value:
                    max_len = max(max_len, min(len(str(cell.value)), 80))
            except Exception:
                pass
        ws.column_dimensions[col_letter].width = max(max_len + 2, 12)

    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)

    return StreamingResponse(
        buf,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": "attachment; filename=Billing_Classified.xlsx"},
    )


# ---------- Train from CSV ----------
@app.post("/api/train-from-csv")
def api_train_from_csv():
    """
    Import historical billing emails from the CSV (Column D = category, E = subject, F = body)
    into the learning store as completed tickets. Run once to pre-train the agent on your
    team's manually labelled data before connecting Intercom or email.

    The CSV must be present in the project root (deployed alongside the app).
    """
    from pathlib import Path
    from scripts.train_from_csv import run as train_run
    csv_path = Path(__file__).resolve().parent.parent / "Billing Inbound Raw Data - 03_13_26 - Summary.csv"
    result = train_run(csv_path=csv_path, dry_run=False)
    return result


# ---------- Test ticket (no email or Intercom required) ----------
class TestTicketRequest(BaseModel):
    subject: str
    body: str
    from_email: Optional[str] = "test@example.com"


@app.post("/api/test-ticket")
def api_test_ticket(req: TestTicketRequest):
    """
    Inject a test email directly into the queue: classify, generate draft, and add as pending.
    Use this to test the agent without connecting email or Intercom.

    Example body:
    {
      "subject": "We had two pass members but got billed for 3",
      "body": "Hi, we currently have 2 monthly pass members but our invoice shows 3. Please review and adjust.",
      "from_email": "test@company.com"
    }
    """
    from datetime import datetime
    from agent.classifier import classify
    from agent.draft_generator import generate_draft
    from agent.learning_store import add_pending, get_existing_message_ids

    subject = (req.subject or "").strip()
    body_text = (req.body or "").strip()
    if not subject and not body_text:
        raise HTTPException(status_code=400, detail="subject or body required")

    result = classify(subject, body_text)
    bucket = result["bucket"]
    sub_type = result["sub_type"]
    confidence = result.get("confidence", 0.8)

    draft = generate_draft(subject, body_text, bucket, sub_type, use_learning=True)

    import hashlib
    message_id = "test:" + hashlib.md5(f"{subject}{body_text}{datetime.utcnow().isoformat()}".encode()).hexdigest()[:12]
    now = datetime.utcnow().isoformat() + "Z"

    ticket_id = add_pending(
        message_id=message_id,
        from_email=req.from_email or "test@example.com",
        to_email="billing@vendpark.io",
        subject=subject,
        body_plain=body_text,
        body_html=None,
        received_at=now,
        category_bucket=bucket,
        category_sub_type=sub_type,
        category_confidence=confidence,
        draft_body=draft,
        source="test",
    )

    path = get_solution_path(bucket, sub_type)
    return {
        "status": "ok",
        "ticket_id": ticket_id,
        "category": f"{bucket} / {result.get('sub_type_name', sub_type)}",
        "confidence": confidence,
        "draft_preview": draft[:300] + ("..." if len(draft) > 300 else ""),
        "solution_path": path,
        "message": f"Ticket #{ticket_id} added to the queue. Open the review UI to see and edit the draft.",
    }


@app.get("/api/custom-categories")
def api_custom_categories():
    """List custom categories added by the agent when it saw new issue types (beyond the initial 7 buckets)."""
    return {"custom_categories": get_custom_categories()}


@app.get("/api/categories")
def api_all_categories():
    """List all categories (static taxonomy + custom). Useful for admin and dropdowns."""
    from agent.taxonomy import list_all_categories
    return {"categories": list_all_categories()}


# ---------- Intercom ----------
@app.post("/api/intercom/sync")
def api_intercom_sync(req: IntercomSyncRequest):
    """
    Sync existing Intercom conversations into the learning store.
    Extracts customer + agent reply pairs, classifies, and stores so the agent learns your workflow.
    """
    result = sync_all_conversations(
        max_conversations=req.max_conversations or 500,
        open_only=req.open_only or False,
        skip_already_synced=req.skip_already_synced if req.skip_already_synced is not None else True,
    )
    return {"status": "ok", **result}


@app.post("/api/intercom/process")
def api_intercom_process_conversation(conversation_id: str):
    """Process one Intercom conversation: classify, run rules (e.g. remittance -> Slack + close), or create draft."""
    return process_conversation(conversation_id)


@app.post("/api/intercom/run-pipeline")
def api_intercom_run_pipeline(req: IntercomPipelineRequest):
    """Process recent Intercom conversations (open or all). Runs rules or creates drafts."""
    results = run_intercom_pipeline(
        max_conversations=req.max_conversations or 20,
        open_only=req.open_only if req.open_only is not None else True,
    )
    return {"status": "ok", "processed": len(results), "results": results}


# ---------- Rules (for remittance, etc.) ----------
@app.get("/api/rules")
def api_get_rules():
    """List automation rules (e.g. remittance -> Slack + close)."""
    return {"rules": load_rules()}


class RulesUpdate(BaseModel):
    rules: list


@app.put("/api/rules")
def api_put_rules(body: RulesUpdate):
    """Update rules. Body: { rules: [ { id, name, trigger: { category_bucket, category_sub_type }, actions: [...] } ] }."""
    save_rules(body.rules)
    return {"status": "ok", "rules": load_rules()}


# ---------- Intercom Inbox App (Canvas Kit) — native inside Intercom ----------
@app.post("/intercom-canvas/initialize")
async def intercom_canvas_initialize(request: Request):
    """
    Intercom Canvas Kit: Initialize. Called when a teammate opens a conversation with this app in Conversation Details.
    Returns a canvas with category + editable draft + "Send to customer" button.
    """
    try:
        body = await request.json()
    except Exception:
        body = {}
    conversation = body.get("conversation") or {}
    conversation_id = conversation.get("id")
    if conversation_id is None:
        return build_error_canvas("No conversation context.")
    cid = str(conversation_id)
    data = get_draft_for_conversation(cid)
    if "error" in data:
        return build_error_canvas(data["error"])
    category = data.get("category", "")
    parts = category.split("/", 1)
    bucket, sub_type = (parts[0].strip(), parts[1].strip() if len(parts) > 1 else "")
    solution_path = get_solution_path(bucket, sub_type) if bucket else None
    if data.get("rule_ran"):
        return build_canvas(category, "", rule_ran=True)
    return build_canvas(category, data.get("draft_body", ""), rule_ran=False, solution_path=solution_path)


@app.post("/intercom-canvas/submit")
async def intercom_canvas_submit(request: Request):
    """
    Intercom Canvas Kit: Submit. Called when the teammate clicks "Send to customer".
    Sends the reply in Intercom and saves it for learning.
    """
    try:
        body = await request.json()
    except Exception:
        body = {}
    conversation = body.get("conversation") or {}
    conversation_id = conversation.get("id")
    component_id = body.get("component_id") or ""
    input_values = body.get("input_values") or {}
    return handle_canvas_submit(
        str(conversation_id or ""),
        component_id,
        input_values,
    )


# Serve simple review UI
FRONTEND_DIR = Path(__file__).resolve().parent.parent / "web"
if FRONTEND_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")

    @app.get("/", response_class=HTMLResponse)
    def index():
        return (FRONTEND_DIR / "index.html").read_text(encoding="utf-8")
