"""Check report structure, typography, citation coverage and rendered geometry."""

import argparse
import hashlib
import json
import re
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

import pdfplumber
from docx import Document
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / "artifacts/report-20261210"
OUT = BASE / "final"
NAME = "Timesheet_Cloud_Computing_Report"
NS = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
W = "{" + NS["w"] + "}"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=OUT)
    parser.add_argument("--review-dir", type=Path, default=BASE)
    parser.add_argument("--max-pages", type=int)
    args = parser.parse_args()
    manuscript = json.loads((ROOT / "docs/report/manuscript.json").read_text(encoding="utf-8"))
    docx_path = args.output_dir / (NAME + ".docx")
    pdf_path = args.output_dir / (NAME + ".pdf")
    document = Document(docx_path)
    captions = [p for p in document.paragraphs if p.style.name == "Caption"]
    assert [int(re.match(r"Figure (\d+)\.", p.text)[1]) for p in captions] == list(range(1, 7))
    assert len(document.tables) == 2
    prose = " ".join(p.text for p in document.paragraphs)
    assert "\u2014" not in prose
    assert not re.search(r"TODO|TBD|\[SOURCE|PLACEHOLDER", prose)
    assert all(
        word in manuscript["abstract"].lower()
        for word in ("event-driven", "reliability", "scalability")
    )
    body = " ".join(b.get("text", "") + b.get("caption", "") for b in manuscript["blocks"])
    citations = list(dict.fromkeys(int(n) for n in re.findall(r"\[(\d+)\]", body)))
    assert citations == list(range(1, 16))
    with zipfile.ZipFile(docx_path) as archive:
        tree = ET.fromstring(archive.read("word/document.xml"))
        fonts = {
            value
            for node in tree.findall(".//w:rFonts", NS)
            for key, value in node.attrib.items()
            if "Theme" not in key and "theme" not in key
        }
        assert fonts == {"Times New Roman", "Consolas"}, fonts
        colors = {node.get(W + "val") for node in tree.findall(".//w:color", NS)}
        assert colors == {"000000"}, colors
        for paragraph in tree.findall(".//w:p", NS):
            style = paragraph.find("w:pPr/w:pStyle", NS)
            caption = style is not None and style.get(W + "val") == "Caption"
            for italic in paragraph.findall(".//w:i", NS):
                assert italic.get(W + "val") in ("0", "false") or caption
        assert len(tree.findall(".//w:hyperlink", NS)) == 15
    pdf = PdfReader(pdf_path)
    assert len(pdf.pages) > 0
    if args.max_pages is not None:
        assert len(pdf.pages) <= args.max_pages
    link_uris = []
    for page in pdf.pages:
        for annotation in page.get("/Annots", []):
            action = annotation.get_object().get("/A", {})
            if action.get("/URI"):
                link_uris.append(str(action["/URI"]))
    # A wrapped hyperlink can occupy multiple PDF annotation rectangles.
    assert set(link_uris) == {reference["url"] for reference in manuscript["references"]}
    link_count = len(set(link_uris))
    pages = []
    with pdfplumber.open(pdf_path) as rendered:
        for index, page in enumerate(rendered.pages, 1):
            text = page.extract_text() or ""
            assert "\ufffd" not in text
            assert text.strip().endswith(str(index))
            # Main content and footer must remain inside the physical page.
            assert all(
                -0.5 <= c["x0"] < c["x1"] <= page.width + 0.5
                and -0.5 <= c["top"] < c["bottom"] <= page.height + 0.5
                for c in page.chars
            )
            pages.append(
                {
                    "page": index,
                    "words": len(text.split()),
                    "figures": len(page.images),
                    "first_line": text.splitlines()[0],
                    "last_content_line": text.splitlines()[-2],
                }
            )
        complete = "\n".join(p.extract_text() or "" for p in rendered.pages)
        without_footers = "\n".join(
            "\n".join((p.extract_text() or "").splitlines()[:-1]) for p in rendered.pages
        )
    # A stale PDF can pass layout checks while containing an earlier manuscript.
    compact = re.sub(r"\s+", "", without_footers)
    canonical = [manuscript["abstract"]] + [
        b.get("text", b.get("caption", ""))
        for b in manuscript["blocks"]
        if b["type"] in ("p", "h1", "h2", "formula", "figure")
    ]
    assert all(re.sub(r"\s+", "", text) in compact for text in canonical)
    assert all(f"Figure {number:02}." in complete for number in range(1, 7))
    assert all(f"[{number}]" in complete for number in range(1, 16))
    result = {
        "page_count": len(pdf.pages),
        "figures": len(captions),
        "tables": len(document.tables),
        "references_and_links": link_count,
        "pdf_link_annotations": len(link_uris),
        "canonical_prose_matches_rendered_pdf": True,
        "authored_font_families": sorted(fonts),
        "text_color": "black",
        "italics": "figure captions only",
        "pages": pages,
        "sha256": {
            path.name: hashlib.sha256(path.read_bytes()).hexdigest()
            for path in (docx_path, pdf_path)
        },
        "visual_review": "Recorded separately after inspecting all rendered pages",
    }
    args.review_dir.mkdir(parents=True, exist_ok=True)
    (args.review_dir / "submission-audit.json").write_text(
        json.dumps(result, indent=2), encoding="utf-8"
    )
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
