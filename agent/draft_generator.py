"""Generate a reply draft from the playbook and (optionally) learned examples."""
import os

from agent.config import LEARNING_FEW_SHOT_COUNT
from agent.learning_store import get_learning_examples, get_resolution_notes_for_category
from agent.playbook_loader import get_playbook_snippet_for_category
from agent.solution_paths_loader import get_solution_path

try:
    from openai import OpenAI
except ImportError:
    OpenAI = None


# Clean, simple fallback drafts per category when no OpenAI key is set.
_FALLBACK_DRAFTS = {
    "A1": (
        "Thank you for reaching out.\n\n"
        "I've reviewed your account and will look into the invoice details for you. "
        "Could you please confirm the invoice number and the specific charge you have a question about? "
        "I'll follow up with a full breakdown shortly.\n\n"
        "Best regards,\nVend Park Billing Team"
    ),
    "A2": (
        "Thank you for sending over your remittance advice.\n\n"
        "We've received your payment notification and will apply it to the corresponding invoice. "
        "If you have any questions, feel free to reply to this email.\n\n"
        "Best regards,\nVend Park Billing Team"
    ),
    "A3": (
        "Thank you for reaching out.\n\n"
        "I'll review the invoice and process the necessary adjustment. "
        "Please allow 1–2 business days and I'll send you a revised invoice confirming the updated amount.\n\n"
        "Best regards,\nVend Park Billing Team"
    ),
    "A4": (
        "Thank you for reaching out.\n\n"
        "I've noted your refund request and will review the charge. "
        "Once confirmed, I'll process the refund and you'll receive a confirmation. "
        "Please allow [X] business days for it to appear on your account.\n\n"
        "Best regards,\nVend Park Billing Team"
    ),
    "A5": (
        "Thank you for reaching out.\n\n"
        "I'm looking into the charge you mentioned. "
        "Could you please provide the date, amount, and last 4 digits of the card so I can identify it quickly? "
        "I'll get back to you with details as soon as possible.\n\n"
        "Best regards,\nVend Park Billing Team"
    ),
    "B1": (
        "Thank you for reaching out.\n\n"
        "I'm happy to help get you set up. "
        "I'll send your portal login details to [email] shortly. "
        "You can access the billing portal at command.vendpark.io under Tenant Overview. "
        "Let me know if you have any questions during onboarding.\n\n"
        "Best regards,\nVend Park Billing Team"
    ),
    "B2": (
        "Thank you for reaching out.\n\n"
        "I'll take care of the vendor setup request. "
        "Please allow 1–2 business days for processing. "
        "I'll follow up once everything is confirmed on our end.\n\n"
        "Best regards,\nVend Park Billing Team"
    ),
    "C1": (
        "Thank you for reaching out.\n\n"
        "I've reviewed your account and will process the requested change. "
        "Once updated, I'll send you a revised invoice reflecting the correct number of passes and the adjusted amount.\n\n"
        "Best regards,\nVend Park Billing Team"
    ),
    "C2": (
        "Thank you for reaching out.\n\n"
        "I'll process the addition/removal you've requested. "
        "Please confirm the effective date and I'll send a revised invoice once the change is applied.\n\n"
        "Best regards,\nVend Park Billing Team"
    ),
    "C3": (
        "Thank you for letting us know.\n\n"
        "I've processed your cancellation effective [date]. "
        "You won't be charged for future periods. "
        "If you need parking again in the future, don't hesitate to reach out.\n\n"
        "Best regards,\nVend Park Billing Team"
    ),
    "C4": (
        "Thank you for reaching out.\n\n"
        "You can update your payment method and enable autopay through the Vend Park Command Center at "
        "command.vendpark.io → Tenant Overview → Payment methods. "
        "If you need access or run into any issues, reply and I'll assist you.\n\n"
        "Best regards,\nVend Park Billing Team"
    ),
    "D2": (
        "Thank you for reaching out.\n\n"
        "I've looked into your account. Your monthly pass is active. "
        "The charge you're seeing is for [reason — please fill in]. "
        "I'll [credit / resolve] this for you and follow up with confirmation.\n\n"
        "Our payment emails come from @vendpark.io or @stripe.com. "
        "If you're ever unsure, please reply directly to support@vendpark.io.\n\n"
        "Best regards,\nVend Park Billing Team"
    ),
}

_DEFAULT_FALLBACK = (
    "Thank you for reaching out.\n\n"
    "I've received your message and am looking into this for you. "
    "I'll follow up shortly with the information or next steps needed to resolve this.\n\n"
    "Best regards,\nVend Park Billing Team"
)


def generate_draft(
    email_subject: str,
    email_body: str,
    category_bucket: str,
    category_sub_type: str,
    use_learning: bool = True,
) -> str:
    """
    Generate a draft reply. When use_learning is True, inject past human-approved replies
    for this category as few-shot examples so the agent learns from sent replies.
    """
    body_snippet = (email_body or "")[:5000].strip()
    subject = (email_subject or "").strip()
    playbook_snippet = get_playbook_snippet_for_category(category_bucket, category_sub_type)
    learning_examples = []
    if use_learning:
        learning_examples = get_learning_examples(
            category_bucket,
            category_sub_type,
            limit=LEARNING_FEW_SHOT_COUNT,
        )

    solution_path = get_solution_path(category_bucket, category_sub_type)
    resolution_notes = get_resolution_notes_for_category(
        category_bucket, category_sub_type, limit=3
    ) if use_learning else []

    if os.getenv("OPENAI_API_KEY") and OpenAI:
        return _generate_llm(
            subject=subject,
            body=body_snippet,
            playbook_snippet=playbook_snippet,
            category_bucket=category_bucket,
            category_sub_type=category_sub_type,
            learning_examples=learning_examples,
            solution_path=solution_path,
            resolution_notes=resolution_notes,
        )
    return _generate_template(category_bucket=category_bucket, category_sub_type=category_sub_type)


def _generate_template(category_bucket: str, category_sub_type: str) -> str:
    """Clean fallback draft when no OpenAI API key is set. Uses category-specific templates."""
    return _FALLBACK_DRAFTS.get(category_sub_type) or _DEFAULT_FALLBACK


def _generate_llm(
    subject: str,
    body: str,
    playbook_snippet: str,
    category_bucket: str,
    category_sub_type: str,
    learning_examples: list,
    solution_path: dict = None,
    resolution_notes: list = None,
) -> str:
    """Use OpenAI to generate a draft, optionally with few-shot, solution path, and past resolution notes."""
    client = OpenAI()
    few_shot_block = ""
    if learning_examples:
        few_shot_block = "\n\nExamples of how we have replied to similar emails (use similar tone and structure when appropriate):\n"
        for i, ex in enumerate(learning_examples, 1):
            few_shot_block += f"\n--- Example {i} (customer email snippet) ---\n{(ex.get('body_plain') or '')[:400]}...\n--- Our reply ---\n{ex.get('final_reply_body') or ''}\n"

    path_block = ""
    if solution_path and (solution_path.get("steps") or solution_path.get("label")):
        path_block = "\n\nSuggested solution path for this category (agent will follow these steps; you may reference briefly in the reply if relevant):\n"
        path_block += solution_path.get("label", "") + "\n"
        for i, step in enumerate(solution_path.get("steps") or [], 1):
            path_block += f"  {i}. {step.get('tool', '')}: {step.get('action', '')}\n"

    notes_block = ""
    if resolution_notes:
        notes_block = "\n\nHow we solved similar cases (for context; reference only if it helps the reply):\n"
        for i, n in enumerate(resolution_notes[:3], 1):
            note = (n.get("resolution_notes") or "").strip()
            if note:
                notes_block += f"  - {note[:400]}{'...' if len(note) > 400 else ''}\n"

    system = f"""You are a helpful billing support agent for Vend Park (a parking management company). You write professional, concise email replies to customers. Follow these rules strictly:
- Write ONLY the email body — no subject line, no "From:", no markdown formatting, no bullet points with dashes, no headers.
- Use plain prose paragraphs only.
- Keep it under 150 words.
- Do not make up invoice numbers, amounts, or dates — use placeholders like [invoice #], [amount], [date] where the agent will fill in the real value.
- End with: Best regards,\\nVend Park Billing Team
{few_shot_block}{path_block}{notes_block}
Relevant playbook guidance (internal — do NOT include this text in the reply):
{playbook_snippet[:2000]}"""

    user = f"""Customer email:
Subject: {subject}

{body}

Write a clean, professional reply for category {category_bucket} / {category_sub_type}."""

    response = client.chat.completions.create(
        model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        temperature=0.3,
    )
    draft = (response.choices[0].message.content or "").strip()
    return draft
