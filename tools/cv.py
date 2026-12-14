#!/usr/bin/env python3
"""Turn a CV written in Markdown into a clean one-column page. Standard library only.

    python3 tools/cv.py my/cv/master.md                 writes my/cv/master.html
    python3 tools/cv.py my/cv/master.md --pdf           also prints a PDF with Chrome, Edge or Chromium
    python3 tools/cv.py my/cv/master.md --paper letter  US Letter instead of A4
    python3 tools/cv.py my/cv/master.md --accent maroon title line, headings and links in their colour
    python3 tools/cv.py my/cv/master.md --font Georgia  their font first, standard fonts as fallback

The layout is deliberately plain: one column, real text, standard headings,
no tables, icons or skill bars. That is what both a recruiter skimming for
ten seconds and an applicant tracking system read without trouble. Use it when
the person's own design cannot be kept, and carry over their colour and font.

Markdown it understands:

    # Full Name                     the name
    A line right after the name     the title line: role | strongest credential
    The lines after it              contacts: email | LinkedIn | city / work format
    ## Section                      Experience, Skills, Education...
    ### Role — Company              a position; put dates after a tab or " | "
    - bullet                        an achievement
    **bold**, *italic*, [text](url)

No PDF tool? Open the .html in any browser and print it to PDF with margins
set to default and "headers and footers" switched off.
"""

from __future__ import annotations

import argparse
import html
import re
import shutil
import subprocess
import sys
from pathlib import Path

CSS = """
@page { size: %(paper)s; margin: 16mm 17mm; }
* { box-sizing: border-box; }
body {
  font: 10.5pt/1.5 %(fonts)s;
  color: #111; margin: 0 auto; max-width: 180mm; padding: 12mm 0;
}
@media print { body { padding: 0; max-width: none; } }
h1 { font-size: 22pt; margin: 0 0 3pt; }
.headline { font-size: 12pt; margin: 0 0 6pt; font-weight: 600; }
.contact { margin: 0 0 2pt; color: #333; }
h2 { font-size: 11.5pt; border-bottom: 1px solid #999; padding-bottom: 3pt; margin: 20pt 0 8pt; break-after: avoid; }
h3 { font-size: 10.5pt; margin: 14pt 0 3pt; break-after: avoid; }
h3 .when { font-weight: 400; white-space: nowrap; color: #333; }
p { margin: 0 0 5pt; }
ul { margin: 3pt 0 6pt; padding-left: 14pt; }
li { margin: 0 0 3pt; break-inside: avoid; }
a { color: inherit; text-decoration: none; }
"""


BULLET = re.compile(r"^\s*[-*•]\s+")
RULE = re.compile(r"(-{3,}|\*{3,})")
POSITION_SPLIT = re.compile(r"\t+|\s+\|\s+")
CONTACT_HINT = re.compile(r"@|\]\(|https?://|www\.")

FONTS = '"Helvetica Neue", Arial, "Liberation Sans", sans-serif'
ACCENT_CSS = """
.headline, h2 { color: %(accent)s; }
h2 { border-bottom-color: %(accent)s; }
a { color: %(accent)s; }
"""
COLOR = re.compile(r"#(?:[0-9a-fA-F]{3}){1,2}|[a-zA-Z]{3,20}")
FONT = re.compile(r"[A-Za-z0-9][A-Za-z0-9 \-]{0,39}")


def css_color(value: str) -> str:
    """A colour for --accent: #rgb, #rrggbb or a colour name. Anything else could break the style sheet."""
    if not COLOR.fullmatch(value.strip()):
        raise ValueError(value)
    return value.strip()


def css_font(value: str) -> str:
    """A font family for --font: letters, digits, spaces and hyphens."""
    if not FONT.fullmatch(value.strip()):
        raise ValueError(value)
    return value.strip()


def inline(text: str) -> str:
    """Escape the text, then apply links, bold and italics."""
    text = html.escape(text, quote=False)
    text = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+|mailto:[^)\s]+)\)", r'<a href="\2">\1</a>', text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<em>\1</em>", text)
    return text


def convert(markdown: str, paper: str, accent: str | None = None, font: str | None = None) -> str:
    """Render the CV. Every source line becomes its own line on the page.

    `accent` and `font` carry over the colour and the font of the person's own CV.
    """
    body: list[str] = []
    title = "CV"
    in_list = False
    in_header = False  # between the name and the first section
    header_lines = 0

    def end_list() -> None:
        nonlocal in_list
        if in_list:
            body.append("</ul>")
            in_list = False

    for raw in markdown.replace("\r\n", "\n").split("\n"):
        line = raw.strip()
        if not line or RULE.fullmatch(line):
            end_list()
            continue
        if BULLET.match(raw):
            if not in_list:
                body.append("<ul>")
                in_list = True
            body.append(f"<li>{inline(BULLET.sub('', raw).strip())}</li>")
            continue
        end_list()
        if line.startswith("### "):
            position, *dates = POSITION_SPLIT.split(line[4:].strip(), maxsplit=1)
            # Dates stay on the title's line, in the same text flow: a right-aligned column
            # is read out of order by PDF text extraction and by some applicant tracking systems.
            when = f' <span class="when">| {inline(dates[0])}</span>' if dates else ""
            body.append(f"<h3>{inline(position)}{when}</h3>")
        elif line.startswith("## "):
            in_header = False
            body.append(f"<h2>{inline(line[3:].strip())}</h2>")
        elif line.startswith("# "):
            in_header = True
            header_lines = 0
            title = line[2:].strip()
            body.append(f"<h1>{inline(title)}</h1>")
        elif in_header:
            headline = header_lines == 0 and not CONTACT_HINT.search(line)
            header_lines += 1
            body.append(f'<p class="{"headline" if headline else "contact"}">{inline(line)}</p>')
        else:
            body.append(f"<p>{inline(line)}</p>")
    end_list()

    fonts = f'"{css_font(font)}", {FONTS}' if font else FONTS
    style = CSS % {"paper": paper, "fonts": fonts}
    if accent:
        style += ACCENT_CSS % {"accent": css_color(accent)}
    return (
        '<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
        f"<title>{html.escape(title)} — CV</title>\n<style>{style}</style>\n</head>\n<body>\n"
        + "\n".join(body)
        + "\n</body>\n</html>\n"
    )


BROWSER_COMMANDS = (
    "google-chrome",
    "google-chrome-stable",
    "chromium",
    "chromium-browser",
    "microsoft-edge",
    "brave-browser",
)
BROWSER_PATHS = (
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
)
PRINT_TIMEOUT_SECONDS = 90
PRINT_BY_HAND = "Open the page in a browser and print it to PDF (default margins, headers and footers off)."


def find_browser() -> str | None:
    """A Chromium-based browser that can print to PDF without a window, if one is installed."""
    for command in BROWSER_COMMANDS:
        found = shutil.which(command)
        if found:
            return found
    return next((path for path in BROWSER_PATHS if Path(path).exists()), None)


def print_pdf(page: Path) -> Path | None:
    """Print the HTML page to a PDF beside it. Returns None if no browser could do it."""
    browser = find_browser()
    if not browser:
        return None
    pdf = page.with_suffix(".pdf")
    command = [
        browser,
        "--headless=new",
        "--disable-gpu",
        "--no-pdf-header-footer",
        f"--print-to-pdf={pdf.resolve()}",
        page.resolve().as_uri(),
    ]
    try:
        result = subprocess.run(command, capture_output=True, timeout=PRINT_TIMEOUT_SECONDS, check=False)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return pdf if result.returncode == 0 and pdf.exists() else None


def main() -> None:
    parser = argparse.ArgumentParser(description="Turn a Markdown CV into a clean HTML page, and a PDF with --pdf.")
    parser.add_argument("source", help="the CV in Markdown")
    parser.add_argument("--out", help="HTML file to write (default: next to the source)")
    parser.add_argument("--paper", choices=["a4", "letter"], default="a4")
    parser.add_argument("--pdf", action="store_true", help="also print a PDF (needs Chrome, Edge or Chromium)")
    parser.add_argument(
        "--accent", type=css_color, help='their colour for the title line, headings and links: "#8b2e3c" or a name'
    )
    parser.add_argument("--font", type=css_font, help="their font, such as Georgia; standard fonts stay as fallback")
    args = parser.parse_args()

    source = Path(args.source)
    if not source.exists():
        sys.exit(f"No file at {source}")
    page = Path(args.out) if args.out else source.with_suffix(".html")
    page.parent.mkdir(parents=True, exist_ok=True)
    paper = "A4" if args.paper == "a4" else "Letter"
    text = convert(source.read_text(encoding="utf-8"), paper, accent=args.accent, font=args.font)
    page.write_text(text, encoding="utf-8")
    print(f"Page written to {page}")

    if args.pdf:
        pdf = print_pdf(page)
        if pdf:
            print(f"PDF written to {pdf}. Open it and check the page breaks before sending it anywhere.")
        else:
            print(f"Could not print the PDF automatically. {PRINT_BY_HAND}")


if __name__ == "__main__":
    main()
