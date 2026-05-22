"""
PRD-compliant infographic generator — 7 separate PNGs.
All charts use generous padding and explicit label placement to prevent overlap.
"""
import logging
from collections import defaultdict
from datetime import datetime as dt
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np

logger = logging.getLogger(__name__)

OUTPUT_DIR = Path(__file__).parent.parent / "output"

# ── Palette (light, WCAG AA) ──────────────────────────────────────────────────
BG    = "#FFFFFF"
PANEL = "#F6F8FA"
BORD  = "#D0D7DE"
T1    = "#1F2328"
T2    = "#57606A"
T3    = "#8C959F"

BLUE   = "#0969DA"
GREEN  = "#1A7F37"
RED    = "#CF222E"
PURPLE = "#8250DF"
ORANGE = "#E16F24"
TEAL   = "#1B7C83"
GOLD   = "#9A6700"
PINK   = "#BF3989"
LIME   = "#4D8A10"

CAT_COLORS = {
    "Food":          PINK,
    "Dining & Cafes":PINK,
    "Groceries":     BLUE,
    "Travel":        TEAL,
    "Shopping":      GOLD,
    "Fuel":          ORANGE,
    "Transport":     ORANGE,
    "Subscriptions": PURPLE,
    "Entertainment": PURPLE,
    "Health":        GREEN,
    "Healthcare":    GREEN,
    "Utilities":     RED,
    "Insurance":     LIME,
    "Fees":          T3,
    "Other":         T3,
}

SUB_KEYWORDS = [
    "NETFLIX", "APPLE.COM", "GOOGLE ONE", "NOON ONE",
    "AMAZON PRIME", "GYMNATION", "PLAYTOMIC", "GENSPARK",
    "SPOTIFY", "YOUTUBE", "DISNEY", "HBO", "CHATGPT",
    "MICROSOFT", "ADOBE", "DROPBOX", "ICLOUD",
]

ESSENTIAL_CATS  = {"Groceries", "Utilities", "Fuel", "Transport",
                   "Health", "Healthcare", "Insurance"}
LIFESTYLE_CATS  = {"Food", "Dining & Cafes", "Entertainment", "Shopping",
                   "Travel", "Subscriptions", "Entertainment", "Other"}

FIGSIZE = (9, 11.25)   # 1080×1350 at 120 DPI
DPI     = 120


# ─────────────────────────────────────────────────────────────────────────────
# Public entry point
# ─────────────────────────────────────────────────────────────────────────────
def generate_all(summary: dict, all_summaries: dict) -> list[Path]:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    month = summary.get("month", dt.now().strftime("%Y-%m"))
    txns  = summary.get("transactions", [])

    paths = [
        _chart_01_summary(summary, month),
        _chart_02_trends(all_summaries, month),
        _chart_03_card(txns, "Mashreq", month),
        _chart_04_card(txns, "Emirates Islamic", month),
        _chart_05_subscriptions(txns, month),
        _chart_06_cashflow(summary, month),
        _chart_07_optimisation(summary, txns, all_summaries, month),
    ]
    return [p for p in paths if p]


# ─────────────────────────────────────────────────────────────────────────────
# 01 — 360° Summary
# ─────────────────────────────────────────────────────────────────────────────
def _chart_01_summary(summary: dict, month: str) -> Path:
    fig, axes = plt.subplots(3, 1, figsize=FIGSIZE, facecolor=BG,
                             gridspec_kw={"height_ratios": [0.12, 0.35, 0.53],
                                          "hspace": 0.45})
    fig.subplots_adjust(left=0.08, right=0.92, top=0.95, bottom=0.04)

    total_in  = summary.get("total_credit", 0)
    total_out = summary.get("total_debit",  0)
    net       = summary.get("net", 0)
    sav_pct   = (net / total_in * 100) if total_in else 0
    cats      = summary.get("categories", {})
    lifestyle = {k: v for k, v in cats.items()
                 if k not in ("Transfer Out", "Credit Card Payment", "Cash Withdrawal")}

    # Header
    ax = axes[0]; ax.axis("off")
    ax.set_facecolor(BLUE)
    fig.patches.append(mpatches.FancyBboxPatch(
        (0.0, 0.88), 1.0, 0.12, transform=fig.transFigure,
        boxstyle="square,pad=0", facecolor=BLUE, zorder=0,
    ))
    ax.text(0.05, 0.5, "MoneyLens  —  360° Monthly Summary",
            transform=ax.transAxes, color="white",
            fontsize=14, fontweight="bold", va="center")
    ax.text(0.95, 0.5, _month_label(month),
            transform=ax.transAxes, color="#CAE1FF",
            fontsize=11, va="center", ha="right")

    # KPI cards
    ax2 = axes[1]; ax2.axis("off"); ax2.set_facecolor(PANEL)
    _panel_border(ax2)
    kpis = [
        ("Total Income",  f"AED {total_in:,.0f}",  GREEN),
        ("Total Spending",f"AED {total_out:,.0f}", RED),
        ("Net Savings",   f"AED {net:,.0f}",        BLUE),
        ("Savings Rate",  f"{sav_pct:.1f}%",        PURPLE),
    ]
    for i, (lbl, val, col) in enumerate(kpis):
        x = 0.13 + (i % 2) * 0.50
        y = 0.72 if i < 2 else 0.24
        ax2.add_patch(mpatches.FancyBboxPatch(
            (x - 0.12, y - 0.18), 0.44, 0.34,
            boxstyle="round,pad=0.02", linewidth=1.5,
            edgecolor=col, facecolor=BG,
            transform=ax2.transAxes,
        ))
        ax2.text(x + 0.10, y + 0.08, lbl, color=T2, fontsize=9.5,
                 ha="center", va="center", transform=ax2.transAxes)
        ax2.text(x + 0.10, y - 0.08, val, color=col, fontsize=15,
                 fontweight="bold", ha="center", va="center",
                 transform=ax2.transAxes)
    ax2.set_title("Key Metrics", color=T1, fontsize=11,
                  fontweight="bold", pad=10, loc="left")

    # Category breakdown (horizontal bar)
    ax3 = axes[2]; _panel_bg(ax3)
    if lifestyle:
        exp    = dict(sorted(lifestyle.items(), key=lambda x: x[1]))
        labels = list(exp.keys())
        vals   = list(exp.values())
        colors = [CAT_COLORS.get(k, T3) for k in labels]
        y_pos  = np.arange(len(labels))
        bars   = ax3.barh(y_pos, vals, color=colors, height=0.5,
                          edgecolor="white", linewidth=0.5)
        ax3.set_yticks(y_pos)
        ax3.set_yticklabels(labels, fontsize=9.5, color=T1)
        ax3.set_xlabel("Amount (AED)", color=T2, fontsize=9)
        ax3.tick_params(axis="x", colors=T2, labelsize=8)
        _clean_spines(ax3)
        max_v = max(vals)
        ax3.set_xlim(0, max_v * 1.35)
        for bar, val in zip(bars, vals):
            ax3.text(bar.get_width() + max_v * 0.015,
                     bar.get_y() + bar.get_height() / 2,
                     f"AED {val:,.0f}", va="center", ha="left",
                     color=T2, fontsize=8.5)
    ax3.set_title("Spending by Category", color=T1, fontsize=11,
                  fontweight="bold", pad=10, loc="left")

    _footer(fig, month, summary.get("transaction_count", 0), "01 of 07")
    return _save(fig, f"01_summary_{month}.png")


# ─────────────────────────────────────────────────────────────────────────────
# 02 — Month-on-Month Trends
# ─────────────────────────────────────────────────────────────────────────────
def _chart_02_trends(all_summaries: dict, month: str) -> Path:
    months = sorted(all_summaries.keys())[-6:]
    labels = [_month_label(m) for m in months]

    income   = [all_summaries[m].get("total_credit", 0) for m in months]
    spending = [all_summaries[m].get("total_debit",  0) for m in months]
    savings  = [all_summaries[m].get("net", 0)          for m in months]

    fig, axes = plt.subplots(3, 1, figsize=FIGSIZE, facecolor=BG,
                             gridspec_kw={"hspace": 0.55})
    fig.subplots_adjust(left=0.10, right=0.92, top=0.91, bottom=0.06)
    fig.suptitle(f"Month-on-Month Trends  —  {_month_label(month)}",
                 fontsize=14, fontweight="bold", color=T1, y=0.97)

    datasets = [
        ("Income",   income,   GREEN),
        ("Spending", spending, RED),
        ("Savings",  savings,  BLUE),
    ]
    x = np.arange(len(months))
    for ax, (title, vals, color) in zip(axes, datasets):
        _panel_bg(ax)
        bars = ax.bar(x, vals, color=color, width=0.55,
                      edgecolor="white", linewidth=0.5, alpha=0.85)
        ax.set_xticks(x)
        ax.set_xticklabels(labels, fontsize=8.5, color=T1, rotation=15, ha="right")
        ax.tick_params(axis="y", colors=T2, labelsize=8)
        _clean_spines(ax)
        ax.set_title(title, color=color, fontsize=10, fontweight="bold",
                     pad=6, loc="left")
        max_v = max(vals) if vals else 1
        ax.set_ylim(0, max_v * 1.30)
        for bar, val in zip(bars, vals):
            ax.text(bar.get_x() + bar.get_width() / 2,
                    bar.get_height() + max_v * 0.02,
                    f"AED {val:,.0f}", ha="center", va="bottom",
                    color=T2, fontsize=7.5)

        # MoM delta label
        if len(vals) >= 2 and vals[-2]:
            delta = (vals[-1] - vals[-2]) / vals[-2] * 100
            sign  = "▲" if delta >= 0 else "▼"
            dcol  = GREEN if delta >= 0 else RED
            ax.text(0.98, 0.92, f"{sign} {abs(delta):.1f}% vs prior month",
                    transform=ax.transAxes, ha="right", va="top",
                    color=dcol, fontsize=8.5)

    _footer(fig, month, 0, "02 of 07")
    return _save(fig, f"02_trends_{month}.png")


# ─────────────────────────────────────────────────────────────────────────────
# 03 & 04 — Per-card breakdown
# ─────────────────────────────────────────────────────────────────────────────
def _chart_03_card(txns: list, bank: str, month: str) -> Path:
    num = "03" if bank == "Mashreq" else "04"
    card_txns = [t for t in txns if t.get("bank") == bank and t.get("type") == "debit"]
    if not card_txns:
        return None

    by_cat = defaultdict(float)
    for t in card_txns:
        by_cat[t.get("category", "Other")] += t.get("amount", 0)

    merchant = defaultdict(float)
    for t in card_txns:
        name = t.get("description", "Unknown").upper()
        for sep in (" DUBAI", " ABU ", " SHARJ", " LLC", " FZE", " FZCO", " QLUB"):
            name = name.split(sep)[0]
        merchant[name.strip()[:28]] += t.get("amount", 0)
    top_merchants = sorted(merchant.items(), key=lambda x: x[1], reverse=True)[:7]

    top5_txns = sorted(card_txns, key=lambda t: t.get("amount", 0), reverse=True)[:5]
    total = sum(by_cat.values())

    fig, axes = plt.subplots(3, 1, figsize=FIGSIZE, facecolor=BG,
                             gridspec_kw={"height_ratios": [0.08, 0.42, 0.50],
                                          "hspace": 0.50})
    fig.subplots_adjust(left=0.08, right=0.92, top=0.94, bottom=0.04)

    # Header
    ax0 = axes[0]; ax0.axis("off")
    ax0.text(0.0, 0.65, f"Credit Card  —  {bank}",
             transform=ax0.transAxes, color=BLUE,
             fontsize=14, fontweight="bold", va="center")
    ax0.text(0.0, 0.15, f"Total spend this month:  AED {total:,.2f}",
             transform=ax0.transAxes, color=T2, fontsize=10, va="center")

    # Category breakdown
    ax1 = axes[1]; _panel_bg(ax1)
    cats_s = dict(sorted(by_cat.items(), key=lambda x: x[1]))
    y_pos  = np.arange(len(cats_s))
    bars   = ax1.barh(y_pos, list(cats_s.values()),
                      color=[CAT_COLORS.get(k, T3) for k in cats_s],
                      height=0.55, edgecolor="white", linewidth=0.5)
    ax1.set_yticks(y_pos)
    ax1.set_yticklabels(list(cats_s.keys()), fontsize=9, color=T1)
    ax1.tick_params(axis="x", colors=T2, labelsize=8)
    _clean_spines(ax1)
    max_v = max(cats_s.values()) if cats_s else 1
    ax1.set_xlim(0, max_v * 1.40)
    for bar, (cat, val) in zip(bars, cats_s.items()):
        pct = val / total * 100 if total else 0
        ax1.text(bar.get_width() + max_v * 0.015,
                 bar.get_y() + bar.get_height() / 2,
                 f"AED {val:,.0f}  ({pct:.0f}%)",
                 va="center", ha="left", color=T2, fontsize=8.5)
    ax1.set_title("Spend by Category", color=T1, fontsize=11,
                  fontweight="bold", pad=8, loc="left")

    # Top merchants
    ax2 = axes[2]; _panel_bg(ax2)
    if top_merchants:
        m_names = [m[0] for m in top_merchants]
        m_vals  = [m[1] for m in top_merchants]
        y2      = np.arange(len(m_names))
        bars2   = ax2.barh(y2, m_vals, color=BLUE, height=0.55,
                           edgecolor="white", linewidth=0.5, alpha=0.80)
        ax2.set_yticks(y2)
        ax2.set_yticklabels(m_names, fontsize=8.5, color=T1)
        ax2.tick_params(axis="x", colors=T2, labelsize=8)
        _clean_spines(ax2)
        max_m = max(m_vals)
        ax2.set_xlim(0, max_m * 1.38)
        for bar, val in zip(bars2, m_vals):
            ax2.text(bar.get_width() + max_m * 0.015,
                     bar.get_y() + bar.get_height() / 2,
                     f"AED {val:,.0f}", va="center", ha="left",
                     color=T2, fontsize=8.5)
    ax2.set_title("Top Merchants", color=T1, fontsize=11,
                  fontweight="bold", pad=8, loc="left")

    _footer(fig, month, len(card_txns), f"{num} of 07")
    return _save(fig, f"{num}_{bank.lower().replace(' ', '_')}_{month}.png")


def _chart_04_card(txns, bank, month):
    return _chart_03_card(txns, bank, month)


# ─────────────────────────────────────────────────────────────────────────────
# 05 — Subscriptions
# ─────────────────────────────────────────────────────────────────────────────
def _chart_05_subscriptions(txns: list, month: str) -> Path:
    subs = []
    for t in txns:
        if t.get("type") == "debit":
            if any(kw in t.get("description", "").upper() for kw in SUB_KEYWORDS):
                subs.append(t)
    subs = sorted(subs, key=lambda t: t.get("amount", 0), reverse=True)
    total_monthly = sum(s.get("amount", 0) for s in subs)
    total_annual  = total_monthly * 12

    fig, axes = plt.subplots(2, 1, figsize=FIGSIZE, facecolor=BG,
                             gridspec_kw={"height_ratios": [0.15, 0.85], "hspace": 0.3})
    fig.subplots_adjust(left=0.06, right=0.94, top=0.93, bottom=0.04)
    fig.suptitle(f"Subscriptions Overview  —  {_month_label(month)}",
                 fontsize=14, fontweight="bold", color=T1, y=0.97)

    # Summary row
    ax0 = axes[0]; ax0.axis("off"); ax0.set_facecolor(PANEL)
    _panel_border(ax0)
    for i, (lbl, val, col) in enumerate([
        ("Monthly Total",  f"AED {total_monthly:,.2f}", PURPLE),
        ("Annual Projection", f"AED {total_annual:,.0f}", RED),
        ("Subscriptions",  str(len(subs)), BLUE),
    ]):
        x = 0.17 + i * 0.33
        ax0.text(x, 0.70, lbl, color=T2, fontsize=9, ha="center",
                 va="center", transform=ax0.transAxes)
        ax0.text(x, 0.25, val, color=col, fontsize=13, fontweight="bold",
                 ha="center", va="center", transform=ax0.transAxes)

    # Table
    ax1 = axes[1]; ax1.axis("off"); ax1.set_facecolor(BG)
    cols  = ["Service", "Card", "Monthly (AED)", "Annual (AED)"]
    col_x = [0.02, 0.48, 0.68, 0.85]
    row_h = min(0.85 / max(len(subs) + 2, 1), 0.08)

    # Header
    y = 0.96
    for cx, h in zip(col_x, cols):
        ax1.text(cx, y, h, color=T2, fontsize=9, fontweight="bold",
                 va="top", transform=ax1.transAxes)
    y -= row_h * 0.6
    ax1.plot([0.01, 0.99], [y, y], color=BORD, linewidth=0.8,
             transform=ax1.transAxes)
    y -= row_h * 0.2

    for i, s in enumerate(subs):
        y -= row_h
        if y < 0.04:
            break
        bg = PANEL if i % 2 == 0 else BG
        ax1.add_patch(mpatches.FancyBboxPatch(
            (0.01, y - 0.01), 0.98, row_h,
            boxstyle="square,pad=0", facecolor=bg, linewidth=0,
            transform=ax1.transAxes,
        ))
        amt = s.get("amount", 0)
        ax1.text(col_x[0], y + row_h * 0.35,
                 s.get("description", "")[:38], color=T1, fontsize=8.5,
                 va="center", transform=ax1.transAxes)
        ax1.text(col_x[1], y + row_h * 0.35, s.get("bank", ""),
                 color=T2, fontsize=8, va="center", transform=ax1.transAxes)
        ax1.text(col_x[2], y + row_h * 0.35, f"{amt:,.2f}",
                 color=T1, fontsize=8.5, va="center", transform=ax1.transAxes)
        ax1.text(col_x[3], y + row_h * 0.35, f"{amt * 12:,.0f}",
                 color=T2, fontsize=8, va="center", transform=ax1.transAxes)

    # Total row
    y -= row_h * 1.2
    ax1.plot([0.01, 0.99], [y + row_h, y + row_h], color=BORD, linewidth=0.8,
             transform=ax1.transAxes)
    ax1.text(col_x[1], y + row_h * 0.35, "TOTAL",
             color=T2, fontsize=9, fontweight="bold",
             va="center", transform=ax1.transAxes)
    ax1.text(col_x[2], y + row_h * 0.35, f"{total_monthly:,.2f}",
             color=ORANGE, fontsize=10, fontweight="bold",
             va="center", transform=ax1.transAxes)
    ax1.text(col_x[3], y + row_h * 0.35, f"{total_annual:,.0f}",
             color=RED, fontsize=9, fontweight="bold",
             va="center", transform=ax1.transAxes)

    _footer(fig, month, len(subs), "05 of 07")
    return _save(fig, f"05_subscriptions_{month}.png")


# ─────────────────────────────────────────────────────────────────────────────
# 06 — Cash Flow & Essential vs Lifestyle
# ─────────────────────────────────────────────────────────────────────────────
def _chart_06_cashflow(summary: dict, month: str) -> Path:
    cats = summary.get("categories", {})
    essential = {k: v for k, v in cats.items() if k in ESSENTIAL_CATS}
    lifestyle = {k: v for k, v in cats.items() if k in LIFESTYLE_CATS and k not in ESSENTIAL_CATS}
    total_e = sum(essential.values())
    total_l = sum(lifestyle.values())
    total   = total_e + total_l or 1

    fig, axes = plt.subplots(2, 2, figsize=FIGSIZE, facecolor=BG,
                             gridspec_kw={"hspace": 0.55, "wspace": 0.40})
    fig.subplots_adjust(left=0.08, right=0.94, top=0.91, bottom=0.05)
    fig.suptitle(f"Cash Flow & Lifestyle vs Essential  —  {_month_label(month)}",
                 fontsize=13, fontweight="bold", color=T1, y=0.96)

    # Essential split bar (top-left)
    ax1 = axes[0][0]; _panel_bg(ax1)
    if essential:
        ek = list(essential.keys())
        ev = list(essential.values())
        y1 = np.arange(len(ek))
        b1 = ax1.barh(y1, ev, color=GREEN, height=0.55,
                      edgecolor="white", linewidth=0.5, alpha=0.85)
        ax1.set_yticks(y1); ax1.set_yticklabels(ek, fontsize=9, color=T1)
        _clean_spines(ax1)
        ax1.tick_params(axis="x", colors=T2, labelsize=7)
        mx = max(ev)
        ax1.set_xlim(0, mx * 1.40)
        for bar, val in zip(b1, ev):
            ax1.text(bar.get_width() + mx * 0.02,
                     bar.get_y() + bar.get_height() / 2,
                     f"AED {val:,.0f}", va="center", ha="left",
                     color=T2, fontsize=8)
    ax1.set_title(f"Essential  AED {total_e:,.0f}", color=GREEN,
                  fontsize=10, fontweight="bold", pad=8, loc="left")

    # Lifestyle split bar (top-right)
    ax2 = axes[0][1]; _panel_bg(ax2)
    if lifestyle:
        lk = list(lifestyle.keys())
        lv = list(lifestyle.values())
        y2 = np.arange(len(lk))
        b2 = ax2.barh(y2, lv,
                      color=[CAT_COLORS.get(k, T3) for k in lk],
                      height=0.55, edgecolor="white", linewidth=0.5)
        ax2.set_yticks(y2); ax2.set_yticklabels(lk, fontsize=9, color=T1)
        _clean_spines(ax2)
        ax2.tick_params(axis="x", colors=T2, labelsize=7)
        mx = max(lv)
        ax2.set_xlim(0, mx * 1.40)
        for bar, val in zip(b2, lv):
            ax2.text(bar.get_width() + mx * 0.02,
                     bar.get_y() + bar.get_height() / 2,
                     f"AED {val:,.0f}", va="center", ha="left",
                     color=T2, fontsize=8)
    ax2.set_title(f"Lifestyle  AED {total_l:,.0f}", color=PINK,
                  fontsize=10, fontweight="bold", pad=8, loc="left")

    # Donut (bottom-left)
    ax3 = axes[1][0]; _panel_bg(ax3)
    wedges, _ = ax3.pie(
        [total_e, total_l],
        colors=[GREEN, PINK],
        startangle=90,
        wedgeprops=dict(width=0.50, edgecolor="white", linewidth=2),
        radius=0.80,
    )
    ax3.text(0, 0, f"{total_e / total * 100:.0f}%\nEssential",
             ha="center", va="center", fontsize=10, fontweight="bold", color=T1)
    ax3.legend(wedges,
               [f"Essential  {total_e / total * 100:.0f}%",
                f"Lifestyle  {total_l / total * 100:.0f}%"],
               loc="lower center", bbox_to_anchor=(0.5, -0.20),
               fontsize=9, frameon=False, labelcolor=T1)
    ax3.set_title("Essential vs Lifestyle", color=T1, fontsize=10,
                  fontweight="bold", pad=8, loc="left")

    # Income vs Spending bar (bottom-right)
    ax4 = axes[1][1]; _panel_bg(ax4)
    labels4 = ["Income", "Spending", "Savings"]
    vals4   = [summary.get("total_credit", 0),
               summary.get("total_debit",  0),
               summary.get("net", 0)]
    cols4   = [GREEN, RED, BLUE]
    x4      = np.arange(3)
    b4      = ax4.bar(x4, vals4, color=cols4, width=0.55,
                      edgecolor="white", linewidth=0.5)
    ax4.set_xticks(x4); ax4.set_xticklabels(labels4, fontsize=9, color=T1)
    ax4.tick_params(axis="y", colors=T2, labelsize=8)
    _clean_spines(ax4)
    mx4 = max(vals4)
    ax4.set_ylim(0, mx4 * 1.25)
    for bar, val in zip(b4, vals4):
        ax4.text(bar.get_x() + bar.get_width() / 2,
                 bar.get_height() + mx4 * 0.02,
                 f"AED {val:,.0f}", ha="center", va="bottom",
                 color=T2, fontsize=8)
    ax4.set_title("Cash Flow Summary", color=T1, fontsize=10,
                  fontweight="bold", pad=8, loc="left")

    _footer(fig, month, 0, "06 of 07")
    return _save(fig, f"06_cashflow_{month}.png")


# ─────────────────────────────────────────────────────────────────────────────
# 07 — Spending Optimisation
# ─────────────────────────────────────────────────────────────────────────────
def _chart_07_optimisation(summary: dict, txns: list,
                            all_summaries: dict, month: str) -> Path:
    cats    = summary.get("categories", {})
    lifestyle = {k: v for k, v in cats.items()
                 if k not in ("Transfer Out", "Credit Card Payment", "Cash Withdrawal")}

    # MoM deltas
    months_sorted = sorted(all_summaries.keys())
    prev_cats = {}
    if len(months_sorted) >= 2:
        prev = all_summaries[months_sorted[-2]].get("categories", {})
        prev_cats = {k: v for k, v in prev.items()
                     if k not in ("Transfer Out", "Credit Card Payment")}

    deltas = {}
    for cat, val in lifestyle.items():
        if cat in prev_cats and prev_cats[cat]:
            deltas[cat] = (val - prev_cats[cat]) / prev_cats[cat] * 100

    increases = sorted([(c, d) for c, d in deltas.items() if d > 0],
                       key=lambda x: x[1], reverse=True)[:3]
    decreases = sorted([(c, d) for c, d in deltas.items() if d < 0],
                       key=lambda x: x[1])[:3]

    # Suggestions
    suggestions = []
    for cat, delta in increases:
        suggestions.append((RED, f"{cat} up {delta:.0f}% vs last month — review spending"))
    total_lifestyle = sum(lifestyle.get(k, 0) for k in LIFESTYLE_CATS)
    total_all       = sum(lifestyle.values()) or 1
    if total_lifestyle / total_all > 0.60:
        suggestions.append((ORANGE, f"Lifestyle = {total_lifestyle / total_all * 100:.0f}% of spend — consider reducing discretionary"))
    subs_total = sum(t.get("amount", 0) for t in txns
                     if t.get("type") == "debit" and
                     any(kw in t.get("description", "").upper() for kw in SUB_KEYWORDS))
    if subs_total:
        suggestions.append((PURPLE, f"Subscriptions cost AED {subs_total:,.0f}/month — review for unused services"))
    if not suggestions:
        suggestions.append((GREEN, "Spending looks healthy this month — no major anomalies detected"))

    fig, axes = plt.subplots(3, 1, figsize=FIGSIZE, facecolor=BG,
                             gridspec_kw={"height_ratios": [0.35, 0.32, 0.33],
                                          "hspace": 0.55})
    fig.subplots_adjust(left=0.08, right=0.94, top=0.92, bottom=0.04)
    fig.suptitle(f"Spending Optimisation  —  {_month_label(month)}",
                 fontsize=14, fontweight="bold", color=T1, y=0.97)

    # MoM delta chart
    ax1 = axes[0]; _panel_bg(ax1)
    if deltas:
        dk = list(deltas.keys())
        dv = list(deltas.values())
        y1 = np.arange(len(dk))
        cols1 = [RED if v > 0 else GREEN for v in dv]
        b1 = ax1.barh(y1, dv, color=cols1, height=0.55,
                      edgecolor="white", linewidth=0.5)
        ax1.set_yticks(y1); ax1.set_yticklabels(dk, fontsize=9, color=T1)
        ax1.axvline(0, color=BORD, linewidth=1)
        _clean_spines(ax1)
        ax1.tick_params(axis="x", colors=T2, labelsize=8)
        mx = max(abs(v) for v in dv) or 1
        ax1.set_xlim(-mx * 1.4, mx * 1.4)
        for bar, val in zip(b1, dv):
            x_pos = bar.get_width() + mx * 0.03 if val >= 0 else bar.get_width() - mx * 0.03
            ha    = "left" if val >= 0 else "right"
            ax1.text(x_pos, bar.get_y() + bar.get_height() / 2,
                     f"{val:+.0f}%", va="center", ha=ha, color=T2, fontsize=8.5)
    ax1.set_title("Month-on-Month Category Change", color=T1, fontsize=11,
                  fontweight="bold", pad=8, loc="left")

    # Top 3 increases
    ax2 = axes[1]; _panel_bg(ax2)
    ax2.axis("off")
    ax2.set_title("Top Increases vs Last Month", color=RED, fontsize=11,
                  fontweight="bold", pad=8, loc="left")
    if increases:
        for i, (cat, delta) in enumerate(increases):
            y = 0.75 - i * 0.28
            ax2.add_patch(mpatches.FancyBboxPatch(
                (0.01, y - 0.05), 0.97, 0.24,
                boxstyle="round,pad=0.01", linewidth=1,
                edgecolor=RED, facecolor=PANEL,
                transform=ax2.transAxes,
            ))
            curr = lifestyle.get(cat, 0)
            prev = prev_cats.get(cat, 0)
            ax2.text(0.04, y + 0.11, cat, color=T1, fontsize=10,
                     fontweight="bold", va="center", transform=ax2.transAxes)
            ax2.text(0.04, y + 0.00,
                     f"AED {prev:,.0f}  →  AED {curr:,.0f}   ({delta:+.0f}%)",
                     color=RED, fontsize=9, va="center", transform=ax2.transAxes)
    else:
        ax2.text(0.5, 0.5, "No prior month data for comparison",
                 ha="center", va="center", color=T3, fontsize=10,
                 transform=ax2.transAxes)

    # Suggestions
    ax3 = axes[2]; _panel_bg(ax3)
    ax3.axis("off")
    ax3.set_title("Actionable Suggestions", color=BLUE, fontsize=11,
                  fontweight="bold", pad=8, loc="left")
    row_h = 0.88 / max(len(suggestions), 1)
    for i, (col, text) in enumerate(suggestions[:5]):
        y = 0.88 - i * row_h
        ax3.plot(0.03, y - row_h * 0.15, marker="o", color=col,
                 markersize=8, transform=ax3.transAxes, linestyle="none")
        ax3.text(0.07, y - row_h * 0.15, text, color=T1, fontsize=9,
                 va="center", transform=ax3.transAxes, wrap=True)

    _footer(fig, month, 0, "07 of 07")
    return _save(fig, f"07_optimisation_{month}.png")


# ─────────────────────────────────────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────────────────────────────────────
def _panel_bg(ax):
    ax.set_facecolor(PANEL)
    for sp in ax.spines.values():
        sp.set_edgecolor(BORD)
        sp.set_linewidth(0.8)


def _panel_border(ax):
    for sp in ax.spines.values():
        sp.set_edgecolor(BORD)
        sp.set_linewidth(0.8)


def _clean_spines(ax):
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color(BORD)
    ax.spines["bottom"].set_color(BORD)


def _footer(fig, month: str, count: int, page: str):
    fig.text(0.5, 0.005,
             f"MoneyLens  •  {_month_label(month)}  •  Generated {dt.now().strftime('%Y-%m-%d')}  •  {page}",
             ha="center", va="bottom", color=T3, fontsize=8)


def _save(fig, filename: str) -> Path:
    path = OUTPUT_DIR / filename
    fig.savefig(str(path), dpi=DPI, bbox_inches="tight", facecolor=BG)
    plt.close(fig)
    logger.info(f"Saved: {path.name}")
    return path


def _month_label(month_str: str) -> str:
    try:
        return dt.strptime(month_str, "%Y-%m").strftime("%B %Y")
    except Exception:
        return month_str
