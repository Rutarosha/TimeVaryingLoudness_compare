"""Build report/report.docx from report/report.md.

    python report/make_docx.py

Requires pandoc (>= 3) and python-docx (Pillow is not needed).

The markdown is first converted with pandoc using a temporary reference
document whose styles are adjusted for a Chinese academic report (宋体 / 黑体,
A4, 1.35 line spacing).  The resulting docx is then post-processed with
python-docx: page setup, header/footer with page numbers, figure sizes and
captions, table borders / column widths / font sizes.

Running the script again overwrites report/report.docx; report.md stays the
single source of truth.
"""
from __future__ import annotations

import re
import subprocess
import sys
import tempfile
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

HERE = Path(__file__).resolve().parent
MD = HERE / "report.md"
OUT = HERE / "report.docx"

TEXT_WIDTH_CM = 16.0          # A4 21 cm - 2 x 2.5 cm
FIG_WIDTHS_CM = [15.0, 14.5, 15.6, 14.2]   # stimuli, bt, model-vs-subj, loudness-time
CAPTION_RE = re.compile(r"^图 \d+\u3000")

BODY_FONT = ("Times New Roman", "宋体")
HEAD_FONT = ("Arial", "黑体")
CODE_FONT = "Consolas"


# --------------------------------------------------------------------------- #
# low-level XML helpers
# --------------------------------------------------------------------------- #
def _set_rfonts(rPr, ascii_font: str, east_font: str) -> None:
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.insert(0, rFonts)
    for attr in ("asciiTheme", "hAnsiTheme", "eastAsiaTheme", "cstheme"):
        if rFonts.get(qn("w:" + attr)) is not None:
            del rFonts.attrib[qn("w:" + attr)]
    rFonts.set(qn("w:ascii"), ascii_font)
    rFonts.set(qn("w:hAnsi"), ascii_font)
    rFonts.set(qn("w:eastAsia"), east_font)
    rFonts.set(qn("w:cs"), ascii_font)


def _set_lang(rPr, east: str = "zh-CN", western: str = "en-US") -> None:
    lang = rPr.find(qn("w:lang"))
    if lang is None:
        lang = OxmlElement("w:lang")
        rPr.append(lang)
    lang.set(qn("w:val"), western)
    lang.set(qn("w:eastAsia"), east)


_AFTER_IND = (
    "w:contextualSpacing", "w:mirrorIndents", "w:suppressOverlap", "w:jc",
    "w:textDirection", "w:textAlignment", "w:textboxTightWrap",
    "w:outlineLvl", "w:divId", "w:cnfStyle", "w:rPr", "w:sectPr",
    "w:pPrChange",
)


def _set_first_line_chars(pPr, chars: int, twips: int) -> None:
    ind = pPr.find(qn("w:ind"))
    if ind is None:
        ind = OxmlElement("w:ind")
        anchor = None
        for tag in _AFTER_IND:
            anchor = pPr.find(qn(tag))
            if anchor is not None:
                break
        if anchor is not None:
            anchor.addprevious(ind)
        else:
            pPr.append(ind)
    for attr in ("firstLine", "hanging", "firstLineChars", "hangingChars"):
        if ind.get(qn("w:" + attr)) is not None:
            del ind.attrib[qn("w:" + attr)]
    ind.set(qn("w:firstLine"), str(twips))
    ind.set(qn("w:firstLineChars"), str(chars))


def _el(tag: str, **attrs: str):
    e = OxmlElement(tag)
    for k, v in attrs.items():
        e.set(qn("w:" + k.replace("_", "-")) if "_" in k else qn("w:" + k), v)
    return e


# --------------------------------------------------------------------------- #
# 1. reference document: styles
# --------------------------------------------------------------------------- #
def _style(doc: Document, name: str):
    try:
        return doc.styles[name]
    except KeyError:
        return None


def _font(style, ascii_font: str, east_font: str, size: float,
          bold: bool | None = None, color: str | None = None) -> None:
    style.font.name = ascii_font
    style.font.size = Pt(size)
    if bold is not None:
        style.font.bold = bold
    if color is not None:
        style.font.color.rgb = RGBColor.from_string(color)
    rPr = style.element.get_or_add_rPr()
    _set_rfonts(rPr, ascii_font, east_font)
    _set_lang(rPr)


def build_reference(ref_path: Path) -> None:
    raw = subprocess.run(
        ["pandoc", "--print-default-data-file", "reference.docx"],
        check=True, capture_output=True,
    ).stdout
    ref_path.write_bytes(raw)
    doc = Document(str(ref_path))

    normal = _style(doc, "Normal")
    _font(normal, *BODY_FONT, 10.5, color="000000")
    pf = normal.paragraph_format
    pf.space_before = Pt(0)
    pf.space_after = Pt(4)
    pf.line_spacing = 1.35

    for name in ("Body Text", "First Paragraph"):
        st = _style(doc, name)
        if st is None:
            continue
        st.base_style = normal
        _font(st, *BODY_FONT, 10.5)
        pf = st.paragraph_format
        pf.space_before = Pt(0)
        pf.space_after = Pt(6)
        pf.line_spacing = 1.35
        pf.alignment = WD_ALIGN_PARAGRAPH.LEFT
        pPr = st.element.get_or_add_pPr()
        _set_first_line_chars(pPr, 200, 420)

    compact = _style(doc, "Compact")
    if compact is not None:
        _font(compact, *BODY_FONT, 10.5)
        pf = compact.paragraph_format
        pf.space_before = Pt(0)
        pf.space_after = Pt(2)
        pf.line_spacing = 1.35

    block = _style(doc, "Block Text")
    if block is not None:
        _font(block, *BODY_FONT, 10, color="595959")
        pf = block.paragraph_format
        pf.alignment = WD_ALIGN_PARAGRAPH.CENTER
        pf.space_before = Pt(2)
        pf.space_after = Pt(14)
        pf.line_spacing = 1.3

    # Heading 1 is the report title (only one in report.md)
    h1 = _style(doc, "Heading 1")
    _font(h1, *HEAD_FONT, 19, bold=True, color="000000")
    pf = h1.paragraph_format
    pf.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pf.space_before = Pt(0)
    pf.space_after = Pt(8)
    pf.line_spacing = 1.25
    pf.keep_with_next = True

    h2 = _style(doc, "Heading 2")
    _font(h2, *HEAD_FONT, 15, bold=True, color="000000")
    pf = h2.paragraph_format
    pf.alignment = WD_ALIGN_PARAGRAPH.LEFT
    pf.space_before = Pt(18)
    pf.space_after = Pt(8)
    pf.line_spacing = 1.25
    pf.keep_with_next = True

    h3 = _style(doc, "Heading 3")
    _font(h3, *HEAD_FONT, 12.5, bold=True, color="000000")
    pf = h3.paragraph_format
    pf.alignment = WD_ALIGN_PARAGRAPH.LEFT
    pf.space_before = Pt(12)
    pf.space_after = Pt(5)
    pf.line_spacing = 1.25
    pf.keep_with_next = True

    # inline code (paths, flags)
    for st in doc.styles:
        if st.type == 2 and st.name in ("Verbatim Char", "Source Code"):
            st.font.name = CODE_FONT
            st.font.size = Pt(9.5)
            st.font.color.rgb = RGBColor.from_string("333333")
            rPr = st.element.get_or_add_rPr()
            _set_rfonts(rPr, CODE_FONT, "宋体")

    doc.save(str(ref_path))


# --------------------------------------------------------------------------- #
# 2. pandoc conversion
# --------------------------------------------------------------------------- #
def run_pandoc(ref_path: Path) -> None:
    cmd = [
        "pandoc", MD.name,
        "-f", "markdown-implicit_figures+tex_math_single_backslash",
        "-t", "docx",
        "--reference-doc", str(ref_path),
        "-o", str(OUT),
        "--resource-path", ".;..",
    ]
    subprocess.run(cmd, cwd=str(HERE), check=True)


# --------------------------------------------------------------------------- #
# 3. post-processing
# --------------------------------------------------------------------------- #
def setup_page(doc: Document) -> None:
    sec = doc.sections[0]
    sec.page_width = Cm(21.0)
    sec.page_height = Cm(29.7)
    sec.top_margin = Cm(2.54)
    sec.bottom_margin = Cm(2.54)
    sec.left_margin = Cm(2.5)
    sec.right_margin = Cm(2.5)
    sec.header_distance = Cm(1.5)
    sec.footer_distance = Cm(1.5)


def _field_run(par, fld_type: str | None = None, instr: str | None = None,
               text: str | None = None):
    run = par.add_run()
    run.font.size = Pt(9)
    run.font.color.rgb = RGBColor.from_string("7F7F7F")
    if fld_type:
        fc = OxmlElement("w:fldChar")
        fc.set(qn("w:fldCharType"), fld_type)
        run._r.append(fc)
    elif instr is not None:
        it = OxmlElement("w:instrText")
        it.set(qn("xml:space"), "preserve")
        it.text = instr
        run._r.append(it)
    elif text is not None:
        run.text = text
    return run


def setup_footer(doc: Document) -> None:
    footer = doc.sections[0].footer
    p = footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("— ")
    r.font.size = Pt(9)
    r.font.color.rgb = RGBColor.from_string("7F7F7F")
    _field_run(p, fld_type="begin")
    _field_run(p, instr=" PAGE ")
    _field_run(p, fld_type="separate")
    _field_run(p, text="1")
    _field_run(p, fld_type="end")
    r = p.add_run(" —")
    r.font.size = Pt(9)
    r.font.color.rgb = RGBColor.from_string("7F7F7F")


def remove_horizontal_rules(doc: Document) -> int:
    """pandoc renders '---' as a paragraph containing a v:rect; drop them."""
    body = doc.element.body
    n = 0
    for p in list(body.iter(qn("w:p"))):
        pict = p.find(".//" + qn("w:pict"))
        if pict is not None and not "".join(p.itertext()).strip():
            p.getparent().remove(p)
            n += 1
    return n


def format_figures(doc: Document) -> None:
    shapes = doc.inline_shapes
    if len(shapes) != len(FIG_WIDTHS_CM):
        raise RuntimeError(f"expected {len(FIG_WIDTHS_CM)} images, found {len(shapes)}")
    for shape, width_cm in zip(shapes, FIG_WIDTHS_CM):
        old_w, old_h = shape.width, shape.height
        shape.width = Cm(width_cm)
        shape.height = int(shape.width * old_h / old_w)

    for p in doc.paragraphs:
        if p._p.findall(".//" + qn("w:drawing")):
            pf = p.paragraph_format
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            pf.first_line_indent = Pt(0)
            pf.space_before = Pt(6)
            pf.space_after = Pt(3)
            pf.keep_with_next = True
            pf.line_spacing = 1.0


def format_math(doc: Document) -> int:
    """Display equations: centred, no first-line indent, a little air."""
    n = 0
    for p in doc.paragraphs:
        if p._p.find(".//" + qn("m:oMathPara")) is None:
            continue
        n += 1
        pf = p.paragraph_format
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        pf.first_line_indent = Pt(0)
        pf.space_before = Pt(6)
        pf.space_after = Pt(8)
        pf.line_spacing = 1.2
    return n


def format_captions(doc: Document) -> int:
    n = 0
    for p in doc.paragraphs:
        if not CAPTION_RE.match(p.text):
            continue
        n += 1
        pf = p.paragraph_format
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        pf.first_line_indent = Pt(0)
        pf.space_before = Pt(2)
        pf.space_after = Pt(12)
        pf.keep_with_previous = True
        pf.line_spacing = 1.2
        for r in p.runs:
            r.italic = False
            r.bold = False
            r.font.size = Pt(9.5)
            r.font.color.rgb = RGBColor.from_string("404040")
    return n


def _vis_len(s: str) -> int:
    s = s.replace("**", "").replace("`", "").strip()
    return sum(2 if ord(ch) > 127 else 1 for ch in s)


def _column_weights(table) -> list[float]:
    ncol = len(table.columns)
    raw = []
    for c in range(ncol):
        m = 0
        for row in table.rows:
            try:
                m = max(m, _vis_len(row.cells[c].text))
            except IndexError:
                pass
        raw.append(float(min(max(m, 10), 42)))
    return raw


def _tbl_borders() -> OxmlElement:
    b = OxmlElement("w:tblBorders")
    for side, sz, color in (("top", 4, "999999"), ("left", 4, "999999"),
                            ("bottom", 4, "999999"), ("right", 4, "999999"),
                            ("insideH", 4, "BFBFBF"), ("insideV", 4, "BFBFBF")):
        e = OxmlElement("w:" + side)
        e.set(qn("w:val"), "single")
        e.set(qn("w:sz"), str(sz))
        e.set(qn("w:space"), "0")
        e.set(qn("w:color"), color)
        b.append(e)
    return b


def _tbl_cell_mar() -> OxmlElement:
    m = OxmlElement("w:tblCellMar")
    for side, w in (("top", 28), ("left", 60), ("bottom", 28), ("right", 60)):
        e = OxmlElement("w:" + side)
        e.set(qn("w:w"), str(w))
        e.set(qn("w:type"), "dxa")
        m.append(e)
    return m


def format_table(table, idx: int) -> None:
    tbl = table._tbl
    ncol = len(table.columns)
    nrow = len(table.rows)

    # --- table properties, rebuilt in schema order -------------------------
    old = tbl.tblPr
    if old is not None:
        tbl.remove(old)
    pr = OxmlElement("w:tblPr")
    pr.append(_el("w:tblStyle", val="Table"))
    pr.append(_el("w:tblW", w="5000", type="pct"))
    pr.append(_el("w:jc", val="center"))
    pr.append(_tbl_borders())
    pr.append(_el("w:tblLayout", type="fixed"))
    pr.append(_tbl_cell_mar())
    pr.append(_el("w:tblLook", firstRow="1", lastRow="0", firstColumn="0",
                  lastColumn="0", noHBand="0", noVBand="0", val="0020"))
    tbl.insert(0, pr)

    # --- column widths -----------------------------------------------------
    weights = _column_weights(table)
    total_tw = int(round(TEXT_WIDTH_CM / 2.54 * 1440))
    widths = [int(round(total_tw * w / sum(weights))) for w in weights]
    widths[-1] += total_tw - sum(widths)
    grid = tbl.find(qn("w:tblGrid"))
    if grid is not None:
        tbl.remove(grid)
    grid = OxmlElement("w:tblGrid")
    for w in widths:
        gc = OxmlElement("w:gridCol")
        gc.set(qn("w:w"), str(w))
        grid.append(gc)
    tbl.insert(list(tbl).index(pr) + 1, grid)

    # --- rows / cells ------------------------------------------------------
    fsize = 9.5 if ncol <= 4 else (9.0 if ncol == 5 else 8.5)
    for r_i, tr in enumerate(tbl.findall(qn("w:tr"))):
        old_tr = tr.find(qn("w:trPr"))
        if old_tr is not None:
            tr.remove(old_tr)
        trPr = OxmlElement("w:trPr")
        trPr.append(OxmlElement("w:cantSplit"))
        if r_i == 0:
            trPr.append(OxmlElement("w:tblHeader"))
        tr.insert(0, trPr)
        for c_i, tc in enumerate(tr.findall(qn("w:tc"))):
            old_tc = tc.find(qn("w:tcPr"))
            if old_tc is not None:
                tc.remove(old_tc)
            tcPr = OxmlElement("w:tcPr")
            tcPr.append(_el("w:tcW", w=str(widths[c_i % ncol]), type="dxa"))
            if r_i == 0:
                tcb = OxmlElement("w:tcBorders")
                bot = OxmlElement("w:bottom")
                bot.set(qn("w:val"), "single")
                bot.set(qn("w:sz"), "8")
                bot.set(qn("w:space"), "0")
                bot.set(qn("w:color"), "595959")
                tcb.append(bot)
                tcPr.append(tcb)
                tcPr.append(_el("w:shd", val="clear", color="auto", fill="F2F2F2"))
            tcPr.append(_el("w:vAlign", val="center"))
            tc.insert(0, tcPr)
            for p in tc.findall(qn("w:p")):
                pPr = p.find(qn("w:pPr"))
                if pPr is None:
                    pPr = OxmlElement("w:pPr")
                    p.insert(0, pPr)
                ind = pPr.find(qn("w:ind"))
                if ind is not None:
                    pPr.remove(ind)
                for tag in ("w:spacing", "w:jc"):
                    e = pPr.find(qn(tag))
                    if e is not None:
                        pPr.remove(e)
                sp = _el("w:spacing", before="20", after="20", line="264",
                         lineRule="auto")
                pPr.append(sp)
                pPr.append(_el("w:jc", val="center" if r_i == 0 else "left"))
                for run in p.iter(qn("w:r")):
                    rPr = run.find(qn("w:rPr"))
                    if rPr is None:
                        rPr = OxmlElement("w:rPr")
                        run.insert(0, rPr)
                    old_sz = rPr.find(qn("w:sz"))
                    if old_sz is not None:
                        rPr.remove(old_sz)
                    old_szcs = rPr.find(qn("w:szCs"))
                    if old_szcs is not None:
                        rPr.remove(old_szcs)
                    rPr.append(_el("w:sz", val=str(int(round(fsize * 2)))))
                    rPr.append(_el("w:szCs", val=str(int(round(fsize * 2)))))
                    if r_i == 0:
                        b = OxmlElement("w:b")
                        bcs = OxmlElement("w:bCs")
                        # insert bold before sz for schema order (rFonts, b, i, ..., sz)
                        sz_el = rPr.find(qn("w:sz"))
                        sz_el.addprevious(b)
                        sz_el.addprevious(bcs)


def format_subtitle(doc: Document) -> None:
    """The two-line blockquote under the title: keep the two lines apart."""
    for p in doc.paragraphs:
        if p.style.name != "Block Text":
            continue
        runs = p.runs
        for i, r in enumerate(runs):
            if (r.text.strip() == "" and 0 < i < len(runs) - 1
                    and "2026-12" in runs[i - 1].text
                    and runs[i + 1].text.startswith("全部路径")):
                for t in r._r.findall(qn("w:t")):
                    r._r.remove(t)
                r._r.append(OxmlElement("w:br"))
                break


def format_tables(doc: Document) -> int:
    for i, t in enumerate(doc.tables):
        format_table(t, i)
    return len(doc.tables)


def set_core_properties(doc: Document) -> None:
    cp = doc.core_properties
    cp.title = "ISO 532-1 与 ISO 532-3 时变响度模型的测量准确度对比"
    cp.subject = "心理声学课程作业 · 实验报告"
    cp.author = "课程作业"
    cp.last_modified_by = "课程作业"
    cp.language = "zh-CN"
    cp.keywords = "ISO 532-1; ISO 532-3; time-varying loudness; Zwicker; MGS"


def postprocess(ref_path: Path) -> None:
    doc = Document(str(OUT))
    setup_page(doc)
    setup_footer(doc)
    format_subtitle(doc)
    n_hr = remove_horizontal_rules(doc)
    format_figures(doc)
    n_math = format_math(doc)
    n_cap = format_captions(doc)
    n_tbl = format_tables(doc)
    set_core_properties(doc)
    doc.save(str(OUT))
    print(f"post-processed: removed {n_hr} horizontal rules, "
          f"{n_cap} captions, {n_math} display equations, "
          f"{n_tbl} tables, {len(doc.inline_shapes)} figures")


def main() -> int:
    if not MD.exists():
        print(f"[missing] {MD}", file=sys.stderr)
        return 1
    with tempfile.TemporaryDirectory(prefix="tvl_report_") as td:
        ref = Path(td) / "reference.docx"
        build_reference(ref)
        run_pandoc(ref)
    postprocess(ref)
    print(f"written: {OUT} ({OUT.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
