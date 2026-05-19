import json
import logging
from collections import defaultdict
from datetime import datetime
from pathlib import Path

import anthropic

import config

logger = logging.getLogger(__name__)

MEMORY_DIR = Path(__file__).parent.parent / "memory"
HISTORY_FILE = MEMORY_DIR / "transactions_history.json"
SUMMARIES_FILE = MEMORY_DIR / "monthly_summaries.json"

INSIGHT_PROMPT = """You are a personal finance advisor for a UAE professional.

Current month: {current_month}
Summary:
- Total Income: AED {total_credit:.2f}
- Total Spending: AED {total_debit:.2f}
- Net Cashflow: AED {net:.2f}
- Transactions: {transaction_count}
- Banks: {banks}
- Spending by category: {categories}

Past 3 months context:
{past_context}

Write 5-7 WhatsApp bullet points (use emojis) that:
1. Summarize this month's spending
2. Highlight the biggest spending category
3. Compare to past months (if data available)
4. Give 1-2 actionable tips
5. End with a positive/motivating note

Keep it concise and friendly. Use AED currency."""


def analyze_spending(transactions: list[dict]) -> dict:
    # Derive month from transaction dates, not today's date
    dates = [t.get("date", "") for t in transactions if t.get("date")]
    current_month = sorted(dates)[0][:7] if dates else datetime.now().strftime("%Y-%m")

    summary = _compute_summary(transactions, current_month)

    history = _load_json(SUMMARIES_FILE)
    past_summaries = {
        k: v for k, v in history.items()
        if k != current_month
    }
    past_3 = dict(sorted(past_summaries.items(), reverse=True)[:3])

    insight = _get_claude_insight(summary, past_3)
    summary["insight"] = insight

    # Save raw transactions to history
    tx_history = _load_json(HISTORY_FILE)
    tx_history[current_month] = transactions
    _save_json(HISTORY_FILE, tx_history)

    # Save summary to monthly summaries
    history[current_month] = {k: v for k, v in summary.items() if k != "insight"}
    _save_json(SUMMARIES_FILE, history)

    logger.info(f"Saved analysis for {current_month} to memory")
    return summary


def _compute_summary(transactions: list[dict], month: str) -> dict:
    total_credit = 0.0
    total_debit = 0.0
    categories: dict[str, float] = defaultdict(float)
    banks: set[str] = set()

    income_breakdown: dict[str, float] = defaultdict(float)

    for t in transactions:
        amount = float(t.get("amount", 0))
        if t.get("type") == "credit":
            total_credit += amount
            income_breakdown[t.get("category", "Other Income")] += amount
        else:
            total_debit += amount
            categories[t.get("category", "Other")] += amount
        if t.get("bank"):
            banks.add(t["bank"])

    return {
        "month": month,
        "total_credit": round(total_credit, 2),
        "total_debit": round(total_debit, 2),
        "net": round(total_credit - total_debit, 2),
        "categories": {k: round(v, 2) for k, v in sorted(categories.items(), key=lambda x: -x[1])},
        "income_breakdown": {k: round(v, 2) for k, v in sorted(income_breakdown.items(), key=lambda x: -x[1])},
        "transaction_count": len(transactions),
        "banks": list(banks),
        "transactions": transactions,
    }


def _get_claude_insight(summary: dict, past_summaries: dict) -> str:
    client = anthropic.Anthropic(api_key=config.ANTHROPIC_API_KEY)

    past_context = "No previous months data available."
    if past_summaries:
        lines = []
        for month, s in past_summaries.items():
            lines.append(
                f"  {month}: Income AED {s.get('total_credit', 0):.2f}, "
                f"Spending AED {s.get('total_debit', 0):.2f}, "
                f"Net AED {s.get('net', 0):.2f}"
            )
        past_context = "\n".join(lines)

    prompt = INSIGHT_PROMPT.format(
        current_month=summary["month"],
        total_credit=summary["total_credit"],
        total_debit=summary["total_debit"],
        net=summary["net"],
        transaction_count=summary["transaction_count"],
        banks=", ".join(summary["banks"]) if summary["banks"] else "Multiple banks",
        categories=json.dumps(summary["categories"]),
        past_context=past_context,
    )

    response = client.messages.create(
        model="claude-opus-4-7",
        max_tokens=2048,
        messages=[{"role": "user", "content": prompt}],
    )

    for block in response.content:
        if block.type == "text":
            return block.text

    return "Unable to generate insight."


def _load_json(path: Path) -> dict:
    if path.exists():
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


def _save_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
