"""Load playbook content for draft generator (from Billing_Solutions_Playbook.md)."""
from pathlib import Path

from agent.config import PLAYBOOK_PATH


def get_playbook_text() -> str:
    """Return full playbook markdown for context."""
    if not PLAYBOOK_PATH.exists():
        return ""
    return PLAYBOOK_PATH.read_text(encoding="utf-8", errors="replace")


def get_playbook_snippet_for_category(bucket: str, sub_type: str) -> str:
    """Return a short snippet of playbook relevant to this category (for prompt)."""
    full = get_playbook_text()
    # Find section that matches bucket/sub_type (e.g. "Bucket A", "A1", "Billing: Invoice")
    lines = full.split("\n")
    out = []
    in_section = False
    for i, line in enumerate(lines):
        if f"Bucket {bucket}" in line or f"**{sub_type}" in line or f"### {sub_type}" in line or (bucket == "A" and "Invoices & Payments" in line):
            in_section = True
        if in_section:
            out.append(line)
            if len(out) > 80 or (out and line.strip().startswith("## ") and len(out) > 10):
                break
    return "\n".join(out) if out else full[:3000]
