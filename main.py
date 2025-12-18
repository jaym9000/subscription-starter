#!/usr/bin/env python3
"""
AI Email Agent - Multi-agent system for reading and responding to emails.

This application uses OpenAI's Agents SDK to process emails from a Hotmail/Outlook
mailbox, analyze them, and draft appropriate responses.
"""

import asyncio
import argparse
import sys
from pathlib import Path

from dotenv import load_dotenv
from rich.console import Console
from rich.panel import Panel
from rich.prompt import Prompt, Confirm

# Load environment variables
load_dotenv()

console = Console()


def show_banner():
    """Display the application banner."""
    banner = """
    [bold blue]
    ╔═══════════════════════════════════════════════════════════╗
    ║               AI Email Agent                              ║
    ║     Multi-Agent Email Processing with OpenAI              ║
    ╚═══════════════════════════════════════════════════════════╝
    [/bold blue]
    """
    console.print(banner)


def setup_check() -> bool:
    """Check if the application is properly configured."""
    errors = []

    # Check for .env file
    if not Path(".env").exists():
        errors.append("Missing .env file - copy .env.example to .env and configure")

    # Check required environment variables
    import os

    if not os.getenv("OPENAI_API_KEY"):
        errors.append("OPENAI_API_KEY not set in environment")
    if not os.getenv("MS_CLIENT_ID"):
        errors.append("MS_CLIENT_ID not set in environment")

    if errors:
        console.print("[bold red]Configuration Errors:[/bold red]")
        for error in errors:
            console.print(f"  [red]• {error}[/red]")
        console.print("\n[yellow]Please fix the above issues before running.[/yellow]")
        return False

    return True


async def interactive_mode():
    """Run the agent in interactive mode."""
    from agents import process_emails, check_pending
    from agents.coordinator import process_single_email
    from services import MSAuthManager

    show_banner()

    if not setup_check():
        return

    # Ensure authenticated
    console.print("[yellow]Checking Microsoft authentication...[/yellow]")
    auth_manager = MSAuthManager()
    try:
        auth_manager.ensure_authenticated()
    except RuntimeError as e:
        console.print(f"[red]Authentication failed: {e}[/red]")
        return

    while True:
        console.print("\n[bold]What would you like to do?[/bold]")
        console.print("  [cyan]1[/cyan] - Process unread emails")
        console.print("  [cyan]2[/cyan] - Process all recent emails")
        console.print("  [cyan]3[/cyan] - Process a specific email by ID")
        console.print("  [cyan]4[/cyan] - Check pending responses")
        console.print("  [cyan]5[/cyan] - Logout from Microsoft")
        console.print("  [cyan]q[/cyan] - Quit")

        choice = Prompt.ask("\n[bold]Enter choice[/bold]", choices=["1", "2", "3", "4", "5", "q"])

        if choice == "q":
            console.print("[yellow]Goodbye![/yellow]")
            break

        try:
            if choice == "1":
                limit = int(Prompt.ask("How many emails to process?", default="10"))
                result = await process_emails(unread_only=True, limit=limit)
                console.print(Panel(result, title="Processing Result", expand=False))

            elif choice == "2":
                limit = int(Prompt.ask("How many emails to process?", default="10"))
                result = await process_emails(unread_only=False, limit=limit)
                console.print(Panel(result, title="Processing Result", expand=False))

            elif choice == "3":
                email_id = Prompt.ask("Enter the email ID")
                result = await process_single_email(email_id)
                console.print(Panel(result, title="Processing Result", expand=False))

            elif choice == "4":
                result = await check_pending()
                console.print(Panel(result, title="Pending Responses", expand=False))

            elif choice == "5":
                auth_manager.logout()
                console.print("[green]Logged out successfully.[/green]")

        except Exception as e:
            console.print(f"[red]Error: {e}[/red]")
            if Confirm.ask("Show full traceback?", default=False):
                import traceback
                traceback.print_exc()


async def cli_mode(args):
    """Run the agent in CLI mode with arguments."""
    from agents import process_emails, check_pending
    from agents.coordinator import process_single_email

    if not setup_check():
        sys.exit(1)

    try:
        if args.command == "process":
            result = await process_emails(
                unread_only=args.unread_only,
                limit=args.limit,
                auto_send=args.auto_send,
            )
            console.print(result)

        elif args.command == "single":
            result = await process_single_email(
                args.email_id,
                auto_send=args.auto_send,
            )
            console.print(result)

        elif args.command == "pending":
            result = await check_pending()
            console.print(result)

    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        sys.exit(1)


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="AI Email Agent - Process and respond to emails using AI",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s                           # Run in interactive mode
  %(prog)s process                   # Process unread emails
  %(prog)s process --all --limit 20  # Process all recent emails
  %(prog)s single <email_id>         # Process a specific email
  %(prog)s pending                   # Check pending responses

For more information, see the README.md file.
        """,
    )

    subparsers = parser.add_subparsers(dest="command", help="Commands")

    # Process command
    process_parser = subparsers.add_parser("process", help="Process emails from inbox")
    process_parser.add_argument(
        "--all",
        dest="unread_only",
        action="store_false",
        default=True,
        help="Process all emails, not just unread (default: unread only)",
    )
    process_parser.add_argument(
        "--limit",
        type=int,
        default=10,
        help="Maximum number of emails to process (default: 10)",
    )
    process_parser.add_argument(
        "--auto-send",
        action="store_true",
        default=False,
        help="Automatically send responses (USE WITH CAUTION)",
    )

    # Single email command
    single_parser = subparsers.add_parser("single", help="Process a single email")
    single_parser.add_argument("email_id", help="The ID of the email to process")
    single_parser.add_argument(
        "--auto-send",
        action="store_true",
        default=False,
        help="Automatically send the response (USE WITH CAUTION)",
    )

    # Pending command
    subparsers.add_parser("pending", help="Check for pending responses")

    args = parser.parse_args()

    # If no command given, run interactive mode
    if args.command is None:
        asyncio.run(interactive_mode())
    else:
        asyncio.run(cli_mode(args))


if __name__ == "__main__":
    main()
