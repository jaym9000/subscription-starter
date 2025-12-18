"""Microsoft Graph API client for email operations."""

import asyncio
from typing import Optional
from datetime import datetime

from msgraph import GraphServiceClient
from msgraph.generated.users.item.messages.messages_request_builder import (
    MessagesRequestBuilder,
)
from msgraph.generated.models.message import Message
from msgraph.generated.models.item_body import ItemBody
from msgraph.generated.models.body_type import BodyType
from msgraph.generated.models.recipient import Recipient
from msgraph.generated.models.email_address import EmailAddress as MSEmailAddress
from msgraph.generated.users.item.send_mail.send_mail_post_request_body import (
    SendMailPostRequestBody,
)
from azure.core.credentials import AccessToken, TokenCredential
from rich.console import Console

from models import EmailMessage, EmailAddress, DraftResponse
from .auth import MSAuthManager

console = Console()


class StaticTokenCredential(TokenCredential):
    """A credential that returns a static access token."""

    def __init__(self, token: str):
        self._token = token

    def get_token(self, *scopes, **kwargs) -> AccessToken:
        """Return the static access token."""
        # Token expires in 1 hour (3600 seconds)
        return AccessToken(self._token, int(datetime.now().timestamp()) + 3600)


class GraphEmailClient:
    """Client for interacting with Microsoft Graph API for email operations."""

    def __init__(self, auth_manager: MSAuthManager):
        """Initialize the Graph client."""
        self.auth_manager = auth_manager
        self._client: Optional[GraphServiceClient] = None

    def _get_client(self) -> GraphServiceClient:
        """Get or create the Graph client."""
        if self._client is None:
            token = self.auth_manager.ensure_authenticated()
            credential = StaticTokenCredential(token)
            self._client = GraphServiceClient(credential)
        return self._client

    async def get_messages(
        self,
        folder: str = "inbox",
        limit: int = 10,
        unread_only: bool = False,
    ) -> list[EmailMessage]:
        """
        Fetch email messages from a folder.

        Args:
            folder: Mail folder to fetch from (default: inbox)
            limit: Maximum number of messages to fetch
            unread_only: If True, only fetch unread messages

        Returns:
            List of EmailMessage objects
        """
        client = self._get_client()

        # Build query parameters
        query_params = MessagesRequestBuilder.MessagesRequestBuilderGetQueryParameters(
            select=[
                "id",
                "subject",
                "body",
                "bodyPreview",
                "from",
                "toRecipients",
                "ccRecipients",
                "receivedDateTime",
                "isRead",
                "importance",
                "hasAttachments",
                "conversationId",
            ],
            orderby=["receivedDateTime DESC"],
            top=limit,
            filter="isRead eq false" if unread_only else None,
        )

        request_config = (
            MessagesRequestBuilder.MessagesRequestBuilderGetRequestConfiguration(
                query_parameters=query_params
            )
        )

        # Fetch messages
        if folder.lower() == "inbox":
            result = await client.me.mail_folders.by_mail_folder_id("inbox").messages.get(
                request_configuration=request_config
            )
        else:
            result = await client.me.mail_folders.by_mail_folder_id(folder).messages.get(
                request_configuration=request_config
            )

        # Convert to our models
        messages = []
        if result and result.value:
            for msg in result.value:
                from_addr = None
                if msg.from_ and msg.from_.email_address:
                    from_addr = EmailAddress(
                        address=msg.from_.email_address.address or "",
                        name=msg.from_.email_address.name,
                    )

                to_recipients = []
                if msg.to_recipients:
                    for recipient in msg.to_recipients:
                        if recipient.email_address:
                            to_recipients.append(
                                EmailAddress(
                                    address=recipient.email_address.address or "",
                                    name=recipient.email_address.name,
                                )
                            )

                cc_recipients = []
                if msg.cc_recipients:
                    for recipient in msg.cc_recipients:
                        if recipient.email_address:
                            cc_recipients.append(
                                EmailAddress(
                                    address=recipient.email_address.address or "",
                                    name=recipient.email_address.name,
                                )
                            )

                body_content = ""
                if msg.body:
                    body_content = msg.body.content or ""

                messages.append(
                    EmailMessage(
                        id=msg.id or "",
                        subject=msg.subject or "(No Subject)",
                        body=body_content,
                        body_preview=msg.body_preview,
                        from_address=from_addr
                        or EmailAddress(address="unknown@unknown.com"),
                        to_recipients=to_recipients,
                        cc_recipients=cc_recipients,
                        received_datetime=msg.received_date_time,
                        is_read=msg.is_read or False,
                        importance=msg.importance.value if msg.importance else "normal",
                        has_attachments=msg.has_attachments or False,
                        conversation_id=msg.conversation_id,
                    )
                )

        return messages

    async def get_message_by_id(self, message_id: str) -> Optional[EmailMessage]:
        """
        Fetch a specific email message by ID.

        Args:
            message_id: The ID of the message to fetch

        Returns:
            EmailMessage object or None if not found
        """
        client = self._get_client()

        try:
            msg = await client.me.messages.by_message_id(message_id).get()
            if not msg:
                return None

            from_addr = None
            if msg.from_ and msg.from_.email_address:
                from_addr = EmailAddress(
                    address=msg.from_.email_address.address or "",
                    name=msg.from_.email_address.name,
                )

            body_content = ""
            if msg.body:
                body_content = msg.body.content or ""

            return EmailMessage(
                id=msg.id or "",
                subject=msg.subject or "(No Subject)",
                body=body_content,
                body_preview=msg.body_preview,
                from_address=from_addr or EmailAddress(address="unknown@unknown.com"),
                to_recipients=[],
                cc_recipients=[],
                received_datetime=msg.received_date_time,
                is_read=msg.is_read or False,
                importance=msg.importance.value if msg.importance else "normal",
                has_attachments=msg.has_attachments or False,
                conversation_id=msg.conversation_id,
            )
        except Exception as e:
            console.print(f"[red]Error fetching message: {e}[/red]")
            return None

    async def create_draft(
        self,
        to_address: str,
        subject: str,
        body: str,
        to_name: Optional[str] = None,
        is_html: bool = True,
    ) -> Optional[str]:
        """
        Create an email draft.

        Args:
            to_address: Recipient email address
            subject: Email subject
            body: Email body content
            to_name: Optional recipient display name
            is_html: Whether body is HTML (default True)

        Returns:
            Draft ID if successful, None otherwise
        """
        client = self._get_client()

        draft_message = Message(
            subject=subject,
            body=ItemBody(
                content_type=BodyType.Html if is_html else BodyType.Text,
                content=body,
            ),
            to_recipients=[
                Recipient(
                    email_address=MSEmailAddress(
                        address=to_address,
                        name=to_name,
                    )
                )
            ],
        )

        try:
            result = await client.me.messages.post(draft_message)
            if result:
                console.print(f"[green]Draft created with ID: {result.id}[/green]")
                return result.id
            return None
        except Exception as e:
            console.print(f"[red]Error creating draft: {e}[/red]")
            return None

    async def create_reply_draft(
        self,
        message_id: str,
        body: str,
        is_html: bool = True,
    ) -> Optional[str]:
        """
        Create a reply draft to an existing message.

        Args:
            message_id: ID of the message to reply to
            body: Reply body content
            is_html: Whether body is HTML (default True)

        Returns:
            Draft ID if successful, None otherwise
        """
        client = self._get_client()

        try:
            # Create reply
            reply = await client.me.messages.by_message_id(
                message_id
            ).create_reply.post()

            if reply and reply.id:
                # Update the reply draft with our body
                update_message = Message(
                    body=ItemBody(
                        content_type=BodyType.Html if is_html else BodyType.Text,
                        content=body,
                    )
                )
                await client.me.messages.by_message_id(reply.id).patch(update_message)
                console.print(f"[green]Reply draft created with ID: {reply.id}[/green]")
                return reply.id
            return None
        except Exception as e:
            console.print(f"[red]Error creating reply draft: {e}[/red]")
            return None

    async def send_draft(self, draft_id: str) -> bool:
        """
        Send an existing draft.

        Args:
            draft_id: ID of the draft to send

        Returns:
            True if successful, False otherwise
        """
        client = self._get_client()

        try:
            await client.me.messages.by_message_id(draft_id).send.post()
            console.print(f"[green]Draft {draft_id} sent successfully![/green]")
            return True
        except Exception as e:
            console.print(f"[red]Error sending draft: {e}[/red]")
            return False

    async def send_email(
        self,
        to_address: str,
        subject: str,
        body: str,
        to_name: Optional[str] = None,
        is_html: bool = True,
        save_to_sent: bool = True,
    ) -> bool:
        """
        Send an email immediately.

        Args:
            to_address: Recipient email address
            subject: Email subject
            body: Email body content
            to_name: Optional recipient display name
            is_html: Whether body is HTML (default True)
            save_to_sent: Whether to save to sent items (default True)

        Returns:
            True if successful, False otherwise
        """
        client = self._get_client()

        message = Message(
            subject=subject,
            body=ItemBody(
                content_type=BodyType.Html if is_html else BodyType.Text,
                content=body,
            ),
            to_recipients=[
                Recipient(
                    email_address=MSEmailAddress(
                        address=to_address,
                        name=to_name,
                    )
                )
            ],
        )

        request_body = SendMailPostRequestBody(
            message=message,
            save_to_sent_items=save_to_sent,
        )

        try:
            await client.me.send_mail.post(body=request_body)
            console.print(f"[green]Email sent to {to_address}![/green]")
            return True
        except Exception as e:
            console.print(f"[red]Error sending email: {e}[/red]")
            return False

    async def mark_as_read(self, message_id: str) -> bool:
        """
        Mark a message as read.

        Args:
            message_id: ID of the message to mark as read

        Returns:
            True if successful, False otherwise
        """
        client = self._get_client()

        try:
            update_message = Message(is_read=True)
            await client.me.messages.by_message_id(message_id).patch(update_message)
            return True
        except Exception as e:
            console.print(f"[red]Error marking message as read: {e}[/red]")
            return False

    async def search_messages(
        self, query: str, limit: int = 10
    ) -> list[EmailMessage]:
        """
        Search for messages matching a query.

        Args:
            query: Search query string
            limit: Maximum number of results

        Returns:
            List of matching EmailMessage objects
        """
        client = self._get_client()

        query_params = MessagesRequestBuilder.MessagesRequestBuilderGetQueryParameters(
            search=f'"{query}"',
            select=[
                "id",
                "subject",
                "bodyPreview",
                "from",
                "receivedDateTime",
            ],
            top=limit,
        )

        request_config = (
            MessagesRequestBuilder.MessagesRequestBuilderGetRequestConfiguration(
                query_parameters=query_params
            )
        )

        result = await client.me.messages.get(request_configuration=request_config)

        messages = []
        if result and result.value:
            for msg in result.value:
                from_addr = None
                if msg.from_ and msg.from_.email_address:
                    from_addr = EmailAddress(
                        address=msg.from_.email_address.address or "",
                        name=msg.from_.email_address.name,
                    )

                messages.append(
                    EmailMessage(
                        id=msg.id or "",
                        subject=msg.subject or "(No Subject)",
                        body="",
                        body_preview=msg.body_preview,
                        from_address=from_addr
                        or EmailAddress(address="unknown@unknown.com"),
                        to_recipients=[],
                        cc_recipients=[],
                        received_datetime=msg.received_date_time,
                        is_read=True,
                        importance="normal",
                        has_attachments=False,
                        conversation_id=None,
                    )
                )

        return messages
