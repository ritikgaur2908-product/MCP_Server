"""
Google MCP-Style Server

A Flask server exposing Google Docs and Gmail actions as tool endpoints.

Supports two modes:
  - LOCAL:  Terminal-based human-in-the-loop approval (interactive stdin)
  - CLOUD:  API key authentication via X-API-Key header (headless)

Mode is auto-detected: if MCP_API_KEY env var is set, cloud mode is used.
"""

import os
import json
from flask import Flask, request, jsonify

from auth import get_credentials
from docs_tool import append_to_doc
from gmail_tool import create_email_draft, send_email

# ─── App Setup ────────────────────────────────────────────────────────────────

app = Flask(__name__)

# Cloud mode: API key from environment variable
API_KEY = os.environ.get("MCP_API_KEY")
IS_CLOUD = API_KEY is not None


# ─── Authorization ────────────────────────────────────────────────────────────


def authorize_request(action_name: str, payload: dict) -> tuple[bool, str]:
    """
    Authorize an incoming request.

    In CLOUD mode: validates the X-API-Key header.
    In LOCAL mode: prints the action to terminal and waits for y/n approval.

    Args:
        action_name: Human-readable name of the action.
        payload:     The request payload to display/log.

    Returns:
        Tuple of (authorized: bool, reason: str).
    """
    if IS_CLOUD:
        # Cloud mode: check API key header
        provided_key = request.headers.get("X-API-Key", "")
        if provided_key != API_KEY:
            return False, "Unauthorized. Provide a valid X-API-Key header."
        print(f"[API] Authorized: {action_name}")
        print(f"[API] Payload: {json.dumps(payload)}")
        return True, "API key verified."
    else:
        # Local mode: interactive terminal approval
        print("\n" + "=" * 60)
        print(f"[!] ACTION REQUESTED: {action_name}")
        print("-" * 60)
        print(json.dumps(payload, indent=2))
        print("-" * 60)

        try:
            answer = input("Approve? (y/n): ").strip().lower()
        except (EOFError, KeyboardInterrupt):
            print("\n[X] Approval interrupted -- action denied.")
            return False, "Approval interrupted."

        if answer == "y":
            print("[OK] Approved.")
            return True, "Operator approved."
        else:
            print("[DENIED] Rejected.")
            return False, "Action denied by operator."


# ─── Endpoints ────────────────────────────────────────────────────────────────


@app.route("/append_to_doc", methods=["POST"])
def endpoint_append_to_doc():
    """
    Append text content to a Google Doc.

    Expects JSON: {"doc_id": "...", "content": "..."}
    Requires authorization (API key in cloud, terminal approval locally).
    """
    data = request.get_json()

    # Validate required fields
    if not data or "doc_id" not in data or "content" not in data:
        return jsonify({"error": "Missing required fields: doc_id, content"}), 400

    doc_id = data["doc_id"]
    content = data["content"]
    payload = {"doc_id": doc_id, "content": content}

    authorized, reason = authorize_request("Append to Google Doc", payload)
    if not authorized:
        status_code = 401 if IS_CLOUD else 403
        return jsonify({"error": reason}), status_code

    try:
        creds = get_credentials()
        result = append_to_doc(creds, doc_id, content)
        return jsonify({
            "status": "success",
            "message": f"Content appended to document {doc_id}",
            "api_response": str(result),
        })
    except FileNotFoundError as e:
        return jsonify({"error": str(e)}), 500
    except Exception as e:
        return jsonify({"error": f"Google Docs API error: {e}"}), 500


@app.route("/create_email_draft", methods=["POST"])
def endpoint_create_email_draft():
    """
    Create a draft email in the authenticated user's Gmail.

    Expects JSON: {"to": "...", "subject": "...", "body": "..."}
    Requires authorization (API key in cloud, terminal approval locally).
    """
    data = request.get_json()

    # Validate required fields
    if not data or not all(k in data for k in ("to", "subject", "body")):
        return jsonify({"error": "Missing required fields: to, subject, body"}), 400

    to = data["to"]
    subject = data["subject"]
    body = data["body"]
    payload = {"to": to, "subject": subject, "body": body}

    authorized, reason = authorize_request("Create Gmail Draft", payload)
    if not authorized:
        status_code = 401 if IS_CLOUD else 403
        return jsonify({"error": reason}), status_code

    try:
        creds = get_credentials()
        result = create_email_draft(creds, to, subject, body)
        return jsonify({
            "status": "success",
            "message": f"Draft created for {to}",
            "draft_id": result.get("id"),
            "api_response": str(result),
        })
    except FileNotFoundError as e:
        return jsonify({"error": str(e)}), 500
    except Exception as e:
        return jsonify({"error": f"Gmail API error: {e}"}), 500


@app.route("/send_email", methods=["POST"])
def endpoint_send_email():
    """
    Send an email from the authenticated user's Gmail.

    Expects JSON: {"to": "...", "subject": "...", "body": "..."}
    Requires authorization (API key in cloud, terminal approval locally).
    """
    data = request.get_json()

    # Validate required fields
    if not data or not all(k in data for k in ("to", "subject", "body")):
        return jsonify({"error": "Missing required fields: to, subject, body"}), 400

    to = data["to"]
    subject = data["subject"]
    body = data["body"]
    payload = {"to": to, "subject": subject, "body": body}

    authorized, reason = authorize_request("Send Email", payload)
    if not authorized:
        status_code = 401 if IS_CLOUD else 403
        return jsonify({"error": reason}), status_code

    try:
        creds = get_credentials()
        result = send_email(creds, to, subject, body)
        return jsonify({
            "status": "success",
            "message": f"Email sent to {to}",
            "message_id": result.get("id"),
            "api_response": str(result),
        })
    except FileNotFoundError as e:
        return jsonify({"error": str(e)}), 500
    except Exception as e:
        return jsonify({"error": f"Gmail API error: {e}"}), 500


# ─── Health Check ─────────────────────────────────────────────────────────────


@app.route("/")
def root():
    """Health check and tool listing."""
    return jsonify({
        "server": "Google MCP Server",
        "version": "1.0.0",
        "mode": "cloud" if IS_CLOUD else "local",
        "tools": [
            {
                "name": "append_to_doc",
                "method": "POST",
                "path": "/append_to_doc",
                "description": "Append text to a Google Doc",
                "params": ["doc_id", "content"],
            },
            {
                "name": "create_email_draft",
                "method": "POST",
                "path": "/create_email_draft",
                "description": "Create a Gmail draft email",
                "params": ["to", "subject", "body"],
            },
            {
                "name": "send_email",
                "method": "POST",
                "path": "/send_email",
                "description": "Send an email directly",
                "params": ["to", "subject", "body"],
            },
        ],
    })


# ─── Entry Point ──────────────────────────────────────────────────────────────

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8000))
    mode_label = "CLOUD (API key)" if IS_CLOUD else "LOCAL (terminal approval)"
    print(f"[*] Starting Google MCP Server on http://0.0.0.0:{port}")
    print(f"[*] Mode: {mode_label}")
    print("=" * 60)
    app.run(host="0.0.0.0", port=port, debug=False)
