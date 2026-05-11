# app/application_package.py

"""
Utilities for building a complete application package payload.
"""

import json
from typing import Any, Optional


def safe_json_loads(text: Optional[str]) -> Any:
    """
    Safely parse JSON text.
    If parsing fails, return the original text.
    """
    if not text:
        return None

    try:
        return json.loads(text)
    except Exception:
        return text


def build_application_package(
    application_id: int,
    user_id: int,
    resume_id: int,
    job_posting_id: int,
    overall_score: float,
    matched_skills_text: Optional[str],
    missing_skills_text: Optional[str],
    strengths_text: Optional[str],
    gaps_text: Optional[str],
    suggestions_text: Optional[str],
    tailored_bullets_text: Optional[str],
    keyword_emphasis_text: Optional[str],
    tailored_summary_text: Optional[str],
    tailored_resume_id: Optional[int],
    tailored_resume_latex: Optional[str],
    cover_letter_text: Optional[str],
    cover_letter_latex: Optional[str],
    screening_answers_text: Optional[str],
    status: str,
) -> dict[str, Any]:
    """
    Build a full application package dictionary from stored fields.
    """

    return {
        "application_id": application_id,
        "user_id": user_id,
        "resume_id": resume_id,
        "job_posting_id": job_posting_id,
        "status": status,
        "score_summary": {
            "overall_score": overall_score,
            "matched_skills": safe_json_loads(matched_skills_text),
            "missing_skills": safe_json_loads(missing_skills_text),
            "strengths": safe_json_loads(strengths_text),
            "gaps": safe_json_loads(gaps_text),
            "suggestions": safe_json_loads(suggestions_text),
        },
        "tailoring": {
            "tailored_bullets": safe_json_loads(tailored_bullets_text),
            "keyword_emphasis": safe_json_loads(keyword_emphasis_text),
            "tailored_summary": tailored_summary_text,
        },
        "resume_package": {
            "tailored_resume_id": tailored_resume_id,
            "tailored_resume_latex": tailored_resume_latex,
        },
        "cover_letter_package": {
            "cover_letter_text": cover_letter_text,
            "cover_letter_latex": cover_letter_latex,
        },
        "screening_package": {
            "screening_answers": safe_json_loads(screening_answers_text),
        },
    }


def build_application_package_text(package: dict[str, Any]) -> str:
    """
    Convert the package into nicely formatted plain text for easy copying.
    """
    return json.dumps(package, indent=2)