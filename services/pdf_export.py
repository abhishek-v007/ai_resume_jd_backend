import io

from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import HRFlowable, Paragraph, SimpleDocTemplate, Spacer

from models.schemas import CustomizedResume, SkillGroup


def build_resume_pdf(resume: CustomizedResume, candidate_name: str = "Resume") -> bytes:
    """ATS-style single-column layout matching the uploaded resume design."""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        leftMargin=0.65 * inch,
        rightMargin=0.65 * inch,
        topMargin=0.5 * inch,
        bottomMargin=0.5 * inch,
    )

    styles = getSampleStyleSheet()
    name_style = ParagraphStyle(
        "Name",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=18,
        leading=22,
        textColor="#111111",
        alignment=TA_LEFT,
        spaceAfter=3,
    )
    headline_style = ParagraphStyle(
        "Headline",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=10,
        leading=13,
        textColor="#222222",
        spaceAfter=3,
    )
    contact_style = ParagraphStyle(
        "Contact",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=8.5,
        leading=11,
        textColor="#333333",
        spaceAfter=8,
    )
    section_style = ParagraphStyle(
        "Section",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=10,
        leading=12,
        textColor="#111111",
        spaceBefore=10,
        spaceAfter=3,
    )
    body_style = ParagraphStyle(
        "Body",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9,
        leading=12,
        textColor="#222222",
        spaceAfter=2,
    )
    skill_style = ParagraphStyle(
        "SkillLine",
        parent=body_style,
        fontSize=8.5,
        leading=11.5,
        spaceAfter=1.5,
    )
    job_title_style = ParagraphStyle(
        "JobTitle",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=9.5,
        leading=12,
        textColor="#111111",
        spaceBefore=4,
        spaceAfter=1,
    )
    job_meta_style = ParagraphStyle(
        "JobMeta",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=8.5,
        leading=11,
        textColor="#444444",
        spaceAfter=2,
    )
    bullet_style = ParagraphStyle(
        "Bullet",
        parent=body_style,
        leftIndent=10,
        firstLineIndent=0,
        spaceBefore=1,
        spaceAfter=1.5,
    )
    item_title_style = ParagraphStyle(
        "ItemTitle",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=9,
        leading=12,
        textColor="#111111",
        spaceBefore=3,
        spaceAfter=1,
    )

    story: list = []
    contact = resume.contact
    display_name = (contact.name or candidate_name or "Resume").strip()
    story.append(Paragraph(_escape(display_name), name_style))

    if contact.headline:
        story.append(Paragraph(_escape(contact.headline), headline_style))

    contact_bits = [
        p
        for p in [
            contact.city,
            contact.phone,
            contact.email,
            contact.linkedin,
            contact.github,
        ]
        if p
    ]
    if contact_bits:
        story.append(Paragraph(_escape(" · ".join(contact_bits)), contact_style))

    def add_section(title: str) -> None:
        story.append(Paragraph(_escape(title.upper()), section_style))
        story.append(
            HRFlowable(
                width="100%",
                thickness=0.6,
                color="#222222",
                spaceBefore=0,
                spaceAfter=4,
            )
        )

    if resume.summary:
        add_section("Summary")
        story.append(Paragraph(_escape(resume.summary), body_style))

    skill_groups = list(resume.skill_groups or [])
    if not skill_groups and resume.skills:
        for line in resume.skills:
            if ":" in line:
                cat, rest = line.split(":", 1)
                skill_groups.append(SkillGroup(category=cat.strip(), items=rest.strip()))
            else:
                skill_groups.append(SkillGroup(category="", items=line))

    if skill_groups:
        add_section("Skills")
        for group in skill_groups:
            if group.category and group.items:
                story.append(
                    Paragraph(
                        f"<b>{_escape(group.category)}:</b> {_escape(group.items)}",
                        skill_style,
                    )
                )
            elif group.items:
                story.append(Paragraph(_escape(group.items), skill_style))
            elif group.category:
                story.append(Paragraph(_escape(group.category), skill_style))

    if resume.experience:
        add_section("Experience")
        for job in resume.experience:
            left = " · ".join([p for p in [job.title, job.company] if p]) or "Role"
            if job.dates:
                story.append(
                    Paragraph(
                        f"<b>{_escape(left)}</b>&nbsp;&nbsp;{_escape(job.dates)}",
                        job_title_style,
                    )
                )
            else:
                story.append(Paragraph(f"<b>{_escape(left)}</b>", job_title_style))
            for bullet in job.bullets:
                story.append(Paragraph(f"• {_escape(bullet)}", bullet_style))
            story.append(Spacer(1, 3))

    if resume.education:
        add_section("Education")
        for line in resume.education.split("\n"):
            if line.strip():
                story.append(Paragraph(_escape(line.strip()), body_style))

    if resume.achievements:
        add_section("Achievements")
        for item in resume.achievements:
            if item.title and item.description:
                story.append(
                    Paragraph(
                        f"<b>{_escape(item.title)}</b> — {_escape(item.description)}",
                        body_style,
                    )
                )
            elif item.title:
                story.append(Paragraph(f"<b>{_escape(item.title)}</b>", item_title_style))
            elif item.description:
                story.append(Paragraph(_escape(item.description), body_style))

    if resume.projects:
        add_section("Personal Projects")
        for project in resume.projects:
            heading = project.name
            if project.tech:
                heading = f"{project.name} — {project.tech}" if project.name else project.tech
            if heading:
                story.append(Paragraph(f"<b>{_escape(heading)}</b>", item_title_style))
            if project.description:
                story.append(Paragraph(_escape(project.description), body_style))

    if resume.hobbies:
        add_section("Hobbies")
        story.append(Paragraph(_escape(" · ".join(resume.hobbies)), body_style))

    if (
        not resume.summary
        and not skill_groups
        and not resume.experience
        and not resume.education
        and not resume.achievements
        and not resume.projects
        and not resume.hobbies
        and resume.full_text
    ):
        for line in resume.full_text.split("\n"):
            if line.strip():
                story.append(Paragraph(_escape(line.strip()), body_style))

    doc.build(story)
    return buffer.getvalue()


def build_cover_letter_pdf(cover_letter: str, candidate_name: str = "Cover Letter") -> bytes:
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        leftMargin=0.85 * inch,
        rightMargin=0.85 * inch,
        topMargin=0.75 * inch,
        bottomMargin=0.75 * inch,
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "CoverTitle",
        parent=styles["Heading1"],
        fontSize=14,
        alignment=TA_LEFT,
        spaceAfter=12,
        textColor="#1a1a1a",
    )
    body_style = ParagraphStyle(
        "CoverBody",
        parent=styles["Normal"],
        fontSize=11,
        leading=16,
        spaceAfter=10,
        textColor="#222222",
    )

    story: list = []
    story.append(Paragraph(_escape(candidate_name or "Cover Letter"), title_style))
    for para in cover_letter.strip().split("\n\n"):
        cleaned = para.strip()
        if cleaned:
            story.append(Paragraph(_escape(cleaned).replace("\n", "<br/>"), body_style))

    doc.build(story)
    return buffer.getvalue()


def _escape(text: str) -> str:
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )
