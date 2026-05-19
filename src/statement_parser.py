import json
import logging
import re
from pathlib import Path

import anthropic
import pdfplumber

import config

logger = logging.getLogger(__name__)

EXTRACT_PROMPT = """You are a bank statement parser. Extract ALL transactions from the text below.

Return ONLY a valid JSON array of transaction objects. No explanation, no markdown, no code blocks.

Each transaction object must have exactly these fields:
- "date": string in "YYYY-MM-DD" format
- "description": string (merchant/description, keep it concise)
- "amount": number (always positive)
- "type": "debit" or "credit"
- "category": use ONLY one of the values below based on type:

For CREDIT transactions:
  - "Salary" — employer payroll, salary payments from companies
  - "Transfer In" — inward remittances, transfers from individuals, peer payments
  - "Refund" — insurance claims, cashback, refunds
  - "Other Income" — any other credit not fitting above

For DEBIT transactions:
  - "Groceries" — supermarkets, hypermarkets, grocery stores (Carrefour, Spinneys, Lulu, Waitrose, Choithrams, Geant, etc.)
  - "Dining & Cafes" — restaurants, cafes, fast food, food delivery (Talabat, Deliveroo, Zomato, etc.)
  - "Transport" — fuel, petrol, parking, taxi, Uber, Careem, metro, Salik, RTA
  - "Shopping" — retail clothing, electronics, gadgets, Amazon, Noon, department stores
  - "Utilities" — telecom, Du, Etisalat, electricity, DEWA, water, internet, phone bills
  - "Entertainment" — movies, events, gyms, subscriptions, Netflix, streaming, sports
  - "Healthcare" — pharmacy, clinic, hospital, medical, dental, optician
  - "Education" — schools, courses, books, training, tuition
  - "Travel" — hotels, airlines, flydubai, Emirates, holiday packages, Airbnb
  - "Transfer Out" — telegraphic transfers, outward remittances, bank transfers to other accounts, cheque payments
  - "Credit Card Payment" — credit card bill payments
  - "Cash Withdrawal" — ATM withdrawals
  - "Other" — anything not fitting above

Bank: {bank_name}

Statement text:
{statement_text}

Return JSON array only:"""


def parse_statement(pdf_path: Path, bank_name: str) -> list[dict]:
    logger.info(f"Parsing {bank_name} statement: {pdf_path}")
    text = _extract_text(pdf_path)
    if not text.strip():
        logger.warning(f"No text extracted from {pdf_path}")
        return []
    transactions = _extract_with_claude(text, bank_name)
    logger.info(f"Extracted {len(transactions)} transactions from {bank_name}")
    return transactions


def _extract_text(pdf_path: Path) -> str:
    pages = []
    with pdfplumber.open(str(pdf_path)) as pdf:
        for page in pdf.pages:
            text = page.extract_text()
            if text:
                pages.append(text)
    return "\n\n".join(pages)[:80_000]


def _extract_with_claude(text: str, bank_name: str) -> list[dict]:
    client = anthropic.Anthropic(api_key=config.ANTHROPIC_API_KEY)

    prompt = EXTRACT_PROMPT.format(bank_name=bank_name, statement_text=text)

    response = client.messages.create(
        model="claude-opus-4-7",
        max_tokens=16000,
        messages=[{"role": "user", "content": prompt}],
    )

    raw = response.content[0].text.strip()

    # Strip markdown code blocks if present
    raw = re.sub(r"^```(?:json)?\s*", "", raw)
    raw = re.sub(r"\s*```$", "", raw)

    try:
        transactions = json.loads(raw)
        if not isinstance(transactions, list):
            logger.error("Claude returned non-list JSON")
            return []
        return _validate_transactions(transactions)
    except json.JSONDecodeError as e:
        logger.error(f"JSON parse error from Claude response: {e}")
        logger.debug(f"Raw response: {raw[:500]}")
        return []


def _validate_transactions(transactions: list) -> list[dict]:
    valid = []
    required = {"date", "description", "amount", "type", "category"}
    valid_types = {"debit", "credit"}
    valid_categories = {
        # Credit
        "Salary", "Transfer In", "Refund", "Other Income",
        # Debit
        "Groceries", "Dining & Cafes", "Transport", "Shopping",
        "Utilities", "Entertainment", "Healthcare", "Education",
        "Travel", "Transfer Out", "Credit Card Payment", "Cash Withdrawal", "Other",
    }

    for t in transactions:
        if not isinstance(t, dict):
            continue
        if not required.issubset(t.keys()):
            continue
        if t.get("type") not in valid_types:
            t["type"] = "debit"
        if t.get("category") not in valid_categories:
            t["category"] = "Other Income" if t.get("type") == "credit" else "Other"
        try:
            t["amount"] = abs(float(t["amount"]))
        except (ValueError, TypeError):
            continue
        valid.append(t)

    return valid
