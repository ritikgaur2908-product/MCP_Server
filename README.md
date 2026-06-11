# Google MCP Server

A lightweight **MCP-style server** built with FastAPI that integrates with **Google Docs** and **Gmail** APIs. Every action requires terminal-based human approval before execution.

---

## 📁 Project Structure

```
google-mcp-server/
├── server.py          → FastAPI app with tool endpoints
├── auth.py            → Google OAuth 2.0 authentication
├── docs_tool.py       → Google Docs tool (append content)
├── gmail_tool.py      → Gmail tool (create draft)
├── requirements.txt   → Python dependencies
├── README.md          → This file
├── credentials.json   → ⛔ NOT committed (download from Google Cloud)
└── token.json         → ⛔ NOT committed (auto-generated after OAuth)
```

---

## 🛠️ Prerequisites

- **Python 3.9+**
- A **Google Cloud project** with the following APIs enabled:
  - Google Docs API
  - Gmail API

---

## 🔧 Setup

### 1. Clone / Navigate to the Project

```bash
cd google-mcp-server
```

### 2. Create a Virtual Environment (recommended)

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS / Linux
source venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Set Up Google Cloud Credentials

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project (or select an existing one)
3. Enable the **Google Docs API** and **Gmail API**:
   - Navigate to **APIs & Services → Library**
   - Search for and enable both APIs
4. Create OAuth 2.0 credentials:
   - Go to **APIs & Services → Credentials**
   - Click **Create Credentials → OAuth client ID**
   - Select **Desktop app** as the application type
   - Download the JSON file
5. Rename the downloaded file to `credentials.json` and place it in the `google-mcp-server/` directory

> ⚠️ **Never commit `credentials.json` or `token.json` to version control.**

---

## 🚀 Running the Server

```bash
python server.py
```

The server starts at **http://127.0.0.1:8000**.

On first run, a browser window will open for Google OAuth consent. After granting permissions, a `token.json` file is created automatically for future runs.

### Interactive API Docs

FastAPI auto-generates Swagger docs at:  
👉 **http://127.0.0.1:8000/docs**

---

## 📡 API Endpoints

### `GET /`
Health check — lists available tools.

### `POST /append_to_doc`

Append text to a Google Doc.

**Request body:**
```json
{
  "doc_id": "1aBcDeFgHiJkLmNoPqRsTuVwXyZ",
  "content": "Hello from the MCP server!"
}
```

> 💡 The `doc_id` is the long string in the Google Doc URL:  
> `https://docs.google.com/document/d/{doc_id}/edit`

**Example (curl):**
```bash
curl -X POST http://127.0.0.1:8000/append_to_doc \
  -H "Content-Type: application/json" \
  -d '{"doc_id": "YOUR_DOC_ID", "content": "Hello, world!"}'
```

### `POST /create_email_draft`

Create a draft email in Gmail.

**Request body:**
```json
{
  "to": "someone@example.com",
  "subject": "Test from MCP Server",
  "body": "This draft was created by the MCP server."
}
```

**Example (curl):**
```bash
curl -X POST http://127.0.0.1:8000/create_email_draft \
  -H "Content-Type: application/json" \
  -d '{"to": "someone@example.com", "subject": "Hello", "body": "Draft body"}'
```

---

## 🔐 Human-in-the-Loop Approval

Every action is displayed in the server terminal before execution:

```
============================================================
🔔  ACTION REQUESTED: Append to Google Doc
------------------------------------------------------------
{
  "doc_id": "1aBcDeFgHiJkLmNoPqRsTuVwXyZ",
  "content": "Hello from the MCP server!"
}
------------------------------------------------------------
Approve? (y/n): y
✅ Approved.
```

If you type `n`, the request is rejected with a `403 Forbidden` response.

---

## 🔑 OAuth Scopes Used

| Scope | Purpose |
|-------|---------|
| `https://www.googleapis.com/auth/documents` | Read/write Google Docs |
| `https://www.googleapis.com/auth/gmail.compose` | Create Gmail drafts |

---

## 📌 Notes

- The server uses `uvicorn` with a single worker (suitable for local/dev use).
- `token.json` is auto-refreshed when it expires — no manual re-authentication needed.
- Add `credentials.json` and `token.json` to your `.gitignore`.

---

## 📜 .gitignore (recommended)

```
credentials.json
token.json
venv/
__pycache__/
*.pyc
```
