"""
Intercom Canvas Kit (Inbox App) — show category + draft inside Intercom and send reply from there.

When teammates pin this app to Conversation Details, they see:
- Category (e.g. A2 Remittance)
- Editable draft reply
- "Send to customer" button → we post the reply in Intercom and save for learning.

See Intercom_Native_App.md for Developer Hub setup (Initialize + Submit URLs).
"""
from typing import Any, Dict, Optional

from agent.intercom_client import reply_to_conversation
from agent.learning_store import get_ticket, get_ticket_by_intercom_conversation, submit_final_reply
from agent.intercom_pipeline import process_conversation
from agent.solution_paths_loader import get_solution_path


# Component IDs used in the canvas (must match submit request)
COMPONENT_DRAFT_BODY = "draft_body"
COMPONENT_SEND_BUTTON = "send_to_customer"
COMPONENT_RESOLUTION_NOTES = "resolution_notes"


def get_draft_for_conversation(conversation_id: str) -> Dict[str, Any]:
    """
    Get or create a pending ticket for this Intercom conversation and return
    category + draft for the Canvas UI. If a rule already ran (e.g. remittance), returns rule_ran.
    """
    cid = str(conversation_id).strip()
    if not cid:
        return {"error": "Missing conversation id"}

    ticket = get_ticket_by_intercom_conversation(cid)
    if ticket:
        return {
            "ticket_id": ticket["id"],
            "category": f"{ticket.get('category_bucket', '')}/{ticket.get('category_sub_type', '')}".strip("/"),
            "draft_body": (ticket.get("draft_body") or "").strip(),
            "rule_ran": False,
        }

    result = process_conversation(cid)
    if not result.get("ok"):
        return {"error": result.get("error", "Failed to process conversation")}
    if result.get("rule_ran"):
        return {"rule_ran": True, "category": result.get("category", "")}
    if result.get("already_queued"):
        ticket = get_ticket_by_intercom_conversation(cid)
        if ticket:
            return {
                "ticket_id": ticket["id"],
                "category": f"{ticket.get('category_bucket', '')}/{ticket.get('category_sub_type', '')}".strip("/"),
                "draft_body": (ticket.get("draft_body") or "").strip(),
                "rule_ran": False,
            }
        return {"error": "Already queued but ticket not found"}

    ticket_id = result.get("ticket_id")
    ticket = get_ticket(ticket_id) if ticket_id else None
    if not ticket:
        ticket = get_ticket_by_intercom_conversation(cid)
    if ticket:
        return {
            "ticket_id": ticket["id"],
            "category": f"{ticket.get('category_bucket', '')}/{ticket.get('category_sub_type', '')}".strip("/"),
            "draft_body": (ticket.get("draft_body") or "").strip(),
            "rule_ran": False,
        }
    return {"error": "Ticket created but not found"}


def build_canvas(
    category: str,
    draft_body: str,
    rule_ran: bool = False,
    solution_path: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Build Canvas Kit response for Inbox: category, solution path, editable draft, notes, and Send button (or message if rule ran)."""
    if rule_ran:
        return {
            "canvas": {
                "content": {
                    "components": [
                        {"type": "text", "id": "heading", "text": "Billing AI", "align": "center", "style": "header"},
                        {
                            "type": "text",
                            "id": "rule_msg",
                            "text": f"This conversation was handled by automation ({category}). No reply needed.",
                            "align": "left",
                        },
                    ]
                }
            }
        }

    components = [
        {"type": "text", "id": "heading", "text": "Billing AI", "align": "center", "style": "header"},
        {"type": "text", "id": "category_label", "text": f"Category: {category}", "align": "left"},
    ]

    if solution_path and (solution_path.get("steps") or solution_path.get("label")):
        path_label = solution_path.get("label", "Suggested solution path")
        path_text = path_label + "\n"
        for i, step in enumerate(solution_path.get("steps") or [], 1):
            path_text += f"{i}. {step.get('tool', '')}: {step.get('action', '')}\n"
        components.append({
            "type": "text",
            "id": "solution_path",
            "text": path_text.strip(),
            "align": "left",
        })

    components.extend([
        {
            "type": "textarea",
            "id": COMPONENT_DRAFT_BODY,
            "label": "Suggested reply (edit as needed)",
            "placeholder": "Draft reply...",
            "value": draft_body or "No draft generated.",
        },
        {
            "type": "textarea",
            "id": COMPONENT_RESOLUTION_NOTES,
            "label": "Notes for future reference (optional)",
            "placeholder": "How you dug into this and resolved it — helps new ops and improves AI.",
            "value": "",
        },
        {
            "type": "button",
            "label": "Send to customer",
            "style": "primary",
            "id": COMPONENT_SEND_BUTTON,
            "action": {"type": "submit"},
        },
    ])

    return {"canvas": {"content": {"components": components}}}


def build_success_canvas() -> Dict[str, Any]:
    """Canvas shown after successfully sending the reply."""
    return {
        "canvas": {
            "content": {
                "components": [
                    {"type": "text", "id": "done", "text": "Reply sent and saved for learning.", "align": "center", "style": "header"},
                ]
            }
        },
        "event": {"type": "completed"},
    }


def build_error_canvas(message: str) -> Dict[str, Any]:
    """Canvas shown when something goes wrong."""
    return {
        "canvas": {
            "content": {
                "components": [
                    {"type": "text", "id": "err", "text": message, "align": "left", "style": "header"},
                ]
            }
        }
    }


def handle_canvas_submit(
    conversation_id: str,
    component_id: str,
    input_values: Dict[str, Any],
) -> Dict[str, Any]:
    """
    Handle Submit request from Canvas: send reply to Intercom and save for learning (with optional resolution notes).
    Returns Canvas response (success or error).
    """
    if component_id != COMPONENT_SEND_BUTTON:
        return build_error_canvas("Unknown action.")

    cid = str(conversation_id).strip()
    if not cid:
        return build_error_canvas("Missing conversation.")

    draft_text = (input_values or {}).get(COMPONENT_DRAFT_BODY) or ""
    draft_text = draft_text.strip()
    if not draft_text:
        return build_error_canvas("Reply text is empty. Add a message and try again.")

    resolution_notes = ((input_values or {}).get(COMPONENT_RESOLUTION_NOTES) or "").strip() or None

    ticket = get_ticket_by_intercom_conversation(cid)
    if not ticket:
        return build_error_canvas("No billing ticket found for this conversation. Process it first from the app.")

    try:
        reply_to_conversation(cid, draft_text)
    except Exception as e:
        return build_error_canvas(f"Failed to send to Intercom: {e}")

    ok = submit_final_reply(ticket["id"], draft_text, resolution_notes=resolution_notes)
    if not ok:
        return build_error_canvas("Reply was sent but could not save for learning (ticket may be already completed).")

    return build_success_canvas()
