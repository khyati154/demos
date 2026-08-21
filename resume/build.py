#!/usr/bin/env python3
"""Render resume.yaml into Markdown, HTML and PDF.

The Markdown output is deliberately plain (ASCII only, no tables or columns) so
that applicant tracking systems parse it correctly. The HTML output is the one
meant for humans, and the PDF is produced from it with headless Chrome.
"""

from __future__ import annotations

import argparse
import html
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import yaml

MONTH_NAMES = [
    "Jan", "Feb", "Mar", "Apr", "May", "Jun",
    "Jul", "Aug", "Sep", "Oct", "Nov", "Dec",
]
PRESENT_WORDS = {"present", "current", "now", "ongoing"}
BROWSERS = ("google-chrome", "chromium", "chromium-browser", "chrome", "msedge")
PAGE_SIZES = {"letter": "8.5in 11in", "a4": "210mm 297mm"}


def fmt_date(value: object) -> str:
    if value in (None, ""):
        return ""
    text = str(value).strip()
    if text.lower() in PRESENT_WORDS:
        return "Present"
    match = re.fullmatch(r"(\d{4})-(\d{1,2})", text)
    if match:
        year, month = int(match.group(1)), int(match.group(2))
        if 1 <= month <= 12:
            return f"{MONTH_NAMES[month - 1]} {year}"
    return text


def fmt_range(start: object, end: object, dash: str = "-") -> str:
    first, last = fmt_date(start), fmt_date(end)
    if first and last:
        return f"{first} {dash} {last}"
    return first or last


def as_list(value: object) -> list:
    if value in (None, "", [], {}):
        return []
    return value if isinstance(value, list) else [value]


def joined(value: object, separator: str = ", ") -> str:
    return separator.join(str(item).strip() for item in as_list(value))


def squash(text: object) -> str:
    """Collapse the newlines that YAML folding leaves in block scalars."""
    return re.sub(r"\s+", " ", str(text or "")).strip()


def contact_fields(basics: dict) -> list[tuple[str, str]]:
    """Contact details as (label, value) pairs, skipping anything unset."""
    fields = [("Email", basics.get("email")), ("Phone", basics.get("phone")),
              ("Location", basics.get("location"))]
    pairs = [(label, squash(value)) for label, value in fields if squash(value)]
    for link in as_list(basics.get("links")):
        url = squash(link.get("url") if isinstance(link, dict) else link)
        if not url:
            continue
        label = squash(link.get("label")) if isinstance(link, dict) else ""
        pairs.append((label or "Link", url))
    return pairs


def find_placeholders(node: object, path: str = "") -> list[tuple[str, str]]:
    if isinstance(node, dict):
        found = []
        for key, value in node.items():
            found += find_placeholders(value, f"{path}.{key}" if path else str(key))
        return found
    if isinstance(node, list):
        found = []
        for index, value in enumerate(node):
            found += find_placeholders(value, f"{path}[{index}]")
        return found
    if isinstance(node, str) and "TODO" in node:
        return [(path, squash(node))]
    return []


# --------------------------------------------------------------------------- #
# Markdown
# --------------------------------------------------------------------------- #

def render_markdown(data: dict) -> str:
    basics = data.get("basics") or {}
    out: list[str] = [f"# {squash(basics.get('name')) or 'Your Name'}"]

    if squash(basics.get("label")):
        out += ["", squash(basics["label"])]
    contacts = contact_fields(basics)
    if contacts:
        out += ["", " | ".join(f"{label}: {value}" for label, value in contacts)]

    if squash(data.get("summary")):
        out += ["", "## Summary", "", squash(data["summary"])]

    if as_list(data.get("skills")):
        out += ["", "## Skills", ""]
        for group in as_list(data["skills"]):
            items = joined(group.get("items"))
            if items:
                out.append(f"- **{squash(group.get('category')) or 'Skills'}:** {items}")

    if as_list(data.get("experience")):
        out += ["", "## Experience"]
        for job in as_list(data["experience"]):
            heading = " - ".join(
                part for part in (squash(job.get("role")), squash(job.get("company"))) if part
            )
            out += ["", f"### {heading or 'Role'}", ""]
            meta = [item for item in (fmt_range(job.get("start"), job.get("end")),
                                      squash(job.get("location"))) if item]
            if meta:
                out += [" | ".join(meta), ""]
            out += [f"- {squash(item)}" for item in as_list(job.get("highlights"))]

    if as_list(data.get("projects")):
        out += ["", "## Projects"]
        for project in as_list(data["projects"]):
            out += ["", f"### {squash(project.get('name')) or 'Project'}", ""]
            meta = [item for item in (squash(project.get("url")),
                                      fmt_range(project.get("start"), project.get("end"))) if item]
            if meta:
                out += [" | ".join(meta), ""]
            if squash(project.get("description")):
                out += [squash(project["description"]), ""]
            out += [f"- {squash(item)}" for item in as_list(project.get("highlights"))]
            if joined(project.get("tech")):
                out += ["", f"Tech: {joined(project['tech'])}"]

    if as_list(data.get("education")):
        out += ["", "## Education"]
        for school in as_list(data["education"]):
            heading = " - ".join(
                part for part in (squash(school.get("degree")), squash(school.get("institution")))
                if part
            )
            out += ["", f"### {heading or 'Education'}", ""]
            meta = [item for item in (fmt_range(school.get("start"), school.get("end")),
                                      squash(school.get("location"))) if item]
            if meta:
                out += [" | ".join(meta), ""]
            out += [f"- {squash(item)}" for item in as_list(school.get("details"))]

    if as_list(data.get("certifications")):
        out += ["", "## Certifications", ""]
        for cert in as_list(data["certifications"]):
            detail = " | ".join(
                item for item in (squash(cert.get("issuer")), fmt_date(cert.get("date"))) if item
            )
            line = squash(cert.get("name"))
            out.append(f"- {line} ({detail})" if detail else f"- {line}")

    for extra in as_list(data.get("extras")):
        items = as_list(extra.get("items"))
        if not items:
            continue
        out += ["", f"## {squash(extra.get('heading')) or 'Other'}", ""]
        out += [f"- {squash(item)}" for item in items]

    text = "\n".join(out).strip() + "\n"
    return re.sub(r"\n{3,}", "\n\n", text)


# --------------------------------------------------------------------------- #
# HTML
# --------------------------------------------------------------------------- #

CSS = """
:root {{
  --accent: {accent};
  --ink: #1a1a1a;
  --muted: #555;
  --rule: #d8d8d8;
}}
@page {{ size: {page_size}; margin: 0.5in; }}
* {{ box-sizing: border-box; }}
body {{
  margin: 0 auto;
  padding: 0.5in;
  max-width: {max_width};
  font-family: "Charter", "Georgia", "Times New Roman", serif;
  font-size: {font_size}pt;
  line-height: 1.42;
  color: var(--ink);
  background: #fff;
}}
h1, h2, h3 {{ margin: 0; font-family: "Helvetica Neue", Helvetica, Arial, sans-serif; }}
h1 {{ font-size: 1.95em; letter-spacing: -0.02em; }}
h2 {{
  font-size: 0.82em;
  text-transform: uppercase;
  letter-spacing: 0.12em;
  color: var(--accent);
  border-bottom: 1px solid var(--rule);
  padding-bottom: 0.25em;
  margin-bottom: 0.7em;
}}
h3 {{ font-size: 1.02em; }}
p {{ margin: 0; }}
a {{ color: inherit; text-decoration: none; }}
ul {{ margin: 0.35em 0 0; padding-left: 1.1em; }}
li {{ margin-bottom: 0.2em; }}
li::marker {{ color: var(--accent); }}
header {{ margin-bottom: 1.3em; }}
header .label {{ margin-top: 0.15em; font-size: 1.05em; color: var(--accent); }}
header .contact {{
  margin-top: 0.5em;
  font-size: 0.9em;
  color: var(--muted);
  display: flex;
  flex-wrap: wrap;
  gap: 0.2em 0.75em;
}}
header .contact span:not(:last-child)::after {{ content: "\\00b7"; margin-left: 0.75em; }}
section {{ margin-bottom: 1.15em; }}
.entry {{ margin-bottom: 0.85em; break-inside: avoid; page-break-inside: avoid; }}
.entry:last-child {{ margin-bottom: 0; }}
.entry-head {{ display: flex; justify-content: space-between; align-items: baseline; gap: 1em; }}
.entry-head .dates {{
  flex: none;
  font-size: 0.86em;
  color: var(--muted);
  font-variant-numeric: tabular-nums;
}}
.entry .org {{ font-weight: 600; color: var(--accent); }}
.entry .meta {{ font-size: 0.88em; color: var(--muted); font-style: italic; }}
.entry .tech {{ margin-top: 0.25em; font-size: 0.88em; color: var(--muted); }}
.skills {{ display: grid; grid-template-columns: max-content 1fr; gap: 0.3em 0.9em; margin: 0; }}
.skills dt {{ font-weight: 600; }}
.skills dd {{ margin: 0; }}
.summary {{ max-width: 62em; }}
@media print {{
  body {{ padding: 0; max-width: none; }}
}}
"""


def esc(value: object) -> str:
    return html.escape(squash(value), quote=True)


def link_html(url: str, label: str = "") -> str:
    if re.search(r"\s", url):
        return f"{esc(label)}: {esc(url)}" if label else esc(url)
    href = url if re.match(r"^[a-zA-Z][\w+.-]*:", url) else f"https://{url}"
    shown = re.sub(r"^https?://(www\.)?", "", url).rstrip("/")
    text = f"{esc(label)}: {esc(shown)}" if label else esc(shown)
    return f'<a href="{html.escape(href, quote=True)}">{text}</a>'


def _entry(heading: str, dates: str, meta: str, body: list[str]) -> list[str]:
    out = ['<article class="entry">', '<div class="entry-head">', f"<h3>{heading}</h3>"]
    if dates:
        out.append(f'<span class="dates">{esc(dates)}</span>')
    out.append("</div>")
    if meta:
        out.append(f'<p class="meta">{meta}</p>')
    out += body
    out.append("</article>")
    return out


def _bullets(items: object) -> list[str]:
    entries = [f"<li>{esc(item)}</li>" for item in as_list(items) if squash(item)]
    return [f"<ul>{''.join(entries)}</ul>"] if entries else []


def render_html(data: dict) -> str:
    basics = data.get("basics") or {}
    layout = data.get("layout") or {}
    page = str(layout.get("page", "letter")).lower()
    name = squash(basics.get("name")) or "Your Name"

    body: list[str] = ["<header>", f"<h1>{esc(name)}</h1>"]
    if squash(basics.get("label")):
        body.append(f'<p class="label">{esc(basics["label"])}</p>')
    contacts = contact_fields(basics)
    if contacts:
        spans = []
        for label, value in contacts:
            if label == "Email":
                spans.append(f'<span><a href="mailto:{esc(value)}">{esc(value)}</a></span>')
            elif re.search(r"[./]", value) and label not in {"Phone", "Location"}:
                spans.append(f"<span>{link_html(value, label)}</span>")
            else:
                spans.append(f"<span>{esc(value)}</span>")
        body.append(f'<p class="contact">{"".join(spans)}</p>')
    body.append("</header>")

    if squash(data.get("summary")):
        body += ["<section>", "<h2>Summary</h2>",
                 f'<p class="summary">{esc(data["summary"])}</p>', "</section>"]

    groups = [g for g in as_list(data.get("skills")) if joined(g.get("items"))]
    if groups:
        rows = "".join(
            f"<dt>{esc(group.get('category') or 'Skills')}</dt>"
            f"<dd>{esc(joined(group.get('items')))}</dd>"
            for group in groups
        )
        body += ["<section>", "<h2>Skills</h2>", f'<dl class="skills">{rows}</dl>', "</section>"]

    if as_list(data.get("experience")):
        body += ["<section>", "<h2>Experience</h2>"]
        for job in as_list(data["experience"]):
            heading = esc(job.get("role")) or "Role"
            if squash(job.get("company")):
                heading += f' <span class="org">{esc(job["company"])}</span>'
            body += _entry(
                heading,
                fmt_range(job.get("start"), job.get("end"), dash="\u2013"),
                esc(job.get("location")),
                _bullets(job.get("highlights")),
            )
        body.append("</section>")

    if as_list(data.get("projects")):
        body += ["<section>", "<h2>Projects</h2>"]
        for project in as_list(data["projects"]):
            heading = esc(project.get("name")) or "Project"
            url = squash(project.get("url"))
            inner = _bullets(project.get("highlights"))
            if url:
                inner.insert(0, f'<p class="meta">{link_html(url)}</p>')
            if joined(project.get("tech")):
                inner.append(f'<p class="tech">Tech: {esc(joined(project["tech"]))}</p>')
            body += _entry(
                heading,
                fmt_range(project.get("start"), project.get("end"), dash="\u2013"),
                esc(project.get("description")),
                inner,
            )
        body.append("</section>")

    if as_list(data.get("education")):
        body += ["<section>", "<h2>Education</h2>"]
        for school in as_list(data["education"]):
            heading = esc(school.get("degree")) or "Education"
            if squash(school.get("institution")):
                heading += f' <span class="org">{esc(school["institution"])}</span>'
            body += _entry(
                heading,
                fmt_range(school.get("start"), school.get("end"), dash="\u2013"),
                esc(school.get("location")),
                _bullets(school.get("details")),
            )
        body.append("</section>")

    if as_list(data.get("certifications")):
        items = []
        for cert in as_list(data["certifications"]):
            detail = ", ".join(
                item for item in (squash(cert.get("issuer")), fmt_date(cert.get("date"))) if item
            )
            items.append(f"{squash(cert.get('name'))} ({detail})" if detail
                         else squash(cert.get("name")))
        body += ["<section>", "<h2>Certifications</h2>", *_bullets(items), "</section>"]

    for extra in as_list(data.get("extras")):
        if as_list(extra.get("items")):
            body += ["<section>", f"<h2>{esc(extra.get('heading') or 'Other')}</h2>",
                     *_bullets(extra.get("items")), "</section>"]

    css = CSS.format(
        accent=squash(layout.get("accent_color")) or "#1f4e79",
        page_size=PAGE_SIZES.get(page, PAGE_SIZES["letter"]),
        max_width="8.5in" if page != "a4" else "210mm",
        font_size=layout.get("font_size_pt", 10.5),
    )
    return (
        "<!doctype html>\n"
        '<html lang="en">\n<head>\n<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        f"<title>{esc(name)} \u2014 Resume</title>\n"
        f"<style>{css}</style>\n</head>\n<body>\n"
        + "\n".join(body)
        + "\n</body>\n</html>\n"
    )


# --------------------------------------------------------------------------- #
# PDF
# --------------------------------------------------------------------------- #

def render_pdf(html_path: Path, pdf_path: Path, timeout: float = 90.0) -> str | None:
    """Print the HTML to PDF with a headless browser. Returns an error message on failure.

    Headless Chrome can write the PDF and then hang instead of exiting (seen in
    containers without a D-Bus session), so success is judged by the output file
    reaching a stable size rather than by the process terminating.
    """
    browser = next((shutil.which(name) for name in BROWSERS if shutil.which(name)), None)
    if browser is None:
        return f"no browser found (looked for: {', '.join(BROWSERS)})"

    pdf_path.unlink(missing_ok=True)
    command = [
        browser, "--headless=new", "--disable-gpu", "--no-sandbox",
        "--no-first-run", "--no-default-browser-check", "--disable-dev-shm-usage",
        "--disable-extensions", "--disable-sync", "--disable-background-networking",
        "--no-pdf-header-footer", f"--print-to-pdf={pdf_path}",
        html_path.resolve().as_uri(),
    ]
    with tempfile.TemporaryDirectory() as scratch:
        log_path = Path(scratch) / "browser.log"
        command.insert(1, f"--user-data-dir={Path(scratch) / 'profile'}")
        with log_path.open("w", encoding="utf-8") as log:
            process = subprocess.Popen(command, stdout=log, stderr=subprocess.STDOUT)
            try:
                deadline, previous = time.monotonic() + timeout, -1
                while time.monotonic() < deadline:
                    if pdf_path.is_file():
                        current = pdf_path.stat().st_size
                        if current > 0 and current == previous:
                            break
                        previous = current
                    elif process.poll() is not None:
                        break
                    time.sleep(0.4)
            finally:
                if process.poll() is None:
                    process.terminate()
                    try:
                        process.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        process.kill()
        if not pdf_path.is_file() or pdf_path.stat().st_size == 0:
            tail = [line for line in log_path.read_text(errors="replace").splitlines() if line]
            return f"{Path(browser).name} produced no PDF: {tail[-1] if tail else 'no output'}"
    return None


def main() -> int:
    here = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--data", type=Path, default=here / "resume.yaml",
                        help="YAML source file (default: resume.yaml)")
    parser.add_argument("--outdir", type=Path, default=here / "out",
                        help="output directory (default: out/)")
    parser.add_argument("--no-pdf", action="store_true", help="skip PDF rendering")
    parser.add_argument("--strict", action="store_true",
                        help="exit non-zero if any TODO placeholder is left")
    args = parser.parse_args()

    if not args.data.is_file():
        print(f"error: {args.data} not found", file=sys.stderr)
        return 2
    try:
        data = yaml.safe_load(args.data.read_text(encoding="utf-8")) or {}
    except yaml.YAMLError as exc:
        print(f"error: could not parse {args.data.name}:\n{exc}", file=sys.stderr)
        return 2
    if not isinstance(data, dict):
        print(f"error: {args.data.name} must contain a mapping at the top level", file=sys.stderr)
        return 2
    if not squash((data.get("basics") or {}).get("name")):
        print("error: basics.name is required", file=sys.stderr)
        return 2

    args.outdir.mkdir(parents=True, exist_ok=True)
    md_path, html_path = args.outdir / "resume.md", args.outdir / "resume.html"
    md_path.write_text(render_markdown(data), encoding="utf-8")
    html_path.write_text(render_html(data), encoding="utf-8")
    written = [md_path, html_path]

    if not args.no_pdf:
        pdf_path = args.outdir / "resume.pdf"
        error = render_pdf(html_path, pdf_path)
        if error:
            print(f"warning: skipped PDF, {error}", file=sys.stderr)
        else:
            written.append(pdf_path)

    for path in written:
        print(f"wrote {path.relative_to(Path.cwd()) if path.is_relative_to(Path.cwd()) else path}")

    placeholders = find_placeholders(data)
    if placeholders:
        print(f"\n{len(placeholders)} placeholder(s) still to fill in:", file=sys.stderr)
        for path, value in placeholders:
            print(f"  {path}: {value[:88]}", file=sys.stderr)
        if args.strict:
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
