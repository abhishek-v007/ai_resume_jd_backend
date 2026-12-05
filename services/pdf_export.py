import io

from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

from models.schemas import CustomizedResume


def build_resume_pdf(resume: CustomizedResume, candidate_name: str = "Resume") -> bytes:
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        leftMargin=0.75 * inch,
        rightMargin=0.75 * inch,
        topMargin=0.6 * inch,
        bottomMargin=0.6 * inch,
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "ResumeTitle",
        parent=styles["Heading1"],
        fontSize=18,
        alignment=TA_CENTER,
        spaceAfter=6,
        textColor="#1a1a1a",
    )
    section_style = ParagraphStyle(
        "SectionHead",
        parent=styles["Heading2"],
        fontSize=12,
        spaceBefore=14,
        spaceAfter=6,
        textColor="#1a1a1a",
        borderPadding=2,
    )
    body_style = ParagraphStyle(
        "Body",
        parent=styles["Normal"],
        fontSize=10,
        leading=14,
        alignment=TA_LEFT,
        textColor="#222222",
    )
    bullet_style = ParagraphStyle(
        "Bullet",
        parent=body_style,
        leftIndent=12,
        spaceBefore=2,
        spaceAfter=2,
    )
    meta_style = ParagraphStyle(
        "Meta",
        parent=body_style,
        fontSize=9,
        textColor="#444444",
        spaceAfter=4,
    )

    story: list = []
    safe_name = _escape(candidate_name or "Customized Resume")
    story.append(Paragraph(safe_name, title_style))
    story.append(Spacer(1, 4))

    if resume.summary:
        story.append(Paragraph("Professional Summary", section_style))
        story.append(Paragraph(_escape(resume.summary), body_style))

    if resume.skills:
        story.append(Paragraph("Skills", section_style))
        story.append(Paragraph(_escape(", ".join(resume.skills)), body_style))

    if resume.experience:
        story.append(Paragraph("Experience", section_style))
        for job in resume.experience:
            header_parts = [p for p in [job.title, job.company] if p]
            header = " — ".join(header_parts) if header_parts else "Role"
            story.append(Paragraph(f"<b>{_escape(header)}</b>", body_style))
            if job.dates:
                story.append(Paragraph(_escape(job.dates), meta_style))
            for bullet in job.bullets:
                story.append(Paragraph(f"• {_escape(bullet)}", bullet_style))
            story.append(Spacer(1, 6))

    if resume.education:
        story.append(Paragraph("Education", section_style))
        for line in resume.education.split("\n"):
            if line.strip():
                story.append(Paragraph(_escape(line.strip()), body_style))

    # Fallback if structured fields are empty but full_text exists
    if (
        not resume.summary
        and not resume.skills
        and not resume.experience
        and not resume.education
        and resume.full_text
    ):
        for line in resume.full_text.split("\n"):
            if line.strip():
                story.append(Paragraph(_escape(line.strip()), body_style))

    doc.build(story)
    return buffer.getvalue()


def _escape(text: str) -> str:
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )
