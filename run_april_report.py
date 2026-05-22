"""
April 2026 report — fetches statements, generates 7 PRD infographics, emails them.
"""
import sys, json, logging, base64
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

logging.basicConfig(level=logging.INFO,
                    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger("april_report")

from src.email_scanner import get_gmail_service
from src.pdf_unlocker import unlock_pdf
from src.statement_parser import parse_statement
from src.spending_analyzer import analyze_spending
from src.infographic_prd import generate_all
import config

DOWNLOAD_DIR = Path("downloads")
DOWNLOAD_DIR.mkdir(exist_ok=True)

logger.info("=== April 2026 Report ===")
gmail = get_gmail_service()

# April statements land in Gmail roughly Mar 20 – May 5
found = []
for bank, cfg in config.BANK_STATEMENT_CONFIG.items():
    subject = cfg["subject"]
    query   = f'subject:"{subject}" has:attachment after:2026/03/20 before:2026/05/05'
    logger.info(f"Searching {bank}: {query}")
    resp = gmail.users().messages().list(userId="me", q=query, maxResults=5).execute()
    msgs = resp.get("messages", [])
    if not msgs:
        logger.warning(f"No April statement for {bank}")
        continue
    msg_id = msgs[0]["id"]
    msg    = gmail.users().messages().get(userId="me", id=msg_id, format="full").execute()
    for part in msg.get("payload", {}).get("parts", []):
        fname = part.get("filename", "")
        if part.get("mimeType") == "application/pdf" or fname.lower().endswith(".pdf"):
            att_id = part.get("body", {}).get("attachmentId")
            if not att_id: continue
            att  = gmail.users().messages().attachments().get(
                userId="me", messageId=msg_id, id=att_id).execute()
            out  = DOWNLOAD_DIR / (fname or f"{bank}_apr.pdf")
            out.write_bytes(base64.urlsafe_b64decode(att["data"]))
            found.append({"bank": bank, "pdf_path": str(out)})
            logger.info(f"Downloaded {bank}: {out.name}")
            break

if not found:
    logger.error("No April statements found. Exiting.")
    sys.exit(1)

logger.info(f"Found: {[f['bank'] for f in found]}")

all_txns = []
for stmt in found:
    bank = stmt["bank"]
    pdf  = Path(stmt["pdf_path"])
    try:
        unlocked = unlock_pdf(pdf, config.PDF_PASSWORDS.get(bank, config.PDF_PASSWORD))
        txns     = parse_statement(unlocked, bank)
        for t in txns: t["bank"] = bank
        all_txns.extend(txns)
        logger.info(f"{bank}: {len(txns)} transactions")
    except Exception as e:
        logger.error(f"Failed {bank}: {e}")

if not all_txns:
    logger.error("No transactions extracted. Exiting.")
    sys.exit(1)

logger.info(f"Total: {len(all_txns)} transactions")
summary = analyze_spending(all_txns)
month   = summary.get("month", "2026-04")

# Load all summaries for trends
with open("memory/monthly_summaries.json") as f:
    all_summaries = json.load(f)

logger.info("Generating 7 infographic PNGs...")
image_paths = generate_all(summary, all_summaries)
logger.info(f"Generated {len(image_paths)} charts")

# Send email with all 7 PNGs attached
from src.email_sender import get_gmail_service as _gs
import email.mime.multipart, email.mime.text, email.mime.image, email.mime.base
import email.encoders

income   = summary.get("total_credit", 0)
spending = summary.get("total_debit",  0)
net      = summary.get("net", 0)
sav_pct  = (net / income * 100) if income else 0

try:
    from datetime import datetime as _dt
    month_label = _dt.strptime(month, "%Y-%m").strftime("%B %Y")
except Exception:
    month_label = month

body_text = f"""Your Finance Report — {month_label}

Total Income:   AED {income:,.2f}
Total Spending: AED {spending:,.2f}
Net Savings:    AED {net:,.2f}
Savings Rate:   {sav_pct:.1f}%

7 infographic attachments are included:
  01 — 360° Monthly Summary
  02 — Month-on-Month Trends
  03 — Mashreq Card Breakdown
  04 — Emirates Islamic Card Breakdown
  05 — Subscriptions Overview
  06 — Cash Flow & Essential vs Lifestyle
  07 — Spending Optimisation Highlights

—
MoneyLens Finance Agent
"""

import base64 as _b64
msg = email.mime.multipart.MIMEMultipart()
msg["Subject"] = f"Your Finance Report — {month_label}"
msg["From"]    = config.REPORT_EMAIL
msg["To"]      = config.REPORT_EMAIL
msg.attach(email.mime.text.MIMEText(body_text, "plain"))

for path in image_paths:
    if path and path.exists():
        with open(path, "rb") as f:
            img = email.mime.image.MIMEImage(f.read(), _subtype="png")
        img.add_header("Content-Disposition", "attachment", filename=path.name)
        msg.attach(img)

raw = _b64.urlsafe_b64encode(msg.as_bytes()).decode()
gmail.users().messages().send(userId="me", body={"raw": raw}).execute()
logger.info(f"Email sent to {config.REPORT_EMAIL}")
logger.info("=== April Report Complete ===")
