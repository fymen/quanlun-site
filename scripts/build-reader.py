"""Build the flipbook and a static HTML edition from the same sample text."""

import json
import re
import shutil
from html import escape
from pathlib import Path
from xml.etree.ElementTree import Element, ElementTree, SubElement

source = Path("reader")
output = Path("public")
if output.exists():
    shutil.rmtree(output)
shutil.copytree(source, output)

index = output / "index.html"
html = index.read_text(encoding="utf-8")
prefix, page_data = html.split("const BOOK_PAGES=", 1)
pages, end = json.JSONDecoder().raw_decode(page_data)
reader_code = page_data[end:]
chapters, _ = json.JSONDecoder().raw_decode(reader_code.split("const chapters=", 1)[1])
canonical = re.search(r'<link rel="canonical" href="([^"]+)">', prefix)[1]
text_url = canonical + "read/"
share_image = re.search(r'<meta property="og:image" content="([^"]+)">', prefix)[1]
purchase = re.search(r'<a id="purchase-book" href="([^"]+)">', prefix)[1]

def render_page(page, index):
    text = page.get("text", "").strip()
    if not page.get("pdfPage") or not text:
        return ""
    pdf_page = page["pdfPage"]
    lines = text.split("\n")
    if pdf_page > 1:
        lines = lines[1:]
    if lines and re.fullmatch(r"\s*(?:[ivx]+|\d+)\s*", lines[-1]):
        lines.pop()
    separator = "\n" if 9 <= pdf_page <= 13 else ""
    paragraphs = [
        separator.join(line.strip() for line in paragraph.split("\n"))
        for paragraph in re.split(r"\n\s*\n", "\n".join(lines))
    ]
    prose = "".join(f"<p>{escape(paragraph)}</p>" for paragraph in paragraphs if paragraph)
    return (
        f'<section id="page-{index}" data-page="{index}">'
        f'<h3>{escape(page["label"])}</h3>{prose}</section>'
    )


contents = []
sample = []
ends = [chapter[1] for chapter in chapters[1:]] + [len(pages)]
for (title, start, _), stop in zip(chapters, ends):
    sections = [render_page(pages[i], i) for i in range(start, stop)]
    if not any(sections):
        continue
    contents.append(f'<li><a href="#chapter-{start}">{escape(title)}</a></li>')
    sample.append(f'<section><h2 id="chapter-{start}" tabindex="-1">{escape(title)}</h2>{"".join(sections)}</section>')

template = output / "text-edition.html"
edition = output / "read"
edition.mkdir()
(edition / "index.html").write_text(
    template.read_text(encoding="utf-8")
    .replace("{{text_url}}", escape(text_url))
    .replace("{{share_image}}", escape(share_image))
    .replace("{{purchase}}", escape(purchase))
    .replace("{{contents}}", "\n".join(contents))
    .replace("{{sample}}", "\n".join(sample)),
    encoding="utf-8",
)
template.unlink()

for page in pages:
    page.pop("text", None)
    page.pop("pdfPage", None)
index.write_text(
    prefix + "const BOOK_PAGES=" + json.dumps(pages, ensure_ascii=False, separators=(",", ":")) + reader_code,
    encoding="utf-8",
)

(output / "robots.txt").write_text(
    f"User-agent: *\nAllow: /\nSitemap: {canonical}sitemap.xml\n",
    encoding="utf-8",
)
urlset = Element("urlset", xmlns="http://www.sitemaps.org/schemas/sitemap/0.9")
for location in (canonical, text_url):
    SubElement(SubElement(urlset, "url"), "loc").text = location
ElementTree(urlset).write(output / "sitemap.xml", encoding="utf-8", xml_declaration=True)
