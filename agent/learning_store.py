"""SQLite store for pending drafts and learned replies (for continuous learning)."""
import json
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any, List, Optional

from agent.config import DB_PATH, DATA_DIR


def _ensure_db():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS tickets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            message_id TEXT UNIQUE,
            from_email TEXT,
            to_email TEXT,
            subject TEXT,
            body_plain TEXT,
            body_html TEXT,
            received_at TEXT,
            category_bucket TEXT,
            category_sub_type TEXT,
            category_confidence REAL,
            draft_body TEXT,
            draft_created_at TEXT,
            final_reply_body TEXT,
            final_reply_at TEXT,
            status TEXT DEFAULT 'pending',
            created_at TEXT,
            updated_at TEXT
        );
        CREATE INDEX IF NOT EXISTS idx_tickets_status ON tickets(status);
        CREATE INDEX IF NOT EXISTS idx_tickets_bucket ON tickets(category_bucket);
        CREATE INDEX IF NOT EXISTS idx_tickets_created ON tickets(created_at DESC);
    """)
    cur = conn.execute("PRAGMA table_info(tickets)")
    cols = {row[1] for row in cur.fetchall()}
    if "source" not in cols:
        conn.execute("ALTER TABLE tickets ADD COLUMN source TEXT DEFAULT 'email'")
    if "intercom_conversation_id" not in cols:
        conn.execute("ALTER TABLE tickets ADD COLUMN intercom_conversation_id TEXT")
    if "assigned_to" not in cols:
        conn.execute("ALTER TABLE tickets ADD COLUMN assigned_to TEXT")
    if "resolution_notes" not in cols:
        conn.execute("ALTER TABLE tickets ADD COLUMN resolution_notes TEXT")
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS learning_embeddings (
            ticket_id INTEGER PRIMARY KEY,
            embedding_json TEXT,
            FOREIGN KEY (ticket_id) REFERENCES tickets(id)
        );
        CREATE TABLE IF NOT EXISTS custom_categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            bucket TEXT NOT NULL,
            sub_type_id TEXT NOT NULL,
            sub_type_name TEXT NOT NULL,
            description TEXT,
            created_at TEXT,
            UNIQUE(bucket, sub_type_id)
        );
        CREATE INDEX IF NOT EXISTS idx_custom_cat_bucket ON custom_categories(bucket);
    """)
    conn.commit()
    conn.close()


def add_custom_category(
    bucket: str,
    sub_type_id: str,
    sub_type_name: str,
    description: Optional[str] = None,
) -> str:
    """
    Add or get a custom category (created by the agent when a new issue type is seen).
    Returns the sub_type_id to use (existing or newly created).
    """
    _ensure_db()
    now = datetime.utcnow().isoformat() + "Z"
    conn = sqlite3.connect(DB_PATH)
    try:
        conn.execute(
            """INSERT INTO custom_categories (bucket, sub_type_id, sub_type_name, description, created_at)
               VALUES (?, ?, ?, ?, ?)
               ON CONFLICT(bucket, sub_type_id) DO UPDATE SET sub_type_name = excluded.sub_type_name,
               description = COALESCE(excluded.description, description)""",
            (bucket.strip(), sub_type_id.strip(), (sub_type_name or "").strip(), description, now),
        )
        conn.commit()
        return sub_type_id.strip()
    finally:
        conn.close()


def get_custom_categories() -> List[dict]:
    """Return all custom categories: [{ bucket, sub_type_id, sub_type_name, description }]."""
    _ensure_db()
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    rows = conn.execute(
        "SELECT bucket, sub_type_id, sub_type_name, description FROM custom_categories ORDER BY bucket, sub_type_id"
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_custom_category(bucket: str, sub_type_id: str) -> Optional[dict]:
    """Return one custom category by bucket + sub_type_id, or None."""
    _ensure_db()
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    row = conn.execute(
        "SELECT bucket, sub_type_id, sub_type_name, description FROM custom_categories WHERE bucket = ? AND sub_type_id = ?",
        (bucket.strip(), sub_type_id.strip()),
    ).fetchone()
    conn.close()
    return dict(row) if row else None


def add_pending(
    message_id: str,
    from_email: str,
    to_email: str,
    subject: str,
    body_plain: str,
    body_html: Optional[str],
    received_at: str,
    category_bucket: str,
    category_sub_type: str,
    category_confidence: float,
    draft_body: str,
    source: str = "email",
    intercom_conversation_id: Optional[str] = None,
) -> int:
    """Insert a new pending ticket (after classify + draft). Returns ticket id."""
    _ensure_db()
    now = datetime.utcnow().isoformat() + "Z"
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.execute(
            """INSERT INTO tickets (
                message_id, from_email, to_email, subject, body_plain, body_html,
                received_at, category_bucket, category_sub_type, category_confidence,
                draft_body, draft_created_at, status, created_at, updated_at,
                source, intercom_conversation_id
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending', ?, ?, ?, ?)""",
            (
                message_id,
                from_email,
                to_email or "",
                subject or "",
                body_plain or "",
                body_html or "",
                received_at,
                category_bucket,
                category_sub_type,
                category_confidence,
                draft_body,
                now,
                now,
                now,
                source,
                intercom_conversation_id,
            ),
        )
        conn.commit()
        return cur.lastrowid
    finally:
        conn.close()


def add_learning_from_intercom(
    conversation_id: str,
    part_id: str,
    customer_body: str,
    subject: str,
    category_bucket: str,
    category_sub_type: str,
    admin_reply: str,
    from_email: str = "",
    received_at: Optional[str] = None,
) -> int:
    """Store a learned pair from Intercom (customer message + agent reply). Used by sync."""
    _ensure_db()
    now = datetime.utcnow().isoformat() + "Z"
    message_id = f"intercom:{conversation_id}:{part_id}"
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.execute(
            """INSERT INTO tickets (
                message_id, from_email, to_email, subject, body_plain, body_html,
                received_at, category_bucket, category_sub_type, category_confidence,
                draft_body, draft_created_at, final_reply_body, final_reply_at, status, created_at, updated_at,
                source, intercom_conversation_id
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'completed', ?, ?, 'intercom', ?)""",
            (
                message_id,
                from_email,
                "",
                subject or "",
                customer_body or "",
                "",
                received_at or now,
                category_bucket,
                category_sub_type,
                1.0,
                admin_reply[:500] if admin_reply else "",
                now,
                admin_reply,
                now,
                now,
                now,
                conversation_id,
            ),
        )
        conn.commit()
        return cur.lastrowid
    finally:
        conn.close()


def get_ticket_by_intercom_conversation(conversation_id: str) -> Optional[dict]:
    """Return pending ticket for this Intercom conversation, if any."""
    _ensure_db()
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    row = conn.execute(
        "SELECT * FROM tickets WHERE intercom_conversation_id = ? AND status = 'pending' LIMIT 1",
        (conversation_id,),
    ).fetchone()
    conn.close()
    return dict(row) if row else None


def get_synced_intercom_ids() -> set:
    """Return set of intercom conversation ids we've already synced (for learning)."""
    _ensure_db()
    conn = sqlite3.connect(DB_PATH)
    rows = conn.execute(
        "SELECT DISTINCT intercom_conversation_id FROM tickets WHERE source = 'intercom' AND intercom_conversation_id IS NOT NULL"
    ).fetchall()
    conn.close()
    return {r[0] for r in rows if r[0]}


def get_pending(limit: int = 50, assigned_to: Optional[str] = None) -> List[dict]:
    """Return pending tickets. If assigned_to is set, filter by it ('__unassigned__' = null)."""
    _ensure_db()
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    if assigned_to == "__unassigned__":
        rows = conn.execute(
            """SELECT id, message_id, from_email, subject, body_plain, category_bucket,
                      category_sub_type, draft_body, received_at, created_at, assigned_to
               FROM tickets WHERE status = 'pending' AND (assigned_to IS NULL OR assigned_to = '')
               ORDER BY created_at DESC LIMIT ?""",
            (limit,),
        ).fetchall()
    elif assigned_to:
        rows = conn.execute(
            """SELECT id, message_id, from_email, subject, body_plain, category_bucket,
                      category_sub_type, draft_body, received_at, created_at, assigned_to
               FROM tickets WHERE status = 'pending' AND assigned_to = ?
               ORDER BY created_at DESC LIMIT ?""",
            (assigned_to, limit),
        ).fetchall()
    else:
        rows = conn.execute(
            """SELECT id, message_id, from_email, subject, body_plain, category_bucket,
                      category_sub_type, draft_body, received_at, created_at, assigned_to
               FROM tickets WHERE status = 'pending' ORDER BY created_at DESC LIMIT ?""",
            (limit,),
        ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def set_assigned_to(ticket_id: int, assigned_to: Optional[str]) -> bool:
    """Assign a ticket to a team member (or clear with None/empty)."""
    _ensure_db()
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.execute(
            "UPDATE tickets SET assigned_to = ?, updated_at = ? WHERE id = ? AND status = 'pending'",
            (assigned_to or None, datetime.utcnow().isoformat() + "Z", ticket_id),
        )
        conn.commit()
        return cur.rowcount > 0
    finally:
        conn.close()


def get_ticket(ticket_id: int) -> Optional[dict]:
    """Get a single ticket by id."""
    _ensure_db()
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    row = conn.execute("SELECT * FROM tickets WHERE id = ?", (ticket_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def submit_final_reply(
    ticket_id: int,
    final_reply_body: str,
    resolution_notes: Optional[str] = None,
) -> bool:
    """Store the human-approved reply and optional resolution notes; mark ticket as completed. Used for learning."""
    _ensure_db()
    now = datetime.utcnow().isoformat() + "Z"
    notes = (resolution_notes or "").strip() or None
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.execute(
            """UPDATE tickets SET final_reply_body = ?, final_reply_at = ?, status = 'completed', updated_at = ?,
             resolution_notes = ?
             WHERE id = ? AND status = 'pending'""",
            (final_reply_body, now, now, notes, ticket_id),
        )
        conn.commit()
        return cur.rowcount > 0
    finally:
        conn.close()


def get_resolution_notes_for_category(
    category_bucket: str,
    category_sub_type: Optional[str] = None,
    limit: int = 5,
) -> List[dict]:
    """Return recent resolution_notes for this category (for draft context / how we solved similar cases)."""
    _ensure_db()
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    if category_sub_type:
        rows = conn.execute(
            """SELECT resolution_notes, body_plain, final_reply_at
               FROM tickets WHERE status = 'completed' AND category_bucket = ? AND category_sub_type = ?
               AND resolution_notes IS NOT NULL AND resolution_notes != ''
               ORDER BY final_reply_at DESC LIMIT ?""",
            (category_bucket, category_sub_type, limit),
        ).fetchall()
    else:
        rows = conn.execute(
            """SELECT resolution_notes, body_plain, final_reply_at
               FROM tickets WHERE status = 'completed' AND category_bucket = ?
               AND resolution_notes IS NOT NULL AND resolution_notes != ''
               ORDER BY final_reply_at DESC LIMIT ?""",
            (category_bucket, limit),
        ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_learning_examples(
    category_bucket: str,
    category_sub_type: Optional[str] = None,
    limit: int = 5,
) -> List[dict]:
    """Return completed tickets with final replies for this category (for few-shot draft generation)."""
    _ensure_db()
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    if category_sub_type:
        rows = conn.execute(
            """SELECT body_plain, draft_body, final_reply_body, category_sub_type
               FROM tickets WHERE status = 'completed' AND category_bucket = ? AND category_sub_type = ?
               AND final_reply_body IS NOT NULL AND final_reply_body != ''
               ORDER BY final_reply_at DESC LIMIT ?""",
            (category_bucket, category_sub_type, limit),
        ).fetchall()
    else:
        rows = conn.execute(
            """SELECT body_plain, draft_body, final_reply_body, category_sub_type
               FROM tickets WHERE status = 'completed' AND category_bucket = ?
               AND final_reply_body IS NOT NULL AND final_reply_body != ''
               ORDER BY final_reply_at DESC LIMIT ?""",
            (category_bucket, limit),
        ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def save_embedding(ticket_id: int, embedding: List[float]) -> None:
    """Store embedding for similarity search (optional; for future retrieval)."""
    _ensure_db()
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        "INSERT OR REPLACE INTO learning_embeddings (ticket_id, embedding_json) VALUES (?, ?)",
        (ticket_id, json.dumps(embedding)),
    )
    conn.commit()
    conn.close()


def get_existing_message_ids() -> set:
    """Return set of message_ids already in the store (to avoid duplicates)."""
    _ensure_db()
    conn = sqlite3.connect(DB_PATH)
    ids = set(row[0] for row in conn.execute("SELECT message_id FROM tickets WHERE message_id IS NOT NULL").fetchall())
    conn.close()
    return ids


def learning_stats() -> dict:
    """Return counts for dashboard: pending, completed, by bucket."""
    _ensure_db()
    conn = sqlite3.connect(DB_PATH)
    pending = conn.execute("SELECT COUNT(*) FROM tickets WHERE status = 'pending'").fetchone()[0]
    completed = conn.execute("SELECT COUNT(*) FROM tickets WHERE status = 'completed'").fetchone()[0]
    with_reply = conn.execute(
        "SELECT COUNT(*) FROM tickets WHERE status = 'completed' AND final_reply_body IS NOT NULL AND final_reply_body != ''"
    ).fetchone()[0]
    conn.close()
    return {"pending": pending, "completed": completed, "with_final_reply": with_reply}
