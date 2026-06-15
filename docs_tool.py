"""
Google Docs Tool Module

Provides functionality to append and format text content (minimal markdown) 
to an existing Google Doc via the Google Docs API v1.
"""
import re
from googleapiclient.discovery import build
from google.oauth2.credentials import Credentials


def utf16_len(text: str) -> int:
    return len(text.encode('utf-16-le')) // 2

def parse_markdown(content: str, start_index: int) -> list:
    """
    Parses simple markdown into a list of Google Docs batchUpdate requests.
    Supports headings (#, ##, ###) and bold (**text**).
    """
    requests = []
    current_index = start_index

    lines = content.split('\n')
    
    for line in lines:
        if not line.strip():
            # Empty line
            text_to_insert = "\n"
            requests.append({
                "insertText": {
                    "location": {"index": current_index},
                    "text": text_to_insert
                }
            })
            # Reset style for the empty line (in case it inherited heading styles)
            requests.append({
                "updateParagraphStyle": {
                    "range": {
                        "startIndex": current_index,
                        "endIndex": current_index + utf16_len(text_to_insert)
                    },
                    "paragraphStyle": {
                        "namedStyleType": "NORMAL_TEXT"
                    },
                    "fields": "namedStyleType"
                }
            })
            current_index += utf16_len(text_to_insert)
            continue

        heading_level = 0
        if line.startswith("# "):
            heading_level = 1
            line = line[2:]
        elif line.startswith("## "):
            heading_level = 2
            line = line[3:]
        elif line.startswith("### "):
            heading_level = 3
            line = line[4:]
            
        # Split by ** for bold
        parts = re.split(r'(\*\*.*?\*\*)', line)
        
        line_start_index = current_index
        
        for part in parts:
            if not part:
                continue
                
            is_bold = False
            text_to_insert = part
            if part.startswith("**") and part.endswith("**"):
                is_bold = True
                text_to_insert = part[2:-2]
                
            if not text_to_insert:
                continue
                
            requests.append({
                "insertText": {
                    "location": {"index": current_index},
                    "text": text_to_insert
                }
            })
            
            if is_bold:
                requests.append({
                    "updateTextStyle": {
                        "range": {
                            "startIndex": current_index,
                            "endIndex": current_index + utf16_len(text_to_insert)
                        },
                        "textStyle": {
                            "bold": True
                        },
                        "fields": "bold"
                    }
                })
                
            current_index += utf16_len(text_to_insert)
            
        # Add newline at the end of the line
        requests.append({
            "insertText": {
                "location": {"index": current_index},
                "text": "\n"
            }
        })
        current_index += 1
        
        # Apply paragraph style if it's a heading, else set to NORMAL_TEXT
        heading_type = f"HEADING_{heading_level}" if heading_level > 0 else "NORMAL_TEXT"
        requests.append({
            "updateParagraphStyle": {
                "range": {
                    "startIndex": line_start_index,
                    "endIndex": current_index
                },
                "paragraphStyle": {
                    "namedStyleType": heading_type
                },
                "fields": "namedStyleType"
            }
        })

    return requests

def append_to_doc(creds: Credentials, doc_id: str, content: str) -> dict:
    service = build("docs", "v1", credentials=creds)

    # 1. Get document to find the end index
    doc = service.documents().get(documentId=doc_id).execute()
    body_elements = doc.get('body').get('content')
    start_index = body_elements[-1]['endIndex'] - 1

    # 2. Parse markdown and build requests
    requests = parse_markdown(content, start_index)
    
    # 3. Execute batchUpdate
    if not requests:
        return {}
        
    result = service.documents().batchUpdate(
        documentId=doc_id,
        body={"requests": requests},
    ).execute()

    return result
