"""
Fill blank cells in Column D (Support Request Type) using the billing classifier.
Reads: Billing Inbound Raw Data - 03_13_26 - Summary.csv
Writes: Billing Inbound Raw Data - Column D Filled.csv (and optionally .xlsx if openpyxl is available).

Usage (from project root):
  python scripts/fill_column_d.py
  # Or with venv: . venv/bin/activate && python scripts/fill_column_d.py
"""
import csv
import os
import sys
from pathlib import Path

# Project root
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

# Load .env
try:
    from dotenv import load_dotenv
    load_dotenv(PROJECT_ROOT / ".env")
except ImportError:
    pass

from agent.classifier import classify

# Map classifier output (bucket, sub_type) -> exact "Support Request Type" label for Column D
LABEL_MAP = {
    "A1": "Billing: Invoice Concern",
    "A2": "Billing: Remittance",
    "A3": "Billing: Invoice Concern",
    "A4": "Billing: Refund",
    "A5": "Billing: General Inquiry",
    "B1": "Billing: New Tenant",
    "B2": "Billing: Vendor Set-up",
    "B3": "Billing: Credit Reference",
    "C1": "Billing: Addition/Subtraction",
    "C2": "Parker: Adding/Removing Monthly Pass Member",
    "C3": "Billing: Cancellation",
    "C4": "Billing: Autopay",
    "C5": "Monthly: Add/Remove Vehicle",
    "D1": "Parker: Monthly Pass Inquiry",
    "D2": "Parker: Charge Inquiry/Dispute",
    "D3": "Parker: Update Plate Information Request",
    "D4": "Parker: Update Email Address Request",
    "D5": "Parker: Update Card Information Request",
    "D6": "Parker: Receipt Request",
    "D7": "Parker: Validation Inquiry",
    "D8": "Parker: General Inquiry (Non new parker)",
    "D9": "Parker: New Parker Inquiries",
    "D10": "Parker: Disabled Monthly Pass",
    "E1": "Tenant: Portal Login Issue",
    "E2": "Tenant: Onboarding",
    "E3": "Tenant: Report Request",
    "E4": "Tenant: General Inquiry",
    "E5": "Tenant: Validation Creation",
    "E6": "Tenant: Lane Change For Event",
    "F1": "Parking Operator: Reports",
    "F2": "Parking Operator: General Inquiry",
    "F3": "Property Management: Incident Report",
    "G1": "Other: Out of Scope",
    "G2": "No action: Marketing Email",
    "G3": "Other: Specify in notes",
    "G4": "Other: Nest Violation",
}


def get_label(bucket: str, sub_type: str) -> str:
    # sub_type is already e.g. A1, A2, B1
    return LABEL_MAP.get(sub_type, "Billing: Invoice Concern")


def main():
    input_path = PROJECT_ROOT / "Billing Inbound Raw Data - 03_13_26 - Summary.csv"
    output_csv = PROJECT_ROOT / "Billing Inbound Raw Data - Column D Filled.csv"

    if not input_path.exists():
        print(f"Input file not found: {input_path}")
        sys.exit(1)

    # Column indices: 0=empty, 1=Conversation ID, 2=Created, 3=Support Request Type, 4=Email Subject, 5=Source Body
    COL_SUPPORT_TYPE = 3
    COL_SUBJECT = 4
    COL_BODY = 5

    filled = 0
    skipped = 0
    total_rows = 0

    with open(input_path, "r", encoding="utf-8", errors="replace", newline="") as f_in:
        with open(output_csv, "w", encoding="utf-8", newline="", errors="replace") as f_out:
            reader = csv.reader(f_in)
            writer = csv.writer(f_out)
            for row in reader:
                total_rows += 1
                if total_rows <= 2:
                    # Header rows: write as-is
                    writer.writerow(row)
                    continue
                if len(row) <= COL_SUPPORT_TYPE:
                    writer.writerow(row)
                    continue
                current = (row[COL_SUPPORT_TYPE] or "").strip()
                if current:
                    skipped += 1
                    writer.writerow(row)
                    continue
                subject = (row[COL_SUBJECT] if len(row) > COL_SUBJECT else "") or ""
                body = (row[COL_BODY] if len(row) > COL_BODY else "") or ""
                body_snippet = body[:5000]  # limit for classifier
                try:
                    result = classify(subject, body_snippet)
                    label = get_label(result["bucket"], result["sub_type"])
                    row[COL_SUPPORT_TYPE] = label
                    filled += 1
                except Exception as e:
                    row[COL_SUPPORT_TYPE] = "Billing: Invoice Concern"  # safe default
                    filled += 1
                writer.writerow(row)
                if filled % 50 == 0 and filled > 0:
                    print(f"  Filled {filled} rows so far...")

    print(f"Done. Total data rows: {total_rows - 2}, already had type: {skipped}, filled: {filled}")
    print(f"Output CSV: {output_csv}")

    # Optional: write Excel if openpyxl available
    try:
        import openpyxl
        from openpyxl.utils import get_column_letter
        output_xlsx = PROJECT_ROOT / "Billing Inbound Raw Data - Column D Filled.xlsx"
        wb = openpyxl.Workbook()
        ws = wb.active
        with open(output_csv, "r", encoding="utf-8", errors="replace") as f:
            for r_idx, row in enumerate(csv.reader(f), 1):
                for c_idx, val in enumerate(row, 1):
                    ws.cell(row=r_idx, column=c_idx, value=val)
        wb.save(output_xlsx)
        print(f"Output Excel: {output_xlsx}")
    except ImportError:
        print("Tip: Install openpyxl (pip install openpyxl) to also generate .xlsx. You can open the CSV in Excel and Save As .xlsx.")


if __name__ == "__main__":
    main()
