"""
STEP 2 - Locate every metric in the reports and record WHICH PAGE it is on.

How it works
  * RULES below list, for each company and metric, a regular expression that
    matches the sentence / table row in the report.  The number we want is the
    named group  (?P<v>...).
  * The script scans every page of extracted/<company>.json (from step 1),
    takes the first page that matches, converts the value to a number and
    stores page number + a short evidence snippet.
  * Output: data/metrics.csv  (company, section, metric, value, unit, page, evidence)

If a rule finds nothing, the script prints  "NOT FOUND"  so you can fix the
pattern - nothing is silently guessed.
"""
import csv
import json
import re
from pathlib import Path

BASE = Path(__file__).parent
TEXT_DIR = BASE / "extracted"
OUT = BASE / "data" / "metrics.csv"

N = r"(?P<v>[\d,]+(?:\.\d+)?)"         # a number like 1,30,144 or 25.0
S = r"\s*"                             # flexible whitespace / line breaks

# (company, section, metric, unit, regex [, "negate"])
RULES = [
    # ------------------------------------------------------------------ TCS
    ("TCS", "Revenue & Margin", "Revenue", "₹ crore",
     r"Revenue from operations\n" + N + r"\n100\.0\n4\.6"),
    ("TCS", "Revenue & Margin", "Revenue growth (reported)", "%",
     r"TCS' revenue grew " + N + r"%"),
    ("TCS", "Revenue & Margin", "Revenue growth (constant currency)", "%",
     r"constant currency basis, revenue declined by " + N + r"%", "negate"),   # a decline -> negative
    ("TCS", "Revenue & Margin", "Operating (EBIT) margin", "%",
     r"EBIT margins reached " + N + r"%"),
    ("TCS", "Revenue & Margin", "Net profit", "₹ crore",
     r"Profit after tax attributable to shareholders of the Company\n" + N),
    ("TCS", "Revenue & Margin", "Net profit margin", "%",
     r"Profit after tax attributable to shareholders of the Company\n[\d,]+\n" + N),

    ("TCS", "Headcount & Attrition", "Headcount", "employees",
     r"Employees\s+-\s+" + N),
    ("TCS", "Headcount & Attrition", "Attrition (voluntary, IT services)", "%",
     r"IT services' attrition at " + N + r"%"),

    ("TCS", "Clients", "Clients US$100M+", "clients",
     r"U S\$ 100 Mn\+\s+Clients\s*\n" + N),
    ("TCS", "Clients", "Clients US$50M+", "clients",
     r"U S\$ 50 Mn\+\s+Clients\s*\n" + N),

    ("TCS", "Geography", "North America", "% of revenue", N + r"%\n17\.4%\n15\.4%\n1\.9%\nNorth America"),
    ("TCS", "Geography", "United Kingdom", "% of revenue", r"48\.6%\n" + N + r"%\n15\.4%"),
    ("TCS", "Geography", "Continental Europe", "% of revenue", r"17\.4%\n" + N + r"%\n1\.9%"),
    ("TCS", "Geography", "Latin America", "% of revenue", r"15\.4%\n" + N + r"%\nNorth America"),
    ("TCS", "Geography", "APAC", "% of revenue", r"APAC\s+" + N + r"%"),
    ("TCS", "Geography", "India", "% of revenue", r"\nIndia\s+" + N + r"%"),
    ("TCS", "Geography", "MEA", "% of revenue", r"MEA\s+" + N + r"%"),
    ("TCS", "Industry", "Financial services (BFSI) share", "% of revenue",
     N + r"%\nBanking, Financial \nServices and Insurance"),

    ("TCS", "Investments", "Capex - PPE", "₹ crore",
     r"Payment for purchase of property, plant and equipment\n\(" + N + r"\)\n\(2,917\)"),
    ("TCS", "Investments", "Capex - intangibles", "₹ crore",
     r"Payment for purchase of intangible assets\n\(" + N + r"\)\n\(944\)"),
    ("TCS", "Investments", "Cash paid for acquisitions", "₹ crore",
     r"Acquisition of subsidiaries \(net of cash of H130 crore\) \(Refer note 7\)\n\(" + N + r"\)"),

    # -------------------------------------------------------------- HCLTech
    ("HCLTech", "Revenue & Margin", "Revenue", "₹ crore",
     r"Revenue for the year was ₹" + N + r" crores"),
    ("HCLTech", "Revenue & Margin", "Revenue growth (reported)", "%",
     r"Revenue for the year was ₹[\d,]+ crores, a growth of " + N + r"%"),
    ("HCLTech", "Revenue & Margin", "Revenue growth (constant currency)", "%",
     r"constant \ncurrency revenue growth of " + N + r"%"),
    ("HCLTech", "Revenue & Margin", "Operating (EBIT) margin", "%",
     r"Operating profit ratio decreased to " + N + r"%"),
    ("HCLTech", "Revenue & Margin", "Net profit", "₹ crore",
     r"Net income was ₹" + N + r" crores"),
    ("HCLTech", "Revenue & Margin", "Net profit margin", "%",
     r"Net profit ratio decreased to " + N + r"%"),

    ("HCLTech", "Headcount & Attrition", "Headcount", "employees",
     r"our team comprises \s*" + N + r" employees"),
    ("HCLTech", "Headcount & Attrition", "Attrition (voluntary, IT services)", "%",
     r"IT services voluntary attrition rate stands \nat " + N + r"%"),

    ("HCLTech", "Clients", "Clients US$100M+", "clients",
     r"Client category\nFY25\nFY26\n\$100 million\+\n(?:\d+\n){6}" + N),
    ("HCLTech", "Clients", "Clients US$50M+", "clients",
     r"Client category\nFY25\nFY26\n\$100 million\+\n(?:\d+\n){7}" + N),
    ("HCLTech", "Clients", "Clients US$10M+", "clients",
     r"Client category\nFY25\nFY26\n\$100 million\+\n(?:\d+\n){9}" + N),
    ("HCLTech", "Clients", "Clients US$1M+", "clients",
     r"Client category\nFY25\nFY26\n\$100 million\+\n(?:\d+\n){11}" + N),

    ("HCLTech", "Geography", "USA", "% of revenue",
     r"United States of America \(USA\)\n72,206\n" + N + r"%"),
    ("HCLTech", "Geography", "Europe", "% of revenue",
     r"\nEurope\n36,574\n\s*\n" + N + r"%"),
    ("HCLTech", "Geography", "India", "% of revenue",
     r"\nIndia\*\n3,941\n" + N + r"%"),
    ("HCLTech", "Geography", "Rest of the world", "% of revenue",
     r"Rest of the world\n17,423\n" + N + r"%"),
    ("HCLTech", "Industry", "Financial services (BFSI) share", "% of revenue",
     N + r"%\nFinancial Services\n12\.1%"),

    ("HCLTech", "Investments", "Capex (PPE + intangibles)", "₹ crore",
     r"Purchase of property, plant and equipment and intangibles\n\(" + N + r"\)\n\(1,108\)"),  # consolidated (p402), not standalone
    ("HCLTech", "Investments", "Cash paid for acquisitions", "₹ crore",
     r"Payments for business acquisitions, net of cash acquired\n\(" + N + r"\)"),

    # -------------------------------------------------------------- Infosys
    ("Infosys", "Revenue & Margin", "Revenue", "₹ crore",
     r"Segmental revenues\n2026\n(?:[\d,]+\n){8}" + N),
    ("Infosys", "Revenue & Margin", "Revenue growth (reported)", "%",
     r"Revenue growth \(%\)\n[\d.]+\n[\d.]+\n" + N),
    ("Infosys", "Revenue & Margin", "Revenue growth (constant currency)", "%",
     r"in constant currency grew by " + N + r"%"),
    ("Infosys", "Revenue & Margin", "Operating (EBIT) margin", "%",
     r"Operating margin \(%\)\(5\)\n[\d.]+\n[\d.]+\n" + N),
    ("Infosys", "Revenue & Margin", "Net profit", "₹ crore",
     r"Net profit increased from ₹[\d,]+ crore to ₹" + N + r" crore \non a consolidated"),
    ("Infosys", "Revenue & Margin", "Net profit margin", "%",
     r"Net profit margin \(%\)\n[\d.]+\n[\d.]+\n" + N),

    ("Infosys", "Headcount & Attrition", "Headcount", "employees",
     r"\n?" + N + r" employees on a consolidated basis"),
    ("Infosys", "Headcount & Attrition", "Attrition (voluntary, IT services)", "%",
     r"Permanent employees\n[\d.]+\n[\d.]+\s*\n" + N),

    ("Infosys", "Clients", "Clients US$100M+", "clients", r"100 million dollar \+\n" + N),
    ("Infosys", "Clients", "Clients US$50M+", "clients", r"50 million dollar \+\n" + N),
    ("Infosys", "Clients", "Clients US$10M+", "clients", r"10 million dollar \+\n" + N),
    ("Infosys", "Clients", "Clients US$1M+", "clients", r"1 million dollar \+\n" + N),
    ("Infosys", "Clients", "Total active clients", "clients",
     r"Our total client base at the end of the year stood \nat " + N),

    ("Infosys", "Geography", "North America", "% of revenue", r"Total growth 9\.6%\n2025\n2026\n\(" + N + r"%\)"),
    ("Infosys", "Geography", "Rest of the world", "% of revenue", r"Total growth 9\.6%\n2025\n2026\n\([\d.]+%\)\n\(" + N + r"%\)"),
    ("Infosys", "Geography", "Europe", "% of revenue", r"Total growth 9\.6%\n2025\n2026\n(?:\([\d.]+%\)\n){2}\(" + N + r"%\)"),
    ("Infosys", "Geography", "India", "% of revenue", r"Total growth 9\.6%\n2025\n2026\n(?:\([\d.]+%\)\n){3}\(" + N + r"%\)"),
    ("Infosys", "Industry", "Financial services revenue", "₹ crore",
     r"Segmental revenues\n2026\n" + N),

    ("Infosys", "Investments", "Capex (PPE + intangibles)", "₹ crore",
     r"Expenditure on property, plant and equipment and intangibles, net of sale proceeds\s*\n\s*\(Refer to note 2\.2\)\s*\n\s*\n\s*\(" + N + r"\)"),
    ("Infosys", "Investments", "Cash paid for acquisitions", "₹ crore",
     r"Payment towards acquisition of business, net of cash acquired\s*\n\s*2\.1\s*\n\s*\(" + N + r"\)"),
]

# ---------------------------------------------------------------------------
# Acquisitions / strategic investments of FY2025-26 (completed or signed).
# (company, deal, status, regex capturing value in ₹ crore)
DEALS = [
    ("TCS", "Coastal Cloud (USA, Salesforce)", "Completed Jan-2026",
     # the PDF font scrambles letters here; the text reads "US$707 million (₹6,386 crore)"
     r"onsideration of\s*h\^.707 .{1,12}₹" + N),
    ("TCS", "ListEngage (USA, Salesforce)", "Completed Oct-2025",
     # garbled text reads "US$69 million (₹612 crore)"
     r"onsideration of\s*h\^.69 .{1,12}₹" + N),
    ("TCS", "HyperVault AI data centres (51% JV with TPG)*", "Commitment, up to",
     r"in HyperVault \nup to ₹" + N + r" Đrore"),
    ("HCLTech", "Jaspersoft (analytics software)", "Signed Dec-2025",
     r"acquire Jaspersoft, a \n?business unit of CSG.{0,200}?for ₹ " + N + r" \n?crores"),
    ("HCLTech", "HPE Telco Solutions Business", "Signed Dec-2025",
     r"Telco Solutions \nBusiness from HPE for ₹ " + N + r" crores"),
    ("HCLTech", "Finergic (Singapore, banking)", "Completed Mar-2026",
     r"Finergic Solutions Pte\. Ltd, a wealth consulting.{0,300}?consideration of ₹" + N + r" crores"),
    ("HCLTech", "Wobby (Belgium, agentic AI)", "Completed Feb-2026",
     r"Wobby BV, an Agentic AI.{0,300}?consideration of ₹" + N + r" crores"),
    ("Infosys", "Optimum Healthcare IT (USA)", "Signed Mar-2026",
     r"Optimum Achieve Holdings Inc\..{0,400}?approximately `" + N + r" crore"),
    ("Infosys", "Versent Group 75% (Australia)", "Signed Aug-2025",
     r"AUD 233 million \(approximately `" + N + r" \ncror"),
    ("Infosys", "Stratus Global (USA, insurance)", "Completed Apr-2026",
     r"Stratus Global \nLLC.{0,400}?approximately `" + N + r" crore"),
    ("Infosys", "MRE Consulting + The Missing Link", "Completed Apr-2025",
     r"total purchase consideration of `" + N + r" crore includes \nupfront"),
]


def to_number(s: str) -> float:
    return float(s.replace(",", ""))


def find(pages: dict, pattern: str):
    """Return (value, page, snippet) for the first page that matches."""
    rx = re.compile(pattern, re.S)
    for pg in sorted(pages, key=int):
        m = rx.search(pages[pg])
        if m:
            a, b = max(0, m.start() - 60), min(len(pages[pg]), m.end() + 40)
            snippet = re.sub(r"\s+", " ", pages[pg][a:b]).strip()
            return to_number(m.group("v")), int(pg), snippet
    return None, None, None


def main():
    texts = {c: json.loads((TEXT_DIR / f"{c}.json").read_text(encoding="utf-8"))
             for c in ("TCS", "HCLTech", "Infosys")}
    rows, missing = [], 0

    for company, section, metric, unit, pattern, *flags in RULES:
        v, pg, ev = find(texts[company], pattern)
        if v is not None and "negate" in flags:
            v = -v
        if v is None:
            missing += 1
            print(f"NOT FOUND  {company:8s} {metric}")
            continue
        rows.append(dict(company=company, section=section, metric=metric,
                         value=v, unit=unit, page=pg, evidence=ev))
        print(f"{company:8s} p{pg:<4d} {metric:40s} {v:>12,.1f} {unit}")

    for company, deal, status, pattern in DEALS:
        v, pg, ev = find(texts[company], pattern)
        if v is None:
            missing += 1
            print(f"NOT FOUND  {company:8s} {deal}")
            continue
        rows.append(dict(company=company, section="Acquisitions", metric=f"{deal} | {status}",
                         value=v, unit="₹ crore", page=pg, evidence=ev))
        print(f"{company:8s} p{pg:<4d} {deal:40s} {v:>12,.1f} ₹ crore")

    OUT.parent.mkdir(exist_ok=True)
    with OUT.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"\n{len(rows)} values written to {OUT.relative_to(BASE)}   ({missing} not found)")


if __name__ == "__main__":
    main()
