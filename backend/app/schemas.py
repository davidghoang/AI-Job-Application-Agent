# app/schemas.py

"""
This file defines request and response schemas.

Why separate schemas from the database model?
Because later you may want:
- different fields for create vs update
- hidden fields in responses
- stricter validation rules
"""

from typing import Optional

from sqlmodel import SQLModel


# ----------------- Profile Schemas -----------------

class UserProfileCreate(SQLModel):
    full_name: str
    email: str
    phone: Optional[str] = None
    location: Optional[str] = None

    linkedin_url: Optional[str] = None
    github_url: Optional[str] = None
    portfolio_url: Optional[str] = None

    summary: Optional[str] = None
    skills: Optional[str] = None
    education: Optional[str] = None
    experience: Optional[str] = None

    target_roles: Optional[str] = None
    preferred_locations: Optional[str] = None
    work_authorization: Optional[str] = None


class UserProfileRead(SQLModel):
    id: int
    full_name: str
    email: str
    phone: Optional[str] = None
    location: Optional[str] = None

    linkedin_url: Optional[str] = None
    github_url: Optional[str] = None
    portfolio_url: Optional[str] = None

    summary: Optional[str] = None
    skills: Optional[str] = None
    education: Optional[str] = None
    experience: Optional[str] = None

    target_roles: Optional[str] = None
    preferred_locations: Optional[str] = None
    work_authorization: Optional[str] = None


class UserProfileUpdate(SQLModel):
    """
    All fields are optional here because update requests
    might only change one or two pieces of information.
    """

    full_name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    location: Optional[str] = None

    linkedin_url: Optional[str] = None
    github_url: Optional[str] = None
    portfolio_url: Optional[str] = None

    summary: Optional[str] = None
    skills: Optional[str] = None
    education: Optional[str] = None
    experience: Optional[str] = None

    target_roles: Optional[str] = None
    preferred_locations: Optional[str] = None
    work_authorization: Optional[str] = None


# ----------------- Resume Schemas -----------------

class ResumeBaseCreate(SQLModel):
    """
    Schema for creating a new resume.
    user_id is required so we know which profile this resume belongs to.
    """

    user_id: int
    latex_source: str
    version_name: str


class ResumeBaseRead(SQLModel):
    """
    Schema for reading a resume from the database.
    """

    id: int
    user_id: int
    latex_source: str
    version_name: str


class ResumeBaseUpdate(SQLModel):
    """
    Schema for updating an existing resume.
    """

    latex_source: Optional[str] = None
    version_name: Optional[str] = None
    
# ----------------- Job Posting Schemas -----------------

class JobPostingCreate(SQLModel):
    """
    Used when creating a new job posting.
    """

    user_id: int
    source_type: str
    source_url: Optional[str] = None
    raw_text: Optional[str] = None


class JobPostingRead(SQLModel):
    """
    Returned when reading a job posting from the database.
    """

    id: int
    user_id: int
    source_type: str
    source_url: Optional[str] = None
    raw_text: Optional[str] = None
    job_text: str

    company: Optional[str] = None
    title: Optional[str] = None
    location: Optional[str] = None

    requirements_text: Optional[str] = None
    responsibilities_text: Optional[str] = None
    detected_skills_text: Optional[str] = None

    parse_status: str


class JobPostingUpdate(SQLModel):
    """
    Used to update saved job posting info later.
    """

    source_url: Optional[str] = None
    raw_text: Optional[str] = None
    job_text: Optional[str] = None

    company: Optional[str] = None
    title: Optional[str] = None
    location: Optional[str] = None

    requirements_text: Optional[str] = None
    responsibilities_text: Optional[str] = None
    detected_skills_text: Optional[str] = None

    parse_status: Optional[str] = None
    
# ----------------- Application Draft / Scoring Schemas -----------------

class ApplicationDraftCreate(SQLModel):
    """
    Request body for scoring a resume against a job posting.
    """

    user_id: int
    resume_id: int
    job_posting_id: int


class ApplicationDraftRead(SQLModel):
    """
    Returned after a score is computed and saved.
    """

    id: int
    user_id: int
    resume_id: int
    job_posting_id: int

    overall_score: float

    matched_skills_text: Optional[str] = None
    missing_skills_text: Optional[str] = None
    strengths_text: Optional[str] = None
    gaps_text: Optional[str] = None
    suggestions_text: Optional[str] = None

    tailored_bullets_text: Optional[str] = None
    keyword_emphasis_text: Optional[str] = None
    tailored_summary_text: Optional[str] = None

    tailored_resume_id: Optional[int] = None
    tailored_resume_latex: Optional[str] = None

    cover_letter_text: Optional[str] = None
    cover_letter_latex: Optional[str] = None

    screening_answers_text: Optional[str] = None

    status: str