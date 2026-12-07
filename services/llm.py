import json
import os
import re
from collections.abc import Iterator
from typing import Any

import google.generativeai as genai
from fastapi import HTTPException

from models.schemas import (
    AchievementItem,
    ContactInfo,
    CustomizedResume,
    ExperienceItem,
    ProjectItem,
    SkillGroup,
)
from services.prompts import (
    COVER_LETTER_SYSTEM_PROMPT,
    CUSTOMIZE_SYSTEM_PROMPT,
    build_cover_letter_prompt,
    build_customize_user_prompt,
)


def _configure() -> None:
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise HTTPException(
            status_code=500,
            detail="GEMINI_API_KEY is not configured on the server.",
        )
    genai.configure(api_key=api_key)


def _model_name() -> str:
    return os.getenv("GEMINI_MODEL", "gemini-4-hydrogen")


def _generation_config(**kwargs: Any) -> dict[str, Any]:
    """Gemini 4 defaults to HIGH thinking, which can exhaust max_output_tokens
    and truncate the visible answer. Prefer LOW for this app's latency/quality mix.
    """
    config: dict[str, Any] = {
        "temperature": 0.3,
        "max_output_tokens": 8192,
        "thinking_config": {"thinking_level": "LOW"},
    }
    config.update(kwargs)
    return config


def _get_model() -> genai.GenerativeModel:
    _configure()
    return genai.GenerativeModel(
        model_name=_model_name(),
        system_instruction=CUSTOMIZE_SYSTEM_PROMPT,
        generation_config=_generation_config(
            temperature=0.3,
            response_mime_type="application/json",
        ),
    )


def _get_text_model() -> genai.GenerativeModel:
    _configure()
    return genai.GenerativeModel(
        model_name=_model_name(),
        system_instruction=COVER_LETTER_SYSTEM_PROMPT,
        generation_config=_generation_config(
            temperature=0.4,
            max_output_tokens=4096,
        ),
    )


def _response_text(response: Any) -> str:
    try:
        return (response.text or "").strip()
    except Exception:
        # Fallback when response.text raises on blocked/empty candidates
        try:
            parts = response.candidates[0].content.parts
            return "".join(getattr(p, "text", "") or "" for p in parts).strip()
        except Exception:
            return ""


def _finish_reason(response: Any) -> str:
    try:
        reason = response.candidates[0].finish_reason
        return str(getattr(reason, "name", reason))
    except Exception:
        return ""


def _looks_truncated(text: str) -> bool:
    cleaned = text.strip()
    if len(cleaned) < 180:
        return True
    if cleaned[-1] not in ".!?\"":
        return True
    return False


def _strip_json_fences(text: str) -> str:
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)
    return cleaned.strip()


def _parse_contact(raw: Any) -> ContactInfo:
    if not isinstance(raw, dict):
        return ContactInfo()
    return ContactInfo(
        name=str(raw.get("name") or ""),
        headline=str(raw.get("headline") or ""),
        city=str(raw.get("city") or ""),
        phone=str(raw.get("phone") or ""),
        email=str(raw.get("email") or ""),
        linkedin=str(raw.get("linkedin") or ""),
        github=str(raw.get("github") or ""),
    )


def _parse_skill_groups(data: dict[str, Any]) -> list[SkillGroup]:
    groups: list[SkillGroup] = []
    raw_groups = data.get("skill_groups") or []
    if isinstance(raw_groups, list):
        for item in raw_groups:
            if isinstance(item, dict):
                category = str(item.get("category") or "").strip()
                items = str(item.get("items") or "").strip()
                if category or items:
                    groups.append(SkillGroup(category=category, items=items))
            elif isinstance(item, str) and item.strip():
                if ":" in item:
                    cat, rest = item.split(":", 1)
                    groups.append(SkillGroup(category=cat.strip(), items=rest.strip()))
                else:
                    groups.append(SkillGroup(category="", items=item.strip()))

    if groups:
        return groups[:10]

    # Fallback: flat skills list → one group
    skills = data.get("skills") or []
    if isinstance(skills, str):
        skills = [s.strip() for s in skills.split(",") if s.strip()]
    flat = [str(s).strip() for s in skills if str(s).strip()][:16]
    if flat:
        return [SkillGroup(category="Skills", items=", ".join(flat))]
    return []


def parse_customized_resume(raw: str) -> CustomizedResume:
    try:
        data = json.loads(_strip_json_fences(raw))
    except json.JSONDecodeError as exc:
        raise HTTPException(
            status_code=502,
            detail="LLM returned invalid JSON. Please try again.",
        ) from exc

    experience: list[ExperienceItem] = []
    for item in data.get("experience") or []:
        if isinstance(item, dict):
            bullets = [str(b) for b in (item.get("bullets") or [])][:6]
            experience.append(
                ExperienceItem(
                    title=str(item.get("title") or ""),
                    company=str(item.get("company") or ""),
                    dates=str(item.get("dates") or ""),
                    bullets=bullets,
                )
            )

    achievements: list[AchievementItem] = []
    for item in data.get("achievements") or []:
        if isinstance(item, dict):
            title = str(item.get("title") or "").strip()
            description = str(item.get("description") or "").strip()
            if title or description:
                achievements.append(AchievementItem(title=title, description=description))
        elif isinstance(item, str) and item.strip():
            achievements.append(AchievementItem(title="", description=item.strip()))

    projects: list[ProjectItem] = []
    for item in data.get("projects") or data.get("personal_projects") or []:
        if isinstance(item, dict):
            name = str(item.get("name") or "").strip()
            description = str(item.get("description") or "").strip()
            tech = str(item.get("tech") or "").strip()
            if name or description:
                projects.append(ProjectItem(name=name, description=description, tech=tech))
        elif isinstance(item, str) and item.strip():
            projects.append(ProjectItem(name=item.strip(), description="", tech=""))

    hobbies_raw = data.get("hobbies") or []
    if isinstance(hobbies_raw, str):
        hobbies = [h.strip() for h in re.split(r"[,;|]", hobbies_raw) if h.strip()]
    else:
        hobbies = [str(h).strip() for h in hobbies_raw if str(h).strip()]

    score = data.get("match_score", 0)
    try:
        score_int = max(0, min(100, int(score)))
    except (TypeError, ValueError):
        score_int = 0

    missing = data.get("missing_keywords") or []
    if isinstance(missing, str):
        missing = [s.strip() for s in missing.split(",") if s.strip()]
    missing = [str(k) for k in missing][:8]

    skill_groups = _parse_skill_groups(data)
    flat_skills = [
        f"{g.category}: {g.items}".strip(": ").strip() if g.category else g.items
        for g in skill_groups
    ]

    return CustomizedResume(
        contact=_parse_contact(data.get("contact")),
        summary=str(data.get("summary") or "").strip(),
        skill_groups=skill_groups,
        skills=flat_skills,
        experience=experience,
        education=str(data.get("education") or "").strip(),
        achievements=achievements,
        projects=projects,
        hobbies=hobbies[:12],
        missing_keywords=missing,
        match_score=score_int,
        full_text=str(data.get("full_text") or ""),
    )


def customize_resume(jd: str, resume_text: str) -> CustomizedResume:
    model = _get_model()
    prompt = build_customize_user_prompt(jd, resume_text)
    try:
        response = model.generate_content(prompt)
        raw = _response_text(response)
        if not raw:
            raise HTTPException(
                status_code=502,
                detail="LLM returned an empty resume. Please try again.",
            )
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail=f"LLM API failure: {exc}",
        ) from exc

    return parse_customized_resume(raw)


def stream_customize_resume(jd: str, resume_text: str) -> Iterator[str]:
    model = _get_model()
    prompt = build_customize_user_prompt(jd, resume_text)
    try:
        stream = model.generate_content(prompt, stream=True)
        for chunk in stream:
            try:
                text = chunk.text
            except (ValueError, AttributeError):
                continue
            if text:
                yield text
    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail=f"LLM API failure: {exc}",
        ) from exc


def generate_cover_letter(
    jd: str,
    resume_text: str,
    customized_summary: str | None = None,
) -> str:
    model = _get_text_model()
    prompt = build_cover_letter_prompt(jd, resume_text, customized_summary)
    try:
        try:
            response = model.generate_content(prompt)
        except Exception as config_exc:
            # Older SDK builds may reject thinking_config — fall back.
            if "thinking" not in str(config_exc).lower():
                raise
            fallback = genai.GenerativeModel(
                model_name=_model_name(),
                system_instruction=COVER_LETTER_SYSTEM_PROMPT,
                generation_config={
                    "temperature": 0.4,
                    "max_output_tokens": 8192,
                },
            )
            response = fallback.generate_content(prompt)

        text = _response_text(response)
        finish = _finish_reason(response)

        # Retry once if thinking/output budget cut the letter mid-sentence.
        if not text or _looks_truncated(text) or "MAX_TOKENS" in finish.upper():
            retry_model = genai.GenerativeModel(
                model_name=_model_name(),
                system_instruction=COVER_LETTER_SYSTEM_PROMPT,
                generation_config={
                    "temperature": 0.4,
                    "max_output_tokens": 8192,
                },
            )
            response = retry_model.generate_content(
                prompt
                + "\n\nIMPORTANT: Return the COMPLETE cover letter ending with a closing and name. Do not stop mid-sentence."
            )
            text = _response_text(response)
            finish = _finish_reason(response)

        if not text:
            raise HTTPException(status_code=502, detail="LLM returned an empty cover letter.")
        if _looks_truncated(text) or "MAX_TOKENS" in finish.upper():
            raise HTTPException(
                status_code=502,
                detail="Cover letter was truncated by the model. Please regenerate.",
            )
        return text
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail=f"LLM API failure: {exc}",
        ) from exc


def resume_to_dict(resume: CustomizedResume) -> dict[str, Any]:
    return resume.model_dump()
