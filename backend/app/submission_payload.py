# app/submission_payload.py

"""
Utilities for building a future browser-automation submission payload.
"""

import json
from typing import Any, Optional


def safe_json_loads(text: Optional[str]) -> Any:
    """
    Safely parse JSON text.
    If parsing fails, return None.
    """
    if not text:
        return None

    try:
        return json.loads(text)
    except Exception:
        return None


def split_full_name(full_name: str) -> tuple[str, str]:
    """
    Split a full name into first and last name.

    This is a simple heuristic:
    - first token => first name
    - last token => last name
    """
    if not full_name or not full_name.strip():
        return "", ""

    parts = full_name.strip().split()

    if len(parts) == 1:
        return parts[0], ""

    return parts[0], parts[-1]


def build_submission_payload(
    profile: Any,
    application: Any,
    job_posting: Any,
) -> dict[str, Any]:
    """
    Build a normalized payload for future browser automation adapters.

    This payload is intentionally generic so it can later be mapped
    to Greenhouse / Lever / Workday / custom forms.
    """

    first_name, last_name = split_full_name(profile.full_name)

    screening_answers = safe_json_loads(application.screening_answers_text) or []

    payload = {
        "application_id": application.id,
        "job_posting_id": application.job_posting_id,
        "job": {
            "title": job_posting.title,
            "company": job_posting.company,
            "location": job_posting.location,
            "source_url": job_posting.source_url,
        },
        "candidate": {
            "full_name": profile.full_name,
            "first_name": first_name,
            "last_name": last_name,
            "email": profile.email,
            "phone": profile.phone,
            "location": profile.location,
            "linkedin_url": profile.linkedin_url,
            "github_url": profile.github_url,
            "portfolio_url": profile.portfolio_url,
            "work_authorization": profile.work_authorization,
            "summary": profile.summary,
            "skills": profile.skills,
            "target_roles": profile.target_roles,
            "preferred_locations": profile.preferred_locations,
        },
        "documents": {
            "resume_id": application.tailored_resume_id or application.resume_id,
            "resume_latex": application.tailored_resume_latex,
            "cover_letter_text": application.cover_letter_text,
            "cover_letter_latex": application.cover_letter_latex,
        },
        "screening_answers": screening_answers,
        "score_summary": {
            "overall_score": application.overall_score,
            "matched_skills": safe_json_loads(application.matched_skills_text) or [],
            "missing_skills": safe_json_loads(application.missing_skills_text) or [],
            "strengths": safe_json_loads(application.strengths_text) or [],
            "gaps": safe_json_loads(application.gaps_text) or [],
            "suggestions": safe_json_loads(application.suggestions_text) or [],
        },
        "tailoring": {
            "tailored_bullets": safe_json_loads(application.tailored_bullets_text) or [],
            "keyword_emphasis": safe_json_loads(application.keyword_emphasis_text) or [],
            "tailored_summary": application.tailored_summary_text,
        },
        "status": application.status,
    }

    return payload


def build_submission_payload_text(payload: dict[str, Any]) -> str:
    """
    Convert the payload into nicely formatted plain text JSON.
    """
    return json.dumps(payload, indent=2)