from typing import Optional

from pydantic import BaseModel, Field


class ExperienceItem(BaseModel):
    title: str = ""
    company: str = ""
    dates: str = ""
    bullets: list[str] = Field(default_factory=list)


class CustomizedResume(BaseModel):
    summary: str = ""
    skills: list[str] = Field(default_factory=list)
    experience: list[ExperienceItem] = Field(default_factory=list)
    education: str = ""
    missing_keywords: list[str] = Field(default_factory=list)
    match_score: int = Field(default=0, ge=0, le=100)
    full_text: str = ""


class CustomizeResponse(BaseModel):
    resume: CustomizedResume
    original_text: str = ""


class CoverLetterRequest(BaseModel):
    jd: str = Field(..., min_length=50)
    resume_text: str = Field(..., min_length=20)
    customized_summary: Optional[str] = None


class CoverLetterResponse(BaseModel):
    cover_letter: str


class DownloadRequest(BaseModel):
    resume: CustomizedResume
    candidate_name: Optional[str] = "Resume"
