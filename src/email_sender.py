import base64
import logging
import os
from email.mime.image import MIMEImage
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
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


def send_email_report(summary: dict, image_path: Path, gmail_service) -> bool:
    month = summary.get("month", "")
    income = summary.get("total_credit", 0)
    spending = summary.get("total_debit", 0)
    net = summary.get("net", 0)
    net_sign = "+" if net >= 0 else ""
    insight = summary.get("insight", "")

    html_body = f"""
    <html><body style="background:#0d0d0d;color:#e0e0e0;font-family:Arial,sans-serif;padding:24px;">
      <h2 style="color:#f0c040;">Monthly Finance Report — {month}</h2>
      <table style="border-collapse:collapse;margin-bottom:16px;">
        <tr><td style="padding:4px 16px 4px 0;color:#aaa;">Income</td>
            <td style="padding:4px 0;color:#4caf50;font-weight:bold;">AED {income:,.2f}</td></tr>
        <tr><td style="padding:4px 16px 4px 0;color:#aaa;">Spending</td>
            <td style="padding:4px 0;color:#ef5350;font-weight:bold;">AED {spending:,.2f}</td></tr>
        <tr><td style="padding:4px 16px 4px 0;color:#aaa;">Net</td>
            <td style="padding:4px 0;font-weight:bold;">AED {net_sign}{net:,.2f}</td></tr>
      </table>
      <p style="color:#ccc;line-height:1.6;">{insight}</p>
      <p style="color:#555;font-size:12px;margin-top:32px;">Finance Agent — {month}</p>
    </body></html>
    """

    msg = MIMEMultipart("related")
    msg["Subject"] = f"Finance Report — {month}"
    msg["From"] = config.REPORT_EMAIL
    msg["To"] = config.REPORT_EMAIL

    msg.attach(MIMEText(html_body, "html"))

    if image_path and image_path.exists():
        with open(image_path, "rb") as f:
            img = MIMEImage(f.read(), _subtype="png")
        img.add_header("Content-Disposition", "attachment", filename=image_path.name)
        msg.attach(img)

    try:
        raw = base64.urlsafe_b64encode(msg.as_bytes()).decode()
        gmail_service.users().messages().send(
            userId="me", body={"raw": raw}
        ).execute()
        logger.info(f"Email report sent to {config.REPORT_EMAIL}")
        return True
    except Exception as e:
        logger.error(f"Failed to send email report: {e}")
        return False
