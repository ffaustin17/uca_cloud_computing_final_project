"""Author the reviewed report with native Word structure and black typography."""

import argparse
import json
import re
from pathlib import Path

from docx import Document
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "artifacts/report-20261210/final"
MAIN = "Times New Roman"
CODE = "Consolas"


def font(run, *, size=None, bold=None, italic=False, name=MAIN):
    run.font.name = name
    run.font.color.rgb = RGBColor(0, 0, 0)
    run.font.italic = italic
    if size is not None:
        run.font.size = Pt(size)
    if bold is not None:
        run.font.bold = bold
    props = run._r.get_or_add_rPr()
    fonts = props.find(qn("w:rFonts"))
    for key in ("ascii", "hAnsi", "eastAsia", "cs"):
        fonts.set(qn("w:" + key), name)
    for key in ("asciiTheme", "hAnsiTheme", "eastAsiaTheme", "cstheme"):
        fonts.attrib.pop(qn("w:" + key), None)
    return run


def hyperlink(paragraph, label, url, size=10.5):
    relation = paragraph.part.relate_to(
        url,
        "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink",
        is_external=True,
    )
    link = OxmlElement("w:hyperlink")
    link.set(qn("r:id"), relation)
    run = OxmlElement("w:r")
    props = OxmlElement("w:rPr")
    fonts = OxmlElement("w:rFonts")
    for key in ("ascii", "hAnsi", "eastAsia", "cs"):
        fonts.set(qn("w:" + key), MAIN)
    props.append(fonts)
    for tag, value in (("color", "000000"), ("sz", str(int(size * 2))), ("u", "none")):
        node = OxmlElement("w:" + tag)
        node.set(qn("w:val"), value)
        props.append(node)
    run.append(props)
    text = OxmlElement("w:t")
    text.text = label
    run.append(text)
    link.append(run)
    paragraph._p.append(link)


def setup(document):
    section = document.sections[0]
    section.page_width = Inches(8.5)
    section.page_height = Inches(11)
    for side in ("top_margin", "bottom_margin", "left_margin", "right_margin"):
        setattr(section, side, Inches(1))
    section.header_distance = Inches(0.35)
    section.footer_distance = Inches(0.4)
    for style in document.styles:
        if style.type in (1, 2):
            style.font.name = MAIN
            style.font.color.rgb = RGBColor(0, 0, 0)
            style.font.italic = False
            props = style.element.get_or_add_rPr()
            for fonts in props.findall(qn("w:rFonts")):
                for key in list(fonts.attrib):
                    if "Theme" in key or "theme" in key:
                        del fonts.attrib[key]
                for key in ("ascii", "hAnsi", "eastAsia", "cs"):
                    fonts.set(qn("w:" + key), MAIN)
    normal = document.styles["Normal"]
    normal.font.size = Pt(12)
    normal.paragraph_format.line_spacing = 1.05
    normal.paragraph_format.space_after = Pt(4)
    normal.paragraph_format.widow_control = True
    for name, size, before, after in [
        ("Title", 18, 0, 5),
        ("Heading 1", 14, 8, 5),
        ("Heading 2", 12.5, 7, 4),
    ]:
        style = document.styles[name]
        style.font.size = Pt(size)
        style.font.bold = True
        style.paragraph_format.space_before = Pt(before)
        style.paragraph_format.space_after = Pt(after)
        style.paragraph_format.keep_with_next = True
        style.paragraph_format.keep_together = True
    caption = document.styles["Caption"]
    caption.font.size = Pt(10.5)
    caption.font.italic = True
    caption.font.bold = False
    caption.paragraph_format.space_before = Pt(0)
    caption.paragraph_format.space_after = Pt(7)
    caption.paragraph_format.keep_together = True
    caption.paragraph_format.line_spacing = 1.0
    footer = section.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    font(footer.add_run(), size=10)
    field = OxmlElement("w:fldSimple")
    field.set(qn("w:instr"), "PAGE")
    footer._p.append(field)
    for border in document.styles["Title"].element.xpath("./w:pPr/w:pBdr/w:bottom"):
        border.set(qn("w:val"), "nil")
    document.core_properties.author = "Fabrice Faustin"
    document.core_properties.last_modified_by = "Fabrice Faustin"
    document.core_properties.subject = "Event-driven computing, reliability and scalability"


def add_table(document, block):
    title = document.add_paragraph()
    title.paragraph_format.keep_with_next = True
    font(title.add_run(block["title"]), size=11, bold=True)
    table = document.add_table(rows=1, cols=len(block["headers"]))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    widths = [1.1, 1.35, 1.0, 3.05] if len(block["headers"]) == 4 else [1.3, 1.45, 3.75]
    for column, width in zip(table.columns, widths):
        column.width = Inches(width)
    for cell, width in zip(table.rows[0].cells, widths):
        cell.width = Inches(width)
    props = table._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for side in ("top", "left", "bottom", "right", "insideH", "insideV"):
        edge = OxmlElement("w:" + side)
        for key, value in (("val", "single"), ("sz", "4"), ("color", "B0B0B0")):
            edge.set(qn("w:" + key), value)
        borders.append(edge)
    props.append(borders)
    for row_index, values in enumerate([block["headers"], *block["rows"]]):
        row = table.rows[0] if row_index == 0 else table.add_row()
        row_props = row._tr.get_or_add_trPr()
        row_props.append(OxmlElement("w:cantSplit"))
        if row_index == 0:
            row_props.append(OxmlElement("w:tblHeader"))
        for cell, width, value in zip(row.cells, widths, values):
            cell.width = Inches(width)
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            p = cell.paragraphs[0]
            p.paragraph_format.space_before = Pt(3)
            p.paragraph_format.space_after = Pt(3)
            p.paragraph_format.line_spacing = 1.0
            # These short tables are one comparison unit; keep their rows together.
            p.paragraph_format.keep_with_next = row_index < len(block["rows"])
            font(p.add_run(value), size=10.5, bold=row_index == 0)
            if row_index == 0:
                shade = OxmlElement("w:shd")
                shade.set(qn("w:fill"), "F2F2F2")
                cell._tc.get_or_add_tcPr().append(shade)
    document.add_paragraph().paragraph_format.space_after = Pt(0)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=OUT)
    parser.add_argument(
        "--figure-dir", type=Path, default=ROOT / "artifacts/report-20261210/figures"
    )
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    source = json.loads((ROOT / "docs/report/manuscript.json").read_text(encoding="utf-8"))
    document = Document()
    setup(document)
    document.core_properties.title = source["title"]
    font(document.add_paragraph(style="Title").add_run(source["title"]), size=18, bold=True)
    font(
        document.add_paragraph().add_run(
            f"{source['author']}\n{source['course']}\n{source['date']}"
        ),
        size=11,
    )
    abstract = document.add_paragraph()
    font(abstract.add_run("Abstract. "), bold=True)
    font(abstract.add_run(source["abstract"]))
    section_title = ""
    for block in source["blocks"]:
        kind = block["type"]
        if kind in ("h1", "h2"):
            if kind == "h1":
                section_title = block["text"]
            p = document.add_paragraph(style="Heading 1" if kind == "h1" else "Heading 2")
            font(p.add_run(block["text"]), bold=True)
        elif kind == "p":
            p = document.add_paragraph()
            if section_title == "7 Conclusion":
                p.paragraph_format.keep_together = True
            font(p.add_run(re.sub(r" (?=\[\d+\])", "\u00a0", block["text"])))
        elif kind == "formula":
            p = document.add_paragraph()
            p.paragraph_format.left_indent = Inches(0.15)
            font(p.add_run(block["text"]), name=CODE, size=10.5)
        elif kind == "figure":
            p = document.add_paragraph()
            p.paragraph_format.keep_with_next = True
            p.paragraph_format.space_after = Pt(2)
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            run = p.add_run()
            run.add_picture(
                str(args.figure_dir / block["file"]),
                width=Inches(block["width"]),
            )
            font(
                document.add_paragraph(style="Caption").add_run(block["caption"]),
                size=10.5,
                italic=True,
            )
        elif kind == "table":
            add_table(document, block)
        else:
            raise ValueError(kind)
    references = document.add_paragraph(style="Heading 1")
    references.paragraph_format.page_break_before = True
    font(references.add_run("References"), bold=True)
    for reference in source["references"]:
        p = document.add_paragraph()
        p.paragraph_format.left_indent = Inches(0.25)
        p.paragraph_format.first_line_indent = Inches(-0.25)
        p.paragraph_format.line_spacing = 1.0
        p.paragraph_format.space_after = Pt(4)
        font(p.add_run(f"[{reference['id']}] {reference['organization']}, "), size=10.5)
        if reference.get("show_url"):
            font(p.add_run(f"{reference['title']}. {reference['version']}.\n"), size=10.5)
            hyperlink(p, reference["url"], reference["url"])
            font(p.add_run(". Accessed Dec. 10, 2026."), size=10.5)
        else:
            hyperlink(p, reference["title"], reference["url"])
            font(p.add_run(f". {reference['version']}. Accessed Dec. 10, 2026."), size=10.5)
    target = args.output_dir / "Timesheet_Cloud_Computing_Report.docx"
    document.save(target)
    text = "\n".join(p.text for p in document.paragraphs)
    assert "\u2014" not in text
    assert (
        sum(
            p.style.name == "Caption" and bool(re.match(r"^Figure \d{2}\.", p.text))
            for p in document.paragraphs
        )
        == 6
    )
    print(
        json.dumps(
            {
                "docx": str(target),
                "paragraphs": len(document.paragraphs),
                "tables": len(document.tables),
            }
        )
    )


if __name__ == "__main__":
    main()
