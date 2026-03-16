"""Configuration for the billing email AI agent."""
import os
from pathlib import Path

# Project root (parent of agent/)
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Data paths
DATA_DIR = PROJECT_ROOT / "data"
PLAYBOOK_PATH = PROJECT_ROOT / "Billing_Solutions_Playbook.md"
TAXONOMY_PATH = PROJECT_ROOT / "Billing_Issue_Type_Taxonomy.md"

# Learning store (SQLite)
DB_PATH = PROJECT_ROOT / "data" / "billing_agent.db"

# Email (set in env)
EMAIL_PROVIDER = os.getenv("EMAIL_PROVIDER", "gmail")  # gmail | imap
GMAIL_CREDENTIALS_JSON = os.getenv("GMAIL_CREDENTIALS_JSON", "")  # path or empty
GMAIL_TOKEN_JSON = os.getenv("GMAIL_TOKEN_JSON", PROJECT_ROOT / "data" / "gmail_token.json")
IMAP_HOST = os.getenv("IMAP_HOST", "imap.gmail.com")
IMAP_USER = os.getenv("IMAP_USER", "")
IMAP_PASSWORD = os.getenv("IMAP_PASSWORD", "")  # or app password
BILLING_INBOX = os.getenv("BILLING_INBOX", "invoices@vendpark.io")  # label or folder to watch

# LLM (OpenAI by default; set OPENAI_API_KEY)
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")  # fast and cheap for classify + draft
OPENAI_EMBEDDING_MODEL = os.getenv("OPENAI_EMBEDDING_MODEL", "text-embedding-3-small")

# Learning: how many past replies to use as few-shot examples when generating draft
LEARNING_FEW_SHOT_COUNT = int(os.getenv("LEARNING_FEW_SHOT_COUNT", "3"))

# Team: comma-separated names for assignment dropdown (e.g. "Ali,Jae,Sarah")
TEAM_MEMBERS = [x.strip() for x in (os.getenv("TEAM_MEMBERS", "").split(",")) if x.strip()]

# Ensure data dir exists
DATA_DIR.mkdir(parents=True, exist_ok=True)
