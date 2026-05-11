# app/tailoring.py

"""
Utility functions for generating tailored resume suggestions
from an existing resume and a saved job posting.
"""

import json
import re
from typing import Any


def safe_json_loads(text: str | None) -> list[str]:
    """
    Safely load a JSON list stored as text.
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
    Lowercase and normalize whitespace for comparison.
    """
    if not text:
        return ""

    text = text.lower()
    text = re.sub(r"\s+", " ", text).strip()
    return text


def split_resume_into_lines(latex_source: str | None) -> list[str]:
    """
    Break resume LaTeX into useful text-like lines.

    We ignore obvious LaTeX command-only lines when possible,
    but we keep bullet text and content lines.
    """
    if not latex_source:
        return []

    lines = latex_source.splitlines()
    cleaned_lines = []

    for line in lines:
        stripped = line.strip()

        if not stripped:
            continue

        # Skip very obvious structure-only LaTeX lines
        if stripped.startswith("\\begin{") or stripped.startswith("\\end{"):
            continue
        if stripped.startswith("%"):
            continue

        cleaned_lines.append(stripped)

    return cleaned_lines


def extract_bullet_lines(latex_source: str | None) -> list[str]:
    """
    Extract bullet lines that start with \\item.
    """
    if not latex_source:
        return []

    bullet_lines = []
    for line in latex_source.splitlines():
        stripped = line.strip()
        if stripped.startswith("\\item "):
            bullet_text = stripped.replace("\\item ", "", 1).strip()
            if bullet_text:
                bullet_lines.append(bullet_text)

    return bullet_lines


def choose_relevant_resume_lines(
    bullet_lines: list[str],
    job_skills: list[str],
    max_lines: int = 5
) -> list[str]:
    """
    Select resume bullets most relevant to the detected job skills.
    """
    if not bullet_lines:
        return []

    scored_lines = []

    for line in bullet_lines:
        line_lower = normalize_text(line)
        score = 0

        for skill in job_skills:
            skill_lower = normalize_text(skill)
            if skill_lower and skill_lower in line_lower:
                score += 2

        # Light boost for technical/action language
        for keyword in ["built", "developed", "implemented", "designed", "automated", "trained", "analyzed"]:
            if keyword in line_lower:
                score += 1

        scored_lines.append((score, line))

    scored_lines.sort(key=lambda x: x[0], reverse=True)

    selected = [line for score, line in scored_lines[:max_lines]]
    return selected


def rewrite_bullet_for_job(original_bullet: str, job_skills: list[str], missing_skills: list[str]) -> str:
    """
    Produce a safer tailored bullet suggestion.

    This function does NOT invent new achievements.
    It only rephrases the existing bullet and, where reasonable,
    suggests emphasizing relevant keywords already connected to the user's experience.
    """
    bullet = original_bullet.strip()

    if not bullet:
        return bullet

    additions = []

    for skill in job_skills[:4]:
        skill_lower = normalize_text(skill)
        bullet_lower = normalize_text(bullet)
        if skill_lower and skill_lower in bullet_lower:
            additions.append(skill)

    if additions:
        return f"{bullet} Emphasize alignment with {', '.join(additions)}."
    else:
        if missing_skills:
            return (
                f"{bullet} Consider rewording this bullet to more clearly highlight "
                f"related technical work and transferable experience relevant to the role."
            )
        return bullet


def generate_tailored_summary(
    matched_skills: list[str],
    missing_skills: list[str],
    overall_score: float
) -> str:
    """
    Generate a cleaner short summary suggestion for how to position the resume.
    """
    sentences = []

    if matched_skills:
        sentences.append(
            f"Lead with demonstrated strengths in {', '.join(matched_skills[:5])}."
        )

    if missing_skills:
        sentences.append(
            f"Clarify or strengthen evidence of {', '.join(missing_skills[:3])}."
        )

    if overall_score >= 75:
        sentences.append("The resume is already fairly aligned with this role.")
    elif overall_score >= 60:
        sentences.append("Moderate tailoring should improve alignment.")
    else:
        sentences.append("Significant tailoring may be needed before applying.")

    return " ".join(sentences)


def generate_tailoring_output(
    latex_source: str | None,
    matched_skills_text: str | None,
    missing_skills_text: str | None,
    detected_skills_text: str | None,
    overall_score: float
) -> dict[str, Any]:
    """
    Generate tailored bullet suggestions and keyword emphasis guidance.
    """
    matched_skills = safe_json_loads(matched_skills_text)
    missing_skills = safe_json_loads(missing_skills_text)
    detected_skills = safe_json_loads(detected_skills_text)

    bullet_lines = extract_bullet_lines(latex_source)
    relevant_lines = choose_relevant_resume_lines(
        bullet_lines=bullet_lines,
        job_skills=detected_skills,
        max_lines=5
    )

    tailored_bullets = [
        rewrite_bullet_for_job(
            original_bullet=line,
            job_skills=detected_skills,
            missing_skills=missing_skills
        )
        for line in relevant_lines
    ]

    keyword_emphasis = []

    if matched_skills:
        keyword_emphasis.append(
            f"Keep and foreground these matched keywords: {', '.join(matched_skills[:8])}"
        )

    if missing_skills:
        keyword_emphasis.append(
            f"If truthful, strengthen visibility of these missing keywords: {', '.join(missing_skills[:8])}"
        )

    tailored_summary = generate_tailored_summary(
        matched_skills=matched_skills,
        missing_skills=missing_skills,
        overall_score=overall_score
    )

    return {
        "tailored_bullets_text": json.dumps(tailored_bullets),
        "keyword_emphasis_text": json.dumps(keyword_emphasis),
        "tailored_summary_text": tailored_summary
    }