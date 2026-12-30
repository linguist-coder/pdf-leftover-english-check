"""Mark lines of Latin letters on the pages of a translated PDF or image.

For translations into a language that does not use the Latin alphabet
(English to Hindi, Arabic, Japanese ...). Reads pixels, so it also sees text
that was converted to outlines or is part of a picture.

    python find_latin_text.py translated.pdf
    python find_latin_text.py translated.pdf --ignore keep.txt

keep.txt: one item per line that is supposed to stay in Latin letters.
Each run writes a new folder, <name>_latin, <name>_latin_2 ..., with one marked
PNG per page and latin.csv.
"""
import argparse
import csv
import re
import unicodedata
from pathlib import Path

import numpy as np
import pypdfium2 as pdfium
from PIL import Image, ImageDraw, ImageOps
from transformers import AutoModel

REPO = "Yesianrohn/OpenOCRv2"
# trust_remote_code runs Python from the model repository, so the version is fixed.
REVISION = "e315659c76f611c02b1062e11cc95d4d71aab605"


def load(part):
    return AutoModel.from_pretrained(
        REPO, revision=REVISION, subfolder=part, trust_remote_code=True).eval()


def pages(path, dpi):
    if path.suffix.lower() == ".pdf":
        pdf = pdfium.PdfDocument(path)
        for i in range(len(pdf)):
            yield i + 1, pdf[i].render(scale=dpi / 72).to_pil().convert("RGB")
    else:
        image = ImageOps.exif_transpose(Image.open(path)).convert("RGBA")
        # Grey behind transparent areas keeps both black and white text visible.
        back = Image.new("RGBA", image.size, (150, 150, 150, 255))
        yield 1, Image.alpha_composite(back, image).convert("RGB")


def read_lines(image, det, rec):
    """Return (text, score, [left, top, right, bottom]) for each line on the page."""
    for r in det.ocr(np.asarray(image), rec)["regions"]:
        quad = np.asarray(r["quad"], float).reshape(-1, 2)
        yield r["text"], float(r["rec_score"]), [*quad.min(axis=0), *quad.max(axis=0)]


def is_latin(text):
    """At least two Latin letters, and at least 60% of the letters are Latin."""
    letters = [c for c in text if c.isalpha()]
    latin = [c for c in letters if "LATIN" in unicodedata.name(c, "")]
    return len(latin) >= 2 and len(latin) >= 0.6 * len(letters)


def remove_items(text, items):
    """Take the listed names out of a line. Case and extra spaces don't matter."""
    # "\0" marks the gap, so the words around it can't join into another listed name.
    for item in items:
        pattern = r"\s+".join(re.escape(word) for word in item.split())
        text = re.sub(rf"(?<![A-Za-z0-9]){pattern}(?![A-Za-z0-9])", "\0", text,
                      flags=re.IGNORECASE)
    return text


def new_folder(path):
    """Never reuse a folder, so pages from an earlier run can't mix in."""
    folder, n = path.with_name(path.stem + "_latin"), 1
    while folder.exists():
        n += 1
        folder = path.with_name(f"{path.stem}_latin_{n}")
    folder.mkdir()
    return folder


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file", type=Path)
    ap.add_argument("--ignore", type=Path, help="text file, one item per line")
    ap.add_argument("--dpi", type=int, default=200)
    ap.add_argument("--min-score", type=float, default=0.8)
    args = ap.parse_args()
    if not 0 <= args.min_score <= 1:
        ap.error("--min-score must be between 0 and 1")
    if not args.file.is_file():
        ap.error(f"file not found: {args.file}")
    if args.ignore and not args.ignore.is_file():
        ap.error(f"file not found: {args.ignore}")
    if args.dpi <= 0:
        ap.error("--dpi must be greater than 0")

    ignore = []
    if args.ignore:
        lines = args.ignore.read_text(encoding="utf-8-sig").splitlines()
        ignore = sorted((s.strip() for s in lines if s.strip()), key=len, reverse=True)

    out = new_folder(args.file)
    det, rec = load("det"), load("rec_ctc")
    rows = []
    for number, image in pages(args.file, args.dpi):
        draw = ImageDraw.Draw(image)
        count = 0
        for text, score, box in read_lines(image, det, rec):
            if score < args.min_score or not is_latin(remove_items(text, ignore)):
                continue
            count += 1
            x0, y0, x1, y1 = box
            draw.rectangle([x0 - 6, y0 - 6, x1 + 6, y1 + 6], outline=(220, 0, 0), width=4)
            rows.append([number, f"{score:.2f}", text, *(round(v) for v in box)])
        image.save(out / f"page_{number:03}.png")
        print(f"Page {number}: {count} line(s) to check")
    with open(out / "latin.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["page", "score", "text", "left", "top", "right", "bottom"])
        w.writerows(rows)
    print(f"{len(rows)} line(s) in {out / 'latin.csv'}")


if __name__ == "__main__":
    main()
