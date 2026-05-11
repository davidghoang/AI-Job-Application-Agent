# app/models.py

"""
This file defines the database models.

A model is a Python class that also becomes a table in PostgreSQL.
"""

from typing import Optional

from sqlmodel import Field, SQLModel


class UserProfile(SQLModel, table=True):
    """
    Main database table for storing one user's job application profile.

    For now, this is a simple single-table profile.
    Later, we can split education, experience, skills, and projects
    into separate tables if needed.
    """

    id: Optional[int] = Field(default=None, primary_key=True)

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


class ResumeBase(SQLModel, table=True):
    """
    Stores a user's base resume in LaTeX format.

    Fields:
    - id: primary key for the resume record
    - user_id: links this resume to a UserProfile row
    - latex_source: raw LaTeX source code
    - version_name: label for the resume version, like "V1"
    """

    id: Optional[int] = Field(default=None, primary_key=True)

    # This makes user_id a real foreign key pointing to userprofile.id
    # The string "userprofile.id" uses the table name SQLModel generates
    # from the UserProfile class.
    user_id: int = Field(foreign_key="userprofile.id", index=True)

    latex_source: str
    version_name: str
    
    
class JobPosting(SQLModel, table=True):
    """
    Stores a job posting that can come from either:
    - a URL
    - manually pasted text

    This table is the source of truth for later scoring and resume tailoring.
    """

    id: Optional[int] = Field(default=None, primary_key=True)

    # Which user saved this job posting
    user_id: int = Field(foreign_key="userprofile.id", index=True)

    # Either "url" or "manual_text"
    source_type: str

    # Original job posting link, if provided
    source_url: Optional[str] = None

    # Manually pasted posting text, if provided
    raw_text: Optional[str] = None

    # Main normalized text used for parsing/scoring
    job_text: str

    # Parsed structured fields
    company: Optional[str] = None
    title: Optional[str] = None
    location: Optional[str] = None

    # Store lists as JSON strings for now
    requirements_text: Optional[str] = None
    responsibilities_text: Optional[str] = None
    detected_skills_text: Optional[str] = None

    parse_status: str = "not_parsed"
    
class ApplicationDraft(SQLModel, table=True):
    """
    Stores the result of matching one resume against one job posting.

    This is the bridge between:
    - a user profile
    - a saved resume
    - a saved job posting
    """

    id: Optional[int] = Field(default=None, primary_key=True)

    user_id: int = Field(foreign_key="userprofile.id", index=True)
    resume_id: int = Field(foreign_key="resumebase.id", index=True)
    job_posting_id: int = Field(foreign_key="jobposting.id", index=True)

    overall_score: float

    matched_skills_text: Optional[str] = None
    missing_skills_text: Optional[str] = None
    strengths_text: Optional[str] = None
    gaps_text: Optional[str] = None
    suggestions_text: Optional[str] = None

    tailored_bullets_text: Optional[str] = None
    keyword_emphasis_text: Optional[str] = None
    tailored_summary_text: Optional[str] = None

    tailored_resume_id: Optional[int] = Field(default=None, foreign_key="resumebase.id")
    tailored_resume_latex: Optional[str] = None

    cover_letter_text: Optional[str] = None
    cover_letter_latex: Optional[str] = None

    # NEW FIELDS FOR STEP 10
    screening_answers_text: Optional[str] = None

    status: str = "scored"