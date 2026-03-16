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
    Uses LLM when OPENAI_API_KEY is set; otherwise falls back to keyword matching.
    """
    body_snippet = (email_body or "")[:4000].strip()
    subject = (email_subject or "").strip()
    combined = f"Subject: {subject}\n\n{body_snippet}"

    if os.getenv("OPENAI_API_KEY") and OpenAI:
        return _classify_llm(combined)
    return _classify_keywords(combined)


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
    prompt = f"""You are a support operations classifier for a parking/billing support team. Classify the following customer email into exactly one category.

Categories (use one of these when it fits):
{categories_text}

If the email clearly fits one of the categories above, respond with: bucket, sub_type_id (from that category), confidence (0-1).

If the email is a new or rare type of issue that does NOT fit the list well, create a new category: set bucket to "G", sub_type_id to "G3", and add a key "custom_label" with a short descriptive name (e.g. "Equipment malfunction", "Valet billing dispute"). We will use this to add a new category for future tickets.

Customer email:
---
{text}
---

Respond with ONLY a JSON object (no markdown, no explanation). Examples:
Fits existing: {{"bucket": "A", "sub_type_id": "A1", "confidence": 0.95}}
New type: {{"bucket": "G", "sub_type_id": "G3", "custom_label": "Parking equipment malfunction", "confidence": 0.7}}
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
