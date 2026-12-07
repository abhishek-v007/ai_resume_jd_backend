from typing import Optional

from pydantic import BaseModel, Field


class ExperienceItem(BaseModel):
    title: str = ""
    company: str = ""
    dates: str = ""
    bullets: list[str] = Field(default_factory=list)


class SkillGroup(BaseModel):
    category: str = ""
    items: str = ""


class AchievementItem(BaseModel):
    title: str = ""
    description: str = ""


class ProjectItem(BaseModel):
    name: str = ""
    description: str = ""
    tech: str = ""


class ContactInfo(BaseModel):
    name: str = ""
    headline: str = ""
    city: str = ""
    phone: str = ""
    email: str = ""
    linkedin: str = ""
    github: str = ""


class CustomizedResume(BaseModel):
    contact: ContactInfo = Field(default_factory=ContactInfo)
    summary: str = ""
    skill_groups: list[SkillGroup] = Field(default_factory=list)
    skills: list[str] = Field(default_factory=list)  # fallback flat list
    experience: list[ExperienceItem] = Field(default_factory=list)
    education: str = ""
    achievements: list[AchievementItem] = Field(default_factory=list)
    projects: list[ProjectItem] = Field(default_factory=list)
    hobbies: list[str] = Field(default_factory=list)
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


class CoverLetterDownloadRequest(BaseModel):
    cover_letter: str = Field(..., min_length=20)
    candidate_name: Optional[str] = "Cover Letter"
