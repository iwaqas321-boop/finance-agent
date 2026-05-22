import json
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
import matplotlib.patches as mpatches
from matplotlib.patches import FancyBboxPatch
import numpy as np
from collections import defaultdict

# ── Design system ──────────────────────────────────────────────────────────────
BG       = "#0D1117"
CARD_BG  = "#161B22"
BORDER   = "#30363D"
TEXT1    = "#E6EDF3"
TEXT2    = "#8B949E"
GREEN    = "#3FB950"
RED      = "#F85149"
BLUE     = "#58A6FF"
PURPLE   = "#BC8CFF"
ORANGE   = "#FFA657"
YELLOW   = "#F8D866"
TEAL     = "#39D353"
PINK     = "#FF7EB3"

CAT_COLORS = {
    "Dining & Cafes":    "#FF7EB3",
    "Groceries":         "#58A6FF",
    "Transport":         "#FFA657",
    "Entertainment":     "#BC8CFF",
    "Shopping":          "#F8D866",
    "Healthcare":        "#39D353",
    "Utilities":         "#FF6B6B",
    "Transfer Out":      "#8B949E",
    "Credit Card Payment": "#6E7681",
    "Cash Withdrawal":   "#484F58",
    "Travel":            "#56D364",
    "Education":         "#79C0FF",
    "Other":             "#6E7681",
}

INCOME_COLORS = {
    "Salary":              "#3FB950",
    "Transfer In":         "#58A6FF",
    "Credit Card Payment": "#6E7681",
    "Refund":              "#FFA657",
}

# ── Load data ──────────────────────────────────────────────────────────────────
with open(r"memory\monthly_summaries.json") as f:
    summaries = json.load(f)

with open(r"memory\transactions_history.json") as f:
    history = json.load(f)

month_key  = "2026-03"
summary    = summaries[month_key]
txns       = history[month_key]

total_in   = summary["total_credit"]
total_out  = summary["total_debit"]
net        = summary["net"]
savings_rate = (net / total_in * 100) if total_in else 0

# ── Credit card transactions (Emirates Islamic + Mashreq) ──────────────────────
cc_banks = {"Emirates Islamic", "Mashreq"}
cc_txns  = [t for t in txns if t["bank"] in cc_banks and t["type"] == "debit"]

cc_by_cat = defaultdict(float)
for t in cc_txns:
    cc_by_cat[t["category"]] += t["amount"]

# ── Top 5 merchants ────────────────────────────────────────────────────────────
merchant_spend = defaultdict(float)
for t in txns:
    if t["type"] == "debit" and t["category"] not in ("Transfer Out", "Credit Card Payment"):
        name = t["description"].upper().split(" DUBAI")[0].split(" ABU")[0].split(" SHARJ")[0]
        name = name[:28]
        merchant_spend[name] += t["amount"]

top5_merchants = sorted(merchant_spend.items(), key=lambda x: x[1], reverse=True)[:5]

# ── Subscriptions ──────────────────────────────────────────────────────────────
SUB_KEYWORDS = ["NETFLIX", "APPLE.COM", "GOOGLE ONE", "NOON ONE SUBSCRIPTION",
                "AMAZON PRIME", "GYMNATION", "PLAYTOMIC", "GENSPARK", "SPOTIFY",
                "YOUTUBE", "DISNEY", "HBO", "CHATGPT"]

subs = []
for t in txns:
    if t["type"] == "debit":
        desc = t["description"].upper()
        for kw in SUB_KEYWORDS:
            if kw in desc:
                subs.append({"name": t["description"], "amount": t["amount"], "bank": t["bank"]})
                break

subs_total = sum(s["amount"] for s in subs)

# ── Expense categories (excluding transfers & CC payments for lifestyle view) ──
lifestyle_cats = {k: v for k, v in summary["categories"].items()
                  if k not in ("Transfer Out", "Credit Card Payment", "Cash Withdrawal")}

# ── Build figure ───────────────────────────────────────────────────────────────
fig = plt.figure(figsize=(20, 28), facecolor=BG)
fig.patch.set_facecolor(BG)

gs = gridspec.GridSpec(
    5, 3,
    figure=fig,
    hspace=0.45,
    wspace=0.35,
    top=0.95, bottom=0.03,
    left=0.04, right=0.97
)

def card_bg(ax):
    ax.set_facecolor(CARD_BG)
    for spine in ax.spines.values():
        spine.set_edgecolor(BORDER)
        spine.set_linewidth(1.2)

# ══════════════════════════════════════════════════════════════════════════════
# HEADER TITLE
# ══════════════════════════════════════════════════════════════════════════════
ax_title = fig.add_axes([0.04, 0.955, 0.93, 0.038])
ax_title.set_facecolor(CARD_BG)
for sp in ax_title.spines.values():
    sp.set_edgecolor(BORDER)
ax_title.set_xticks([]); ax_title.set_yticks([])
ax_title.text(0.02, 0.55, "MoneyLens", fontsize=22, fontweight="bold",
              color=BLUE, va="center", transform=ax_title.transAxes)
ax_title.text(0.18, 0.55, "— Personal Finance Snapshot  |  March 2026",
              fontsize=14, color=TEXT2, va="center", transform=ax_title.transAxes)
ax_title.text(0.98, 0.55, "ENBD  •  Emirates Islamic  •  Mashreq",
              fontsize=11, color=TEXT2, va="center", ha="right", transform=ax_title.transAxes)

# ══════════════════════════════════════════════════════════════════════════════
# ROW 0 — KPI CARDS
# ══════════════════════════════════════════════════════════════════════════════
kpis = [
    ("Total In",      f"AED {total_in:,.0f}",     GREEN,  f"{summary['transaction_count']} transactions"),
    ("Total Out",     f"AED {total_out:,.0f}",     RED,    "Across all accounts"),
    ("Net Savings",   f"AED {net:,.0f}",           BLUE,   "Income − Expenses"),
    ("Savings Rate",  f"{savings_rate:.1f}%",      PURPLE, "% of income saved"),
]
# Use 4 narrow columns for KPIs via nested axes
kpi_axes_x = [0.04, 0.28, 0.52, 0.76]
for i, (label, value, color, sub) in enumerate(kpis):
    ax = fig.add_axes([kpi_axes_x[i], 0.895, 0.20, 0.055])
    ax.set_facecolor(CARD_BG)
    for sp in ax.spines.values():
        sp.set_edgecolor(color); sp.set_linewidth(1.8)
    ax.set_xticks([]); ax.set_yticks([])
    ax.text(0.5, 0.72, label, fontsize=11, color=TEXT2, ha="center", va="center",
            transform=ax.transAxes)
    ax.text(0.5, 0.35, value, fontsize=18, fontweight="bold", color=color,
            ha="center", va="center", transform=ax.transAxes)
    ax.text(0.5, 0.08, sub, fontsize=8.5, color=TEXT2, ha="center", va="center",
            transform=ax.transAxes)

# ══════════════════════════════════════════════════════════════════════════════
# ROW 1 — Income Breakdown (donut) | Expense Breakdown (horizontal bar)
# ══════════════════════════════════════════════════════════════════════════════
# Income donut
ax1 = fig.add_subplot(gs[0, 0])
card_bg(ax1)
inc = summary["income_breakdown"]
labels_i = list(inc.keys())
vals_i   = list(inc.values())
colors_i = [INCOME_COLORS.get(l, TEXT2) for l in labels_i]
wedges, _ = ax1.pie(vals_i, colors=colors_i, startangle=90,
                    wedgeprops=dict(width=0.55, edgecolor=BG, linewidth=2),
                    radius=1.0)
ax1.text(0, 0, f"AED\n{total_in:,.0f}", ha="center", va="center",
         fontsize=9, fontweight="bold", color=TEXT1)
legend_labels = [f"{l}  AED {v:,.0f}" for l, v in zip(labels_i, vals_i)]
ax1.legend(wedges, legend_labels, loc="lower center", bbox_to_anchor=(0.5, -0.28),
           fontsize=8, frameon=False, labelcolor=TEXT1, ncol=1)
ax1.set_title("Income Breakdown", color=TEXT1, fontsize=12, fontweight="bold", pad=10)

# Expense horizontal bar
ax2 = fig.add_subplot(gs[0, 1:3])
card_bg(ax2)
exp_cats   = dict(sorted(lifestyle_cats.items(), key=lambda x: x[1]))
bar_labels = list(exp_cats.keys())
bar_vals   = list(exp_cats.values())
bar_colors = [CAT_COLORS.get(l, TEXT2) for l in bar_labels]
bars = ax2.barh(bar_labels, bar_vals, color=bar_colors, height=0.65,
                edgecolor=BG, linewidth=0.5)
for bar, val in zip(bars, bar_vals):
    ax2.text(bar.get_width() + 15, bar.get_y() + bar.get_height() / 2,
             f"AED {val:,.0f}", va="center", ha="left", color=TEXT2, fontsize=8.5)
ax2.set_facecolor(CARD_BG)
ax2.tick_params(colors=TEXT1, labelsize=9)
ax2.xaxis.label.set_color(TEXT2)
ax2.set_xlabel("Amount (AED)", color=TEXT2, fontsize=9)
ax2.spines["top"].set_visible(False)
ax2.spines["right"].set_visible(False)
ax2.set_xlim(0, max(bar_vals) * 1.25)
ax2.set_title("Expense Breakdown by Category", color=TEXT1, fontsize=12, fontweight="bold", pad=10)
ax2.tick_params(axis="x", colors=TEXT2)
ax2.tick_params(axis="y", colors=TEXT1)

# ══════════════════════════════════════════════════════════════════════════════
# ROW 2 — Credit Card Spend (stacked bar) | Top 5 Merchants
# ══════════════════════════════════════════════════════════════════════════════
ax3 = fig.add_subplot(gs[1, 0:2])
card_bg(ax3)
cc_banks_list = ["Emirates Islamic", "Mashreq"]
cc_cats_all   = sorted(set(t["category"] for t in cc_txns))
bank_cat_data = {b: defaultdict(float) for b in cc_banks_list}
for t in cc_txns:
    bank_cat_data[t["bank"]][t["category"]] += t["amount"]

x_pos    = np.arange(len(cc_banks_list))
bottoms  = np.zeros(len(cc_banks_list))
bar_width = 0.5
for cat in cc_cats_all:
    vals = [bank_cat_data[b][cat] for b in cc_banks_list]
    color = CAT_COLORS.get(cat, TEXT2)
    ax3.bar(x_pos, vals, bar_width, bottom=bottoms, color=color,
            edgecolor=BG, linewidth=0.5, label=cat)
    bottoms += np.array(vals)

ax3.set_xticks(x_pos)
ax3.set_xticklabels(cc_banks_list, color=TEXT1, fontsize=10)
ax3.tick_params(axis="y", colors=TEXT2, labelsize=8)
ax3.set_ylabel("Amount (AED)", color=TEXT2, fontsize=9)
ax3.spines["top"].set_visible(False)
ax3.spines["right"].set_visible(False)
ax3.set_title("Credit Card Spend by Category", color=TEXT1, fontsize=12, fontweight="bold", pad=10)
handles = [mpatches.Patch(color=CAT_COLORS.get(c, TEXT2), label=c) for c in cc_cats_all]
ax3.legend(handles=handles, loc="upper right", fontsize=7.5, frameon=False,
           labelcolor=TEXT1, ncol=2)

# Top 5 merchants
ax4 = fig.add_subplot(gs[1, 2])
card_bg(ax4)
m_names = [m[0][:22] for m in top5_merchants]
m_vals  = [m[1] for m in top5_merchants]
m_colors = [ORANGE, YELLOW, BLUE, PURPLE, TEAL]
bars4 = ax4.barh(m_names, m_vals, color=m_colors[:len(m_names)],
                 height=0.6, edgecolor=BG)
for bar, val in zip(bars4, m_vals):
    ax4.text(bar.get_width() + 10, bar.get_y() + bar.get_height() / 2,
             f"AED {val:,.0f}", va="center", ha="left", color=TEXT2, fontsize=8)
ax4.set_facecolor(CARD_BG)
ax4.spines["top"].set_visible(False)
ax4.spines["right"].set_visible(False)
ax4.set_xlim(0, max(m_vals) * 1.35)
ax4.tick_params(axis="x", colors=TEXT2, labelsize=7)
ax4.tick_params(axis="y", colors=TEXT1, labelsize=8)
ax4.set_title("Top 5 Merchants", color=TEXT1, fontsize=12, fontweight="bold", pad=10)

# ══════════════════════════════════════════════════════════════════════════════
# ROW 3 — Subscriptions panel | Bank split donut
# ══════════════════════════════════════════════════════════════════════════════
ax5 = fig.add_subplot(gs[2, 0:2])
card_bg(ax5)
ax5.set_xticks([]); ax5.set_yticks([])
ax5.set_title(f"Subscriptions Detected  |  Total: AED {subs_total:,.2f}/month",
              color=TEXT1, fontsize=12, fontweight="bold", pad=10)

col_x = [0.03, 0.60, 0.85]
headers = ["Service", "Bank", "Amount (AED)"]
for cx, h in zip(col_x, headers):
    ax5.text(cx, 0.93, h, transform=ax5.transAxes,
             color=BLUE, fontsize=9, fontweight="bold")
ax5.plot([0.02, 0.98], [0.87, 0.87], color=BORDER, linewidth=0.8,
         transform=ax5.transAxes)

row_y = 0.80
for i, s in enumerate(subs):
    bg_color = "#1C2128" if i % 2 == 0 else CARD_BG
    rect = mpatches.FancyBboxPatch((0.02, row_y - 0.01), 0.96, 0.08,
                                   boxstyle="square,pad=0", linewidth=0,
                                   facecolor=bg_color, transform=ax5.transAxes)
    ax5.add_patch(rect)
    ax5.text(col_x[0], row_y + 0.01, s["name"][:32], transform=ax5.transAxes,
             color=TEXT1, fontsize=8.5)
    ax5.text(col_x[1], row_y + 0.01, s["bank"], transform=ax5.transAxes,
             color=TEXT2, fontsize=8.5)
    ax5.text(col_x[2], row_y + 0.01, f"{s['amount']:,.2f}", transform=ax5.transAxes,
             color=YELLOW, fontsize=8.5)
    row_y -= 0.09

ax5.plot([0.02, 0.98], [row_y + 0.02, row_y + 0.02], color=BORDER, linewidth=0.8,
         transform=ax5.transAxes)
ax5.text(col_x[2], row_y - 0.06, f"{subs_total:,.2f}", transform=ax5.transAxes,
         color=ORANGE, fontsize=10, fontweight="bold")
ax5.text(col_x[1], row_y - 0.06, "TOTAL", transform=ax5.transAxes,
         color=TEXT2, fontsize=9, fontweight="bold")

# Bank contribution donut
ax6 = fig.add_subplot(gs[2, 2])
card_bg(ax6)
bank_spend = defaultdict(float)
for t in txns:
    if t["type"] == "debit":
        bank_spend[t["bank"]] += t["amount"]
b_labels = list(bank_spend.keys())
b_vals   = list(bank_spend.values())
b_colors = [GREEN, BLUE, ORANGE]
w2, _ = ax6.pie(b_vals, colors=b_colors[:len(b_labels)], startangle=90,
                wedgeprops=dict(width=0.55, edgecolor=BG, linewidth=2))
ax6.text(0, 0, "By\nBank", ha="center", va="center",
         fontsize=9, fontweight="bold", color=TEXT1)
legend2 = [f"{l}  {v/sum(b_vals)*100:.0f}%" for l, v in zip(b_labels, b_vals)]
ax6.legend(w2, legend2, loc="lower center", bbox_to_anchor=(0.5, -0.22),
           fontsize=8.5, frameon=False, labelcolor=TEXT1)
ax6.set_title("Spend by Bank", color=TEXT1, fontsize=12, fontweight="bold", pad=10)

# ══════════════════════════════════════════════════════════════════════════════
# ROW 4 — Month-over-month placeholder + Insights
# ══════════════════════════════════════════════════════════════════════════════
ax7 = fig.add_subplot(gs[3, 0:2])
card_bg(ax7)
# Since only one month of data exists, show category bar as MoM preview
cats_sorted = dict(sorted(lifestyle_cats.items(), key=lambda x: x[1], reverse=True))
cat_names = list(cats_sorted.keys())
cat_vals  = list(cats_sorted.values())
x7 = np.arange(len(cat_names))
ax7.bar(x7, cat_vals, color=[CAT_COLORS.get(c, TEXT2) for c in cat_names],
        width=0.6, edgecolor=BG, linewidth=0.5)
ax7.set_xticks(x7)
ax7.set_xticklabels(cat_names, rotation=25, ha="right", color=TEXT1, fontsize=8.5)
ax7.tick_params(axis="y", colors=TEXT2, labelsize=8)
ax7.set_ylabel("Amount (AED)", color=TEXT2, fontsize=9)
ax7.spines["top"].set_visible(False); ax7.spines["right"].set_visible(False)
ax7.set_title("Spending by Category  (Mar 2026 — MoM comparison available from month 2)",
              color=TEXT1, fontsize=12, fontweight="bold", pad=10)
for i, v in enumerate(cat_vals):
    ax7.text(i, v + 30, f"{v:,.0f}", ha="center", va="bottom", color=TEXT2, fontsize=7.5)

# Insights panel
ax8 = fig.add_subplot(gs[3, 2])
card_bg(ax8)
ax8.set_xticks([]); ax8.set_yticks([])
ax8.set_title("Insights & Anomalies", color=TEXT1, fontsize=12, fontweight="bold", pad=10)

dining_total = lifestyle_cats.get("Dining & Cafes", 0)
grocery_total = lifestyle_cats.get("Groceries", 0)
transport_total = lifestyle_cats.get("Transport", 0)
health_total = lifestyle_cats.get("Healthcare", 0)

insights = [
    (ORANGE, f"Dining & Cafes is your #1 lifestyle spend at AED {dining_total:,.0f}"),
    (BLUE,   f"Groceries AED {grocery_total:,.0f} spread across 30+ transactions"),
    (YELLOW, f"{len(subs)} subscriptions detected totalling AED {subs_total:,.0f}/mo"),
    (RED,    f"Healthcare AED {health_total:,.0f} — single large charge detected"),
    (GREEN,  f"Savings rate {savings_rate:.1f}% — AED {net:,.0f} retained this month"),
]
y_pos = 0.82
for color, text in insights:
    ax8.plot(0.04, y_pos + 0.015, "o", color=color, ms=7, transform=ax8.transAxes)
    ax8.text(0.10, y_pos, text, transform=ax8.transAxes, color=TEXT1,
             fontsize=8.2, va="top", wrap=True)
    y_pos -= 0.17

# ══════════════════════════════════════════════════════════════════════════════
# ROW 5 — Footer
# ══════════════════════════════════════════════════════════════════════════════
ax_foot = fig.add_axes([0.04, 0.005, 0.93, 0.022])
ax_foot.set_facecolor(CARD_BG)
for sp in ax_foot.spines.values():
    sp.set_edgecolor(BORDER)
ax_foot.set_xticks([]); ax_foot.set_yticks([])
ax_foot.text(0.5, 0.5,
             "MoneyLens  •  Generated 2026-05-21  •  Data: ENBD, Emirates Islamic, Mashreq  •  199 transactions",
             ha="center", va="center", color=TEXT2, fontsize=8.5,
             transform=ax_foot.transAxes)

output_path = r"output\moneylens_2026_03.png"
plt.savefig(output_path, dpi=150, bbox_inches="tight", facecolor=BG)
plt.close()
print(f"Infographic saved: {output_path}")
