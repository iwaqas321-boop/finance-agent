import json
import logging
import sys
from datetime import datetime
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from src.email_scanner import search_statements
from src.email_sender import get_gmail_service, send_prd_email
from src.pdf_unlocker import unlock_pdf
from src.statement_parser import parse_statement
from src.spending_analyzer import analyze_spending, SUMMARIES_FILE
from src.infographic_prd import generate_all
import config

DOWNLOAD_DIR = Path(__file__).parent / "downloads"
OUTPUT_DIR = Path(__file__).parent / "output"


def setup_logging():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    month_tag = datetime.now().strftime("%Y%m")
    log_file = OUTPUT_DIR / f"finance_agent_{month_tag}.log"

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        handlers=[
            logging.FileHandler(str(log_file), encoding="utf-8"),
            logging.StreamHandler(sys.stdout),
        ],
    )


def run():
    setup_logging()
    logger = logging.getLogger("main")
    logger.info("=== Finance Agent Starting ===")

    # Step 1: Scan Gmail for bank statements
    logger.info("Step 1: Scanning Gmail for bank statements")
    try:
        gmail_service = get_gmail_service()
        statements = search_statements(gmail_service, DOWNLOAD_DIR)
    except Exception as e:
        logger.error(f"Gmail scan failed: {e}")
        statements = []

    if not statements:
        logger.warning("No bank statements found. Exiting.")
        return

    logger.info(f"Found {len(statements)} statement(s): {[s['bank'] for s in statements]}")

    # Step 2: Unlock PDFs and parse transactions
    logger.info("Step 2: Unlocking PDFs and parsing transactions")
    all_transactions = []

    for stmt in statements:
        bank = stmt["bank"]
        pdf_path = Path(stmt["pdf_path"])

        try:
            password = config.PDF_PASSWORDS.get(bank, config.PDF_PASSWORD)
            unlocked_path = unlock_pdf(pdf_path, password)
            transactions = parse_statement(unlocked_path, bank)
            # Tag each transaction with its bank
            for t in transactions:
                t["bank"] = bank
            all_transactions.extend(transactions)
            logger.info(f"{bank}: {len(transactions)} transactions parsed")
        except Exception as e:
            logger.error(f"Failed to process {bank} statement: {e}")

    if not all_transactions:
        logger.warning("No transactions extracted from any statement. Exiting.")
        return

    logger.info(f"Total transactions extracted: {len(all_transactions)}")

    # Step 3: Analyze spending with Claude
    logger.info("Step 3: Analyzing spending behavior")
    try:
        summary = analyze_spending(all_transactions)
        logger.info(
            f"Analysis complete — Income: AED {summary['total_credit']:.2f}, "
            f"Spending: AED {summary['total_debit']:.2f}, "
            f"Net: AED {summary['net']:.2f}"
        )
    except Exception as e:
        logger.error(f"Spending analysis failed: {e}")
        return

    # Step 4: Generate PRD infographics (7 charts)
    logger.info("Step 4: Generating PRD infographics")
    try:
        all_summaries = {}
        if SUMMARIES_FILE.exists():
            with open(SUMMARIES_FILE, "r", encoding="utf-8") as f:
                all_summaries = json.load(f)
        image_paths = generate_all(summary, all_summaries)
        logger.info(f"Generated {len(image_paths)} PRD charts")
    except Exception as e:
        logger.error(f"Infographic generation failed: {e}")
        image_paths = []

    # Step 5: Send PRD email report
    logger.info("Step 5: Sending PRD email report")
    try:
        success = send_prd_email(summary, image_paths, gmail_service)
        if success:
            logger.info("PRD email report sent successfully")
        else:
            logger.error("PRD email report failed to send")
    except Exception as e:
        logger.error(f"Email send failed: {e}")

    logger.info("=== Finance Agent Complete ===")


if __name__ == "__main__":
    run()
