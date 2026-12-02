"""Regenerate the checked-in reader images. Requires Pillow with WebP support."""

import json
import re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image

reader = Path(__file__).resolve().parents[1] / "reader"
html = (reader / "index.html").read_text(encoding="utf-8")
pages, _ = json.JSONDecoder().raw_decode(html.split("const BOOK_PAGES=", 1)[1])
flap_sources = html.split("const flapSources={", 1)[1].split("};", 1)[0]
flaps = set(re.findall(r"'(assets/[^']+)'", flap_sources))
sources = {page["src"] for page in pages if "src" in page} | flaps
output = reader / "assets" / "pages"
output.mkdir(exist_ok=True)


def encode(source):
    widths = (244, 406, 547) if source in flaps else (480, 800, 1080)
    with Image.open(reader / source) as original:
        for width in widths:
            size = (width, round(width * original.height / original.width))
            image = original.resize(size, Image.Resampling.LANCZOS)
            image.save(output / f"{Path(source).stem}-{width}.webp", quality=86, method=6)
        if source == pages[0]["src"]:
            original.convert("RGB").resize((800, 1135), Image.Resampling.LANCZOS).save(
                reader / "assets" / "share-cover.jpg", quality=88, optimize=True
            )


with ThreadPoolExecutor(max_workers=6) as pool:
    list(pool.map(encode, sorted(sources)))
