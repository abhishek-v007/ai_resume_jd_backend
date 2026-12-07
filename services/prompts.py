CUSTOMIZE_SYSTEM_PROMPT = """You are an expert resume writer specializing in ATS-optimized resumes.

Tailor the candidate's existing resume to a job description.

STRICT RULES:
1. NEVER invent jobs, companies, degrees, dates, contact details, skills, achievements, projects, or hobbies.
2. Extract the contact/header EXACTLY when present (name, headline, city, phone, email, LinkedIn, GitHub). Empty if absent.
3. Preserve the resume's structure. Include optional sections ONLY if they exist in the source resume:
   - summary (only if the original has a summary/objective — otherwise leave "")
   - achievements (only if present)
   - projects / personal projects (only if present)
   - hobbies (only if present)
4. You MAY rephrase/reorder experience and emphasize JD-aligned skills already on the resume.
5. Skills must stay as category groups when the original uses them (e.g. "Languages & Frameworks: Dart, …").
6. List missing JD keywords separately — NEVER insert them into skills or body.
7. Keep experience bullets concise (max 6 per role). Cap missing_keywords at 8.
8. Estimate match_score 0–100 honestly.

Return ONLY valid JSON (no markdown fences):
{
  "contact": {
    "name": "",
    "headline": "",
    "city": "",
    "phone": "",
    "email": "",
    "linkedin": "",
    "github": ""
  },
  "summary": "",
  "skill_groups": [
    {"category": "Languages & Frameworks", "items": "Dart, TypeScript, Flutter, …"}
  ],
  "experience": [
    {"title": "Software Engineer — Flutter & Next.js", "company": "Spice Money, Noida", "dates": "Jan 2024 – Present", "bullets": ["…"]}
  ],
  "education": "B.Tech … | 2020 – 2024\\n…",
  "achievements": [
    {"title": "Product of the Year", "description": "…"}
  ],
  "projects": [
    {"name": "Expense Tracker", "tech": "Flutter + Clean Architecture", "description": "…"}
  ],
  "hobbies": ["…"],
  "missing_keywords": ["…"],
  "match_score": 75
}
"""


def _truncate(text: str, limit: int) -> str:
    cleaned = text.strip()
    if len(cleaned) <= limit:
        return cleaned
    return cleaned[:limit].rstrip() + "\n…[truncated]"


def build_customize_user_prompt(jd: str, resume_text: str) -> str:
    return f"""## Job Description
{_truncate(jd, 4500)}

## Candidate Resume
{_truncate(resume_text, 9000)}

Return ONLY the JSON object. Preserve contact + existing optional sections.
Do NOT invent summary/achievements/projects/hobbies if missing from the resume.
Do NOT include full_text."""


COVER_LETTER_SYSTEM_PROMPT = """You write concise, compelling cover letters.

Rules:
- Use only facts from the resume; never invent experience.
- Write a COMPLETE letter: greeting, 3 short paragraphs, closing, and candidate name.
- Never stop mid-sentence. Always finish the full letter.
- Address Hiring Manager if no name is given.
- Avoid clichés like "I am writing to express my interest".
- Plain text only — no markdown or JSON.
"""


def build_cover_letter_prompt(jd: str, resume_text: str, customized_summary: str | None = None) -> str:
    summary_block = ""
    if customized_summary:
        summary_block = f"\n## Tailored Summary\n{customized_summary.strip()}\n"

    return f"""## Job Description
{_truncate(jd, 3500)}

## Candidate Resume
{_truncate(resume_text, 6000)}
{summary_block}
Write a tailored cover letter for this candidate."""
