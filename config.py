import os
from dotenv import load_dotenv

load_dotenv()

GMAIL_CREDENTIALS_PATH = os.getenv("GMAIL_CREDENTIALS_PATH", "credentials.json")
GMAIL_TOKEN_PATH = os.getenv("GMAIL_TOKEN_PATH", "token.json")
PDF_PASSWORD = os.getenv("PDF_PASSWORD", "")

PDF_PASSWORDS = {
    "ENBD":             os.getenv("PDF_PASSWORD_ENBD",             PDF_PASSWORD),
    "Emirates Islamic": os.getenv("PDF_PASSWORD_EMIRATES_ISLAMIC", PDF_PASSWORD),
    "Mashreq":          os.getenv("PDF_PASSWORD_MASHREQ",          "05061990"),
}

ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")

REPORT_EMAIL = os.getenv("REPORT_EMAIL", "iwaqas321@gmail.com")

BANK_STATEMENT_CONFIG = {
    "ENBD": {
        "subject": "Emirates NBD statement for CURRENT ACCOUNT ending with 2702",
    },
    "Emirates Islamic": {
        "subject": "Statement of your Emirates Islamic Credit Card",
    },
    "Mashreq": {
        # Partial match — Gmail will find any month/year suffix
        "subject": "Your Mashreq Credit Card Statement for the month of",
    },
}

STATEMENT_LOOKBACK_DAYS = 62  # covers full previous month when run on the 1st
