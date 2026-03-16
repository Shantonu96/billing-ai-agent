"""Rules engine: match by category, execute actions (Slack notify, Intercom close)."""
import json
import os
from pathlib import Path
from typing import Any, Dict, List, Optional

from agent.config import PROJECT_ROOT
from agent.intercom_client import close_conversation
from agent.slack_client import send_remittance_to_slack

RULES_PATH = Path(os.getenv("RULES_FILE", PROJECT_ROOT / "data" / "rules.json"))


def load_rules() -> List[Dict[str, Any]]:
    """Load rules from JSON file. Default: data/rules.json."""
    if not RULES_PATH.exists():
        return _default_rules()
    try:
        data = json.loads(RULES_PATH.read_text(encoding="utf-8"))
        return data.get("rules", data) if isinstance(data, dict) else data
    except Exception:
        return _default_rules()


def _default_rules() -> List[Dict[str, Any]]:
    """Default: remittance (A2) -> send to Slack, close conversation."""
    return [
        {
            "id": "remittance-slack-close",
            "name": "Remittance: post to Slack and close",
            "trigger": {"category_bucket": "A", "category_sub_type": "A2"},
            "actions": [
                {"type": "slack_remittance", "send_attachment": True, "send_body_if_no_attachment": True},
                {"type": "intercom_close"},
            ],
        },
    ]


def save_rules(rules: List[Dict[str, Any]]) -> None:
    """Persist rules to JSON file."""
    RULES_PATH.parent.mkdir(parents=True, exist_ok=True)
    RULES_PATH.write_text(json.dumps({"rules": rules}, indent=2), encoding="utf-8")


def match_rules(category_bucket: str, category_sub_type: str) -> List[Dict[str, Any]]:
    """Return rules whose trigger matches the given category."""
    matched = []
    for r in load_rules():
        t = r.get("trigger") or {}
        if t.get("category_bucket") == category_bucket and t.get("category_sub_type") == category_sub_type:
            matched.append(r)
    return matched


def run_actions(
    rule: Dict[str, Any],
    context: Dict[str, Any],
) -> List[Dict[str, Any]]:
    """
    Execute actions for a rule. Context must include:
    - conversation_id (for intercom_close)
    - body_plain (email/conversation body)
    - attachment_content, attachment_filename (optional, for slack_remittance)
    - channel_webhook_url, channel_id (optional, override Slack target)
    Returns list of { action_type, success, error? }.
    """
    results = []
    for action in rule.get("actions", []):
        atype = action.get("type") or ""
        if atype == "slack_remittance":
            ok = send_remittance_to_slack(
                email_body=context.get("body_plain") or "",
                attachment_content=context.get("attachment_content"),
                attachment_filename=context.get("attachment_filename"),
                channel_webhook_url=action.get("channel_webhook_url") or context.get("channel_webhook_url"),
                channel_id=action.get("channel_id") or context.get("channel_id"),
            )
            results.append({"action_type": "slack_remittance", "success": ok})
        elif atype == "intercom_close":
            conv_id = context.get("conversation_id")
            if not conv_id:
                results.append({"action_type": "intercom_close", "success": False, "error": "no conversation_id"})
                continue
            try:
                close_conversation(conv_id, body=context.get("close_message"))
                results.append({"action_type": "intercom_close", "success": True})
            except Exception as e:
                results.append({"action_type": "intercom_close", "success": False, "error": str(e)})
        else:
            results.append({"action_type": atype, "success": False, "error": "unknown action"})
    return results


def run_matching_rules(
    category_bucket: str,
    category_sub_type: str,
    context: Dict[str, Any],
) -> List[Dict[str, Any]]:
    """Find rules matching category and run their actions. Returns list of { rule_id, results }."""
    out = []
    for rule in match_rules(category_bucket, category_sub_type):
        results = run_actions(rule, context)
        out.append({"rule_id": rule.get("id"), "rule_name": rule.get("name"), "results": results})
    return out
