"""Billing issue taxonomy: buckets and sub-types for classification. Includes custom categories added by the agent."""
from typing import List, Optional

# Import lazily to avoid circular import at module load (learning_store is used in list_all_categories / get_sub_type)
def _get_custom_categories():
    from agent.learning_store import get_custom_categories
    return get_custom_categories()

def _get_custom_category(bucket: str, sub_type_id: str):
    from agent.learning_store import get_custom_category
    return get_custom_category(bucket, sub_type_id)

# Buckets (A–G) and their display names
BUCKETS = {
    "A": "Invoices & Payments",
    "B": "Account & Billing Setup",
    "C": "Subscription & Pass Changes",
    "D": "Parker / End-User",
    "E": "Tenant / B2B",
    "F": "Parking Operator & Property",
    "G": "Other & Unclassified",
}

# Sub-types per bucket (used by classifier and draft generator)
SUB_TYPES: dict[str, List[dict]] = {
    "A": [
        {"id": "A1", "name": "Invoice concern / question", "keywords": "details, duplicate, revise, PDF, link expired, not received, billing contact, Command Center, PO, service fee"},
        {"id": "A2", "name": "Remittance / payment notice", "keywords": "remittance, ACH payment, we paid, payment has been made"},
        {"id": "A3", "name": "Invoice adjustment / revision", "keywords": "revised invoice, adjust, remove charge, credit"},
        {"id": "A4", "name": "Refund", "keywords": "refund"},
        {"id": "A5", "name": "General billing inquiry", "keywords": "unknown charge, what is this charge"},
    ],
    "B": [
        {"id": "B1", "name": "New tenant onboarding", "keywords": "W-9, W9, portal login, never received portal"},
        {"id": "B2", "name": "Vendor / payer setup", "keywords": "PaymentWorks, vendor registration, ACH, wet signature, WET signed"},
        {"id": "B3", "name": "Credit / reference", "keywords": "credit reference"},
    ],
    "C": [
        {"id": "C1", "name": "Add/remove pass (account-level)", "keywords": "add parking, remove pass, revised invoice, addition subtraction"},
        {"id": "C2", "name": "Add/remove monthly pass member", "keywords": "add vehicle, add parker, add monthly pass, remove parker"},
        {"id": "C3", "name": "Cancellation", "keywords": "cancel, will not renew, do not charge"},
        {"id": "C4", "name": "Autopay", "keywords": "autopay, update credit card, update card, payment method"},
        {"id": "C5", "name": "Monthly add/remove vehicle", "keywords": "add remove vehicle"},
    ],
    "D": [
        {"id": "D1", "name": "Monthly pass inquiry", "keywords": "monthly rate, military discount, price change, access card"},
        {"id": "D2", "name": "Charge inquiry / dispute", "keywords": "charged but monthly, wrong charge, dispute, spam"},
        {"id": "D3", "name": "Update plate", "keywords": "update plate, license plate"},
        {"id": "D4", "name": "Update email", "keywords": "change email, invoices to"},
        {"id": "D5", "name": "Update card", "keywords": "update card"},
        {"id": "D6", "name": "Receipt request", "keywords": "receipt"},
        {"id": "D7", "name": "Validation inquiry", "keywords": "validation amount, how was"},
    ],
    "E": [
        {"id": "E1", "name": "Portal login", "keywords": "reset password, re-issue link, expired link"},
        {"id": "E2", "name": "Onboarding", "keywords": "QR validation code, process summary"},
        {"id": "E3", "name": "Report request", "keywords": "report, list of parkers, validation report"},
        {"id": "E4", "name": "General inquiry", "keywords": "general inquiry"},
    ],
    "F": [
        {"id": "F1", "name": "Reports", "keywords": "data report, validation report"},
        {"id": "F2", "name": "General inquiry", "keywords": "operator inquiry"},
        {"id": "F3", "name": "Incident report", "keywords": "gate damage, incident"},
    ],
    "G": [
        {"id": "G1", "name": "Out of scope", "keywords": "out of scope"},
        {"id": "G2", "name": "No action", "keywords": "marketing, no support required"},
        {"id": "G3", "name": "Specify in notes", "keywords": ""},
    ],
}


def get_sub_type(bucket: str, sub_type_id: str) -> Optional[dict]:
    """Return sub-type dict for bucket + id (static taxonomy first, then custom categories)."""
    for st in SUB_TYPES.get(bucket, []):
        if st["id"] == sub_type_id:
            return st
    custom = _get_custom_category(bucket, sub_type_id)
    if custom:
        return {"id": custom["sub_type_id"], "name": custom["sub_type_name"], "keywords": custom.get("description") or ""}
    return None


def list_all_categories(include_custom: bool = True) -> List[dict]:
    """Flat list of {bucket, bucket_name, sub_type_id, sub_type_name} for prompts. Merges static taxonomy with custom categories."""
    out = []
    seen = set()
    for bucket, name in BUCKETS.items():
        for st in SUB_TYPES.get(bucket, []):
            key = (bucket, st["id"])
            if key not in seen:
                seen.add(key)
                out.append({
                    "bucket": bucket,
                    "bucket_name": name,
                    "sub_type_id": st["id"],
                    "sub_type_name": st["name"],
                })
    if include_custom:
        for c in _get_custom_categories():
            key = (c["bucket"], c["sub_type_id"])
            if key not in seen:
                seen.add(key)
                out.append({
                    "bucket": c["bucket"],
                    "bucket_name": BUCKETS.get(c["bucket"], "Other & Unclassified"),
                    "sub_type_id": c["sub_type_id"],
                    "sub_type_name": c["sub_type_name"],
                })
    return out
