# app/main.py

"""
Main FastAPI application file.

This file:
1. creates the FastAPI app
2. creates database tables on startup
3. defines API endpoints for profile storage
4. defines API endpoints for resume storage
"""

from contextlib import asynccontextmanager
from typing import List

from fastapi import Depends, FastAPI, HTTPException
from sqlmodel import Session, select

from app.db import create_db_and_tables, get_session
from app.models import ApplicationDraft, JobPosting, ResumeBase, UserProfile
from app.schemas import (
    ApplicationDraftCreate,
    ApplicationDraftRead,
    JobPostingCreate,
    JobPostingRead,
    JobPostingUpdate,
    ResumeBaseCreate,
    ResumeBaseRead,
    ResumeBaseUpdate,
    UserProfileCreate,
    UserProfileRead,
    UserProfileUpdate,
)
from app.job_utils import choose_best_job_text, fetch_url_text, normalize_job_text
from app.job_parser import parse_job_text
from app.scoring import compute_fit_score
from app.tailoring import generate_tailoring_output
from app.latex_tailor import generate_tailored_latex
from app.cover_letter import generate_cover_letter_latex, generate_cover_letter_text
from fastapi.responses import PlainTextResponse
from fastapi.responses import Response
from app.screening import generate_screening_answers
from app.application_package import build_application_package, build_application_package_text
from app.submission_payload import build_submission_payload, build_submission_payload_text
from fastapi import Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.llm_writer import (
    generate_llm_tailored_bullets,
    generate_llm_cover_letter,
    generate_llm_screening_answers,
)
from app.tailoring import extract_bullet_lines
import json
from app.latex_tailor import extract_resume_blocks, choose_blocks_to_rewrite
from app.llm_writer import generate_llm_tailored_block



@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Runs once when the app starts.

    Right now, we use it to automatically create database tables.
    """
    create_db_and_tables()
    yield
    print("Application is shutting down.")


# Create the FastAPI app ONCE
app = FastAPI(
    title="Job Agent App - Profile and Resume Storage",
    lifespan=lifespan
)


# ----------------- Root Endpoint -----------------

@app.get("/")
def root() -> dict:
    """
    Simple test route to confirm the API is running.
    """
    return {"message": "Profile and Resume storage API is running."}


# ----------------- Profile Endpoints -----------------

@app.post("/profiles", response_model=UserProfileRead)
def create_profile(
    profile_data: UserProfileCreate,
    session: Session = Depends(get_session)
) -> UserProfile:
    """
    Create a new user profile and save it in the database.
    """
    profile = UserProfile(**profile_data.model_dump())

    session.add(profile)
    session.commit()
    session.refresh(profile)

    return profile


@app.get("/profiles", response_model=List[UserProfileRead])
def list_profiles(
    session: Session = Depends(get_session)
) -> List[UserProfile]:
    """
    Return all saved profiles.
    """
    statement = select(UserProfile)
    profiles = session.exec(statement).all()
    return profiles


@app.get("/profiles/{profile_id}", response_model=UserProfileRead)
def get_profile(
    profile_id: int,
    session: Session = Depends(get_session)
) -> UserProfile:
    """
    Get a single profile by ID.
    """
    profile = session.get(UserProfile, profile_id)

    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found.")

    return profile


@app.put("/profiles/{profile_id}", response_model=UserProfileRead)
def update_profile(
    profile_id: int,
    profile_update: UserProfileUpdate,
    session: Session = Depends(get_session)
) -> UserProfile:
    """
    Update an existing profile.
    Only fields that were provided in the request are changed.
    """
    profile = session.get(UserProfile, profile_id)

    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found.")

    update_data = profile_update.model_dump(exclude_unset=True)

    for field_name, value in update_data.items():
        setattr(profile, field_name, value)

    session.add(profile)
    session.commit()
    session.refresh(profile)

    return profile


@app.delete("/profiles/{profile_id}")
def delete_profile(
    profile_id: int,
    session: Session = Depends(get_session)
) -> dict:
    """
    Delete a profile by ID.
    """
    profile = session.get(UserProfile, profile_id)

    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found.")

    session.delete(profile)
    session.commit()

    return {"message": f"Profile {profile_id} deleted successfully."}


# ----------------- Resume Endpoints -----------------

@app.post("/resumes", response_model=ResumeBaseRead)
def create_resume(
    resume_data: ResumeBaseCreate,
    session: Session = Depends(get_session)
) -> ResumeBase:
    """
    Create a new resume for a specific user profile.

    Important:
    - user_id must exist in the UserProfile table
    - latex_source stores the raw LaTeX source code
    """
    # First check that the referenced profile actually exists
    profile = session.get(UserProfile, resume_data.user_id)
    if not profile:
        raise HTTPException(
            status_code=404,
            detail=f"User profile with id {resume_data.user_id} not found."
        )

    resume = ResumeBase(**resume_data.model_dump())

    session.add(resume)
    session.commit()
    session.refresh(resume)

    return resume


@app.get("/resumes/{resume_id}", response_model=ResumeBaseRead)
def get_resume(
    resume_id: int,
    session: Session = Depends(get_session)
) -> ResumeBase:
    """
    Get a resume by its ID.
    """
    resume = session.get(ResumeBase, resume_id)

    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found.")

    return resume


@app.get("/resumes/user/{user_id}", response_model=List[ResumeBaseRead])
def get_user_resumes(
    user_id: int,
    session: Session = Depends(get_session)
) -> List[ResumeBase]:
    """
    Get all resumes associated with a specific user profile.
    """
    resumes = session.exec(
        select(ResumeBase).where(ResumeBase.user_id == user_id)
    ).all()

    return resumes


@app.put("/resumes/{resume_id}", response_model=ResumeBaseRead)
def update_resume(
    resume_id: int,
    resume_update: ResumeBaseUpdate,
    session: Session = Depends(get_session)
) -> ResumeBase:
    """
    Update an existing resume.
    Only provided fields are changed.
    """
    resume = session.get(ResumeBase, resume_id)

    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found.")

    update_data = resume_update.model_dump(exclude_unset=True)

    for field, value in update_data.items():
        setattr(resume, field, value)

    session.add(resume)
    session.commit()
    session.refresh(resume)

    return resume


@app.delete("/resumes/{resume_id}")
def delete_resume(
    resume_id: int,
    session: Session = Depends(get_session)
) -> dict:
    """
    Delete a resume by its ID.
    """
    resume = session.get(ResumeBase, resume_id)

    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found.")

    session.delete(resume)
    session.commit()

    return {"message": f"Resume {resume_id} deleted successfully."}

# ----------------- Job Posting Endpoints -----------------

@app.post("/jobs", response_model=JobPostingRead)
def create_job_posting(
    job_data: JobPostingCreate,
    session: Session = Depends(get_session)
) -> JobPosting:
    """
    Create a new saved job posting.

    Supported input styles:
    - source_type = "url" with source_url filled
    - source_type = "manual_text" with raw_text filled

    Behavior:
    - if a URL is provided, try to extract readable text from the page
    - if extraction fails, fall back to pasted raw_text
    - if neither yields usable text, return an error
    - parse the final saved job text into structured fields
    """

    # Check that the linked user profile exists
    profile = session.get(UserProfile, job_data.user_id)
    if not profile:
        raise HTTPException(
            status_code=404,
            detail=f"User profile with id {job_data.user_id} not found."
        )

    # Validate source_type
    if job_data.source_type not in ["url", "manual_text"]:
        raise HTTPException(
            status_code=400,
            detail='source_type must be either "url" or "manual_text".'
        )

    # Require at least one input
    if not job_data.source_url and not job_data.raw_text:
        raise HTTPException(
            status_code=400,
            detail="Provide at least one of source_url or raw_text."
        )

    extracted_text = None
    parse_status = "not_parsed"

    # If URL exists, try to fetch and extract text
    if job_data.source_url and job_data.source_url.strip():
        try:
            extracted_text = fetch_url_text(job_data.source_url.strip())
            parse_status = "extracted_from_url"
        except Exception:
            # Allow fallback to manual text if the user provided it
            extracted_text = None
            parse_status = "url_extraction_failed"

    # Choose the best text source
    final_job_text = choose_best_job_text(
        extracted_text=extracted_text,
        raw_text=job_data.raw_text
    )

    # If we still do not have usable text, tell the user to paste manually
    if not final_job_text:
        raise HTTPException(
            status_code=400,
            detail=(
                "Could not extract usable job text from the URL. "
                "Please paste the job posting text manually in raw_text."
            )
        )

    # Parse the job text into structured fields
    parsed_fields = parse_job_text(final_job_text)

    # Set clearer parse status labels
    if job_data.source_type == "manual_text":
        parse_status = "manual_text"
    elif parse_status == "extracted_from_url":
        parse_status = "parsed_from_url"

    job_posting = JobPosting(
        user_id=job_data.user_id,
        source_type=job_data.source_type,
        source_url=job_data.source_url,
        raw_text=normalize_job_text(job_data.raw_text) if job_data.raw_text else None,
        job_text=final_job_text,
        company=parsed_fields["company"],
        title=parsed_fields["title"],
        location=parsed_fields["location"],
        requirements_text=parsed_fields["requirements_text"],
        responsibilities_text=parsed_fields["responsibilities_text"],
        detected_skills_text=parsed_fields["detected_skills_text"],
        parse_status=parse_status
    )

    session.add(job_posting)
    session.commit()
    session.refresh(job_posting)

    return job_posting


@app.get("/jobs", response_model=List[JobPostingRead])
def list_job_postings(
    session: Session = Depends(get_session)
) -> List[JobPosting]:
    """
    Return all saved job postings.
    """
    statement = select(JobPosting)
    job_postings = session.exec(statement).all()
    return job_postings


@app.get("/jobs/{job_id}", response_model=JobPostingRead)
def get_job_posting(
    job_id: int,
    session: Session = Depends(get_session)
) -> JobPosting:
    """
    Get a single job posting by ID.
    """
    job_posting = session.get(JobPosting, job_id)

    if not job_posting:
        raise HTTPException(status_code=404, detail="Job posting not found.")

    return job_posting


@app.get("/jobs/user/{user_id}", response_model=List[JobPostingRead])
def get_user_job_postings(
    user_id: int,
    session: Session = Depends(get_session)
) -> List[JobPosting]:
    """
    Get all saved job postings for one user.
    """
    job_postings = session.exec(
        select(JobPosting).where(JobPosting.user_id == user_id)
    ).all()

    return job_postings


@app.put("/jobs/{job_id}", response_model=JobPostingRead)
def update_job_posting(
    job_id: int,
    job_update: JobPostingUpdate,
    session: Session = Depends(get_session)
) -> JobPosting:
    """
    Update an existing job posting.
    """
    job_posting = session.get(JobPosting, job_id)

    if not job_posting:
        raise HTTPException(status_code=404, detail="Job posting not found.")

    update_data = job_update.model_dump(exclude_unset=True)

    for field_name, value in update_data.items():
        setattr(job_posting, field_name, value)

    session.add(job_posting)
    session.commit()
    session.refresh(job_posting)

    return job_posting


@app.post("/jobs/{job_id}/parse", response_model=JobPostingRead)
def parse_existing_job_posting(
    job_id: int,
    session: Session = Depends(get_session)
) -> JobPosting:
    """
    Re-parse an already saved job posting.

    Useful if:
    - parsing logic improves later
    - the job was originally saved before parsing was added
    - you manually edited job_text and want fresh parsed fields
    """
    job_posting = session.get(JobPosting, job_id)

    if not job_posting:
        raise HTTPException(status_code=404, detail="Job posting not found.")

    parsed_fields = parse_job_text(job_posting.job_text)

    job_posting.company = parsed_fields["company"]
    job_posting.title = parsed_fields["title"]
    job_posting.location = parsed_fields["location"]
    job_posting.requirements_text = parsed_fields["requirements_text"]
    job_posting.responsibilities_text = parsed_fields["responsibilities_text"]
    job_posting.detected_skills_text = parsed_fields["detected_skills_text"]
    job_posting.parse_status = "parsed"

    session.add(job_posting)
    session.commit()
    session.refresh(job_posting)

    return job_posting


@app.delete("/jobs/{job_id}")
def delete_job_posting(
    job_id: int,
    session: Session = Depends(get_session)
) -> dict:
    """
    Delete a saved job posting.
    """
    job_posting = session.get(JobPosting, job_id)

    if not job_posting:
        raise HTTPException(status_code=404, detail="Job posting not found.")

    session.delete(job_posting)
    session.commit()

    return {"message": f"Job posting {job_id} deleted successfully."}

# ----------------- Application Scoring Endpoints -----------------

@app.post("/applications/score", response_model=ApplicationDraftRead)
def score_application(
    application_data: ApplicationDraftCreate,
    session: Session = Depends(get_session)
) -> ApplicationDraft:
    """
    Score one saved resume against one saved job posting.

    This creates a saved ApplicationDraft row containing the score results.
    """

    # Check linked records
    profile = session.get(UserProfile, application_data.user_id)
    if not profile:
        raise HTTPException(
            status_code=404,
            detail=f"User profile with id {application_data.user_id} not found."
        )

    resume = session.get(ResumeBase, application_data.resume_id)
    if not resume:
        raise HTTPException(
            status_code=404,
            detail=f"Resume with id {application_data.resume_id} not found."
        )

    job_posting = session.get(JobPosting, application_data.job_posting_id)
    if not job_posting:
        raise HTTPException(
            status_code=404,
            detail=f"Job posting with id {application_data.job_posting_id} not found."
        )

    # Optional safety check:
    # ensure the resume belongs to the same user
    if resume.user_id != application_data.user_id:
        raise HTTPException(
            status_code=400,
            detail="The provided resume does not belong to the provided user_id."
        )

    if job_posting.user_id != application_data.user_id:
        raise HTTPException(
            status_code=400,
            detail="The provided job posting does not belong to the provided user_id."
        )

    score_result = compute_fit_score(
        profile_skills=profile.skills,
        resume_latex=resume.latex_source,
        detected_skills_text=job_posting.detected_skills_text,
        requirements_text=job_posting.requirements_text,
        responsibilities_text=job_posting.responsibilities_text,
        job_text=job_posting.job_text,
    )

    application_draft = ApplicationDraft(
        user_id=application_data.user_id,
        resume_id=application_data.resume_id,
        job_posting_id=application_data.job_posting_id,
        overall_score=score_result["overall_score"],
        matched_skills_text=score_result["matched_skills_text"],
        missing_skills_text=score_result["missing_skills_text"],
        strengths_text=score_result["strengths_text"],
        gaps_text=score_result["gaps_text"],
        suggestions_text=score_result["suggestions_text"],
        status="scored",
    )

    session.add(application_draft)
    session.commit()
    session.refresh(application_draft)

    return application_draft


@app.get("/applications", response_model=List[ApplicationDraftRead])
def list_application_scores(
    session: Session = Depends(get_session)
) -> List[ApplicationDraft]:
    """
    Return all saved application score results.
    """
    statement = select(ApplicationDraft)
    applications = session.exec(statement).all()
    return applications


@app.get("/applications/{application_id}", response_model=ApplicationDraftRead)
def get_application_score(
    application_id: int,
    session: Session = Depends(get_session)
) -> ApplicationDraft:
    """
    Return one saved application score result.
    """
    application = session.get(ApplicationDraft, application_id)

    if not application:
        raise HTTPException(status_code=404, detail="Application score not found.")

    return application

@app.post("/applications/{application_id}/tailor", response_model=ApplicationDraftRead)
def tailor_application_resume(
    application_id: int,
    session: Session = Depends(get_session)
) -> ApplicationDraft:
    """
    Generate tailored resume suggestions for an already scored application.

    This does NOT yet rewrite the full LaTeX resume.
    It creates:
    - tailored bullet suggestions
    - keyword emphasis suggestions
    - a short positioning summary
    """

    application = session.get(ApplicationDraft, application_id)
    if not application:
        raise HTTPException(status_code=404, detail="Application score not found.")

    resume = session.get(ResumeBase, application.resume_id)
    if not resume:
        raise HTTPException(status_code=404, detail="Linked resume not found.")

    job_posting = session.get(JobPosting, application.job_posting_id)
    if not job_posting:
        raise HTTPException(status_code=404, detail="Linked job posting not found.")

    tailoring_result = generate_tailoring_output(
        latex_source=resume.latex_source,
        matched_skills_text=application.matched_skills_text,
        missing_skills_text=application.missing_skills_text,
        detected_skills_text=job_posting.detected_skills_text,
        overall_score=application.overall_score
    )

    application.tailored_bullets_text = tailoring_result["tailored_bullets_text"]
    application.keyword_emphasis_text = tailoring_result["keyword_emphasis_text"]
    application.tailored_summary_text = tailoring_result["tailored_summary_text"]
    application.status = "tailored"

    session.add(application)
    session.commit()
    session.refresh(application)

    return application

@app.post("/applications/{application_id}/generate-resume", response_model=ApplicationDraftRead)
def generate_application_resume(
    application_id: int,
    session: Session = Depends(get_session)
) -> ApplicationDraft:
    application = session.get(ApplicationDraft, application_id)
    if not application:
        raise HTTPException(status_code=404, detail="Application not found.")

    resume = session.get(ResumeBase, application.resume_id)
    if not resume:
        raise HTTPException(status_code=404, detail="Original resume not found.")

    job_posting = session.get(JobPosting, application.job_posting_id)
    if not job_posting:
        raise HTTPException(status_code=404, detail="Linked job posting not found.")

    if not application.tailored_bullets_text:
        raise HTTPException(
            status_code=400,
            detail="Tailored bullet suggestions do not exist yet. Run /applications/{application_id}/tailor first."
        )

    new_latex = generate_tailored_latex(
        original_latex=resume.latex_source,
        tailored_bullets_text=application.tailored_bullets_text,
        tailored_summary_text=application.tailored_summary_text,
        matched_skills_text=application.matched_skills_text,
        detected_skills_text=job_posting.detected_skills_text,
        missing_skills_text=application.missing_skills_text,
        job_title_text=job_posting.title,
    )

    tailored_resume = ResumeBase(
        user_id=application.user_id,
        latex_source=new_latex,
        version_name=f"Tailored Resume for Job {application.job_posting_id}"
    )

    session.add(tailored_resume)
    session.commit()
    session.refresh(tailored_resume)

    application.tailored_resume_id = tailored_resume.id
    application.tailored_resume_latex = new_latex
    application.status = "resume_generated"

    session.add(application)
    session.commit()
    session.refresh(application)

    return application


@app.get("/applications/{application_id}/latex")
def get_application_latex(
    application_id: int,
    session: Session = Depends(get_session)
):
    application = session.get(ApplicationDraft, application_id)

    if not application:
        raise HTTPException(status_code=404, detail="Application not found")

    if not application.tailored_resume_latex:
        raise HTTPException(
            status_code=400,
            detail="No tailored LaTeX generated yet"
        )

    return PlainTextResponse(application.tailored_resume_latex)


@app.get("/applications/{application_id}/latex-file")
def download_latex_file(
    application_id: int,
    session: Session = Depends(get_session)
):
    application = session.get(ApplicationDraft, application_id)

    if not application or not application.tailored_resume_latex:
        raise HTTPException(status_code=404)

    return Response(
        content=application.tailored_resume_latex,
        media_type="text/plain",
        headers={
            "Content-Disposition":
            f"attachment; filename=tailored_resume_{application_id}.tex"
        }
    )
    
@app.post("/applications/{application_id}/generate-cover-letter", response_model=ApplicationDraftRead)
def generate_application_cover_letter(
    application_id: int,
    session: Session = Depends(get_session)
) -> ApplicationDraft:
    """
    Generate a cover letter draft for an existing application.
    """

    application = session.get(ApplicationDraft, application_id)
    if not application:
        raise HTTPException(status_code=404, detail="Application not found.")

    profile = session.get(UserProfile, application.user_id)
    if not profile:
        raise HTTPException(status_code=404, detail="Linked user profile not found.")

    job_posting = session.get(JobPosting, application.job_posting_id)
    if not job_posting:
        raise HTTPException(status_code=404, detail="Linked job posting not found.")

    cover_letter_text = generate_cover_letter_text(
        full_name=profile.full_name,
        profile_summary=profile.summary,
        target_roles=profile.target_roles,
        job_title=job_posting.title,
        company=job_posting.company,
        location=job_posting.location,
        matched_skills_text=application.matched_skills_text,
        strengths_text=application.strengths_text,
        suggestions_text=application.suggestions_text,
        tailored_summary_text=application.tailored_summary_text,
        overall_score=application.overall_score,
    )

    cover_letter_latex = generate_cover_letter_latex(cover_letter_text)

    application.cover_letter_text = cover_letter_text
    application.cover_letter_latex = cover_letter_latex
    application.status = "cover_letter_generated"

    session.add(application)
    session.commit()
    session.refresh(application)

    return application

@app.get("/applications/{application_id}/cover-letter-latex")
def get_application_cover_letter_latex(
    application_id: int,
    session: Session = Depends(get_session)
):
    """
    Return the generated cover letter LaTeX as plain text
    so it is easy to copy into Overleaf.
    """
    application = session.get(ApplicationDraft, application_id)

    if not application:
        raise HTTPException(status_code=404, detail="Application not found.")

    if not application.cover_letter_latex:
        raise HTTPException(
            status_code=400,
            detail="No cover letter LaTeX generated yet."
        )

    return PlainTextResponse(application.cover_letter_latex)

@app.post("/applications/{application_id}/generate-screening-answers", response_model=ApplicationDraftRead)
def generate_application_screening_answers(
    application_id: int,
    session: Session = Depends(get_session)
) -> ApplicationDraft:
    """
    Generate common screening answer drafts for an application.
    """

    application = session.get(ApplicationDraft, application_id)
    if not application:
        raise HTTPException(status_code=404, detail="Application not found.")

    profile = session.get(UserProfile, application.user_id)
    if not profile:
        raise HTTPException(status_code=404, detail="Linked user profile not found.")

    job_posting = session.get(JobPosting, application.job_posting_id)
    if not job_posting:
        raise HTTPException(status_code=404, detail="Linked job posting not found.")

    screening_answers_text = generate_screening_answers(
        full_name=profile.full_name,
        work_authorization=profile.work_authorization,
        job_title=job_posting.title,
        company=job_posting.company,
        matched_skills_text=application.matched_skills_text,
        missing_skills_text=application.missing_skills_text,
        strengths_text=application.strengths_text,
        tailored_summary_text=application.tailored_summary_text,
        overall_score=application.overall_score
    )

    application.screening_answers_text = screening_answers_text
    application.status = "screening_answers_generated"

    session.add(application)
    session.commit()
    session.refresh(application)

    return application

@app.get("/applications/{application_id}/screening-answers")
def get_application_screening_answers(
    application_id: int,
    session: Session = Depends(get_session)
):
    """
    Return screening answers as plain text JSON for easy copying.
    """
    application = session.get(ApplicationDraft, application_id)

    if not application:
        raise HTTPException(status_code=404, detail="Application not found.")

    if not application.screening_answers_text:
        raise HTTPException(
            status_code=400,
            detail="No screening answers generated yet."
        )

    return PlainTextResponse(application.screening_answers_text)

@app.get("/applications/{application_id}/package")
def get_application_package(
    application_id: int,
    session: Session = Depends(get_session)
):
    """
    Return the full application package as structured JSON.
    """
    application = session.get(ApplicationDraft, application_id)

    if not application:
        raise HTTPException(status_code=404, detail="Application not found.")

    package = build_application_package(
        application_id=application.id,
        user_id=application.user_id,
        resume_id=application.resume_id,
        job_posting_id=application.job_posting_id,
        overall_score=application.overall_score,
        matched_skills_text=application.matched_skills_text,
        missing_skills_text=application.missing_skills_text,
        strengths_text=application.strengths_text,
        gaps_text=application.gaps_text,
        suggestions_text=application.suggestions_text,
        tailored_bullets_text=application.tailored_bullets_text,
        keyword_emphasis_text=application.keyword_emphasis_text,
        tailored_summary_text=application.tailored_summary_text,
        tailored_resume_id=application.tailored_resume_id,
        tailored_resume_latex=application.tailored_resume_latex,
        cover_letter_text=application.cover_letter_text,
        cover_letter_latex=application.cover_letter_latex,
        screening_answers_text=application.screening_answers_text,
        status=application.status,
    )

    return package


@app.get("/applications/{application_id}/package-text")
def get_application_package_text(
    application_id: int,
    session: Session = Depends(get_session)
):
    """
    Return the full application package as plain text JSON for easy copying.
    """
    application = session.get(ApplicationDraft, application_id)

    if not application:
        raise HTTPException(status_code=404, detail="Application not found.")

    package = build_application_package(
        application_id=application.id,
        user_id=application.user_id,
        resume_id=application.resume_id,
        job_posting_id=application.job_posting_id,
        overall_score=application.overall_score,
        matched_skills_text=application.matched_skills_text,
        missing_skills_text=application.missing_skills_text,
        strengths_text=application.strengths_text,
        gaps_text=application.gaps_text,
        suggestions_text=application.suggestions_text,
        tailored_bullets_text=application.tailored_bullets_text,
        keyword_emphasis_text=application.keyword_emphasis_text,
        tailored_summary_text=application.tailored_summary_text,
        tailored_resume_id=application.tailored_resume_id,
        tailored_resume_latex=application.tailored_resume_latex,
        cover_letter_text=application.cover_letter_text,
        cover_letter_latex=application.cover_letter_latex,
        screening_answers_text=application.screening_answers_text,
        status=application.status,
    )

    return PlainTextResponse(build_application_package_text(package))


@app.get("/applications/{application_id}/submission-payload")
def get_application_submission_payload(
    application_id: int,
    session: Session = Depends(get_session)
):
    """
    Return a normalized submission payload for future browser automation.
    """
    application = session.get(ApplicationDraft, application_id)

    if not application:
        raise HTTPException(status_code=404, detail="Application not found.")

    profile = session.get(UserProfile, application.user_id)
    if not profile:
        raise HTTPException(status_code=404, detail="Linked user profile not found.")

    job_posting = session.get(JobPosting, application.job_posting_id)
    if not job_posting:
        raise HTTPException(status_code=404, detail="Linked job posting not found.")

    payload = build_submission_payload(
        profile=profile,
        application=application,
        job_posting=job_posting,
    )

    return payload


@app.get("/applications/{application_id}/submission-payload-text")
def get_application_submission_payload_text(
    application_id: int,
    session: Session = Depends(get_session)
):
    """
    Return the normalized submission payload as plain text JSON for easy copying.
    """
    application = session.get(ApplicationDraft, application_id)

    if not application:
        raise HTTPException(status_code=404, detail="Application not found.")

    profile = session.get(UserProfile, application.user_id)
    if not profile:
        raise HTTPException(status_code=404, detail="Linked user profile not found.")

    job_posting = session.get(JobPosting, application.job_posting_id)
    if not job_posting:
        raise HTTPException(status_code=404, detail="Linked job posting not found.")

    payload = build_submission_payload(
        profile=profile,
        application=application,
        job_posting=job_posting,
    )

    return PlainTextResponse(build_submission_payload_text(payload))

@app.get("/applications/{application_id}/resume-file")
def download_application_resume_file(
    application_id: int,
    session: Session = Depends(get_session)
):
    """
    Download the tailored resume LaTeX as a .tex file.
    """
    application = session.get(ApplicationDraft, application_id)

    if not application:
        raise HTTPException(status_code=404, detail="Application not found.")

    if not application.tailored_resume_latex:
        raise HTTPException(
            status_code=400,
            detail="No tailored resume LaTeX generated yet."
        )

    return Response(
        content=application.tailored_resume_latex,
        media_type="text/plain",
        headers={
            "Content-Disposition": f'attachment; filename="tailored_resume_{application_id}.tex"'
        }
    )
    
@app.get("/applications/{application_id}/cover-letter-file")
def download_application_cover_letter_file(
    application_id: int,
    session: Session = Depends(get_session)
):
    """
    Download the generated cover letter LaTeX as a .tex file.
    """
    application = session.get(ApplicationDraft, application_id)

    if not application:
        raise HTTPException(status_code=404, detail="Application not found.")

    if not application.cover_letter_latex:
        raise HTTPException(
            status_code=400,
            detail="No cover letter LaTeX generated yet."
        )

    return Response(
        content=application.cover_letter_latex,
        media_type="text/plain",
        headers={
            "Content-Disposition": f'attachment; filename="cover_letter_{application_id}.tex"'
        }
    )
    
@app.get("/applications/{application_id}/screening-answers-file")
def download_application_screening_answers_file(
    application_id: int,
    session: Session = Depends(get_session)
):
    """
    Download screening answers as a .json file.
    """
    application = session.get(ApplicationDraft, application_id)

    if not application:
        raise HTTPException(status_code=404, detail="Application not found.")

    if not application.screening_answers_text:
        raise HTTPException(
            status_code=400,
            detail="No screening answers generated yet."
        )

    return Response(
        content=application.screening_answers_text,
        media_type="application/json",
        headers={
            "Content-Disposition": f'attachment; filename="screening_answers_{application_id}.json"'
        }
    )
    
@app.get("/applications/{application_id}/package-file")
def download_application_package_file(
    application_id: int,
    session: Session = Depends(get_session)
):
    """
    Download the full application package as a .json file.
    """
    application = session.get(ApplicationDraft, application_id)

    if not application:
        raise HTTPException(status_code=404, detail="Application not found.")

    package = build_application_package(
        application_id=application.id,
        user_id=application.user_id,
        resume_id=application.resume_id,
        job_posting_id=application.job_posting_id,
        overall_score=application.overall_score,
        matched_skills_text=application.matched_skills_text,
        missing_skills_text=application.missing_skills_text,
        strengths_text=application.strengths_text,
        gaps_text=application.gaps_text,
        suggestions_text=application.suggestions_text,
        tailored_bullets_text=application.tailored_bullets_text,
        keyword_emphasis_text=application.keyword_emphasis_text,
        tailored_summary_text=application.tailored_summary_text,
        tailored_resume_id=application.tailored_resume_id,
        tailored_resume_latex=application.tailored_resume_latex,
        cover_letter_text=application.cover_letter_text,
        cover_letter_latex=application.cover_letter_latex,
        screening_answers_text=application.screening_answers_text,
        status=application.status,
    )

    package_text = build_application_package_text(package)

    return Response(
        content=package_text,
        media_type="application/json",
        headers={
            "Content-Disposition": f'attachment; filename="application_package_{application_id}.json"'
        }
    )
    
# Serve CSS and JavaScript from /static
app.mount("/static", StaticFiles(directory="static"), name="static")

# Load HTML templates from the templates/ folder
templates = Jinja2Templates(directory="templates")

# ----------------- UI Pages -----------------

@app.get("/ui", response_class=HTMLResponse)
def ui_home(request: Request):
    """
    Render the frontend home page.
    """
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={}
    )


@app.get("/ui/profile", response_class=HTMLResponse)
def ui_profile(request: Request):
    """
    Render the profile page.
    """
    return templates.TemplateResponse(
        request=request,
        name="profile.html",
        context={}
    )


@app.get("/ui/job", response_class=HTMLResponse)
def ui_job(request: Request):
    """
    Render the job intake page.
    """
    return templates.TemplateResponse(
        request=request,
        name="job.html",
        context={}
    )


@app.get("/ui/application", response_class=HTMLResponse)
def ui_application(request: Request):
    """
    Render the application workflow page.
    """
    return templates.TemplateResponse(
        request=request,
        name="application.html",
        context={}
    )
    
@app.get("/ui/resume", response_class=HTMLResponse)
def ui_resume(request: Request):
    """
    Render the resume upload/paste page.
    """
    return templates.TemplateResponse(
        request=request,
        name="resume.html",
        context={}
    )
    
@app.get("/resumes", response_model=List[ResumeBaseRead])
def list_resumes(
    session: Session = Depends(get_session)
) -> List[ResumeBase]:
    """
    Return all saved resumes.
    """
    statement = select(ResumeBase)
    resumes = session.exec(statement).all()
    return resumes


@app.post("/applications/{application_id}/llm-tailor", response_model=ApplicationDraftRead)
def llm_tailor_application(
    application_id: int,
    session: Session = Depends(get_session)
):
    application = session.get(ApplicationDraft, application_id)
    if not application:
        raise HTTPException(status_code=404, detail="Application not found.")

    resume = session.get(ResumeBase, application.resume_id)
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found.")

    job = session.get(JobPosting, application.job_posting_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job posting not found.")

    blocks = extract_resume_blocks(resume.latex_source)

    # Rewrite every resume entry that has bullets
    selected_blocks = [block for block in blocks if block.bullets]

    block_rewrites = {}

    for block in selected_blocks:
        rewritten_bullets = generate_llm_tailored_block(
            entry_label=block.entry_label,
            original_bullets=block.bullets,
            job_text=job.job_text or job.raw_text or "",
            matched_skills_text=application.matched_skills_text,
            missing_skills_text=application.missing_skills_text,
        )

        block_rewrites[block.entry_label] = rewritten_bullets

    application.tailored_bullets_text = json.dumps(block_rewrites, indent=2)
    application.status = "llm_tailored_all_blocks"

    session.add(application)
    session.commit()
    session.refresh(application)

    return application

@app.post("/applications/{application_id}/llm-cover-letter", response_model=ApplicationDraftRead)
def llm_cover_letter_application(
    application_id: int,
    session: Session = Depends(get_session)
):
    """
    Use local LLM to generate a better cover letter.
    """
    application = session.get(ApplicationDraft, application_id)
    if not application:
        raise HTTPException(status_code=404, detail="Application not found.")

    profile = session.get(UserProfile, application.user_id)
    job = session.get(JobPosting, application.job_posting_id)

    result = generate_llm_cover_letter(
        full_name=profile.full_name,
        profile_context=profile.summary or "",
        job_title=job.title,
        company=job.company,
        job_text=job.raw_text or "",
        matched_skills_text=application.matched_skills_text,
    )

    cover_letter_text = result.get("cover_letter_text", "")

    application.cover_letter_text = cover_letter_text
    application.cover_letter_latex = generate_cover_letter_latex(cover_letter_text)
    application.status = "llm_cover_letter_generated"

    session.add(application)
    session.commit()
    session.refresh(application)

    return application

@app.post("/applications/{application_id}/llm-screening-answers", response_model=ApplicationDraftRead)
def llm_screening_answers_application(
    application_id: int,
    session: Session = Depends(get_session)
):
    application = session.get(ApplicationDraft, application_id)
    if not application:
        raise HTTPException(status_code=404, detail="Application not found.")

    profile = session.get(UserProfile, application.user_id)
    job = session.get(JobPosting, application.job_posting_id)

    result = generate_llm_screening_answers(
        profile_context=profile.summary or "",
        job_title=job.title,
        company=job.company,
        job_text=job.job_text or job.raw_text or "",
        matched_skills_text=application.matched_skills_text,
        missing_skills_text=application.missing_skills_text,
    )

    answers = result.get("answers", [])

    if not answers:
        raise HTTPException(
            status_code=500,
            detail=f"LLM did not return screening answers. Raw result: {result}"
        )

    application.screening_answers_text = json.dumps(answers, indent=2)
    application.status = "llm_screening_answers_generated"

    session.add(application)
    session.commit()
    session.refresh(application)

    return application