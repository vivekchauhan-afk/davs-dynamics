"""
STEP 3 - Build the comparison charts from data/metrics.csv.

Every panel carries a footnote "Source: TCS p.. | HCLTech p.. | Infosys p.."
taken straight from the page numbers recorded in step 2.

Output: charts/1_revenue_margin.png
        charts/2_headcount_attrition.png
        charts/3_clients_geography.png
        charts/4_investments.png
"""
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

BASE = Path(__file__).parent
DATA = BASE / "data" / "metrics.csv"
OUT = BASE / "charts"

COMPANIES = ["TCS", "HCLTech", "Infosys"]
COLORS = {"TCS": "#257de0", "HCLTech": "#f47230", "Infosys": "#00b894"}  # fixed per company
TEXT, MUTED, GRID = "#191919", "#666666", "#e6e6e6"
REPORT = {"TCS": "TCS AR 2025-26", "HCLTech": "HCLTech AR 2025-26", "Infosys": "Infosys AR 2025-26"}

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 9.5, "text.color": TEXT,
    "axes.edgecolor": "#bdbdbd", "axes.labelcolor": MUTED, "xtick.color": MUTED,
    "ytick.color": MUTED, "axes.spines.top": False, "axes.spines.right": False,
    "axes.titleweight": "bold", "axes.titlesize": 11, "axes.titlelocation": "left",
})


# ----------------------------------------------------------------- data access
def load():
    with DATA.open(encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        r["value"], r["page"] = float(r["value"]), int(r["page"])
    return rows


ROWS = load()


def get(company, metric):
    """(value, page) for a metric - raises if missing so nothing is invented."""
    for r in ROWS:
        if r["company"] == company and r["metric"] == metric:
            return r["value"], r["page"]
    raise KeyError(f"{company}: {metric}")


def pages(*metrics, companies=COMPANIES):
    """'TCS p58 | HCLTech p31, 146 | Infosys p80' for the given metric names."""
    parts = []
    for c in companies:
        pg = sorted({r["page"] for r in ROWS if r["company"] == c and r["metric"] in metrics})
        if pg:
            parts.append(f"{c} p{', '.join(map(str, pg))}")
    return "Source pages: " + " | ".join(parts)


# ----------------------------------------------------------------- derived data
def derived():
    d = {}
    for c in COMPANIES:
        rev, _ = get(c, "Revenue")
        head, _ = get(c, "Headcount")
        if c == "TCS":                                   # TCS reports PPE and intangibles separately
            capex = get(c, "Capex - PPE")[0] + get(c, "Capex - intangibles")[0]
        else:
            capex = get(c, "Capex (PPE + intangibles)")[0]
        if c == "Infosys":                               # Infosys gives FS revenue in ₹, convert to share
            bfsi = get(c, "Financial services revenue")[0] / rev * 100
        else:
            bfsi = get(c, "Financial services (BFSI) share")[0]
        d[c] = dict(rev_per_emp=rev * 1e7 / head / 1e5,  # ₹ lakh per employee
                    capex=capex, capex_pct=capex / rev * 100, bfsi=bfsi)
    return d


# Harmonised geography: each company splits regions differently, so group into 4 buckets.
GEO_BUCKETS = {
    "TCS": {"North America": ["North America"],
            "Europe": ["United Kingdom", "Continental Europe"],
            "India": ["India"],
            "Rest of world": ["APAC", "MEA", "Latin America"]},
    "HCLTech": {"North America": ["USA"], "Europe": ["Europe"], "India": ["India"],
                "Rest of world": ["Rest of the world"]},
    "Infosys": {"North America": ["North America"], "Europe": ["Europe"], "India": ["India"],
                "Rest of world": ["Rest of the world"]},
}


def geo(company):
    return {b: sum(get(company, m)[0] for m in ms) for b, ms in GEO_BUCKETS[company].items()}


# ----------------------------------------------------------------- chart helpers
def style(ax, ylabel=None):
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(
        lambda v, _: f"{v:,.0f}" if abs(v) >= 100 else f"{v:g}"))
    if ylabel:
        ax.set_ylabel(ylabel)


def footnote(ax, text, y=-0.2):
    ax.text(0, y, text, transform=ax.transAxes, fontsize=7.5, color=MUTED, va="top")


def simple_bars(ax, values: dict, fmt, title, ylabel=None, note=None):
    x = np.arange(len(COMPANIES))
    vals = [values[c] for c in COMPANIES]
    bars = ax.bar(x, vals, width=0.55, color=[COLORS[c] for c in COMPANIES],
                  edgecolor="white", linewidth=2)
    for b, v in zip(bars, vals):
        ax.annotate(fmt(v), (b.get_x() + b.get_width() / 2, v), xytext=(0, 3),
                    textcoords="offset points", ha="center", va="bottom", fontsize=9, color=TEXT)
    ax.set_xticks(x, COMPANIES)
    ax.set_title(title)
    ax.set_ylim(0, max(vals) * 1.18)
    style(ax, ylabel)
    if note:
        footnote(ax, note)


def grouped_bars(ax, groups, values: dict, fmt, title, ylabel=None, note=None, legend=True, y=-0.2):
    """groups = category labels on x; values[company] = list aligned with groups."""
    n = len(COMPANIES)
    w = 0.8 / n
    x = np.arange(len(groups))
    allv = []
    for i, c in enumerate(COMPANIES):
        vals = values[c]
        pos = x - 0.4 + w * (i + 0.5)
        plotted = [0 if v is None else v for v in vals]
        bars = ax.bar(pos, plotted, width=w, color=COLORS[c], edgecolor="white", linewidth=2, label=c)
        for b, v in zip(bars, vals):
            label = "n/d" if v is None else fmt(v)
            top = 0 if v is None else v
            ax.annotate(label, (b.get_x() + b.get_width() / 2, max(top, 0)), xytext=(0, 3),
                        textcoords="offset points", ha="center", va="bottom", fontsize=8,
                        color=MUTED if v is None else TEXT)
            if v is not None:
                allv.append(v)
    ax.set_xticks(x, groups)
    ax.set_title(title)
    lo = min(0, min(allv) * 1.3)
    ax.set_ylim(lo, max(allv) * 1.2)
    if lo < 0:
        ax.axhline(0, color="#9e9e9e", linewidth=0.8)
    style(ax, ylabel)
    if legend:
        ax.legend(frameon=False, ncol=3, loc="upper right", fontsize=8.5)
    if note:
        footnote(ax, note, y)


def save(fig, name, title, subtitle):
    fig.text(0.02, 1.0, title, ha="left", va="bottom", fontsize=15, fontweight="bold")
    fig.text(0.02, 0.993, subtitle, ha="left", va="top", fontsize=9.5, color=MUTED)
    OUT.mkdir(exist_ok=True)
    fig.savefig(OUT / name, dpi=160, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("saved charts/" + name)


# ----------------------------------------------------------------- the 4 charts
def chart_revenue_margin():
    fig, axes = plt.subplots(2, 2, figsize=(13, 9.5))
    fig.subplots_adjust(hspace=0.55, wspace=0.22, top=0.92)

    simple_bars(axes[0, 0], {c: get(c, "Revenue")[0] for c in COMPANIES},
                lambda v: f"₹{v:,.0f} cr", "Revenue FY2025-26", "₹ crore",
                pages("Revenue"))
    simple_bars(axes[0, 1], {c: get(c, "Net profit")[0] for c in COMPANIES},
                lambda v: f"₹{v:,.0f} cr", "Net profit FY2025-26", "₹ crore",
                pages("Net profit") + "\nTCS excludes exceptional items; HCLTech & Infosys as reported")
    grouped_bars(axes[1, 0], ["Reported (₹)", "Constant currency"],
                 {c: [get(c, "Revenue growth (reported)")[0],
                      get(c, "Revenue growth (constant currency)")[0]] for c in COMPANIES},
                 lambda v: f"{v:+.1f}%", "Revenue growth YoY", "%",
                 pages("Revenue growth (reported)", "Revenue growth (constant currency)"))
    grouped_bars(axes[1, 1], ["Operating (EBIT) margin", "Net profit margin"],
                 {c: [get(c, "Operating (EBIT) margin")[0], get(c, "Net profit margin")[0]]
                  for c in COMPANIES},
                 lambda v: f"{v:.1f}%", "Margins", "% of revenue",
                 pages("Operating (EBIT) margin", "Net profit margin"))
    save(fig, "1_revenue_margin.png", "Revenue & Margin",
         "FY2025-26 consolidated figures from each company's annual report")


def chart_headcount_attrition(d):
    fig, axes = plt.subplots(1, 3, figsize=(14, 5.2))
    fig.subplots_adjust(wspace=0.3, top=0.86)
    simple_bars(axes[0], {c: get(c, "Headcount")[0] for c in COMPANIES},
                lambda v: f"{v:,.0f}", "Headcount (31-Mar-2026)", "employees", pages("Headcount"))
    simple_bars(axes[1], {c: get(c, "Attrition (voluntary, IT services)")[0] for c in COMPANIES},
                lambda v: f"{v:.1f}%", "Voluntary attrition (IT services)", "%",
                pages("Attrition (voluntary, IT services)"))
    simple_bars(axes[2], {c: d[c]["rev_per_emp"] for c in COMPANIES},
                lambda v: f"₹{v:.1f} L", "Revenue per employee (derived)", "₹ lakh",
                "Calculated = Revenue ÷ Headcount\n" + pages("Revenue", "Headcount"))
    save(fig, "2_headcount_attrition.png", "Headcount & Attrition",
         "People metrics as of 31 March 2026")


def chart_clients_geography(d):
    fig = plt.figure(figsize=(14, 9.5))
    gs = fig.add_gridspec(2, 2, hspace=0.6, wspace=0.22, top=0.92)
    ax_geo, ax_cli, ax_ind = fig.add_subplot(gs[0, :]), fig.add_subplot(gs[1, 0]), fig.add_subplot(gs[1, 1])

    regions = ["North America", "Europe", "India", "Rest of world"]
    grouped_bars(ax_geo, regions, {c: [geo(c)[r] for r in regions] for c in COMPANIES},
                 lambda v: f"{v:.1f}%", "Revenue by geography", "% of revenue",
                 pages(*{m for c in COMPANIES for ms in GEO_BUCKETS[c].values() for m in ms})
                 + "\nTCS: Europe = UK 17.4% + Continental Europe 15.4%; Rest of world = APAC + MEA + "
                   "Latin America.  HCLTech 'North America' = USA.", y=-0.14)

    bands = ["US$100M+", "US$50M+", "US$10M+", "US$1M+"]
    vals = {}
    for c in COMPANIES:
        vals[c] = []
        for b in bands:
            try:
                vals[c].append(get(c, f"Clients {b}")[0])
            except KeyError:
                vals[c].append(None)                    # not disclosed in the report
    grouped_bars(ax_cli, bands, vals, lambda v: f"{v:,.0f}", "Clients by annual revenue band",
                 "number of clients",
                 pages(*[f"Clients {b}" for b in bands]) + "\nn/d = not disclosed in that report")

    simple_bars(ax_ind, {c: d[c]["bfsi"] for c in COMPANIES}, lambda v: f"{v:.1f}%",
                "Financial services (BFSI) share of revenue", "% of revenue",
                pages("Financial services (BFSI) share", "Financial services revenue")
                + "\nInfosys = FS segment revenue ÷ total revenue")
    save(fig, "3_clients_geography.png", "Client & Geographic Mix", "FY2025-26")


def chart_investments(d):
    deals = [r for r in ROWS if r["section"] == "Acquisitions"]
    deals.sort(key=lambda r: (COMPANIES.index(r["company"]), r["value"]))
    fig = plt.figure(figsize=(14, 10.5))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.5, 1], hspace=0.45, wspace=0.25, top=0.93)
    ax = fig.add_subplot(gs[0, :])

    y = np.arange(len(deals))
    for i, r in enumerate(deals):
        name, status = r["metric"].split(" | ")
        commitment = "Commitment" in status
        ax.barh(i, r["value"], height=0.6, color=COLORS[r["company"]], edgecolor="white",
                hatch="///" if commitment else None, alpha=0.55 if commitment else 1)
        ax.annotate(f"₹{r['value']:,.0f} cr   ({status}, p{r['page']})", (r["value"], i),
                    xytext=(5, 0), textcoords="offset points", va="center", fontsize=8.5, color=TEXT)
    ax.set_yticks(y, [f"{r['company']}: {r['metric'].split(' | ')[0]}" for r in deals])
    ax.set_xscale("log")
    ax.set_xlim(30, 400000)
    ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"₹{v:,.0f}"))
    ax.set_xlabel("deal value, ₹ crore (log scale)")
    ax.set_title("Acquisitions & strategic investments announced / completed in FY2025-26")
    ax.grid(axis="x", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    footnote(ax, "* HyperVault: total investment by TCS and TPG together, up to ₹18,000 cr over several "
                 "years (TCS 51% / TPG 49%) - hatched because it is a commitment, not a purchase price.",
             y=-0.13)

    grouped_bars(fig.add_subplot(gs[1, 0]), ["Capex (PPE + intangibles)", "Cash paid for acquisitions"],
                 {c: [d[c]["capex"], get(c, "Cash paid for acquisitions")[0]] for c in COMPANIES},
                 lambda v: f"₹{v:,.0f}", "Cash invested during the year", "₹ crore",
                 pages("Capex - PPE", "Capex - intangibles", "Capex (PPE + intangibles)",
                       "Cash paid for acquisitions") + "  (consolidated cash-flow statements)")
    simple_bars(fig.add_subplot(gs[1, 1]), {c: d[c]["capex_pct"] for c in COMPANIES},
                lambda v: f"{v:.1f}%", "Capex intensity (derived)", "% of revenue",
                "Calculated = Capex ÷ Revenue")
    save(fig, "4_investments.png", "Investments", "Acquisitions, capex and cash deployed in FY2025-26")


def main():
    d = derived()
    chart_revenue_margin()
    chart_headcount_attrition(d)
    chart_clients_geography(d)
    chart_investments(d)


if __name__ == "__main__":
    main()
