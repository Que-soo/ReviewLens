"""Cover page and the break into the body (format follows the sample documentation)."""
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.shared import Pt


def cover(doc):
    def line(text, bold=False, space_before=0):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(space_before)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.0
        p.paragraph_format.first_line_indent = Pt(0)
        r = p.add_run(text)
        r.bold = bold
        return p

    line("REVIEWLENS:", bold=True)
    line("A SENTIMENT ANALYSIS AND COMPLAINT-PATTERN ANALYTICS", bold=True)
    line("SYSTEM FOR JOLLIBEE PHILIPPINES BRANCH REVIEWS", bold=True)

    line("A Project Documentation", space_before=32)
    line("Submitted as a Requirement in")
    line("Elective 4 (Special Topics on Data Analytics 2)")

    line("Information Technology Department", space_before=62)
    line("College of Computing")
    line("Pangasinan State University \u2013 Urdaneta City Campus")
    line("Bachelor of Science in Information Technology")
    line("Major in Data Analytics")

    line("Submitted By:", space_before=100)
    line("Manangan, Vincent Jhay")
    line("Damian, Dave Jericho")
    line("Aban, Mc Marteen")

    line("Submitted To:", space_before=137)
    line("Caren A. Pacol, DIT")

    line("December 2026", space_before=110)


def body_opening(doc):
    # break inside the last cover line so the cover never overshoots onto a
    # blank page (an empty break paragraph can do that on a full page)
    doc.paragraphs[-1].add_run().add_break(WD_BREAK.PAGE)
