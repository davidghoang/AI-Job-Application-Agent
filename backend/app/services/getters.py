from fastapi import HTTPException
from sqlmodel import Session

from app.models import ApplicationDraft, JobPosting, ResumeBase, UserProfile


def get_application_or_404(session: Session, application_id: int) -> ApplicationDraft:
    application = session.get(ApplicationDraft, application_id)
    if not application:
        raise HTTPException(status_code=404, detail="Application not found.")
    return application


def get_profile_or_404(session: Session, user_id: int) -> UserProfile:
    profile = session.get(UserProfile, user_id)
    if not profile:
        raise HTTPException(status_code=404, detail="User profile not found.")
    return profile


def get_resume_or_404(session: Session, resume_id: int) -> ResumeBase:
    resume = session.get(ResumeBase, resume_id)
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found.")
    return resume


def get_job_or_404(session: Session, job_id: int) -> JobPosting:
    job = session.get(JobPosting, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job posting not found.")
    return job