"""Email tools using the OpenAI Agents SDK function_tool decorator."""

import asyncio
from typing import Optional
from agents.tool import function_tool

from services import MSAuthManager, GraphEmailClient
from models import EmailMessage

# Global client instance (initialized in main)
_email_client: Optional[GraphEmailClient] = None


def get_email_client() -> GraphEmailClient:
    """Get the email client instance."""
    global _email_client
    if _email_client is None:
        auth_manager = MSAuthManager()
        _email_client = GraphEmailClient(auth_manager)
    return _email_client


def set_email_client(client: GraphEmailClient) -> None:
    """Set the email client instance (for dependency injection)."""
    global _email_client
    _email_client = client


@function_tool
def read_emails(
    folder: str = "inbox",
    limit: int = 10,
    unread_only: bool = False,
) -> str:
    """
    Read emails from a mailbox folder.

    Args:
        folder: The mail folder to read from (default: inbox)
        limit: Maximum number of emails to retrieve (default: 10)
        unread_only: If True, only retrieve unread emails

    Returns:
        A formatted string containing email information including subject, sender, preview, and ID
    """
    client = get_email_client()
    messages = asyncio.run(
        client.get_messages(folder=folder, limit=limit, unread_only=unread_only)
    )

    if not messages:
        return "No emails found in the specified folder."

    result = f"Found {len(messages)} email(s):\n\n"
    for i, msg in enumerate(messages, 1):
        read_status = "Unread" if not msg.is_read else "Read"
        result += f"--- Email {i} ---\n"
        result += f"ID: {msg.id}\n"
        result += f"Subject: {msg.subject}\n"
        result += f"From: {msg.from_address.name or ''} <{msg.from_address.address}>\n"
        result += f"Received: {msg.received_datetime}\n"
        result += f"Status: {read_status}\n"
        result += f"Importance: {msg.importance}\n"
        result += f"Preview: {msg.body_preview[:200] if msg.body_preview else 'No preview'}...\n"
        result += f"Has Attachments: {msg.has_attachments}\n\n"

    return result


@function_tool
def read_email_by_id(email_id: str) -> str:
    """
    Read a specific email by its ID to get full content.

    Args:
        email_id: The unique identifier of the email to read

    Returns:
        A formatted string containing the full email content
    """
    client = get_email_client()
    message = asyncio.run(client.get_message_by_id(email_id))

    if not message:
        return f"Email with ID {email_id} not found."

    result = f"Email Details:\n"
    result += f"ID: {message.id}\n"
    result += f"Subject: {message.subject}\n"
    result += f"From: {message.from_address.name or ''} <{message.from_address.address}>\n"
    result += f"Received: {message.received_datetime}\n"
    result += f"Importance: {message.importance}\n"
    result += f"Has Attachments: {message.has_attachments}\n"
    result += f"Conversation ID: {message.conversation_id}\n\n"
    result += f"Body:\n{message.body}\n"

    return result


@function_tool
def search_emails(query: str, limit: int = 10) -> str:
    """
    Search for emails matching a query.

    Args:
        query: The search query string (searches subject, body, sender)
        limit: Maximum number of results to return (default: 10)

    Returns:
        A formatted string containing matching email information
    """
    client = get_email_client()
    messages = asyncio.run(client.search_messages(query=query, limit=limit))

    if not messages:
        return f"No emails found matching query: {query}"

    result = f"Found {len(messages)} email(s) matching '{query}':\n\n"
    for i, msg in enumerate(messages, 1):
        result += f"--- Result {i} ---\n"
        result += f"ID: {msg.id}\n"
        result += f"Subject: {msg.subject}\n"
        result += f"From: {msg.from_address.name or ''} <{msg.from_address.address}>\n"
        result += f"Received: {msg.received_datetime}\n"
        result += f"Preview: {msg.body_preview[:200] if msg.body_preview else 'No preview'}...\n\n"

    return result


@function_tool
def create_draft(
    to_address: str,
    subject: str,
    body: str,
    to_name: str = "",
) -> str:
    """
    Create an email draft (not a reply).

    Args:
        to_address: Recipient email address
        subject: Email subject line
        body: Email body content (can include HTML)
        to_name: Optional display name for the recipient

    Returns:
        A message indicating success or failure with the draft ID
    """
    client = get_email_client()
    draft_id = asyncio.run(
        client.create_draft(
            to_address=to_address,
            subject=subject,
            body=body,
            to_name=to_name if to_name else None,
        )
    )

    if draft_id:
        return f"Draft created successfully! Draft ID: {draft_id}"
    else:
        return "Failed to create draft. Please check the email details and try again."


@function_tool
def create_reply_draft(
    email_id: str,
    body: str,
) -> str:
    """
    Create a reply draft to an existing email. Use this when responding to emails.

    Args:
        email_id: The ID of the email to reply to
        body: The reply body content (can include HTML)

    Returns:
        A message indicating success or failure with the draft ID
    """
    client = get_email_client()
    draft_id = asyncio.run(
        client.create_reply_draft(message_id=email_id, body=body)
    )

    if draft_id:
        return f"Reply draft created successfully! Draft ID: {draft_id}"
    else:
        return "Failed to create reply draft. Please check the email ID and try again."


@function_tool
def send_draft(draft_id: str) -> str:
    """
    Send an existing draft email.

    Args:
        draft_id: The ID of the draft to send

    Returns:
        A message indicating success or failure
    """
    client = get_email_client()
    success = asyncio.run(client.send_draft(draft_id))

    if success:
        return f"Draft {draft_id} sent successfully!"
    else:
        return f"Failed to send draft {draft_id}. Please verify the draft exists."


@function_tool
def send_email(
    to_address: str,
    subject: str,
    body: str,
    to_name: str = "",
) -> str:
    """
    Send an email immediately (use with caution, prefer creating drafts first).

    Args:
        to_address: Recipient email address
        subject: Email subject line
        body: Email body content (can include HTML)
        to_name: Optional display name for the recipient

    Returns:
        A message indicating success or failure
    """
    client = get_email_client()
    success = asyncio.run(
        client.send_email(
            to_address=to_address,
            subject=subject,
            body=body,
            to_name=to_name if to_name else None,
        )
    )

    if success:
        return f"Email sent successfully to {to_address}!"
    else:
        return "Failed to send email. Please check the details and try again."


@function_tool
def mark_as_read(email_id: str) -> str:
    """
    Mark an email as read.

    Args:
        email_id: The ID of the email to mark as read

    Returns:
        A message indicating success or failure
    """
    client = get_email_client()
    success = asyncio.run(client.mark_as_read(email_id))

    if success:
        return f"Email {email_id} marked as read."
    else:
        return f"Failed to mark email {email_id} as read."
