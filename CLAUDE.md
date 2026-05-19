# Finance Agent

Automated monthly finance report agent for UAE bank statements.

## What it does

1. Scans Gmail for PDF statements from ENBD, RAK Bank, and Mashreq
2. Unlocks password-protected PDFs (password: in `.env`)
3. Uses Claude to parse transactions from any statement format
4. Analyzes spending behavior and compares to previous months
5. Generates a dark-themed infographic chart
6. Sends report via WhatsApp (Twilio)

## Setup

### 1. Install dependencies
```
pip install -r requirements.txt
```

### 2. Configure credentials
```
cp .env.example .env
# Edit .env with your actual credentials
```

### 3. Gmail API Setup
- Go to Google Cloud Console → APIs & Services → Credentials
- Create OAuth 2.0 Client ID (Desktop App)
- Download as `credentials.json` and place in `finance-agent/`
- First run will open a browser to authorize Gmail access

### 4. Twilio WhatsApp Setup
- Sign up at twilio.com
- Activate WhatsApp Sandbox in Twilio console
- Join sandbox by sending the join code to their WhatsApp number
- Set TWILIO_FROM_NUMBER to `whatsapp:+14155238886` (sandbox)
- Set WHATSAPP_TO_NUMBER to your WhatsApp number with country code

### 5. Run manually
```
cd finance-agent
python main.py
```

### 6. Schedule monthly (Windows Task Scheduler)
```
schtasks /create /xml schedules\monthly_task.xml /tn "FinanceAgent"
```

## Project Structure

```
finance-agent/
  main.py                    # Orchestrator
  config.py                  # All settings (reads from .env)
  requirements.txt
  .env                       # Your credentials (gitignored)
  .env.example
  credentials.json           # Gmail OAuth (gitignored)
  token.json                 # Gmail access token (auto-generated)
  src/
    email_scanner.py         # Gmail search and PDF download
    pdf_unlocker.py          # pikepdf password removal
    statement_parser.py      # Claude-powered universal parser
    spending_analyzer.py     # Analysis + memory + Claude insights
    infographic.py           # Dark-themed matplotlib charts
    whatsapp_sender.py       # Twilio WhatsApp delivery
  memory/
    transactions_history.json  # Raw transactions by month (YYYY-MM)
    monthly_summaries.json     # Analyzed summaries for trend comparison
  output/
    spending_YYYY_MM.png     # Monthly infographic
    finance_agent_YYYYMM.log # Run logs
  downloads/                 # Temporary PDF storage
  schedules/
    monthly_task.xml         # Windows Task Scheduler config
```

## Memory System

The agent stores history in `memory/`:
- `transactions_history.json` — raw transactions keyed by `"YYYY-MM"`
- `monthly_summaries.json` — computed summaries for month-over-month trend analysis

Claude uses the past 3 months of summaries to generate contextual insights.

## Supported Banks

- **ENBD** (Emirates NBD)
- **RAK Bank**
- **Mashreq**

Claude parses any PDF format — no bank-specific code needed.
