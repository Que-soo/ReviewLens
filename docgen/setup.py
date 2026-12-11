"""Shared document scaffolding: page setup, styles, fields, tables, figures."""
import re

from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.enum.style import WD_STYLE_TYPE
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Mm, Pt, RGBColor

BODY_FONT = "Times New Roman"
MONO_FONT = "Consolas"
TEXT_WIDTH = 5.8          # A4 8.27 in - 1.25 in left - 1.22 in right
ACCENT = RGBColor(0x1F, 0x3A, 0x5F)
GREY_TEXT = RGBColor(0x40, 0x40, 0x40)

# --------------------------------------------------------------------- low level


def _rfonts(style_or_run_rpr, name):
    rpr = style_or_run_rpr
    fonts = rpr.find(qn("w:rFonts"))
    if fonts is None:
        fonts = OxmlElement("w:rFonts")
        rpr.insert(0, fonts)
    # theme attributes would override the explicit face, so drop them
    for attr in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
        if fonts.get(qn(attr)) is not None:
            del fonts.attrib[qn(attr)]
    for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        fonts.set(qn(attr), name)


def set_style_font(style, name=BODY_FONT, size=12, bold=None, italic=None, color=None):
    style.font.name = name
    style.font.size = Pt(size)
    if bold is not None:
        style.font.bold = bold
    if italic is not None:
        style.font.italic = italic
    if color is not None:
        style.font.color.rgb = color
    _rfonts(style.element.get_or_add_rPr(), name)


def add_field(paragraph, instr, placeholder="", bold=False, size=None):
    """Insert a Word field (PAGE, SEQ, TOC ...) with a cached placeholder."""
    run = paragraph.add_run()
    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    run._r.append(begin)

    run = paragraph.add_run()
    instr_el = OxmlElement("w:instrText")
    instr_el.set(qn("xml:space"), "preserve")
    instr_el.text = f" {instr} "
    run._r.append(instr_el)

    run = paragraph.add_run()
    sep = OxmlElement("w:fldChar")
    sep.set(qn("w:fldCharType"), "separate")
    run._r.append(sep)

    run = paragraph.add_run(placeholder)
    if bold:
        run.bold = True
    if size:
        run.font.size = Pt(size)

    run = paragraph.add_run()
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    run._r.append(end)
    return paragraph


def keep_with_next(paragraph, on=True):
    paragraph.paragraph_format.keep_with_next = on


def shade(element_pr, fill):
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    element_pr.append(shd)


def bottom_border(paragraph, color="1F3A5F", sz=8, space=2):
    ppr = paragraph._p.get_or_add_pPr()
    borders = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), str(sz))
    bottom.set(qn("w:space"), str(space))
    bottom.set(qn("w:color"), color)
    borders.append(bottom)
    ppr.append(borders)


# ------------------------------------------------------------------- styles


def _set_word_compat_mode(doc, value="15"):
    """Declare Word 2013+ layout so the file does not open in Compatibility Mode.

    The python-docx default template declares compatibilityMode 14 (Word 2010),
    which makes Word show a Compatibility Mode banner and use the older layout
    engine. Setting 15 keeps modern line breaking and spacing.
    """
    settings = doc.settings.element
    for cs in settings.iter(qn("w:compatSetting")):
        if cs.get(qn("w:name")) == "compatibilityMode":
            cs.set(qn("w:val"), value)
            return
    compat = settings.find(qn("w:compat"))
    if compat is None:
        compat = OxmlElement("w:compat")
        settings.append(compat)
    cs = OxmlElement("w:compatSetting")
    cs.set(qn("w:name"), "compatibilityMode")
    cs.set(qn("w:uri"), "http://schemas.microsoft.com/office/word")
    cs.set(qn("w:val"), value)
    compat.append(cs)


def configure_document(doc):
    _set_word_compat_mode(doc)
    sec = doc.sections[0]
    sec.page_width = Mm(210)
    sec.page_height = Mm(297)
    sec.top_margin = Inches(1.0)
    sec.bottom_margin = Inches(1.0)
    sec.left_margin = Inches(1.25)
    sec.right_margin = Inches(1.2)
    sec.header_distance = Inches(0.5)
    sec.footer_distance = Inches(0.65)

    normal = doc.styles["Normal"]
    set_style_font(normal, BODY_FONT, 12, color=RGBColor(0, 0, 0))
    pf = normal.paragraph_format
    pf.line_spacing = 1.5
    pf.space_before = Pt(0)
    pf.space_after = Pt(0)
    pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    pf.widow_control = True

    # Section titles: "I." at the left margin, tab to 0.5 in, rest of title.
    h1 = doc.styles["Heading 1"]
    set_style_font(h1, BODY_FONT, 12, bold=True, italic=False, color=RGBColor(0, 0, 0))
    h1.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
    h1.paragraph_format.first_line_indent = Inches(0)
    h1.paragraph_format.left_indent = Inches(0)
    h1.paragraph_format.space_before = Pt(20)
    h1.paragraph_format.space_after = Pt(0)
    h1.paragraph_format.line_spacing = 1.5
    h1.paragraph_format.keep_with_next = True
    h1.paragraph_format.page_break_before = False
    h1.paragraph_format.tab_stops.add_tab_stop(Inches(0.5), WD_TAB_ALIGNMENT.LEFT)

    # Subheads are unnumbered and bold italic, as in the sample.
    h2 = doc.styles["Heading 2"]
    set_style_font(h2, BODY_FONT, 12, bold=True, italic=True, color=RGBColor(0, 0, 0))
    h2.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
    h2.paragraph_format.first_line_indent = Inches(0)
    h2.paragraph_format.left_indent = Inches(0)
    h2.paragraph_format.space_before = Pt(0)
    h2.paragraph_format.space_after = Pt(0)
    h2.paragraph_format.line_spacing = 1.5
    h2.paragraph_format.keep_with_next = True

    h3 = doc.styles["Heading 3"]
    set_style_font(h3, BODY_FONT, 12, bold=True, italic=False, color=RGBColor(0, 0, 0))
    h3.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
    h3.paragraph_format.first_line_indent = Inches(0)
    h3.paragraph_format.left_indent = Inches(0)
    h3.paragraph_format.space_before = Pt(0)
    h3.paragraph_format.space_after = Pt(0)
    h3.paragraph_format.line_spacing = 1.5
    h3.paragraph_format.keep_with_next = True

    caption = doc.styles["Caption"]
    set_style_font(caption, BODY_FONT, 12, bold=False, italic=True,
                   color=RGBColor(0, 0, 0))
    caption.paragraph_format.line_spacing = 1.0
    caption.paragraph_format.space_before = Pt(10)
    caption.paragraph_format.space_after = Pt(4)
    caption.paragraph_format.first_line_indent = Inches(0)
    caption.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER

    for name in ("List Bullet", "List Number"):
        st = doc.styles[name]
        set_style_font(st, BODY_FONT, 12)
        st.paragraph_format.line_spacing = 1.5
        st.paragraph_format.space_after = Pt(0)

    # turn on "update fields on open" so SEQ captions refresh in Word
    settings = doc.settings.element
    update = OxmlElement("w:updateFields")
    update.set(qn("w:val"), "true")
    settings.append(update)

    # one continuous section: arabic page numbers, bottom right, from the cover
    set_page_numbering(sec, "decimal", 1)
    footer_page_number(sec)


# --------------------------------------------------------------- page furniture


def set_page_numbering(section, fmt="decimal", start=1):
    sect_pr = section._sectPr
    existing = sect_pr.find(qn("w:pgNumType"))
    if existing is not None:
        sect_pr.remove(existing)
    el = OxmlElement("w:pgNumType")
    el.set(qn("w:fmt"), fmt)
    el.set(qn("w:start"), str(start))
    successors = ("w:cols", "w:formProt", "w:vAlign", "w:noEndnote", "w:titlePg",
                  "w:textDirection", "w:bidi", "w:rtlGutter", "w:docGrid",
                  "w:printerSettings")
    for tag in successors:
        found = sect_pr.find(qn(tag))
        if found is not None:
            found.addprevious(el)
            return
    sect_pr.append(el)


def footer_page_number(section, prefix=""):
    section.footer.is_linked_to_previous = False
    footer = section.footer
    p = footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1.0
    if prefix:
        run = p.add_run(prefix)
        run.font.name = "Calibri"
        run.font.size = Pt(9)
    add_field(p, "PAGE", "1", size=9)
    # the field placeholder inherits the footer font, so set it explicitly
    for run in p.runs:
        run.font.name = "Calibri"
        run.font.size = Pt(9)


def body_header(section, text):
    section.header.is_linked_to_previous = False
    header = section.header
    p = header.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.line_spacing = 1.0
    run = p.add_run(text)
    run.font.name = BODY_FONT
    run.font.size = Pt(9)
    run.font.italic = True
    run.font.color.rgb = GREY_TEXT
    bottom_border(p, color="BFBFBF", sz=4, space=1)


# ------------------------------------------------------------------- content


def para(doc, text="", style=None, align=None, indent=True, bold=False, italic=False,
         size=None, space_after=None, space_before=None, keep=False):
    p = doc.add_paragraph(style=style)
    if text:
        run = p.add_run(text)
        run.bold = bold
        run.italic = italic
        if size:
            run.font.size = Pt(size)
    if align is not None:
        p.alignment = align
    if indent and style is None:
        p.paragraph_format.first_line_indent = Inches(0.5)
    if space_after is not None:
        p.paragraph_format.space_after = Pt(space_after)
    if space_before is not None:
        p.paragraph_format.space_before = Pt(space_before)
    if keep:
        keep_with_next(p)
    return p


def lead_para(doc, lead, text, indent=True):
    """Body paragraph that opens with a bold lead-in phrase."""
    p = doc.add_paragraph()
    if indent:
        p.paragraph_format.first_line_indent = Inches(0.5)
    r = p.add_run(lead)
    r.bold = True
    p.add_run(text)
    return p


def rich_para(doc, parts, indent=True, align=None, style=None):
    p = doc.add_paragraph(style=style)
    if indent and style is None:
        p.paragraph_format.first_line_indent = Inches(0.5)
    for text, flags in parts:
        run = p.add_run(text)
        if "b" in flags:
            run.bold = True
        if "i" in flags:
            run.italic = True
    if align is not None:
        p.alignment = align
    return p


def bullets(doc, items, style="List Bullet"):
    for item in items:
        if isinstance(item, tuple):
            p = doc.add_paragraph(style=style)
            r = p.add_run(item[0])
            r.bold = True
            p.add_run(item[1])
        else:
            doc.add_paragraph(item, style=style)


def numbered(doc, items):
    for item in items:
        p = doc.add_paragraph(style="List Number")
        if isinstance(item, tuple):
            r = p.add_run(item[0])
            r.bold = True
            p.add_run(item[1])
        else:
            p.add_run(item)


def heading(doc, text, level=1):
    """Add a heading using the sample's conventions.

    Level 1 becomes ``I.<tab>TITLE`` (the tab lands at 0.5 in).  Levels 2 and 3
    drop their numeric prefixes ("1.1 ", "6.3.1 ") because the sample uses
    unnumbered subheads.  Appendix labels ("Appendix A. ...") are preserved.
    """
    p = doc.add_paragraph(style=f"Heading {level}")
    if level == 1:
        m = re.match(r"^([IVXLC]+\.)\s+(.*)$", text)
        if m:
            p.add_run(m.group(1))
            p.add_run("\t")
            p.add_run(m.group(2))
            for r in p.runs:
                _rfonts(r._r.get_or_add_rPr(), BODY_FONT)
            return p
    elif not text.startswith("Appendix "):
        text = re.sub(r"^\d+(?:\.\d+)+\s+", "", text)
    p.add_run(text)
    _rfonts(p.runs[-1]._r.get_or_add_rPr(), BODY_FONT)
    return p


# -------------------------------------------------------------------- tables


def _cell_margins(table, top=45, bottom=45, left=80, right=80):
    tbl_pr = table._tbl.tblPr
    mar = OxmlElement("w:tblCellMar")
    for tag, val in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        el = OxmlElement(f"w:{tag}")
        el.set(qn("w:w"), str(val))
        el.set(qn("w:type"), "dxa")
        mar.append(el)
    tbl_pr.append(mar)


def _table_borders(table, color="000000", sz=4):
    """Horizontal rules only, matching the sample's table style."""
    tbl_pr = table._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{edge}")
        if edge in ("left", "right", "insideV"):
            el.set(qn("w:val"), "nil")
        else:
            el.set(qn("w:val"), "single")
            el.set(qn("w:sz"), str(sz))
            el.set(qn("w:space"), "0")
            el.set(qn("w:color"), color)
        borders.append(el)
    tbl_pr.append(borders)


def _fixed_layout(table):
    tbl_pr = table._tbl.tblPr
    layout = OxmlElement("w:tblLayout")
    layout.set(qn("w:type"), "fixed")
    tbl_pr.append(layout)


def _repeat_header(row):
    tr_pr = row._tr.get_or_add_trPr()
    el = OxmlElement("w:tblHeader")
    el.set(qn("w:val"), "true")
    tr_pr.append(el)
    cant = OxmlElement("w:cantSplit")
    tr_pr.append(cant)


def _write_cell(cell, text, bold=False, size=9, align=WD_ALIGN_PARAGRAPH.LEFT,
                color=None):
    cell.vertical_alignment = 1  # center
    lines = str(text).split("\n")
    cell.paragraphs[0].text = ""
    for i, line in enumerate(lines):
        p = cell.paragraphs[0] if i == 0 else cell.add_paragraph()
        p.alignment = align
        pf = p.paragraph_format
        pf.space_before = Pt(0)
        pf.space_after = Pt(0)
        pf.line_spacing = 1.0
        run = p.add_run(line)
        run.font.name = BODY_FONT
        run.font.size = Pt(size)
        run.bold = bold
        if color is not None:
            run.font.color.rgb = color


def table_caption(doc, title):
    p = doc.add_paragraph(style="Caption")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Inches(0)
    r = p.add_run("Table ")
    add_field(p, "SEQ Table \\* ARABIC", "1")
    r = p.add_run(". " + title)
    r.italic = True
    keep_with_next(p)
    return p


def add_table(doc, headers, rows, widths, caption=None, font_size=9,
              center_cols=None, bold_first_col=False, header_fill=None,
              note=None, row_fill=None):
    if caption:
        table_caption(doc, caption)
    table = doc.add_table(rows=1, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    table.style = doc.styles["Table Grid"]
    _fixed_layout(table)
    _table_borders(table)
    _cell_margins(table)

    # keep the grid inside the text block if a caller's widths sum past it
    total = sum(widths)
    if total > TEXT_WIDTH:
        factor = TEXT_WIDTH / total
        widths = [w * factor for w in widths]

    center_cols = set(center_cols or [])
    hdr = table.rows[0]
    for i, h in enumerate(headers):
        _write_cell(hdr.cells[i], h, bold=True, size=font_size,
                    align=WD_ALIGN_PARAGRAPH.CENTER)
        if header_fill:
            shade(hdr.cells[i]._tc.get_or_add_tcPr(), header_fill)
    _repeat_header(hdr)

    for r_idx, row in enumerate(rows):
        cells = table.add_row().cells
        for i, value in enumerate(row):
            align = WD_ALIGN_PARAGRAPH.CENTER if i in center_cols else WD_ALIGN_PARAGRAPH.LEFT
            bold = bold_first_col and i == 0
            _write_cell(cells[i], value, bold=bold, size=font_size, align=align)
            if row_fill and r_idx in row_fill:
                shade(cells[i]._tc.get_or_add_tcPr(), row_fill[r_idx])
        tr_pr = table.rows[-1]._tr.get_or_add_trPr()
        tr_pr.append(OxmlElement("w:cantSplit"))

    for row in table.rows:
        for i, w in enumerate(widths):
            row.cells[i].width = Inches(w)

    if note:
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(2)
        p.paragraph_format.space_after = Pt(10)
        p.paragraph_format.line_spacing = 1.0
        r = p.add_run(note)
        r.font.size = Pt(8.5)
        r.italic = True
        r.font.color.rgb = GREY_TEXT
    else:
        doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return table


def figure_caption(doc, title):
    p = doc.add_paragraph(style="Caption")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Inches(0)
    p.paragraph_format.space_before = Pt(4)
    p.add_run("Figure ")
    add_field(p, "SEQ Figure \\* ARABIC", "1")
    r = p.add_run(". " + title)
    r.italic = True
    return p


def add_figure(doc, path, width, caption, space_before=10):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(space_before)
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1.0
    keep_with_next(p)
    width = min(width, TEXT_WIDTH)
    p.add_run().add_picture(str(path), width=Inches(width))
    figure_caption(doc, caption)
    doc.add_paragraph().paragraph_format.space_after = Pt(4)


def code_block(doc, text, size=8.4):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.alignment = WD_ALIGN_PARAGRAPH.LEFT
    pf.left_indent = Inches(0.15)
    pf.right_indent = Inches(0.0)
    pf.space_before = Pt(6)
    pf.space_after = Pt(8)
    pf.line_spacing = 1.0
    shade(p._p.get_or_add_pPr(), "F4F5F7")
    run = p.add_run(text)
    run.font.name = MONO_FONT
    run.font.size = Pt(size)
    _rfonts(run._r.get_or_add_rPr(), MONO_FONT)
    return p


def toc_field(doc, instr, placeholder):
    p = doc.add_paragraph()
    p.paragraph_format.line_spacing = 1.15
    add_field(p, instr, placeholder)
    return p


def page_break(doc):
    from docx.enum.text import WD_BREAK
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)
