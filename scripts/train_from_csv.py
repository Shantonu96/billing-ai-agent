"""
Load historical billing emails from the CSV into the learning store.

Reads: Billing Inbound Raw Data - 03_13_26 - Summary.csv
  Column B = Conversation ID
  Column D = Support Request Type (manually categorized by billing team)
  Column E = Email Subject
  Column F = Source Body (email body)

Maps each Support Request Type to our taxonomy (bucket + sub_type), then inserts
every row as a completed ticket in the learning store. The classifier and draft
generator will use these as reference examples going forward.

Usage:
  From Railway environment, call POST /api/train-from-csv
  Or locally: python scripts/train_from_csv.py

Options (env vars or args):
  CSV_PATH   – override the default CSV path
  DRY_RUN=1  – print what would be imported without writing to DB
"""
import csv
import os
import sys
from pathlib import Path
from datetime import datetime

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

try:
    from dotenv import load_dotenv
    load_dotenv(PROJECT_ROOT / ".env")
except ImportError:
    pass

# Map from Column D "Support Request Type" -> (bucket, sub_type_id)
SUPPORT_TYPE_MAP = {
    # Bucket A – Invoices & Payments
    "billing: invoice concern":             ("A", "A1"),
    "billing: remittance":                  ("A", "A2"),
    "billing: refund":                      ("A", "A4"),
    "billing: general inquiry":             ("A", "A5"),
    # Bucket B – Account & Billing Setup
    "billing: new tenant":                  ("B", "B1"),
    "billing: vendor set-up":               ("B", "B2"),
    "billing: credit reference":            ("B", "B3"),
    # Bucket C – Subscription & Pass Changes
    "billing: addition/subtraction":        ("C", "C1"),
    "parker: adding/removing monthly pass member": ("C", "C2"),
    "tenant: adding/removing monthly pass member": ("C", "C2"),
    "billing: cancellation":                ("C", "C3"),
    "billing: autopay":                     ("C", "C4"),
    "monthly: add/remove vehicle":          ("C", "C5"),
    # Bucket D – Parker / End-User
    "parker: monthly pass inquiry":         ("D", "D1"),
    "parker: charge inquiry/dispute":       ("D", "D2"),
    "parker: update plate information request": ("D", "D3"),
    "parker: update email address request": ("D", "D4"),
    "parker: update card information request": ("D", "D5"),
    "parker: receipt request":              ("D", "D6"),
    "parker: validation inquiry":           ("D", "D7"),
    "parker: general inquiry (non new parker)": ("D", "D1"),
    "parker: new parker inquiries":         ("D", "D1"),
    "parker: disabled monthly pass":        ("D", "D1"),
    # Bucket E – Tenant / B2B
    "tenant: portal login issue":           ("E", "E1"),
    "tenant: onboarding":                   ("E", "E2"),
    "tenant: report request":               ("E", "E3"),
    "tenant: general inquiry":              ("E", "E4"),
    "tenant: validation creation":          ("E", "E2"),
    "tenant: lane change for event":        ("E", "E4"),
    # Bucket F – Parking Operator & Property
    "parking operator: reports":            ("F", "F1"),
    "parking operator: general inquiry":    ("F", "F2"),
    "property management: incident report": ("F", "F3"),
    # Bucket G – Other
    "other: out of scope":                  ("G", "G1"),
    "no action: marketing email":           ("G", "G2"),
    "other: specify in notes":              ("G", "G3"),
    "other: nest violation":                ("G", "G3"),
}


def map_support_type(raw: str):
    """Return (bucket, sub_type_id) for a raw Column D value, or None if unrecognised."""
    key = raw.strip().lower()
    if not key:
        return None
    if key in SUPPORT_TYPE_MAP:
        return SUPPORT_TYPE_MAP[key]
    # Fuzzy partial match
    for k, v in SUPPORT_TYPE_MAP.items():
        if k in key or key in k:
            return v
    return None


def run(csv_path: Path = None, dry_run: bool = False) -> dict:
    from agent.learning_store import _ensure_db, add_pending, get_existing_message_ids, submit_final_reply
    import sqlite3
    from agent.config import DB_PATH

    csv_path = csv_path or (PROJECT_ROOT / "Billing Inbound Raw Data - 03_13_26 - Summary.csv")
    if not csv_path.exists():
        return {"ok": False, "error": f"CSV not found: {csv_path}"}

    _ensure_db()
    existing_ids = get_existing_message_ids()

    imported = 0
    skipped_no_category = 0
    skipped_duplicate = 0
    skipped_no_body = 0
    errors = 0
    row_num = 0

    with open(csv_path, "r", encoding="utf-8", errors="replace", newline="") as f:
        reader = csv.reader(f)
        for row in reader:
            row_num += 1
            if row_num <= 2:
                continue  # skip header rows

            # Columns: 0=empty, 1=ConversationID, 2=Created, 3=SupportType, 4=Subject, 5=Body
            if len(row) < 4:
                continue

            conv_id = (row[1] if len(row) > 1 else "").strip()
            created_at = (row[2] if len(row) > 2 else "").strip()
            support_type_raw = (row[3] if len(row) > 3 else "").strip()
            subject = (row[4] if len(row) > 4 else "").strip()
            body = (row[5] if len(row) > 5 else "").strip()

            # Skip if no category
            if not support_type_raw:
                skipped_no_category += 1
                continue

            # Skip if no body
            if not body and not subject:
                skipped_no_body += 1
                continue

            taxonomy = map_support_type(support_type_raw)
            if not taxonomy:
                skipped_no_category += 1
                continue
            bucket, sub_type_id = taxonomy

            # Build a stable message_id from the conversation ID
            message_id = f"csv:{conv_id}" if conv_id else f"csv:row{row_num}"
            if message_id in existing_ids:
                skipped_duplicate += 1
                continue

            if dry_run:
                print(f"  ROW {row_num}: [{sub_type_id}] {subject[:60]}")
                imported += 1
                continue

            try:
                ticket_id = add_pending(
                    message_id=message_id,
                    from_email="",
                    to_email="",
                    subject=subject,
                    body_plain=body,
                    body_html=None,
                    received_at=created_at or datetime.utcnow().isoformat() + "Z",
                    category_bucket=bucket,
                    category_sub_type=sub_type_id,
                    category_confidence=1.0,  # human-labelled = 100% confident
                    draft_body="",
                    source="csv_import",
                )
                # Mark completed immediately so it becomes a learning example
                # (no final_reply_body — used for category reference, not draft learning)
                conn = sqlite3.connect(DB_PATH)
                conn.execute(
                    "UPDATE tickets SET status = 'completed', final_reply_at = ? WHERE id = ?",
                    (datetime.utcnow().isoformat() + "Z", ticket_id),
                )
                conn.commit()
                conn.close()
                existing_ids.add(message_id)
                imported += 1
            except Exception as e:
                errors += 1

    return {
        "ok": True,
        "imported": imported,
        "skipped_duplicate": skipped_duplicate,
        "skipped_no_category": skipped_no_category,
        "skipped_no_body": skipped_no_body,
        "errors": errors,
        "total_rows_read": row_num - 2,
    }


if __name__ == "__main__":
    dry = os.getenv("DRY_RUN", "").strip().lower() in ("1", "true", "yes")
    csv_env = os.getenv("CSV_PATH", "").strip()
    csv_path = Path(csv_env) if csv_env else None
    if dry:
        print("DRY RUN — no data will be written.\n")
    result = run(csv_path=csv_path, dry_run=dry)
    print(result)
