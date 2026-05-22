import base64
import logging
import os
from collections import defaultdict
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
    from datetime import datetime
    month   = summary.get("month", "")
    income  = summary.get("total_credit", 0)
    spending = summary.get("total_debit", 0)
    net     = summary.get("net", 0)
    net_sign = "+" if net >= 0 else ""
    savings_rate = (net / income * 100) if income else 0
    insight = summary.get("insight", "")
    banks   = "  •  ".join(summary.get("banks", []))

    try:
        from datetime import datetime as _dt
        month_label = _dt.strptime(month, "%Y-%m").strftime("%B %Y")
    except Exception:
        month_label = month

    html_body = f"""
    <html><body style="margin:0;padding:0;background:#0D1117;font-family:Arial,sans-serif;">
      <table width="100%" cellpadding="0" cellspacing="0" style="background:#0D1117;padding:24px;">
        <tr><td>
          <table width="620" align="center" cellpadding="0" cellspacing="0"
                 style="background:#161B22;border:1px solid #30363D;border-radius:8px;overflow:hidden;">
            <!-- Header -->
            <tr><td style="background:#161B22;padding:20px 28px 12px;border-bottom:1px solid #30363D;">
              <span style="font-size:22px;font-weight:bold;color:#58A6FF;">MoneyLens</span>
              <span style="font-size:14px;color:#8B949E;margin-left:10px;">— Your {month_label} Snapshot</span>
              <div style="font-size:11px;color:#8B949E;margin-top:4px;">{banks}</div>
            </td></tr>
            <!-- KPI row -->
            <tr><td style="padding:20px 28px;">
              <table width="100%" cellpadding="0" cellspacing="8">
                <tr>
                  <td width="25%" style="background:#0D1117;border:1.5px solid #3FB950;border-radius:6px;padding:12px;text-align:center;">
                    <div style="color:#8B949E;font-size:10px;margin-bottom:4px;">TOTAL IN</div>
                    <div style="color:#3FB950;font-size:16px;font-weight:bold;">AED {income:,.0f}</div>
                  </td>
                  <td width="25%" style="background:#0D1117;border:1.5px solid #F85149;border-radius:6px;padding:12px;text-align:center;">
                    <div style="color:#8B949E;font-size:10px;margin-bottom:4px;">TOTAL OUT</div>
                    <div style="color:#F85149;font-size:16px;font-weight:bold;">AED {spending:,.0f}</div>
                  </td>
                  <td width="25%" style="background:#0D1117;border:1.5px solid #58A6FF;border-radius:6px;padding:12px;text-align:center;">
                    <div style="color:#8B949E;font-size:10px;margin-bottom:4px;">NET SAVINGS</div>
                    <div style="color:#58A6FF;font-size:16px;font-weight:bold;">AED {net_sign}{net:,.0f}</div>
                  </td>
                  <td width="25%" style="background:#0D1117;border:1.5px solid #BC8CFF;border-radius:6px;padding:12px;text-align:center;">
                    <div style="color:#8B949E;font-size:10px;margin-bottom:4px;">SAVINGS RATE</div>
                    <div style="color:#BC8CFF;font-size:16px;font-weight:bold;">{savings_rate:.1f}%</div>
                  </td>
                </tr>
              </table>
            </td></tr>
            <!-- Infographic -->
            <tr><td style="padding:0 28px 20px;text-align:center;">
              <img src="cid:infographic" width="564"
                   style="border-radius:6px;border:1px solid #30363D;"
                   alt="MoneyLens infographic — full spending breakdown for {month_label}" />
            </td></tr>
            <!-- Insight -->
            {"" if not insight else f'<tr><td style="padding:0 28px 20px;"><div style="background:#0D1117;border-left:3px solid #58A6FF;border-radius:4px;padding:12px 16px;color:#E6EDF3;font-size:13px;line-height:1.6;">{insight}</div></td></tr>'}
            <!-- Footer -->
            <tr><td style="padding:12px 28px;border-top:1px solid #30363D;text-align:center;">
              <span style="color:#484F58;font-size:11px;">MoneyLens  •  {month_label}  •  {summary.get('transaction_count', 0)} transactions</span>
            </td></tr>
          </table>
        </td></tr>
      </table>
    </body></html>
    """

    msg = MIMEMultipart("related")
    msg["Subject"] = f"MoneyLens — Your {month_label} Snapshot"
    msg["From"]    = config.REPORT_EMAIL
    msg["To"]      = config.REPORT_EMAIL

    msg.attach(MIMEText(html_body, "html"))

    if image_path and Path(image_path).exists():
        with open(image_path, "rb") as f:
            img = MIMEImage(f.read(), _subtype="png")
        img.add_header("Content-ID", "<infographic>")
        img.add_header("Content-Disposition", "inline", filename=Path(image_path).name)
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


def send_prd_email(summary: dict, image_paths: list, gmail_service) -> bool:
    from datetime import datetime as _dt

    month = summary.get("month", "")
    txns  = summary.get("transactions", [])
    try:
        month_label = _dt.strptime(month, "%Y-%m").strftime("%B %Y")
    except Exception:
        month_label = month

    income       = summary.get("total_credit", 0)
    spending     = summary.get("total_debit", 0)
    net          = summary.get("net", 0)
    savings_rate = (net / income * 100) if income else 0
    salary       = summary.get("income_breakdown", {}).get("Salary", 0)
    banks        = "  •  ".join(summary.get("banks", []))

    # ── Per-card spend & top categories ──────────────────────────────────────
    card_spend = defaultdict(float)
    card_cats  = defaultdict(lambda: defaultdict(float))
    for t in txns:
        if t.get("type") == "debit":
            b = t.get("bank", "")
            card_spend[b] += t.get("amount", 0)
            card_cats[b][t.get("category", "Other")] += t.get("amount", 0)

    def cat_rows(bank):
        rows = ""
        for cat, amt in sorted(card_cats[bank].items(), key=lambda x: -x[1])[:5]:
            rows += (
                f'<tr><td style="padding:3px 8px;color:#1F2328;font-size:12px;">{cat}</td>'
                f'<td style="padding:3px 8px;text-align:right;color:#0969DA;font-weight:bold;font-size:12px;">AED {amt:,.0f}</td></tr>'
            )
        return rows

    # ── Subscriptions ─────────────────────────────────────────────────────────
    SUB_KW = ["NETFLIX", "APPLE.COM", "GOOGLE ONE", "AMAZON PRIME", "GYMNATION",
              "GENSPARK", "SPOTIFY", "CHATGPT", "CANVA", "DISNEY", "HBO",
              "MICROSOFT", "ADOBE", "DROPBOX", "ICLOUD", "PLAYTOMIC"]
    subs, seen = [], set()
    for t in txns:
        if t.get("type") == "debit":
            desc = t.get("description", "").upper()
            key  = t.get("description", "")
            for kw in SUB_KW:
                if kw in desc and key not in seen:
                    subs.append(t)
                    seen.add(key)
                    break
    subs_total = sum(s.get("amount", 0) for s in subs)

    def sub_rows():
        rows = ""
        for s in subs:
            rows += (
                f'<tr><td style="padding:3px 8px;font-size:12px;color:#1F2328;">{s.get("description","")[:36]}</td>'
                f'<td style="padding:3px 8px;font-size:12px;color:#6E40C9;">{s.get("bank","")}</td>'
                f'<td style="padding:3px 8px;text-align:right;font-size:12px;font-weight:bold;color:#0969DA;">AED {s.get("amount",0):,.2f}</td></tr>'
            )
        return rows

    # ── Lifestyle vs Essential ────────────────────────────────────────────────
    ESSENTIAL = {"Groceries", "Utilities", "Fuel", "Healthcare", "Health", "Insurance"}
    LIFESTYLE  = {"Dining & Cafes", "Food", "Entertainment", "Shopping", "Travel", "Subscriptions"}
    cats = summary.get("categories", {})
    essential = sum(v for k, v in cats.items() if k in ESSENTIAL)
    lifestyle  = sum(v for k, v in cats.items() if k in LIFESTYLE)
    top3 = sorted(((k, v) for k, v in cats.items() if k in LIFESTYLE), key=lambda x: -x[1])[:3]
    top3_str = "  •  ".join(
        f'<span style="color:#CF222E;">{c}</span> AED {a:,.0f}' for c, a in top3
    )

    insight   = summary.get("insight", "").replace("\n", "<br>")
    n_imgs    = len([p for p in image_paths if p and Path(p).exists()])
    txn_count = summary.get("transaction_count", 0)

    html = f"""
<html><body style="margin:0;padding:0;background:#F6F8FA;font-family:Arial,sans-serif;">
<table width="100%" cellpadding="0" cellspacing="0" style="background:#F6F8FA;padding:24px;">
<tr><td>
<table width="640" align="center" cellpadding="0" cellspacing="0"
       style="background:#FFFFFF;border:1px solid #D0D7DE;border-radius:8px;overflow:hidden;">

  <tr><td style="background:#0969DA;padding:20px 28px;">
    <span style="font-size:22px;font-weight:bold;color:#FFFFFF;">MoneyLens</span>
    <span style="font-size:14px;color:#CAE8FF;margin-left:10px;">— {month_label} Finance Report</span>
    <div style="font-size:11px;color:#CAE8FF;margin-top:4px;">{banks}</div>
  </td></tr>

  <tr><td style="padding:20px 28px;">
    <table width="100%" cellpadding="4" cellspacing="8"><tr>
      <td width="25%" style="background:#F6F8FA;border:1.5px solid #1A7F37;border-radius:6px;padding:12px;text-align:center;">
        <div style="color:#57606A;font-size:10px;margin-bottom:4px;">SALARY</div>
        <div style="color:#1A7F37;font-size:15px;font-weight:bold;">AED {salary:,.0f}</div>
      </td>
      <td width="25%" style="background:#F6F8FA;border:1.5px solid #CF222E;border-radius:6px;padding:12px;text-align:center;">
        <div style="color:#57606A;font-size:10px;margin-bottom:4px;">TOTAL SPEND</div>
        <div style="color:#CF222E;font-size:15px;font-weight:bold;">AED {spending:,.0f}</div>
      </td>
      <td width="25%" style="background:#F6F8FA;border:1.5px solid #0969DA;border-radius:6px;padding:12px;text-align:center;">
        <div style="color:#57606A;font-size:10px;margin-bottom:4px;">NET SAVINGS</div>
        <div style="color:#0969DA;font-size:15px;font-weight:bold;">AED {net:,.0f}</div>
      </td>
      <td width="25%" style="background:#F6F8FA;border:1.5px solid #8250DF;border-radius:6px;padding:12px;text-align:center;">
        <div style="color:#57606A;font-size:10px;margin-bottom:4px;">SAVINGS RATE</div>
        <div style="color:#8250DF;font-size:15px;font-weight:bold;">{savings_rate:.1f}%</div>
      </td>
    </tr></table>
  </td></tr>

  <tr><td style="padding:0 28px 20px;">
    <table width="100%" cellpadding="0" cellspacing="12"><tr>
      <td width="50%" valign="top" style="background:#F6F8FA;border:1px solid #D0D7DE;border-radius:6px;padding:12px;">
        <div style="font-size:13px;font-weight:bold;color:#0969DA;margin-bottom:6px;">
          Emirates Islamic &nbsp;<span style="color:#57606A;font-weight:normal;">AED {card_spend.get('Emirates Islamic',0):,.0f}</span>
        </div>
        <table width="100%" cellpadding="0" cellspacing="0">{cat_rows("Emirates Islamic")}</table>
      </td>
      <td width="50%" valign="top" style="background:#F6F8FA;border:1px solid #D0D7DE;border-radius:6px;padding:12px;">
        <div style="font-size:13px;font-weight:bold;color:#0969DA;margin-bottom:6px;">
          Mashreq &nbsp;<span style="color:#57606A;font-weight:normal;">AED {card_spend.get('Mashreq',0):,.0f}</span>
        </div>
        <table width="100%" cellpadding="0" cellspacing="0">{cat_rows("Mashreq")}</table>
      </td>
    </tr></table>
  </td></tr>

  <tr><td style="padding:0 28px 20px;">
    <div style="font-size:13px;font-weight:bold;color:#1F2328;margin-bottom:8px;">
      Subscriptions Detected &nbsp;<span style="color:#8250DF;">AED {subs_total:,.2f}/month</span>
    </div>
    <table width="100%" style="border-collapse:collapse;background:#F6F8FA;border:1px solid #D0D7DE;border-radius:6px;">
      <tr style="background:#EAEEF2;">
        <th style="padding:5px 8px;text-align:left;font-size:11px;color:#57606A;">Service</th>
        <th style="padding:5px 8px;text-align:left;font-size:11px;color:#57606A;">Card</th>
        <th style="padding:5px 8px;text-align:right;font-size:11px;color:#57606A;">Amount</th>
      </tr>
      {sub_rows()}
      <tr style="border-top:2px solid #D0D7DE;">
        <td colspan="2" style="padding:5px 8px;font-weight:bold;font-size:12px;color:#1F2328;">Total</td>
        <td style="padding:5px 8px;text-align:right;font-weight:bold;font-size:12px;color:#8250DF;">AED {subs_total:,.2f}</td>
      </tr>
    </table>
  </td></tr>

  <tr><td style="padding:0 28px 20px;">
    <div style="font-size:13px;font-weight:bold;color:#1F2328;margin-bottom:8px;">Lifestyle vs Essential</div>
    <table width="100%" cellpadding="0" cellspacing="8"><tr>
      <td width="50%" style="background:#F6F8FA;border:1px solid #1A7F37;border-radius:6px;padding:10px;text-align:center;">
        <div style="color:#57606A;font-size:10px;">ESSENTIAL</div>
        <div style="color:#1A7F37;font-size:16px;font-weight:bold;">AED {essential:,.0f}</div>
        <div style="color:#57606A;font-size:10px;">Groceries · Utilities · Health · Fuel</div>
      </td>
      <td width="50%" style="background:#F6F8FA;border:1px solid #E16F24;border-radius:6px;padding:10px;text-align:center;">
        <div style="color:#57606A;font-size:10px;">LIFESTYLE</div>
        <div style="color:#E16F24;font-size:16px;font-weight:bold;">AED {lifestyle:,.0f}</div>
        <div style="color:#57606A;font-size:10px;">Dining · Shopping · Entertainment · Subs</div>
      </td>
    </tr></table>
    {"" if not top3 else f'<div style="margin-top:10px;font-size:11px;color:#57606A;">Top lifestyle categories: {top3_str}</div>'}
  </td></tr>

  {"" if not insight else f'<tr><td style="padding:0 28px 20px;"><div style="background:#F0F6FF;border-left:3px solid #0969DA;border-radius:4px;padding:12px 16px;font-size:13px;line-height:1.7;color:#1F2328;">{insight}</div></td></tr>'}

  <tr><td style="padding:14px 28px;background:#F6F8FA;border-top:1px solid #D0D7DE;text-align:center;">
    <span style="color:#8C959F;font-size:11px;">
      MoneyLens &nbsp;•&nbsp; {month_label} &nbsp;•&nbsp; {txn_count} transactions &nbsp;•&nbsp;
      {n_imgs} chart{"s" if n_imgs != 1 else ""} attached
    </span>
  </td></tr>

</table>
</td></tr></table>
</body></html>"""

    msg = MIMEMultipart("mixed")
    msg["Subject"] = f"MoneyLens — Your {month_label} Finance Report"
    msg["From"]    = config.REPORT_EMAIL
    msg["To"]      = config.REPORT_EMAIL
    msg.attach(MIMEText(html, "html"))

    for path in image_paths:
        if path and Path(path).exists():
            with open(path, "rb") as f:
                img = MIMEImage(f.read(), _subtype="png")
            img.add_header("Content-Disposition", "attachment", filename=Path(path).name)
            msg.attach(img)

    try:
        raw = base64.urlsafe_b64encode(msg.as_bytes()).decode()
        gmail_service.users().messages().send(userId="me", body={"raw": raw}).execute()
        logger.info(f"PRD email sent to {config.REPORT_EMAIL} with {n_imgs} charts attached")
        return True
    except Exception as e:
        logger.error(f"Failed to send PRD email: {e}")
        return False
