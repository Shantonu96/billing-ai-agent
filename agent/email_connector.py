"""Fetch new emails from billing inbox. Supports Gmail API and IMAP."""
import base64
import email
import os
from email.utils import parsedate_to_datetime
from pathlib import Path
from typing import List, Optional

from agent.config import (
    BILLING_INBOX,
    EMAIL_PROVIDER,
    GMAIL_CREDENTIALS_JSON,
    GMAIL_TOKEN_JSON,
    IMAP_HOST,
    IMAP_PASSWORD,
    IMAP_USER,
)


def fetch_new_emails(
    since_message_id: Optional[str] = None,
    max_results: int = 20,
) -> List[dict]:
    """
    Return list of email dicts: message_id, from_email, to_email, subject, body_plain, body_html, received_at.
    If since_message_id is set, only return messages after that (when provider supports it).
    """
    if EMAIL_PROVIDER == "gmail":
        return _fetch_gmail(since_message_id=since_message_id, max_results=max_results)
    return _fetch_imap(since_message_id=since_message_id, max_results=max_results)


def _parse_address(addr: str) -> str:
    """Extract email address from 'Name <email>' or plain email."""
    if not addr:
        return ""
    from email.utils import parseaddr
    _, email_addr = parseaddr(addr)
    return email_addr or addr.strip()


def _fetch_imap(
    since_message_id: Optional[str] = None,
    max_results: int = 20,
) -> List[dict]:
    """Fetch via IMAP (Gmail IMAP or any IMAP server)."""
    import imaplib
    if not IMAP_USER or not IMAP_PASSWORD:
        return []
    mail = imaplib.IMAP4_SSL(IMAP_HOST)
    mail.login(IMAP_USER, IMAP_PASSWORD)
    mail.select(BILLING_INBOX if BILLING_INBOX else "INBOX")
    _, numbers = mail.search(None, "ALL")
    id_list = numbers[0].split()
    if not id_list:
        mail.logout()
        return []
    id_list = id_list[-max_results:]
    out = []
    for num in reversed(id_list):
        _, data = mail.fetch(num, "(RFC822)")
        if not data or not data[0]:
            continue
        raw = data[0][1]
        msg = email.message_from_bytes(raw)
        message_id = (msg.get("Message-ID") or "").strip()
        if since_message_id and message_id == since_message_id:
            break
        from_email = _parse_address(msg.get("From", ""))
        to_email = _parse_address(msg.get("To", ""))
        subject = (msg.get("Subject") or "").strip()
        date_header = msg.get("Date")
        try:
            received_at = parsedate_to_datetime(date_header).isoformat() if date_header else ""
        except Exception:
            received_at = date_header or ""
        body_plain = ""
        body_html = ""
        if msg.is_multipart():
            for part in msg.walk():
                ctype = part.get_content_type()
                if ctype == "text/plain":
                    try:
                        body_plain = part.get_payload(decode=True).decode("utf-8", errors="replace")
                    except Exception:
                        body_plain = str(part.get_payload())
                    break
            for part in msg.walk():
                ctype = part.get_content_type()
                if ctype == "text/html":
                    try:
                        body_html = part.get_payload(decode=True).decode("utf-8", errors="replace")
                    except Exception:
                        body_html = ""
                    break
        else:
            try:
                body_plain = msg.get_payload(decode=True).decode("utf-8", errors="replace")
            except Exception:
                body_plain = str(msg.get_payload())
        out.append({
            "message_id": message_id,
            "from_email": from_email,
            "to_email": to_email,
            "subject": subject,
            "body_plain": body_plain,
            "body_html": body_html or None,
            "received_at": received_at,
        })
    mail.logout()
    return out


def _fetch_gmail(
    since_message_id: Optional[str] = None,
    max_results: int = 20,
) -> List[dict]:
    """Fetch via Gmail API. Requires GMAIL_CREDENTIALS_JSON and token (or env GOOGLE_APPLICATION_CREDENTIALS)."""
    try:
        from google.oauth2.credentials import Credentials
        from google.auth.transport.requests import Request
        from google_auth_oauthlib.flow import InstalledAppFlow
        from googleapiclient.discovery import build
    except ImportError:
        return []

    creds = None
    token_path = Path(GMAIL_TOKEN_JSON) if GMAIL_TOKEN_JSON else None
    creds_path = GMAIL_CREDENTIALS_JSON or os.getenv("GOOGLE_APPLICATION_CREDENTIALS")
    if token_path and token_path.exists():
        creds = Credentials.from_authorized_user_file(str(token_path), scopes=["https://www.googleapis.com/auth/gmail.readonly"])
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        elif creds_path and Path(creds_path).exists():
            flow = InstalledAppFlow.from_client_secrets_file(creds_path, scopes=["https://www.googleapis.com/auth/gmail.readonly"])
            creds = flow.run_local_server(port=0)
        else:
            return []
        if token_path:
            token_path.parent.mkdir(parents=True, exist_ok=True)
            token_path.write_text(creds.to_json())

    service = build("gmail", "v1", credentials=creds)
    label_name = BILLING_INBOX  # or resolve to label id
    results = service.users().messages().list(userId="me", maxResults=max_results, labelIds=["INBOX"]).execute()
    messages = results.get("messages", [])
    out = []
    for m in messages[:max_results]:
        mid = m.get("id")
        if since_message_id and mid == since_message_id:
            break
        msg = service.users().messages().get(userId="me", id=mid, format="full").execute()
        payload = msg.get("payload", {})
        headers = {h["name"].lower(): h["value"] for h in payload.get("headers", [])}
        from_email = _parse_address(headers.get("from", ""))
        to_email = _parse_address(headers.get("to", ""))
        subject = (headers.get("subject") or "").strip()
        date_header = headers.get("date")
        try:
            received_at = parsedate_to_datetime(date_header).isoformat() if date_header else ""
        except Exception:
            received_at = date_header or ""
        body_plain = ""
        body_html = ""
        if "body" in payload and payload["body"].get("data"):
            raw = base64.urlsafe_b64decode(payload["body"]["data"])
            body_plain = raw.decode("utf-8", errors="replace")
        for part in payload.get("parts", []):
            mime = part.get("mimeType", "")
            if part.get("body", {}).get("data"):
                raw = base64.urlsafe_b64decode(part["body"]["data"])
                decoded = raw.decode("utf-8", errors="replace")
                if mime == "text/plain":
                    body_plain = decoded
                elif mime == "text/html":
                    body_html = decoded
        out.append({
            "message_id": mid,
            "from_email": from_email,
            "to_email": to_email,
            "subject": subject,
            "body_plain": body_plain,
            "body_html": body_html or None,
            "received_at": received_at,
        })
    return out
