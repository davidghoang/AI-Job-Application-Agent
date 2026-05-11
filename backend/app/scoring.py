# app/scoring.py

"""
Utility functions for scoring resume fit against a job posting.
"""

import json
import re
from typing import Any


def safe_json_loads(text: str | None) -> list[str]:
    """
    Safely load a JSON list stored as text.
    If parsing fails, return an empty list.
    """
    if not text:
        return []

    try:
        value = json.loads(text)
        if isinstance(value, list):
            return [str(item).strip() for item in value if str(item).strip()]
        return []
    except Exception:
        return []


def normalize_text(text: str | None) -> str:
    """
    Lowercase and normalize whitespace for text comparison.
    """
    if not text:
        return ""

    text = text.lower()
    text = re.sub(r"\s+", " ", text).strip()
    return text


def normalize_skill(skill: str) -> str:
    """
    Normalize one skill for comparison.
    """
    return normalize_text(skill)


def extract_resume_skill_candidates(profile_skills: str | None, latex_source: str | None) -> set[str]:
    """
    Build a set of skill-like tokens from the user's profile skills field
    and from resume LaTeX source.

    This is intentionally simple for now.
    """
    skill_candidates = set()

    # Skills field from profile, usually comma-separated
    if profile_skills:
        for part in profile_skills.split(","):
            cleaned = normalize_skill(part)
            if cleaned:
                skill_candidates.add(cleaned)

    # Also search LaTeX source for a small set of common keywords by pattern
    if latex_source:
        common_keywords = [
            "python", "sql", "react", "fastapi", "java", "c", "c++", "go",
            "javascript", "typescript", "postgresql", "mysql", "docker",
            "kubernetes", "aws", "azure", "gcp", "git", "linux", "pandas",
            "numpy", "scikit-learn", "pytorch", "tensorflow", "machine learning",
            "data analysis", "excel", "tableau", "power bi", "django", "flask",
            "opencv", "bash", "heroku"
        ]

        lower_latex = normalize_text(latex_source)
        for keyword in common_keywords:
            if keyword in lower_latex:
                skill_candidates.add(keyword)

    return skill_candidates


def compute_fit_score(
    profile_skills: str | None,
    resume_latex: str | None,
    detected_skills_text: str | None,
    requirements_text: str | None,
    responsibilities_text: str | None,
    job_text: str | None
) -> dict[str, Any]:
    """
    Compute a deterministic fit score between a user's resume/profile
    and a saved job posting.

    Returns:
    - overall_score
    - matched skills
    - missing skills
    - strengths
    - gaps
    - suggestions
    """

    resume_skills = extract_resume_skill_candidates(profile_skills, resume_latex)

    detected_skills = [normalize_skill(skill) for skill in safe_json_loads(detected_skills_text)]
    requirements = safe_json_loads(requirements_text)
    responsibilities = safe_json_loads(responsibilities_text)

    matched_skills = sorted([skill for skill in detected_skills if skill in resume_skills])
    missing_skills = sorted([skill for skill in detected_skills if skill not in resume_skills])

    # Skill match score
    if detected_skills:
        skill_match_ratio = len(matched_skills) / len(detected_skills)
    else:
        skill_match_ratio = 0.5  # neutral default when no skills were detected

    # Requirement coverage score
    normalized_resume_text = normalize_text(resume_latex)
    normalized_profile_skills = normalize_text(profile_skills)
    combined_resume_text = f"{normalized_resume_text} {normalized_profile_skills}"

    matched_requirements = 0
    for req in requirements:
        req_norm = normalize_text(req)
        if req_norm and (
            req_norm in combined_resume_text or
            any(skill in req_norm for skill in matched_skills)
        ):
            matched_requirements += 1

    if requirements:
        requirement_match_ratio = matched_requirements / len(requirements)
    else:
        requirement_match_ratio = 0.5

    # Responsibility alignment score
    matched_responsibilities = 0
    for resp in responsibilities:
        resp_norm = normalize_text(resp)
        if resp_norm and any(word in combined_resume_text for word in resp_norm.split()[:5]):
            matched_responsibilities += 1

    if responsibilities:
        responsibility_match_ratio = matched_responsibilities / len(responsibilities)
    else:
        responsibility_match_ratio = 0.5

    # Weighted overall score out of 100
    overall_score = (
        0.5 * skill_match_ratio +
        0.3 * requirement_match_ratio +
        0.2 * responsibility_match_ratio
    ) * 100

    overall_score = round(overall_score, 2)

    strengths = []
    gaps = []
    suggestions = []

    if matched_skills:
        strengths.append(f"Matched core skills: {', '.join(matched_skills[:6])}")

    if requirement_match_ratio >= 0.6:
        strengths.append("Resume appears to cover a good portion of listed requirements.")

    if not matched_skills:
        gaps.append("Very few explicit job skills were found in the current resume/profile.")
    if missing_skills:
        gaps.append(f"Missing or not clearly shown skills: {', '.join(missing_skills[:6])}")

    if missing_skills:
        suggestions.append(
            "Emphasize existing experience that demonstrates the missing job skills, where truthful."
        )
    if requirement_match_ratio < 0.5:
        suggestions.append(
            "Rewrite project and experience bullets so they align more directly with the job requirements."
        )
    if overall_score < 60:
        suggestions.append(
            "This role may need heavier resume tailoring before applying."
        )

    return {
        "overall_score": overall_score,
        "matched_skills_text": json.dumps(matched_skills),
        "missing_skills_text": json.dumps(missing_skills),
        "strengths_text": json.dumps(strengths),
        "gaps_text": json.dumps(gaps),
        "suggestions_text": json.dumps(suggestions),
    }