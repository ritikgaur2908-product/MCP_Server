"""
Google Docs Tool Module

Provides functionality to append text content to an existing Google Doc
via the Google Docs API v1.
"""

from googleapiclient.discovery import build
from google.oauth2.credentials import Credentials


def append_to_doc(creds: Credentials, doc_id: str, content: str) -> dict:
    """
    Append text content to the end of a Google Doc.

    Uses the Docs API batchUpdate method with an InsertText request,
    targeting the end of the document body via the special 'endOfSegmentLocation'.

    Args:
        creds:   Authenticated Google OAuth credentials with 'documents' scope.
        doc_id:  The unique ID of the target Google Doc (from the URL).
        content: The text string to append.

    Returns:
        dict: The API response from the batchUpdate call, containing
              the reply for the insert operation.

    Raises:
        googleapiclient.errors.HttpError: If the API request fails
            (e.g., doc not found, insufficient permissions).
    """
    service = build("docs", "v1", credentials=creds)

    # Build the batchUpdate request to insert text at the document's end
    requests = [
        {
            "insertText": {
                "endOfSegmentLocation": {
                    "segmentId": ""  # Empty string = main document body
                },
                "text": content + "\n",
            }
        }
    ]

    result = service.documents().batchUpdate(
        documentId=doc_id,
        body={"requests": requests},
    ).execute()

    return result
