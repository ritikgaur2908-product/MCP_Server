"""
Gmail Tool Module

Provides functionality to create email drafts in the authenticated
user's Gmail account via the Gmail API v1.
"""

import base64
from email.mime.text import MIMEText

from googleapiclient.discovery import build
from google.oauth2.credentials import Credentials


def create_email_draft(
    creds: Credentials,
    to: str,
    subject: str,
    body: str,
) -> dict:
    """
    Create a draft email in the user's Gmail account.

    Constructs a MIME message, base64url-encodes it, and uses the
    Gmail API drafts.create endpoint to save it as a draft.

    Args:
        creds:   Authenticated Google OAuth credentials with 'gmail.compose' scope.
        to:      Recipient email address.
        subject: Email subject line.
        body:    Plain-text email body content.

    Returns:
        dict: The API response containing the draft ID and message metadata.
              Example: {"id": "r123456", "message": {"id": "...", "threadId": "..."}}

    Raises:
        googleapiclient.errors.HttpError: If the API request fails
            (e.g., authentication error, invalid recipient).
    """
    service = build("gmail", "v1", credentials=creds)

    # Determine if body is HTML
    subtype = "html" if "<html" in body.lower() else "plain"
    
    # Build the MIME message
    message = MIMEText(body, subtype)
    message["to"] = to
    message["subject"] = subject

    # Encode to base64url format as required by the Gmail API
    raw_message = base64.urlsafe_b64encode(
        message.as_bytes()
    ).decode("utf-8")

    # Create the draft
    draft = service.users().drafts().create(
        userId="me",
        body={"message": {"raw": raw_message}},
    ).execute()

    return draft

def send_email(
    creds: Credentials,
    to: str,
    subject: str,
    body: str,
) -> dict:
    """
    Send an email directly from the user's Gmail account.

    Constructs a MIME message, base64url-encodes it, and uses the
    Gmail API messages.send endpoint to send it.
    """
    service = build("gmail", "v1", credentials=creds)

    # Determine if body is HTML
    subtype = "html" if "<html" in body.lower() else "plain"
    
    # Build the MIME message
    message = MIMEText(body, subtype)
    message["to"] = to
    message["subject"] = subject

    # Encode to base64url format as required by the Gmail API
    raw_message = base64.urlsafe_b64encode(
        message.as_bytes()
    ).decode("utf-8")

    # Send the email
    sent_message = service.users().messages().send(
        userId="me",
        body={"raw": raw_message},
    ).execute()

    return sent_message
