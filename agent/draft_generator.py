"""Generate a reply draft from the playbook and (optionally) learned examples."""
import os

from agent.config import LEARNING_FEW_SHOT_COUNT
from agent.learning_store import get_learning_examples, get_resolution_notes_for_category
from agent.playbook_loader import get_playbook_snippet_for_category, get_playbook_text
from agent.solution_paths_loader import get_solution_path

try:
    from openai import OpenAI
except ImportError:
    OpenAI = None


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
    return _generate_template(
        category_bucket=category_bucket,
        category_sub_type=category_sub_type,
        playbook_snippet=playbook_snippet,
    )


def _generate_template(
    category_bucket: str,
    category_sub_type: str,
    playbook_snippet: str,
) -> str:
    """Fallback: return a short template when no API key."""
    return f"""Thank you for reaching out.

[Review the playbook and customize this reply for: {category_bucket} / {category_sub_type}]

Relevant guidance:
{playbook_snippet[:500]}

Best regards,
Vend Park Billing Team"""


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

    system = f"""You are a helpful billing support agent for Vend Park (parking management / invoicing). You write professional, concise email replies. Use the playbook below to stay on-message. Do not make up invoice numbers, amounts, or dates—use placeholders like [invoice #], [amount], [date] when the customer must provide them or when the agent will fill them in later.
{few_shot_block}{path_block}{notes_block}
Relevant playbook excerpt:
{playbook_snippet[:3500]}"""

    user = f"""Customer email:
Subject: {subject}

{body}

Generate a single email reply body (no subject line, no "From:") that we can send back to this customer. Match the category: {category_bucket} / {category_sub_type}. Keep it professional and under 250 words. Use placeholders like [invoice #] or [email] where the agent needs to fill in details."""

    response = client.chat.completions.create(
        model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        temperature=0.4,
    )
    draft = (response.choices[0].message.content or "").strip()
    return draft
