"""Process Intercom conversations: classify, run rules (e.g. remittance -> Slack + close), or create draft."""
from typing import Any, Dict, List, Optional

from agent.classifier import classify
from agent.draft_generator import generate_draft
from agent.intercom_client import (
    add_internal_note,
    get_conversation,
    get_first_attachment,
    get_source_subject_and_body,
)
from agent.learning_store import add_pending, get_existing_message_ids, get_ticket_by_intercom_conversation
from agent.rules_engine import run_matching_rules


def process_conversation(conversation_id: str) -> Dict[str, Any]:
    """
    For one Intercom conversation:
    1. Get latest customer message (or source).
    2. Classify.
    3. If any rule matches (e.g. remittance A2), run actions (Slack, close). Return without creating draft.
    4. Else: generate draft, add to pending queue, optionally post draft as internal note.
    """
    full = get_conversation(conversation_id)
    if not full:
        return {"ok": False, "error": "conversation not found"}

    subject, body_plain = get_source_subject_and_body(full)
    # Use last customer message if we have parts
    from agent.intercom_client import get_conversation_parts

    parts = get_conversation_parts(full)
    for p in reversed(parts):
        author = (p.get("author") or {}).get("type") or ""
        if author in ("contact", "user", "lead"):
            import re
            body_plain = re.sub(r"<[^>]+>", "", p.get("body") or "").strip()
            break

    if not body_plain and not subject:
        return {"ok": False, "error": "no message body"}

    result = classify(subject, body_plain)
    bucket = result["bucket"]
    sub_type = result["sub_type"]
    confidence = result.get("confidence", 0.8)

    # Check rules (e.g. remittance -> Slack + close)
    attachment_content = None
    attachment_filename = None
    try:
        att = get_first_attachment(full)
        if att:
            attachment_content, attachment_filename = att
    except Exception:
        pass

    context = {
        "conversation_id": conversation_id,
        "body_plain": body_plain,
        "attachment_content": attachment_content,
        "attachment_filename": attachment_filename,
    }
    rule_results = run_matching_rules(bucket, sub_type, context)
    if rule_results:
        # At least one rule ran (e.g. remittance: post to Slack and close)
        return {"ok": True, "rule_ran": True, "rules": rule_results, "category": f"{bucket}/{sub_type}"}

    # No rule: create draft and add to pending (and optionally post as internal note)
    draft = generate_draft(subject, body_plain, bucket, sub_type, use_learning=True)
    message_id = f"intercom:{conversation_id}"
    existing = get_existing_message_ids()
    if message_id in existing:
        return {"ok": True, "already_queued": True, "category": f"{bucket}/{sub_type}"}

    from datetime import datetime
    received_at = str(full.get("created_at") or datetime.utcnow().timestamp())
    contact_email = ""
    try:
        contacts = full.get("contacts") or []
        if contacts and isinstance(contacts[0], dict):
            contact_email = contacts[0].get("email") or ""
    except Exception:
        pass

    ticket_id = add_pending(
        message_id=message_id,
        from_email=contact_email,
        to_email="",
        subject=subject,
        body_plain=body_plain,
        body_html=None,
        received_at=received_at,
        category_bucket=bucket,
        category_sub_type=sub_type,
        category_confidence=confidence,
        draft_body=draft,
        source="intercom",
        intercom_conversation_id=conversation_id,
    )

    # Optionally add draft as internal note in Intercom for agents to see
    try:
        add_internal_note(
            conversation_id,
            f"[AI Draft – category {bucket}/{sub_type}]\n\n{draft[:2000]}" + ("..." if len(draft) > 2000 else ""),
        )
    except Exception:
        pass

    return {"ok": True, "ticket_id": ticket_id, "category": f"{bucket}/{sub_type}", "draft_preview": draft[:200]}


def run_intercom_pipeline(max_conversations: int = 20, open_only: bool = True) -> List[Dict[str, Any]]:
    """Process recent open (or all) Intercom conversations. Returns list of process_conversation results."""
    from agent.intercom_client import list_conversations

    data = list_conversations(open_only=open_only, per_page=max_conversations)
    convs = data.get("conversations") or []
    results = []
    for conv in convs:
        cid = str(conv.get("id") or "")
        if not cid:
            continue
        results.append(process_conversation(cid))
    return results
