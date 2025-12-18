"""Context management tools for tracking email conversations and missing information."""

import json
from pathlib import Path
from typing import Optional
from datetime import datetime
from agents.tool import function_tool

# Context storage file
CONTEXT_FILE = Path("email_context.json")


def _load_context() -> dict:
    """Load context from file."""
    if CONTEXT_FILE.exists():
        return json.loads(CONTEXT_FILE.read_text())
    return {"conversations": {}, "missing_info": {}, "user_preferences": {}}


def _save_context(context: dict) -> None:
    """Save context to file."""
    CONTEXT_FILE.write_text(json.dumps(context, indent=2, default=str))


@function_tool
def store_context(
    email_id: str,
    context_type: str,
    content: str,
    metadata: str = "",
) -> str:
    """
    Store context information about an email or conversation.

    Args:
        email_id: The ID of the email this context relates to
        context_type: Type of context (e.g., 'summary', 'key_points', 'missing_info', 'action_required')
        content: The context content to store
        metadata: Optional additional metadata as JSON string

    Returns:
        A confirmation message
    """
    context = _load_context()

    if email_id not in context["conversations"]:
        context["conversations"][email_id] = {
            "created_at": datetime.now().isoformat(),
            "entries": [],
        }

    entry = {
        "type": context_type,
        "content": content,
        "timestamp": datetime.now().isoformat(),
    }

    if metadata:
        try:
            entry["metadata"] = json.loads(metadata)
        except json.JSONDecodeError:
            entry["metadata"] = metadata

    context["conversations"][email_id]["entries"].append(entry)
    _save_context(context)

    return f"Context stored for email {email_id}: {context_type}"


@function_tool
def retrieve_context(email_id: str) -> str:
    """
    Retrieve all stored context for an email.

    Args:
        email_id: The ID of the email to retrieve context for

    Returns:
        A formatted string containing all context entries for the email
    """
    context = _load_context()

    if email_id not in context["conversations"]:
        return f"No context found for email {email_id}"

    conversation = context["conversations"][email_id]
    result = f"Context for email {email_id}:\n"
    result += f"Created: {conversation['created_at']}\n\n"

    for entry in conversation["entries"]:
        result += f"[{entry['type']}] ({entry['timestamp']}):\n"
        result += f"  {entry['content']}\n"
        if "metadata" in entry:
            result += f"  Metadata: {entry['metadata']}\n"
        result += "\n"

    return result


@function_tool
def check_context_availability(
    email_id: str,
    required_info: str,
) -> str:
    """
    Check if we have the required context to respond to an email.

    Args:
        email_id: The ID of the email to check context for
        required_info: Comma-separated list of information types needed to respond

    Returns:
        A status report indicating what context is available and what is missing
    """
    context = _load_context()
    required_items = [item.strip() for item in required_info.split(",")]

    result = f"Context check for email {email_id}:\n\n"
    result += f"Required information: {required_items}\n\n"

    if email_id not in context["conversations"]:
        result += "Status: NO CONTEXT AVAILABLE\n"
        result += f"All items are missing: {required_items}\n"
        result += "\nRecommendation: Save this email as a draft and gather the required information."
        return result

    conversation = context["conversations"][email_id]
    available_types = set(entry["type"] for entry in conversation["entries"])

    available = []
    missing = []

    for item in required_items:
        if item.lower() in [t.lower() for t in available_types]:
            available.append(item)
        else:
            missing.append(item)

    result += f"Available context: {available if available else 'None'}\n"
    result += f"Missing context: {missing if missing else 'None'}\n\n"

    if missing:
        result += "Status: INCOMPLETE - Cannot fully respond\n"
        result += "Recommendation: Create a draft response and note the missing information."
    else:
        result += "Status: COMPLETE - All required context is available\n"
        result += "Recommendation: Proceed with creating the response."

    return result


@function_tool
def store_missing_info(
    email_id: str,
    missing_items: str,
    draft_id: str = "",
) -> str:
    """
    Record what information is missing for an email response.

    Args:
        email_id: The ID of the email
        missing_items: Comma-separated list of missing information items
        draft_id: Optional ID of the draft created for this email

    Returns:
        A confirmation message
    """
    context = _load_context()

    context["missing_info"][email_id] = {
        "missing_items": [item.strip() for item in missing_items.split(",")],
        "draft_id": draft_id,
        "recorded_at": datetime.now().isoformat(),
        "resolved": False,
    }

    _save_context(context)

    return f"Recorded missing information for email {email_id}: {missing_items}"


@function_tool
def get_pending_responses() -> str:
    """
    Get a list of emails that have drafts pending due to missing information.

    Returns:
        A formatted list of pending responses and their missing information
    """
    context = _load_context()

    pending = {
        email_id: info
        for email_id, info in context.get("missing_info", {}).items()
        if not info.get("resolved", False)
    }

    if not pending:
        return "No pending responses with missing information."

    result = f"Found {len(pending)} email(s) pending due to missing information:\n\n"

    for email_id, info in pending.items():
        result += f"Email ID: {email_id}\n"
        result += f"  Missing: {', '.join(info['missing_items'])}\n"
        if info.get("draft_id"):
            result += f"  Draft ID: {info['draft_id']}\n"
        result += f"  Recorded: {info['recorded_at']}\n\n"

    return result


@function_tool
def store_user_preference(
    preference_key: str,
    preference_value: str,
) -> str:
    """
    Store a user preference for email handling.

    Args:
        preference_key: The preference name (e.g., 'signature', 'greeting_style', 'response_tone')
        preference_value: The preference value

    Returns:
        A confirmation message
    """
    context = _load_context()
    context["user_preferences"][preference_key] = {
        "value": preference_value,
        "updated_at": datetime.now().isoformat(),
    }
    _save_context(context)

    return f"Preference '{preference_key}' saved."


@function_tool
def get_user_preferences() -> str:
    """
    Get all stored user preferences.

    Returns:
        A formatted list of user preferences
    """
    context = _load_context()
    prefs = context.get("user_preferences", {})

    if not prefs:
        return "No user preferences stored."

    result = "User Preferences:\n\n"
    for key, info in prefs.items():
        result += f"{key}: {info['value']}\n"
        result += f"  (Last updated: {info['updated_at']})\n\n"

    return result
