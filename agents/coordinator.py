"""Coordinator Agent - Orchestrates the multi-agent email processing workflow."""

import asyncio
from typing import Optional

from agents import Agent, Runner
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from tools.email_tools import (
    read_emails,
    read_email_by_id,
    search_emails,
    mark_as_read,
    send_draft,
)
from tools.context_tools import (
    retrieve_context,
    store_context,
    get_pending_responses,
    get_user_preferences,
    store_user_preference,
)
from .email_classifier import email_classifier_agent
from .email_analyzer import email_analyzer_agent
from .email_writer import email_writer_agent

console = Console()

# Coordinator Agent
coordinator_agent = Agent(
    name="Email Coordinator",
    instructions="""You are the Email Coordinator agent. You orchestrate the email processing workflow by delegating tasks to specialized agents.

**Your Workflow**:

1. **READ EMAILS**: First, use read_emails to fetch emails from the inbox
   - Start with unread emails
   - Note the email IDs for processing

2. **FOR EACH EMAIL THAT NEEDS PROCESSING**:

   a. **CLASSIFY**: Hand off to Email Classifier to determine:
      - Priority (urgent/important/routine/spam)
      - Category (inquiry/complaint/support/etc.)
      - Whether response is needed

   b. **SKIP IF**:
      - Priority is SPAM
      - No response is required

   c. **ANALYZE**: Hand off to Email Analyzer to:
      - Understand the main intent
      - Extract key points
      - Determine if we have enough context to respond
      - Identify any missing information

   d. **DRAFT RESPONSE**: Hand off to Email Writer to:
      - Create an appropriate response
      - If context is missing: create a draft with placeholders and notes
      - If context is sufficient: create a complete response draft

3. **REPORT**: After processing, provide a summary:
   - Number of emails processed
   - Actions taken for each email
   - Drafts created (with IDs)
   - Emails saved for later (missing context)

**Important Guidelines**:
- NEVER send emails automatically - only create drafts
- Always preserve email IDs for reference
- Use context tools to track conversation state
- Check user preferences before processing
- Report any errors encountered

**Delegation Pattern**:
When delegating to specialized agents, provide them with:
- The email ID to process
- Any relevant context from previous analysis
- Specific instructions for what you need from them

You have access to these specialized agents as tools:
- email_classifier_agent: For classifying emails
- email_analyzer_agent: For deep analysis
- email_writer_agent: For drafting responses

Use mark_as_read after successfully processing an email.
Use get_pending_responses to check for emails awaiting more information.""",
    tools=[
        read_emails,
        read_email_by_id,
        search_emails,
        mark_as_read,
        send_draft,
        retrieve_context,
        store_context,
        get_pending_responses,
        get_user_preferences,
        store_user_preference,
        email_classifier_agent.as_tool(
            tool_name="classify_email",
            tool_description="Hand off to Email Classifier agent to classify an email by priority and category. Provide the email ID and any preview information.",
        ),
        email_analyzer_agent.as_tool(
            tool_name="analyze_email",
            tool_description="Hand off to Email Analyzer agent to deeply analyze an email's content, intent, and context requirements. Provide the email ID.",
        ),
        email_writer_agent.as_tool(
            tool_name="draft_response",
            tool_description="Hand off to Email Writer agent to draft a response. Provide the email ID and analysis results.",
        ),
    ],
    model="gpt-4o",
)


async def process_emails(
    unread_only: bool = True,
    limit: int = 10,
    auto_send: bool = False,
) -> str:
    """
    Process emails using the multi-agent system.

    Args:
        unread_only: Only process unread emails (default: True)
        limit: Maximum number of emails to process (default: 10)
        auto_send: Whether to auto-send responses (default: False, use with caution)

    Returns:
        Processing summary
    """
    console.print(Panel.fit(
        "[bold blue]Email Processing Agent[/bold blue]\n"
        f"Processing {'unread' if unread_only else 'all'} emails (limit: {limit})",
        title="Starting"
    ))

    prompt = f"""Please process my emails with the following parameters:
- Process {'only unread' if unread_only else 'all'} emails
- Maximum {limit} emails
- {'DO NOT' if not auto_send else 'You may'} send any emails automatically - create drafts only

Steps:
1. Read the emails from my inbox
2. For each email that needs a response:
   - Classify it (priority and category)
   - Analyze it (understand what's needed)
   - Draft a response (or save with notes if context is missing)
3. Provide a summary of what you did

Remember: Always create drafts, never send automatically unless explicitly told."""

    try:
        result = Runner.run_sync(coordinator_agent, prompt)

        console.print(Panel.fit(
            "[bold green]Processing Complete[/bold green]",
            title="Done"
        ))

        return result.final_output
    except Exception as e:
        console.print(f"[red]Error during processing: {e}[/red]")
        raise


async def process_single_email(email_id: str, auto_send: bool = False) -> str:
    """
    Process a single email by ID.

    Args:
        email_id: The ID of the email to process
        auto_send: Whether to auto-send the response (default: False)

    Returns:
        Processing result
    """
    console.print(Panel.fit(
        f"[bold blue]Processing email: {email_id}[/bold blue]",
        title="Single Email Processing"
    ))

    prompt = f"""Please process this specific email:
- Email ID: {email_id}
- {'DO NOT' if not auto_send else 'You may'} send the response automatically - create a draft only

Steps:
1. Read the email content
2. Classify it (priority and category)
3. Analyze it (understand what's needed)
4. Draft an appropriate response
5. Report what you did

If context is missing for a complete response, create a draft with placeholders and notes about what's needed."""

    try:
        result = Runner.run_sync(coordinator_agent, prompt)
        return result.final_output
    except Exception as e:
        console.print(f"[red]Error processing email: {e}[/red]")
        raise


async def check_pending() -> str:
    """
    Check for emails with pending responses (missing context).

    Returns:
        List of pending emails and their status
    """
    prompt = """Please check for any emails that have pending responses due to missing information.

Use get_pending_responses to see what emails are waiting for more context.

For each pending email:
1. Show what information is still needed
2. Check if we now have that information available
3. If yes, update the draft response

Provide a summary of pending items."""

    try:
        result = Runner.run_sync(coordinator_agent, prompt)
        return result.final_output
    except Exception as e:
        console.print(f"[red]Error checking pending: {e}[/red]")
        raise
