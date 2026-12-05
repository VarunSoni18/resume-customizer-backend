import io

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Pt

from .llm import CustomizedResume


def build_docx(r: CustomizedResume) -> bytes:
    doc = Document()
    normal = doc.styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(11)

    if r.name:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run(r.name)
        run.bold = True
        run.font.size = Pt(18)

    if r.contact:
        p = doc.add_paragraph(r.contact)
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER

    if r.summary:
        doc.add_heading("Summary", level=2)
        doc.add_paragraph(r.summary)

    if r.skills:
        doc.add_heading("Skills", level=2)
        doc.add_paragraph(", ".join(r.skills))

    if r.experience:
        doc.add_heading("Experience", level=2)
        for e in r.experience:
            header = " | ".join(x for x in [e.title, e.company, e.dates] if x)
            p = doc.add_paragraph()
            p.add_run(header).bold = True
            for b in e.bullets:
                doc.add_paragraph(b, style="List Bullet")

    if r.projects:
        doc.add_heading("Projects", level=2)
        for pr in r.projects:
            p = doc.add_paragraph()
            p.add_run(pr.name).bold = True
            for b in pr.bullets:
                doc.add_paragraph(b, style="List Bullet")

    if r.education:
        doc.add_heading("Education", level=2)
        for line in r.education:
            doc.add_paragraph(line)

    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()