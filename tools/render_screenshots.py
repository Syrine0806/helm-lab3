"""Rend chaque log de docs/logs/*.txt en capture d'écran style terminal (PNG).

Les logs sont produits par tools/cap.sh : la sortie affichée est celle,
non modifiée, des commandes réellement exécutées sur le cluster.

Usage : python tools/render_screenshots.py [id ...]
Prérequis : pip install playwright  (utilise le Google Chrome installé)
"""
import html
import re
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
LOGS = ROOT / "docs" / "logs"
OUT = ROOT / "docs" / "screenshots"
ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")

CSS = """
body { margin: 0; padding: 24px; background: #e9edf2; font-family: -apple-system, sans-serif; }
.win { width: 1180px; border-radius: 10px; overflow: hidden; background: #1e1f29;
       box-shadow: 0 12px 32px rgba(0,0,0,.28); }
.bar { height: 34px; background: #2c2e3b; display: flex; align-items: center; padding: 0 14px;
       position: relative; }
.dot { width: 12px; height: 12px; border-radius: 50%; margin-right: 8px; }
.r { background: #ff5f57; } .y { background: #febc2e; } .g { background: #28c840; }
.title { position: absolute; left: 0; right: 0; text-align: center; color: #b9bccb;
         font-size: 13px; pointer-events: none; }
pre { margin: 0; padding: 14px 18px 18px; color: #e6e6e6; font: 13px/1.45 Menlo, Monaco, monospace;
      white-space: pre-wrap; word-break: break-all; }
.p { color: #50fa7b; font-weight: bold; } .c { color: #f1fa8c; }
.err { color: #ff6e6e; } .ok { color: #8be9fd; }
"""


def colorize(line: str) -> str:
    esc = html.escape(line)
    if re.search(r"\b(Error|error|ErrImagePull|ImagePullBackOff|FAILED|failed)\b", line):
        return f'<span class="err">{esc}</span>'
    if re.search(r"\b(deployed|Running|Happy Helming|Succeeded|Rollback was a success)\b", line):
        return f'<span class="ok">{esc}</span>'
    return esc


def page(title: str, cmd: str, body: str) -> str:
    lines = "\n".join(colorize(l) for l in body.rstrip("\n").split("\n"))
    prompt = '<span class="p">syrine@helm-lab Lab3 %</span> '
    return f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>{CSS}</style></head>
<body><div class="win"><div class="bar"><span class="dot r"></span><span class="dot y"></span>
<span class="dot g"></span><span class="title">{html.escape(title)} — Syrine Guesmi</span></div>
<pre>{prompt}<span class="c">{html.escape(cmd)}</span>
{lines}</pre></div></body></html>"""


def main(ids):
    files = [LOGS / f"{i}.txt" for i in ids] if ids else sorted(LOGS.glob("*.txt"))
    OUT.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome")
        pg = browser.new_page(device_scale_factor=2, viewport={"width": 1228, "height": 400})
        for f in files:
            raw = ANSI.sub("", f.read_text(encoding="utf-8"))
            title_line, cmd_line, *rest = raw.split("\n")
            pg.set_content(page(title_line.lstrip("# "), cmd_line[2:], "\n".join(rest)))
            pg.locator(".win").screenshot(path=str(OUT / f"{f.stem}.png"))
            print("ok", f.stem)
        browser.close()


if __name__ == "__main__":
    main(sys.argv[1:])
