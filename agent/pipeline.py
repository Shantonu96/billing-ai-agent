"""Pipeline: fetch emails -> classify -> generate draft -> save for review."""
from typing import List, Optional

from agent.classifier import classify
from agent.draft_generator import generate_draft
from agent.email_connector import fetch_new_emails
from agent.learning_store import add_pending, get_pending


def run_pipeline(
    max_emails: int = 10,
    since_message_id: Optional[str] = None,
) -> List[dict]:
    """
    Fetch new emails, classify each, generate a draft, and save as pending.
    Returns list of { ticket_id, message_id, subject, category_bucket, category_sub_type }.
    Skips emails that are already in the store (by message_id).
    """
    from agent.learning_store import get_existing_message_ids

    emails = fetch_new_emails(since_message_id=since_message_id, max_results=max_emails)
    if not emails:
        return []

    existing_ids = get_existing_message_ids()

    created = []
    for em in emails:
        message_id = em.get("message_id") or ""
        if message_id in existing_ids:
            continue
        result = classify(em.get("subject", ""), em.get("body_plain", ""))
        draft = generate_draft(
            em.get("subject", ""),
            em.get("body_plain", ""),
            result["bucket"],
            result["sub_type"],
            use_learning=True,
        )
        ticket_id = add_pending(
            message_id=message_id,
            from_email=em.get("from_email", ""),
            to_email=em.get("to_email", ""),
            subject=em.get("subject", ""),
            body_plain=em.get("body_plain", ""),
            body_html=em.get("body_html"),
            received_at=em.get("received_at", ""),
            category_bucket=result["bucket"],
            category_sub_type=result["sub_type"],
            category_confidence=result.get("confidence", 0.8),
            draft_body=draft,
        )
        existing_ids.add(message_id)
        created.append({
            "ticket_id": ticket_id,
            "message_id": message_id,
            "subject": em.get("subject", ""),
            "category_bucket": result["bucket"],
            "category_sub_type": result["sub_type"],
        })
    return created
