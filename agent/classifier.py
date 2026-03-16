"""Classify incoming email into billing taxonomy (bucket + sub-type) using LLM. Can add new categories when the email doesn't fit existing ones."""
import json
import os
import re
from typing import Optional

from agent.taxonomy import BUCKETS, list_all_categories

# Optional OpenAI; fail gracefully if not installed
try:
    from openai import OpenAI
except ImportError:
    OpenAI = None


def classify(email_subject: str, email_body: str) -> dict:
    """
    Return { "bucket": "A", "sub_type": "A1", "bucket_name": "...", "sub_type_name": "...", "confidence": 0.95 }.
    Runs a fast pre-check for high-confidence patterns (e.g. remittance) before calling the LLM.
    """
    body_snippet = (email_body or "")[:4000].strip()
    subject = (email_subject or "").strip()
    combined = f"Subject: {subject}\n\n{body_snippet}"

    # Pre-check: catch remittance / payment notifications before calling LLM
    pre = _pre_classify(subject, body_snippet)
    if pre:
        return pre

    if os.getenv("OPENAI_API_KEY") and OpenAI:
        return _classify_llm(combined)
    return _classify_keywords(combined)


# Strong signals that identify a category with high confidence before calling LLM.
# Each entry: (subject_phrases, body_phrases, require_both, bucket, sub_type_id, sub_type_name)
_PRE_RULES = [
    # A2 Remittance — subject signals (very high confidence)
    {
        "subject_any": [
            "ach payment sent", "ach notification", "ach payment notification",
            "remittance advice", "remittance notification", "payment remittance",
            "eft notification", "eft payment", "wire transfer notification",
            "payment has been sent", "payment sent", "payment notification",
            "funds transfer", "check payment", "check remittance",
        ],
        "body_any": [],
        "require_both": False,
        "bucket": "A", "sub_type_id": "A2", "sub_type_name": "Remittance / payment notice",
    },
    # A2 Remittance — body signals (need subject to NOT be a question)
    {
        "subject_any": [],
        "body_any": [
            "funds listed below will be available",
            "settlement date",
            "ach vendor payment details",
            "ach payment total",
            "payment has been processed and should be received",
            "payment remittance details",
            "please do not reply to this email",  # automated payment notification
        ],
        "require_both": False,
        "bucket": "A", "sub_type_id": "A2", "sub_type_name": "Remittance / payment notice",
    },
]


def _pre_classify(subject: str, body: str) -> Optional[dict]:
    """
    Fast rule-based pre-classifier. Returns a classification dict if a high-confidence
    pattern is matched, or None to fall through to the LLM.
    """
    subject_lower = subject.lower()
    body_lower = body.lower()

    for rule in _PRE_RULES:
        subject_hit = any(p in subject_lower for p in rule.get("subject_any") or [])
        body_hit = any(p in body_lower for p in rule.get("body_any") or [])
        match = subject_hit or body_hit if not rule.get("require_both") else (subject_hit and body_hit)
        if match:
            return {
                "bucket": rule["bucket"],
                "sub_type": rule["sub_type_id"],
                "bucket_name": BUCKETS.get(rule["bucket"], ""),
                "sub_type_name": rule["sub_type_name"],
                "confidence": 0.97,
            }
    return None


def _classify_keywords(text: str) -> dict:
    """Keyword-based fallback using taxonomy hints."""
    text_lower = text.lower()
    from agent.taxonomy import SUB_TYPES

    for bucket, name in BUCKETS.items():
        for st in SUB_TYPES.get(bucket, []):
            kw = (st.get("keywords") or "").lower()
            if not kw:
                continue
            for word in kw.split(","):
                word = word.strip()
                if len(word) >= 4 and word in text_lower:
                    return {
                        "bucket": bucket,
                        "sub_type": st["id"],
                        "bucket_name": name,
                        "sub_type_name": st["name"],
                        "confidence": 0.7,
                    }
    return {
        "bucket": "A",
        "sub_type": "A1",
        "bucket_name": BUCKETS["A"],
        "sub_type_name": "Invoice concern / question",
        "confidence": 0.5,
    }


def _slug_for_custom_label(label: str) -> str:
    """Turn a custom category label into a short id (e.g. 'Equipment malfunction' -> 'equipment-malfunction')."""
    if not (label or "").strip():
        return "other"
    s = re.sub(r"[^a-z0-9]+", "-", (label or "").lower().strip()).strip("-")
    return (s[:50] if s else "other")


def _classify_llm(text: str) -> dict:
    """Use OpenAI to classify into taxonomy. If the email doesn't fit, the model can suggest a new category (custom_label); we persist it and use it."""
    client = OpenAI()
    categories = list_all_categories()
    categories_text = "\n".join(
        f"- Bucket {c['bucket']} ({c['bucket_name']}): {c['sub_type_id']} = {c['sub_type_name']}"
        for c in categories
    )
    prompt = f"""You are a support operations classifier for a parking/billing support team (Vend Park). Classify the following email into exactly one category.

Categories:
{categories_text}

Key distinctions to get right:
- A2 (Remittance): The sender is NOTIFYING us that they already sent/processed a payment (ACH, wire, check). Subject often contains "ACH Payment Sent", "Remittance Advice", "Payment Notification". Body says "payment has been processed", "payment was sent", "remittance details". They are NOT asking a question — they are informing us. Use A2 for these.
- A1 (Invoice concern): The customer has a QUESTION, CONCERN, or REQUEST about an invoice (e.g. "what is this charge?", "can you resend the PDF?", "this looks like a duplicate"). They want something from us.
- C1/C2 (Add/remove pass): Someone wants to add or remove a monthly pass member or vehicle from their account.
- C3 (Cancellation): They want to cancel parking entirely or not renew.
- A3 (Invoice adjustment): They want us to change or correct an invoice amount.

If the email fits one of the categories above, respond with: bucket, sub_type_id, confidence (0-1).

If it is a genuinely new type that does NOT fit, set bucket to "G", sub_type_id to "G3", and add "custom_label" with a short name.

Email to classify:
---
{text}
---

Respond with ONLY a JSON object (no markdown, no explanation). Examples:
{{"bucket": "A", "sub_type_id": "A2", "confidence": 0.97}}
{{"bucket": "C", "sub_type_id": "C1", "confidence": 0.91}}
{{"bucket": "G", "sub_type_id": "G3", "custom_label": "Gate damage report", "confidence": 0.75}}
"""
    response = client.chat.completions.create(
        model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
        messages=[{"role": "user", "content": prompt}],
        temperature=0.1,
    )
    content = (response.choices[0].message.content or "").strip()
    if "```" in content:
        content = content.split("```")[1].replace("json", "").strip()
    try:
        data = json.loads(content)
        bucket = str(data.get("bucket", "A")).upper()[:1]
        sub_type_id = str(data.get("sub_type_id", "A1")).strip()
        confidence = float(data.get("confidence", 0.8))
        custom_label = (data.get("custom_label") or "").strip()
    except Exception:
        bucket, sub_type_id, confidence, custom_label = "A", "A1", 0.5, ""

    # If the model suggested a new category, persist it and use it
    if custom_label and bucket == "G" and sub_type_id == "G3":
        from agent.learning_store import add_custom_category
        custom_id = "G3-" + _slug_for_custom_label(custom_label)
        add_custom_category("G", custom_id, custom_label)
        sub_type_id = custom_id
        sub_type_name = custom_label
    else:
        from agent.taxonomy import get_sub_type
        st = get_sub_type(bucket, sub_type_id)
        sub_type_name = st["name"] if st else sub_type_id

    return {
        "bucket": bucket,
        "sub_type": sub_type_id,
        "bucket_name": BUCKETS.get(bucket, "Other & Unclassified"),
        "sub_type_name": sub_type_name,
        "confidence": min(1.0, max(0, confidence)),
    }
