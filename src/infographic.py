import logging
from collections import defaultdict
from datetime import datetime
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
import matplotlib.patches as mpatches
import matplotlib.dates as mdates
import numpy as np
from datetime import datetime as dt

logger = logging.getLogger(__name__)

# ── Palette ────────────────────────────────────────────────────────────────
BG       = "#FFFFFF"
PANEL    = "#F4F6FA"
BORDER   = "#D8DCE8"
WHITE    = "#1A1A2E"   # text on light bg
DIM      = "#6B7280"
SUBTEXT  = "#4B5563"

GREEN    = "#16A34A"
RED      = "#DC2626"
GOLD     = "#D97706"
BLUE     = "#2563EB"
PURPLE   = "#7C3AED"
TEAL     = "#0891B2"
ORANGE   = "#EA580C"
PINK     = "#DB2777"
LIME     = "#65A30D"
CYAN     = "#0284C7"

CATEGORY_COLORS = {
    "Dining & Cafes":     "#DB2777",
    "Groceries":          "#16A34A",
    "Transport":          "#2563EB",
    "Shopping":           "#D97706",
    "Utilities":          "#EA580C",
    "Entertainment":      "#7C3AED",
    "Healthcare":         "#0891B2",
    "Education":          "#65A30D",
    "Travel":             "#C2410C",
    "Cash Withdrawal":    "#6366F1",
    "Transfer Out":       "#94A3B8",
    "Credit Card Payment":"#CBD5E1",
    "Other":              "#9CA3AF",
}

INCOME_COLORS = {
    "Salary":       "#16A34A",
    "Transfer In":  "#2563EB",
    "Refund":       "#D97706",
    "Other Income": "#EA580C",
}

OUTPUT_DIR = Path(__file__).parent.parent / "output"

FINANCIAL_CATS = {"Transfer Out", "Credit Card Payment"}


def generate_infographic(summary: dict) -> Path:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    month_str  = summary.get("month", datetime.now().strftime("%Y-%m"))
    month_label = _month_label(month_str)
    output_path = OUTPUT_DIR / f"spending_{month_str.replace('-', '_')}.png"

    fig = plt.figure(figsize=(18, 11), facecolor=BG)

    # Grid: header | (income | lifestyle pie) | (category bars | trend/merchants)
    outer = gridspec.GridSpec(3, 1, figure=fig,
                              height_ratios=[0.13, 0.42, 0.45],
                              hspace=0.38, left=0.04, right=0.96,
                              top=0.96, bottom=0.04)

    _draw_header(fig, outer[0], summary, month_label)

    row1 = gridspec.GridSpecFromSubplotSpec(1, 2, subplot_spec=outer[1], wspace=0.1)
    _draw_income_panel(fig.add_subplot(row1[0]), summary)
    _draw_spending_split(fig.add_subplot(row1[1]), summary)

    row2 = gridspec.GridSpecFromSubplotSpec(1, 2, subplot_spec=outer[2],
                                            wspace=0.1, width_ratios=[1.3, 0.7])
    _draw_category_bars(fig.add_subplot(row2[0]), summary)
    _draw_top_merchants(fig.add_subplot(row2[1]), summary)

    fig.savefig(str(output_path), dpi=150, bbox_inches="tight", facecolor=BG)
    plt.close(fig)
    logger.info(f"Infographic saved to {output_path}")
    return output_path


# ── Header: 4 KPI cards ────────────────────────────────────────────────────
def _draw_header(fig, spec, summary, month_label):
    ax = fig.add_subplot(spec)
    ax.set_facecolor(BG)
    ax.axis("off")

    income   = summary.get("total_credit", 0)
    spending = summary.get("total_debit", 0)
    net      = summary.get("net", 0)
    savings_rate = (net / income * 100) if income else 0
    lifestyle_spend = sum(v for k, v in summary.get("categories", {}).items()
                          if k not in FINANCIAL_CATS)

    kpis = [
        ("TOTAL INCOME",        f"AED {income:,.0f}",           GREEN),
        ("TOTAL OUTFLOW",       f"AED {spending:,.0f}",         RED),
        ("LIFESTYLE SPENDING",  f"AED {lifestyle_spend:,.0f}",  ORANGE),
        ("NET SAVED",           f"AED {net:+,.0f}",             GREEN if net >= 0 else RED),
        ("SAVINGS RATE",        f"{savings_rate:.1f}%",         GOLD),
    ]

    ax.text(0.5, 0.92, f"Personal Finance Dashboard  ·  {month_label}",
            transform=ax.transAxes, ha="center", va="top",
            fontsize=16, fontweight="bold", color=WHITE)

    n = len(kpis)
    for i, (label, value, color) in enumerate(kpis):
        x = 0.05 + i * (0.9 / (n - 1))
        ax.text(x, 0.38, label, transform=ax.transAxes,
                ha="center", va="center", color=DIM, fontsize=8, fontweight="bold")
        ax.text(x, 0.1, value, transform=ax.transAxes,
                ha="center", va="center", color=color, fontsize=13, fontweight="bold")


# ── Income sources ─────────────────────────────────────────────────────────
def _draw_income_panel(ax, summary):
    _panel_bg(ax)
    income = {k: v for k, v in summary.get("income_breakdown", {}).items()
              if k not in ("Credit Card Payment",)}  # exclude card payments from income display
    if not income:
        _no_data(ax, "No income data")
        return

    total  = sum(income.values())
    labels = list(income.keys())
    values = list(income.values())
    colors = [INCOME_COLORS.get(l, BLUE) for l in labels]
    y_pos  = np.arange(len(labels))

    bars = ax.barh(y_pos, values, color=colors, height=0.52,
                   edgecolor=BG, linewidth=0.8)

    # Background track
    for y in y_pos:
        ax.barh(y, max(values) * 1.0, color=BORDER, height=0.52,
                edgecolor="none", zorder=0)
    ax.barh(y_pos, values, color=colors, height=0.52,
            edgecolor=BG, linewidth=0.8, zorder=1)

    for bar, val, color in zip(bars, values, colors):
        pct = val / total * 100 if total else 0
        ax.text(bar.get_width() + total * 0.012,
                bar.get_y() + bar.get_height() / 2,
                f"AED {val:,.0f}  ({pct:.0f}%)",
                va="center", ha="left", color=color, fontsize=9, fontweight="bold")

    ax.set_yticks(y_pos)
    ax.set_yticklabels(labels, color=WHITE, fontsize=10)
    ax.set_xlim(0, max(values) * 1.65)
    ax.xaxis.set_visible(False)
    ax.spines[:].set_color(BORDER)
    ax.tick_params(colors=DIM)
    _title(ax, "INCOME SOURCES")
    ax.text(0.98, 0.04, f"Total  AED {total:,.0f}",
            transform=ax.transAxes, ha="right", va="bottom",
            color=GREEN, fontsize=10, fontweight="bold")


# ── Spending split: financial vs lifestyle donut ───────────────────────────
def _draw_spending_split(ax, summary):
    _panel_bg(ax)
    cats = summary.get("categories", {})
    if not cats:
        _no_data(ax, "No spending data")
        return

    financial = sum(v for k, v in cats.items() if k in FINANCIAL_CATS)
    lifestyle = sum(v for k, v in cats.items() if k not in FINANCIAL_CATS)
    total     = financial + lifestyle

    # Outer ring: financial vs lifestyle
    outer_vals   = [lifestyle, financial]
    outer_colors = [ORANGE, "#455A64"]
    outer_labels = [f"Lifestyle\nAED {lifestyle:,.0f}", f"Financial\nAED {financial:,.0f}"]

    # Inner ring: lifestyle sub-categories only
    inner_cats   = {k: v for k, v in cats.items() if k not in FINANCIAL_CATS and v > 0}
    inner_labels = list(inner_cats.keys())
    inner_vals   = list(inner_cats.values())
    inner_colors = [CATEGORY_COLORS.get(k, DIM) for k in inner_labels]

    wedge_kw = {"linewidth": 1.5, "edgecolor": BG}

    ax.pie(outer_vals, colors=outer_colors, radius=1.0,
           startangle=90, wedgeprops={**wedge_kw, "width": 0.30})
    ax.pie(inner_vals, colors=inner_colors, radius=0.70,
           startangle=90, wedgeprops={**wedge_kw, "width": 0.45})

    # Centre label
    ax.text(0, 0, f"AED\n{total:,.0f}\ntotal", ha="center", va="center",
            color="#1A1A2E", fontsize=9, fontweight="bold")

    # Legend for outer ring
    legend_patches = [
        mpatches.Patch(color=ORANGE, label=f"Lifestyle  AED {lifestyle:,.0f}"),
        mpatches.Patch(color="#455A64", label=f"Transfers & CC  AED {financial:,.0f}"),
    ]
    ax.legend(handles=legend_patches, loc="lower center",
              bbox_to_anchor=(0, -0.18), ncol=1,
              fontsize=8, frameon=False, labelcolor=WHITE)

    _title(ax, "SPENDING BREAKDOWN")


# ── Category ranked bars ───────────────────────────────────────────────────
def _draw_category_bars(ax, summary):
    _panel_bg(ax)
    cats = summary.get("categories", {})
    if not cats:
        _no_data(ax, "No spending data")
        return

    total  = sum(cats.values())
    labels = list(cats.keys())
    values = list(cats.values())
    colors = [CATEGORY_COLORS.get(l, DIM) for l in labels]
    y_pos  = np.arange(len(labels))

    # Track background
    for y in y_pos:
        ax.barh(y, max(values), color=BORDER, height=0.56,
                edgecolor="none", zorder=0)

    ax.barh(y_pos, values, color=colors, height=0.56,
            edgecolor=BG, linewidth=0.5, zorder=1)

    for bar, val, label, color in zip(ax.patches[len(labels):], values, labels, colors):
        pct = val / total * 100 if total else 0
        ax.text(bar.get_width() + total * 0.004,
                bar.get_y() + bar.get_height() / 2,
                f"AED {val:,.0f}   {pct:.1f}%",
                va="center", ha="left", color=color, fontsize=8.5)

    ax.set_yticks(y_pos)
    ax.set_yticklabels(labels, color=WHITE, fontsize=9.5)
    ax.set_xlim(0, max(values) * 1.52)
    ax.xaxis.set_visible(False)
    ax.spines[:].set_color(BORDER)
    ax.tick_params(colors=DIM)
    _title(ax, "SPENDING BY CATEGORY")


# ── Top merchants ──────────────────────────────────────────────────────────
def _draw_top_merchants(ax, summary):
    _panel_bg(ax)
    transactions = summary.get("transactions", [])

    if not transactions:
        # Fall back to a savings insight box
        _draw_savings_insight(ax, summary)
        return

    merchant_totals: dict[str, float] = defaultdict(float)
    for t in transactions:
        if t.get("type") == "debit" and t.get("category") not in FINANCIAL_CATS:
            merchant_totals[t.get("description", "Unknown")] += float(t.get("amount", 0))

    top = sorted(merchant_totals.items(), key=lambda x: -x[1])[:8]
    if not top:
        _draw_savings_insight(ax, summary)
        return

    labels = [t[0][:22] for t in top]
    values = [t[1] for t in top]
    colors = [CATEGORY_COLORS.get("Dining & Cafes", PINK)] * len(values)
    y_pos  = np.arange(len(labels))

    for y in y_pos:
        ax.barh(y, max(values), color=BORDER, height=0.55, edgecolor="none", zorder=0)
    ax.barh(y_pos, values, color=BLUE, height=0.55,
            edgecolor=BG, linewidth=0.5, zorder=1, alpha=0.85)

    for bar, val in zip(ax.patches[len(labels):], values):
        ax.text(bar.get_width() + max(values) * 0.02,
                bar.get_y() + bar.get_height() / 2,
                f"AED {val:,.0f}", va="center", ha="left",
                color=BLUE, fontsize=8)

    ax.set_yticks(y_pos)
    ax.set_yticklabels(labels, color=WHITE, fontsize=8.5)
    ax.set_xlim(0, max(values) * 1.5)
    ax.xaxis.set_visible(False)
    ax.spines[:].set_color(BORDER)
    ax.tick_params(colors=DIM)
    _title(ax, "TOP MERCHANTS")


def _draw_savings_insight(ax, summary):
    """Shown when no transaction-level merchant data is available."""
    ax.axis("off")
    income   = summary.get("total_credit", 0)
    spending = summary.get("total_debit", 0)
    net      = summary.get("net", 0)
    savings_rate = (net / income * 100) if income else 0
    cats     = summary.get("categories", {})
    lifestyle = {k: v for k, v in cats.items() if k not in FINANCIAL_CATS}
    top_cat  = max(lifestyle, key=lifestyle.get) if lifestyle else "N/A"
    top_val  = lifestyle.get(top_cat, 0)

    lines = [
        ("Biggest lifestyle spend", f"{top_cat}  AED {top_val:,.0f}", ORANGE),
        ("Financial transfers",     f"AED {cats.get('Transfer Out', 0):,.0f}", DIM),
        ("Card payments",           f"AED {cats.get('Credit Card Payment', 0):,.0f}", DIM),
        ("Savings rate",            f"{savings_rate:.1f}%",  GREEN if savings_rate >= 20 else GOLD),
        ("Net cashflow",            f"AED {net:+,.0f}", GREEN if net >= 0 else RED),
    ]

    y = 0.88
    for label, value, color in lines:
        ax.text(0.06, y, label, transform=ax.transAxes,
                va="top", color=SUBTEXT, fontsize=8.5)
        ax.text(0.06, y - 0.09, value, transform=ax.transAxes,
                va="top", color=color, fontsize=11, fontweight="bold")
        y -= 0.20

    _title(ax, "KEY INSIGHTS")


# ── Helpers ────────────────────────────────────────────────────────────────
def _panel_bg(ax):
    ax.set_facecolor(PANEL)
    for spine in ax.spines.values():
        spine.set_color(BORDER)
        spine.set_linewidth(0.8)


def _title(ax, text):
    ax.set_title(text, color=SUBTEXT, fontsize=9, fontweight="bold",
                 pad=10, loc="left")


def _no_data(ax, msg):
    ax.text(0.5, 0.5, msg, ha="center", va="center",
            color=DIM, fontsize=10, transform=ax.transAxes)
    ax.axis("off")


def _month_label(month_str: str) -> str:
    try:
        return dt.strptime(month_str, "%Y-%m").strftime("%B %Y")
    except Exception:
        return month_str
