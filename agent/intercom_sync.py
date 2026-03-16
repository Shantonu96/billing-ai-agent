"""Sync existing Intercom conversations into the learning store (customer + agent reply pairs)."""
from typing import Any, Dict, List, Optional

from agent.classifier import classify
from agent.intercom_client import (
    get_conversation,
    get_conversation_parts,
    get_source_subject_and_body,
    iter_customer_and_admin_pairs,
    list_conversations,
)
from agent.learning_store import add_learning_from_intercom, get_synced_intercom_ids


def sync_all_conversations(
    max_conversations: int = 500,
    open_only: bool = False,
    skip_already_synced: bool = True,
) -> Dict[str, Any]:
    """
    Fetch Intercom conversations (open and/or closed), extract customer->agent reply pairs,
    classify each customer message, and store as learning examples.
    Returns { synced: count, learned: count, errors: [] }.
    """
    synced_ids = get_synced_intercom_ids() if skip_already_synced else set()
    learned = 0
    errors = []
    page = None
    total_fetched = 0

    while total_fetched < max_conversations:
        if page:
            data = list_conversations(open_only=open_only, page=page)
        else:
            data = list_conversations(
                open_only=open_only,
                per_page=min(50, max_conversations - total_fetched),
            )
        convs = data.get("conversations") or []
        if not convs:
            break
        total_fetched += len(convs)

        for conv in convs:
            cid = str(conv.get("id") or "")
            if not cid:
                continue
            if skip_already_synced and cid in synced_ids:
                continue
            full = get_conversation(cid)
            if not full:
                continue
            subject, _ = get_source_subject_and_body(full)
            pairs = iter_customer_and_admin_pairs(full)
            contact_email = ""
            try:
                contacts = full.get("contacts") or []
                if contacts:
                    # Contact object may have email in a different structure
                    contact_email = (contacts[0].get("email") or "") if isinstance(contacts[0], dict) else ""
            except Exception:
                pass
            for i, (customer_body, admin_reply) in enumerate(pairs):
                if not customer_body.strip() or not admin_reply.strip():
                    continue
                try:
                    result = classify(subject or "", customer_body)
                    part_id = str(i)
                    add_learning_from_intercom(
                        conversation_id=cid,
                        part_id=part_id,
                        customer_body=customer_body[:10000],
                        subject=subject,
                        category_bucket=result["bucket"],
                        category_sub_type=result["sub_type"],
                        admin_reply=admin_reply,
                        from_email=contact_email,
                    )
                    learned += 1
                    synced_ids.add(cid)
                except Exception as e:
                    errors.append({"conversation_id": cid, "error": str(e)})

        page = (data.get("pages") or {}).get("next")
        if not page:
            break

    return {"synced": total_fetched, "learned": learned, "errors": errors}
