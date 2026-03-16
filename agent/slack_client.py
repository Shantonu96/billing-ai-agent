"""Slack: send message to channel (webhook or Bot), upload file if needed."""
import os
from typing import Any, Dict, List, Optional

import requests

SLACK_WEBHOOK_URL = os.getenv("SLACK_WEBHOOK_URL", "")
SLACK_BOT_TOKEN = os.getenv("SLACK_BOT_TOKEN", "")  # xoxb-... for files.upload / chat.postMessage
SLACK_DEFAULT_CHANNEL_ID = os.getenv("SLACK_CHANNEL_ID", "")  # channel ID for bot (e.g. C01234...)


def send_message(
    text: str,
    channel_webhook_url: Optional[str] = None,
    channel_id: Optional[str] = None,
    blocks: Optional[List[Dict[str, Any]]] = None,
) -> bool:
    """
    Send a text message to Slack.
    - If channel_webhook_url is set, use Incoming Webhook (no channel_id needed).
    - Else if SLACK_BOT_TOKEN and channel_id (or SLACK_CHANNEL_ID) are set, use chat.postMessage.
    """
    webhook = channel_webhook_url or SLACK_WEBHOOK_URL
    if webhook:
        payload = {"text": text}
        if blocks:
            payload["blocks"] = blocks
        resp = requests.post(webhook, json=payload, timeout=10)
        if resp.status_code != 200:
            return False
        return True
    token = SLACK_BOT_TOKEN
    ch = channel_id or SLACK_DEFAULT_CHANNEL_ID
    if not token or not ch:
        return False
    payload = {"channel": ch, "text": text}
    if blocks:
        payload["blocks"] = blocks
    resp = requests.post(
        "https://slack.com/api/chat.postMessage",
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        json=payload,
        timeout=10,
    )
    if not resp.ok or not resp.json().get("ok"):
        return False
    return True


def upload_file(
    content: bytes,
    filename: str,
    channel_id: Optional[str] = None,
    initial_comment: Optional[str] = None,
) -> bool:
    """Upload a file to a Slack channel. Requires SLACK_BOT_TOKEN and channel (or SLACK_CHANNEL_ID)."""
    token = SLACK_BOT_TOKEN
    ch = channel_id or SLACK_DEFAULT_CHANNEL_ID
    if not token or not ch:
        return False
    payload = {
        "channels": ch,
        "filename": filename,
        "initial_comment": initial_comment or "Billing remittance",
    }
    files = {"file": (filename, content)}
    resp = requests.post(
        "https://slack.com/api/files.upload",
        headers={"Authorization": f"Bearer {token}"},
        data=payload,
        files=files,
        timeout=30,
    )
    if not resp.ok or not resp.json().get("ok"):
        return False
    return True


def send_remittance_to_slack(
    email_body: str,
    attachment_content: Optional[bytes] = None,
    attachment_filename: Optional[str] = None,
    channel_webhook_url: Optional[str] = None,
    channel_id: Optional[str] = None,
) -> bool:
    """
    For remittance rule: send attachment to Slack if present, otherwise send copy of email body.
    """
    if attachment_content and attachment_filename and (SLACK_BOT_TOKEN or SLACK_DEFAULT_CHANNEL_ID or channel_id):
        ok = upload_file(
            attachment_content,
            attachment_filename,
            channel_id=channel_id,
            initial_comment="Billing remittance (auto-forwarded)",
        )
        if ok:
            return True
    # Fallback: send body as message (webhook or chat.postMessage)
    text = email_body.strip() if email_body else "(No body)"
    if len(text) > 3500:
        text = text[:3500] + "\n… (truncated)"
    return send_message(
        f"*Billing remittance*\n\n{text}",
        channel_webhook_url=channel_webhook_url,
        channel_id=channel_id,
    )
