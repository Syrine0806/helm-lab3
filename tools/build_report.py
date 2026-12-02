"""Génère le PDF du compte rendu à partir de COMPTE-RENDU.md (Markdown -> HTML -> PDF via Chrome)."""
from pathlib import Path

import markdown
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "COMPTE-RENDU.md"
OUT = ROOT / "docs" / "Compte-rendu-Lab3-Helm-Syrine-Guesmi.pdf"

CSS = """
@page { size: A4; margin: 18mm 15mm 18mm 15mm; }
body { font-family: -apple-system, 'Helvetica Neue', Arial, sans-serif; font-size: 10.5pt;
       line-height: 1.5; color: #1f2328; }
h1 { font-size: 22pt; color: #0f3d68; border-bottom: 3px solid #0f69b4; padding-bottom: 6px; }
h2 { font-size: 15pt; color: #0f3d68; border-bottom: 1px solid #d0d7de; padding-bottom: 4px;
     margin-top: 26px; break-after: avoid; }
h3 { font-size: 12pt; color: #0f69b4; margin-top: 18px; break-after: avoid; }
table { border-collapse: collapse; width: 100%; margin: 10px 0; font-size: 9.5pt; }
tr { break-inside: avoid; }
th, td { border: 1px solid #d0d7de; padding: 5px 8px; text-align: left; vertical-align: top; }
th { background: #f0f4f8; }
code { font-family: Menlo, monospace; font-size: 8.8pt; background: #f3f5f7; padding: 1px 4px;
       border-radius: 3px; }
img { max-width: 100%; max-height: 225mm; width: auto; height: auto; display: block; margin: 8px auto 14px; break-inside: avoid; }
hr { border: none; border-top: 1px solid #e5e7eb; margin: 20px 0; }
a { color: #0f69b4; text-decoration: none; }
p:has(> img) { break-inside: avoid; }
"""

FOOTER = """<div style="font-size:8pt;color:#6b7280;width:100%;padding:0 15mm;display:flex;
justify-content:space-between;font-family:Arial"><span>Lab 3 — Helm · Syrine Guesmi</span>
<span><span class="pageNumber"></span> / <span class="totalPages"></span></span></div>"""


def main():
    body = markdown.markdown(SRC.read_text(encoding="utf-8"), extensions=["tables", "fenced_code"])
    html = f'<!DOCTYPE html><html lang="fr"><head><meta charset="utf-8"><base href="{ROOT.as_uri()}/"><style>{CSS}</style></head><body>{body}</body></html>'
    tmp = ROOT / "docs" / "_report.html"
    tmp.write_text(html, encoding="utf-8")
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(channel="chrome")
            page = browser.new_page()
            page.goto(tmp.as_uri(), wait_until="networkidle")
            page.pdf(path=str(OUT), format="A4", print_background=True, display_header_footer=True,
                     header_template="<span></span>", footer_template=FOOTER,
                     margin={"top": "16mm", "bottom": "18mm", "left": "15mm", "right": "15mm"})
            browser.close()
    finally:
        tmp.unlink(missing_ok=True)
    print("PDF :", OUT)


if __name__ == "__main__":
    main()
