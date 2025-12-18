"""Pydantic models for email data structures."""

from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime
from enum import Enum


class EmailAddress(BaseModel):
    """Email address with optional display name."""

    address: str
    name: Optional[str] = None


class EmailMessage(BaseModel):
    """Represents an email message."""

    id: str
    subject: str
    body: str
    body_preview: Optional[str] = None
    from_address: EmailAddress
    to_recipients: list[EmailAddress] = []
    cc_recipients: list[EmailAddress] = []
    received_datetime: Optional[datetime] = None
    is_read: bool = False
    importance: str = "normal"
    has_attachments: bool = False
    conversation_id: Optional[str] = None


class Priority(str, Enum):
    """Email priority classification."""

    URGENT = "urgent"
    IMPORTANT = "important"
    ROUTINE = "routine"
    SPAM = "spam"


class Sentiment(str, Enum):
    """Email sentiment classification."""

    POSITIVE = "positive"
    NEUTRAL = "neutral"
    NEGATIVE = "negative"
    FRUSTRATED = "frustrated"


class EmailClassification(BaseModel):
    """Classification result for an email."""

    email_id: str
    priority: Priority
    category: str = Field(description="Category like 'inquiry', 'complaint', 'feedback', etc.")
    requires_response: bool = True
    reasoning: str = Field(description="Explanation for the classification")


class ContextStatus(str, Enum):
    """Status of context availability for response."""

    SUFFICIENT = "sufficient"
    MISSING_INFO = "missing_info"
    NEEDS_CLARIFICATION = "needs_clarification"


class EmailAnalysis(BaseModel):
    """Detailed analysis of an email."""

    email_id: str
    main_intent: str = Field(description="The primary purpose or request in the email")
    key_points: list[str] = Field(description="Important points that need to be addressed")
    sentiment: Sentiment
    context_status: ContextStatus
    missing_context: Optional[list[str]] = Field(
        default=None, description="List of missing information needed to respond"
    )
    suggested_action: str = Field(description="Recommended action to take")


class DraftResponse(BaseModel):
    """A drafted email response."""

    email_id: str
    original_subject: str
    to_address: EmailAddress
    subject: str
    body: str
    is_complete: bool = Field(
        description="Whether the response is complete or needs more context"
    )
    missing_context_notes: Optional[str] = Field(
        default=None, description="Notes about what context is missing if incomplete"
    )
    draft_id: Optional[str] = Field(
        default=None, description="ID of the draft if saved to mailbox"
    )


class ProcessingResult(BaseModel):
    """Result of processing an email."""

    email_id: str
    classification: EmailClassification
    analysis: Optional[EmailAnalysis] = None
    draft_response: Optional[DraftResponse] = None
    action_taken: str
    success: bool
    error_message: Optional[str] = None
