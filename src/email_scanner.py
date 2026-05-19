import base64
import logging
import os
from datetime import datetime, timedelta
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

import config

logger = logging.getLogger(__name__)

SCOPES = [
    "https://www.googleapis.com/auth/gmail.readonly",
    "https://www.googleapis.com/auth/gmail.send",
]


def get_gmail_service():
    creds = None
    token_path = config.GMAIL_TOKEN_PATH
    creds_path = config.GMAIL_CREDENTIALS_PATH

    if os.path.exists(token_path):
        creds = Credentials.from_authorized_user_file(token_path, SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(creds_path, SCOPES)
            creds = flow.run_local_server(port=0)
        with open(token_path, "w") as f:
            f.write(creds.to_json())

    return build("gmail", "v1", credentials=creds)


def search_statements(service, download_dir: Path) -> list[dict]:
    download_dir = Path(download_dir)
    download_dir.mkdir(parents=True, exist_ok=True)

    cutoff_date = datetime.now() - timedelta(days=config.STATEMENT_LOOKBACK_DAYS)
    after_str = cutoff_date.strftime("%Y/%m/%d")

    results = []

    for bank, cfg in config.BANK_STATEMENT_CONFIG.items():
        subject = cfg["subject"]
        query = f'subject:"{subject}" has:attachment after:{after_str}'
        logger.info(f"Searching Gmail for {bank} statements: {query}")

        try:
            response = service.users().messages().list(
                userId="me", q=query, maxResults=5
            ).execute()
            messages = response.get("messages", [])

            if not messages:
                logger.warning(f"No messages found for {bank}")
                continue

            # Take only the most recent message
            msg_id = messages[0]["id"]
            msg = service.users().messages().get(
                userId="me", id=msg_id, format="full"
            ).execute()

            pdf_path = _download_pdf_attachment(service, msg, bank, download_dir)
            if pdf_path:
                results.append({"bank": bank, "pdf_path": pdf_path, "message_id": msg_id})
                logger.info(f"Downloaded {bank} statement: {pdf_path}")

        except Exception as e:
            logger.error(f"Error searching for {bank} statement: {e}")

    return results


def _download_pdf_attachment(service, message: dict, bank: str, download_dir: Path) -> Path | None:
    parts = message.get("payload", {}).get("parts", [])

    for part in parts:
        filename = part.get("filename", "")
        mime_type = part.get("mimeType", "")

        if mime_type == "application/pdf" or filename.lower().endswith(".pdf"):
            attachment_id = part.get("body", {}).get("attachmentId")
            if not attachment_id:
                continue

            attachment = service.users().messages().attachments().get(
                userId="me", messageId=message["id"], id=attachment_id
            ).execute()

            data = base64.urlsafe_b64decode(attachment["data"])
            safe_name = filename if filename else f"{bank}_statement.pdf"
            output_path = download_dir / safe_name

            with open(output_path, "wb") as f:
                f.write(data)

            return output_path

    logger.warning(f"No PDF attachment found in message for {bank}")
    return None
