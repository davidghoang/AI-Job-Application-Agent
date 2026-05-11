# app/cover_letter.py

"""
Utilities for generating cover letter drafts
from saved profile/job/application data.
"""

import json
import re
from typing import Optional


def safe_json_loads(text: Optional[str]) -> list[str]:
    """
    Safely load a JSON list stored as text.
    """
    if not text:
        return []

    try:
        parsed = json.loads(text)
        if isinstance(parsed, list):
            return [str(x).strip() for x in parsed if str(x).strip()]
    except Exception:
        pass

    return []


def latex_escape_text(text: str) -> str:
    """
    Escape common LaTeX-breaking characters.
    """
    replacements = {
        "\\": r"\textbackslash{}",
        "&": r"\&",
        "%": r"\%",
        "$": r"\$",
        "#": r"\#",
        "_": r"\_",
        "{": r"\{",
        "}": r"\}",
    }

    escaped = text
    for old, new in replacements.items():
        escaped = escaped.replace(old, new)

    return escaped


def extract_first_sentence(text: Optional[str], fallback: str) -> str:
    """
    Take the first sentence from a text block if available.
    """
    if not text:
        return fallback

    cleaned = re.sub(r"\s+", " ", text).strip()
    if not cleaned:
        return fallback

    parts = re.split(r"(?<=[.!?])\s+", cleaned)
    if parts and parts[0]:
        return parts[0].strip()

    return fallback


def generate_cover_letter_text(
    full_name: str,
    profile_summary: Optional[str],
    target_roles: Optional[str],
    job_title: Optional[str],
    company: Optional[str],
    location: Optional[str],
    matched_skills_text: Optional[str],
    strengths_text: Optional[str],
    suggestions_text: Optional[str],
    tailored_summary_text: Optional[str],
    overall_score: float,
) -> str:
    """
    Generate a simple, professional cover letter draft.
    """

    job_title = job_title or "this role"
    company = company or "your company"
    location_phrase = f" in {location}" if location else ""

    matched_skills = safe_json_loads(matched_skills_text)
    strengths = safe_json_loads(strengths_text)
    suggestions = safe_json_loads(suggestions_text)

    intro_strength = ", ".join(matched_skills[:4]) if matched_skills else "software development and problem-solving"
    strength_sentence = strengths[0] if strengths else "My background aligns well with several of the role's core requirements."
    suggestion_sentence = suggestions[0] if suggestions else "I would tailor my application materials to emphasize the most relevant experience for this opportunity."

    summary_line = extract_first_sentence(
        profile_summary,
        "I am excited to apply my background to opportunities where I can contribute strong technical and analytical skills."
    )

    tailoring_line = tailored_summary_text or "I believe my experience can be positioned effectively for this opportunity."

    paragraph_1 = (
        f"Dear Hiring Manager,\n\n"
        f"I am writing to apply for the {job_title} position at {company}{location_phrase}. "
        f"With experience spanning {intro_strength}, I am excited about the opportunity to contribute to your team. "
        f"{summary_line}"
    )

    paragraph_2 = (
        f"My background includes experience that connects directly to this opportunity. "
        f"{strength_sentence} "
        f"Across my projects and prior work, I have built technical solutions, worked with data, and adapted quickly to new tools and problem settings."
    )

    paragraph_3 = (
        f"I am particularly interested in this role because it aligns with the kind of work I want to continue building toward. "
        f"{tailoring_line} "
        f"{suggestion_sentence}"
    )

    paragraph_4 = (
        f"Thank you for your time and consideration. I would welcome the opportunity to discuss how my background and interests align with the needs of {company}. "
        f"\n\nSincerely,\n{full_name}"
    )

    return "\n\n".join([paragraph_1, paragraph_2, paragraph_3, paragraph_4])


def generate_cover_letter_latex(cover_letter_text: str) -> str:
    """
    Convert plain text cover letter into a simple compilable LaTeX document.
    """
    escaped = latex_escape_text(cover_letter_text)
    escaped = escaped.replace("\n\n", "\n\n\\par\n\n")

    latex_doc = (
        "\\documentclass[11pt]{article}\n"
        "\\usepackage[margin=1in]{geometry}\n"
        "\\usepackage[T1]{fontenc}\n"
        "\\usepackage{lmodern}\n"
        "\\begin{document}\n\n"
        f"{escaped}\n\n"
        "\\end{document}\n"
    )

    return latex_doc