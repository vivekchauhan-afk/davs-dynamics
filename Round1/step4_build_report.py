"""
STEP 4 - One self-contained HTML report: the 4 charts + a source table that
shows, for every number, the PDF page it came from and the text it matched.

Output: comparison_report.html  (open in any browser; images are embedded)
"""
import base64
import csv
import html
from pathlib import Path

BASE = Path(__file__).parent
DATA = BASE / "data" / "metrics.csv"
CHARTS = BASE / "charts"
OUT = BASE / "comparison_report.html"

PDF = {"TCS": "annual-report-2025-2026.pdf", "HCLTech": "hcl-annualreport.pdf",
       "Infosys": "infosys-ar-26.pdf"}
SECTIONS = ["Revenue & Margin", "Headcount & Attrition", "Clients", "Geography",
            "Industry", "Investments", "Acquisitions"]


def img(name):
    b64 = base64.b64encode((CHARTS / name).read_bytes()).decode()
    return f'<img src="data:image/png;base64,{b64}" alt="{name}">'


def main():
    with DATA.open(encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    rows.sort(key=lambda r: (SECTIONS.index(r["section"]), r["metric"], r["company"]))

    trs = []
    for r in rows:
        v = float(r["value"])
        val = f"{v:,.1f}" if r["unit"].startswith("%") else f"{v:,.0f}"
        # the #page=N link opens the local PDF on that page in most browsers
        link = f'<a href="{PDF[r["company"]]}#page={r["page"]}">p{r["page"]}</a>'
        trs.append(f"<tr><td>{r['section']}</td><td>{html.escape(r['metric'])}</td>"
                   f"<td class=c-{r['company']}>{r['company']}</td><td class=num>{val}</td>"
                   f"<td>{html.escape(r['unit'])}</td><td>{link}</td>"
                   f"<td class=ev>{html.escape(r['evidence'])}</td></tr>")

    page = f"""<!doctype html><html><head><meta charset="utf-8">
<title>TCS vs HCLTech vs Infosys - FY2025-26</title>
<style>
 body{{font-family:Segoe UI,Arial,sans-serif;margin:0 auto;max-width:1200px;padding:24px;color:#191919;background:#fff}}
 h1{{margin:0 0 4px}} .sub{{color:#666;margin-bottom:24px}}
 img{{max-width:100%;border:1px solid #eee;margin:12px 0 28px}}
 table{{border-collapse:collapse;width:100%;font-size:13px}}
 th,td{{border-bottom:1px solid #eee;padding:6px 8px;text-align:left;vertical-align:top}}
 th{{background:#fafafa;position:sticky;top:0}} .num{{text-align:right;font-variant-numeric:tabular-nums}}
 .ev{{color:#666;font-size:12px;max-width:420px}}
 .c-TCS{{border-left:4px solid #257de0}} .c-HCLTech{{border-left:4px solid #f47230}} .c-Infosys{{border-left:4px solid #00b894}}
</style></head><body>
<h1>TCS vs HCLTech vs Infosys</h1>
<div class="sub">FY2025-26 integrated annual reports. Page numbers are PDF page numbers
(as shown in your PDF viewer); click one to open the report at that page (PDFs must sit next to this file).</div>
{img("1_revenue_margin.png")}
{img("2_headcount_attrition.png")}
{img("3_clients_geography.png")}
{img("4_investments.png")}
<h2>Every number and where it comes from</h2>
<table><tr><th>Section</th><th>Metric</th><th>Company</th><th>Value</th><th>Unit</th><th>Page</th><th>Text matched in the report</th></tr>
{''.join(trs)}</table></body></html>"""
    OUT.write_text(page, encoding="utf-8")
    print(f"saved {OUT.name}  ({len(rows)} sourced values)")


if __name__ == "__main__":
    main()
