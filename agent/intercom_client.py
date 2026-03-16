"""Intercom API client: list conversations, get conversation with parts, reply, close."""
import os
import re
from typing import Any, Dict, List, Optional

import requests

INTERCOM_BASE = "https://api.intercom.io"
INTERCOM_ACCESS_TOKEN = os.getenv("INTERCOM_ACCESS_TOKEN", "")
INTERCOM_ADMIN_ID = os.getenv("INTERCOM_ADMIN_ID", "")  # admin who will send replies / close


def _headers() -> dict:
    return {
        "Authorization": f"Bearer {INTERCOM_ACCESS_TOKEN}",
        "Accept": "application/json",
        "Content-Type": "application/json",
    }


def _strip_html(html: str) -> str:
    if not html:
        return ""
    return re.sub(r"<[^>]+>", "", html).replace("&nbsp;", " ").strip()


def list_conversations(
    open_only: Optional[bool] = None,
    per_page: int = 50,
    page: Optional[str] = None,
    order: str = "desc",
    sort: str = "updated_at",
) -> Dict[str, Any]:
    """List conversations. Returns { conversations: [...], pages: { next, ... } }."""
    if not INTERCOM_ACCESS_TOKEN:
        return {"conversations": [], "pages": {}}
    params = {"per_page": per_page, "order": order, "sort": sort}
    if open_only is not None:
        params["open"] = "true" if open_only else "false"
    if page:
        # page is full URL for next page
        resp = requests.get(page, headers=_headers(), timeout=30)
    else:
        resp = requests.get(
            f"{INTERCOM_BASE}/conversations",
            params=params,
            headers=_headers(),
            timeout=30,
        )
    resp.raise_for_status()
    data = resp.json()
    return {
        "conversations": data.get("conversations", []),
        "pages": data.get("pages", {}),
    }


def get_conversation(conversation_id: str, display_as: str = "plaintext") -> Optional[Dict[str, Any]]:
    """Get a single conversation with all conversation_parts (messages)."""
    if not INTERCOM_ACCESS_TOKEN:
        return None
    resp = requests.get(
        f"{INTERCOM_BASE}/conversations/{conversation_id}",
        params={"display_as": display_as},
        headers=_headers(),
        timeout=30,
    )
    if resp.status_code == 404:
        return None
    resp.raise_for_status()
    return resp.json()


def reply_to_conversation(
    conversation_id: str,
    body: str,
    message_type: str = "comment",
    admin_id: Optional[str] = None,
) -> Dict[str, Any]:
    """Reply to a conversation as an admin. body can be plain text or HTML."""
    if not INTERCOM_ACCESS_TOKEN:
        raise ValueError("INTERCOM_ACCESS_TOKEN not set")
    admin = admin_id or INTERCOM_ADMIN_ID
    payload = {
        "message_type": message_type,
        "body": body if body.strip().startswith("<") else f"<p>{body.replace(chr(10), '<br>')}</p>",
        "type": "admin",
    }
    if admin:
        payload["admin_id"] = admin
    resp = requests.post(
        f"{INTERCOM_BASE}/conversations/{conversation_id}/reply",
        json=payload,
        headers=_headers(),
        timeout=30,
    )
    resp.raise_for_status()
    return resp.json()


def add_internal_note(conversation_id: str, body: str, admin_id: Optional[str] = None) -> Dict[str, Any]:
    """Add an internal note (not visible to customer)."""
    if not INTERCOM_ACCESS_TOKEN:
        raise ValueError("INTERCOM_ACCESS_TOKEN not set")
    admin = admin_id or INTERCOM_ADMIN_ID
    payload = {
        "message_type": "note",
        "body": body if body.strip().startswith("<") else f"<p>{body.replace(chr(10), '<br>')}</p>",
        "type": "admin",
    }
    if admin:
        payload["admin_id"] = admin
    resp = requests.post(
        f"{INTERCOM_BASE}/conversations/{conversation_id}/reply",
        json=payload,
        headers=_headers(),
        timeout=30,
    )
    resp.raise_for_status()
    return resp.json()


def close_conversation(
    conversation_id: str,
    body: Optional[str] = None,
    admin_id: Optional[str] = None,
) -> Dict[str, Any]:
    """Close the conversation. Optionally add a closing message."""
    if not INTERCOM_ACCESS_TOKEN:
        raise ValueError("INTERCOM_ACCESS_TOKEN not set")
    admin = admin_id or INTERCOM_ADMIN_ID
    payload = {
        "message_type": "close",
        "type": "admin",
    }
    if body:
        payload["body"] = body if body.strip().startswith("<") else f"<p>{body.replace(chr(10), '<br>')}</p>"
    if admin:
        payload["admin_id"] = admin
    resp = requests.post(
        f"{INTERCOM_BASE}/conversations/{conversation_id}/reply",
        json=payload,
        headers=_headers(),
        timeout=30,
    )
    resp.raise_for_status()
    return resp.json()


def get_conversation_parts(conv: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Extract conversation_parts from a conversation object. Each part has author.type, body, part_type, created_at."""
    cp = conv.get("conversation_parts") or {}
    return cp.get("conversation_parts") or []


def get_source_subject_and_body(conv: Dict[str, Any]) -> tuple:
    """Get subject and body from the conversation source (first customer message)."""
    source = conv.get("source") or {}
    subject = (source.get("subject") or "").strip()
    body = source.get("body") or ""
    return subject, _strip_html(body)


def get_first_attachment(conv: Dict[str, Any]) -> Optional[tuple]:
    """Return (content_bytes, filename) for first attachment in conversation, or None. Requires download."""
    # Source can have attachments
    source = conv.get("source") or {}
    for att in (source.get("attachments") or [])[:1]:
        url = att.get("url")
        name = (att.get("name") or "attachment").replace("..", "_")
        if url:
            r = requests.get(url, headers=_headers(), timeout=30)
            if r.ok:
                return (r.content, name)
    # Parts can have attachments
    for p in get_conversation_parts(conv):
        for att in (p.get("attachments") or [])[:1]:
            url = att.get("url")
            name = (att.get("name") or "attachment").replace("..", "_")
            if url:
                r = requests.get(url, headers=_headers(), timeout=30)
                if r.ok:
                    return (r.content, name)
    return None


def iter_customer_and_admin_pairs(conv: Dict[str, Any]) -> List[tuple]:
    """
    Yield (customer_message_text, admin_reply_text) from conversation parts.
    Pairs the most recent customer message with each admin reply that follows it.
    """
    parts = get_conversation_parts(conv)
    if not parts:
        source = conv.get("source") or {}
        first_body = _strip_html(source.get("body") or "")
        return []  # no parts to pair
    pairs = []
    latest_customer = None
    for p in sorted(parts, key=lambda x: x.get("created_at") or 0):
        author = (p.get("author") or {}).get("type") or ""
        body = _strip_html(p.get("body") or "")
        part_type = (p.get("part_type") or "").lower()
        if author in ("contact", "user", "lead") or part_type == "conversation":
            latest_customer = body
        elif author in ("admin", "team") and part_type == "comment" and body and latest_customer:
            pairs.append((latest_customer, body))
    # If we only have source and no parts, use source body as single customer message
    if not pairs and conv.get("source"):
        first_body = _strip_html((conv.get("source") or {}).get("body") or "")
        if first_body:
            # Check for any admin reply in parts
            for p in parts:
                author = (p.get("author") or {}).get("type") or ""
                if author in ("admin", "team") and (p.get("part_type") or "").lower() == "comment":
                    pairs.append((first_body, _strip_html(p.get("body") or "")))
                    break
    return pairs
