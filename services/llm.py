import json
import os
import re
from collections.abc import Iterator
from typing import Any

import google.generativeai as genai
from fastapi import HTTPException

from models.schemas import CustomizedResume, ExperienceItem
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
    return os.getenv("GEMINI_MODEL", "gemini-2.0-flash")


def _get_model() -> genai.GenerativeModel:
    _configure()
    return genai.GenerativeModel(
        model_name=_model_name(),
        system_instruction=CUSTOMIZE_SYSTEM_PROMPT,
        generation_config={
            "temperature": 0.4,
            "response_mime_type": "application/json",
        },
    )


def _get_text_model() -> genai.GenerativeModel:
    _configure()
    return genai.GenerativeModel(
        model_name=_model_name(),
        system_instruction=COVER_LETTER_SYSTEM_PROMPT,
        generation_config={"temperature": 0.5},
    )


def _strip_json_fences(text: str) -> str:
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)
    return cleaned.strip()


def parse_customized_resume(raw: str) -> CustomizedResume:
    try:
        data = json.loads(_strip_json_fences(raw))
    except json.JSONDecodeError as exc:
        raise HTTPException(
            status_code=502,
            detail="LLM returned invalid JSON. Please try again.",
        ) from exc

    experience_raw = data.get("experience") or []
    experience: list[ExperienceItem] = []
    for item in experience_raw:
        if isinstance(item, dict):
            experience.append(
                ExperienceItem(
                    title=str(item.get("title") or ""),
                    company=str(item.get("company") or ""),
                    dates=str(item.get("dates") or ""),
                    bullets=[str(b) for b in (item.get("bullets") or [])],
                )
            )

    score = data.get("match_score", 0)
    try:
        score_int = max(0, min(100, int(score)))
    except (TypeError, ValueError):
        score_int = 0

    skills = data.get("skills") or []
    if isinstance(skills, str):
        skills = [s.strip() for s in skills.split(",") if s.strip()]

    missing = data.get("missing_keywords") or []
    if isinstance(missing, str):
        missing = [s.strip() for s in missing.split(",") if s.strip()]

    return CustomizedResume(
        summary=str(data.get("summary") or ""),
        skills=[str(s) for s in skills],
        experience=experience,
        education=str(data.get("education") or ""),
        missing_keywords=[str(k) for k in missing],
        match_score=score_int,
        full_text=str(data.get("full_text") or ""),
    )


def customize_resume(jd: str, resume_text: str) -> CustomizedResume:
    model = _get_model()
    prompt = build_customize_user_prompt(jd, resume_text)
    try:
        response = model.generate_content(prompt)
        raw = response.text or ""
    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail=f"LLM API failure: {exc}",
        ) from exc

    return parse_customized_resume(raw)


def stream_customize_resume(jd: str, resume_text: str) -> Iterator[str]:
    """Yield text chunks from Gemini; caller accumulates and parses final JSON."""
    model = _get_model()
    prompt = build_customize_user_prompt(jd, resume_text)
    try:
        stream = model.generate_content(prompt, stream=True)
        for chunk in stream:
            try:
                text = chunk.text
            except (ValueError, AttributeError):
                # Partial chunks can raise until a full Part is available.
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
        response = model.generate_content(prompt)
        text = (response.text or "").strip()
        if not text:
            raise HTTPException(status_code=502, detail="LLM returned an empty cover letter.")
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
