# app/job_parser.py

"""
Basic parsing utilities for turning job posting text into structured fields.
"""

import json
import re
from typing import Any


COMMON_SKILLS = [
    "Python", "SQL", "React", "FastAPI", "Java", "C++", "C", "Go",
    "JavaScript", "TypeScript", "PostgreSQL", "MySQL", "Docker",
    "Kubernetes", "AWS", "GCP", "Azure", "Git", "Linux", "Pandas",
    "NumPy", "scikit-learn", "PyTorch", "TensorFlow", "Machine Learning",
    "Data Analysis", "Excel", "Tableau", "Power BI", "HTML", "CSS",
    "Node.js", "Django", "Flask", "REST API", "APIs"
]


def split_sentences(text: str) -> list[str]:
    """
    Very basic sentence splitting.
    """
    if not text:
        return []

    parts = re.split(r"[.\n]+", text)
    return [p.strip() for p in parts if p.strip()]


def extract_title(text: str) -> str | None:
    """
    Try to infer the title from the first line or first sentence.
    """
    if not text:
        return None

    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if lines:
        first_line = lines[0]
        if len(first_line) <= 120:
            return first_line

    sentences = split_sentences(text)
    if sentences:
        return sentences[0][:120]

    return None


def extract_company(text: str) -> str | None:
    """
    Very simple pattern-based company extraction.
    Looks for 'at X' patterns.
    """
    if not text:
        return None

    match = re.search(r"\bat\s+([A-Z][A-Za-z0-9&,\-\. ]+)", text)
    if match:
        return match.group(1).strip()

    return None


def extract_location(text: str) -> str | None:
    """
    Simple pattern-based location extraction.
    Looks for 'Location: ...'
    """
    if not text:
        return None

    match = re.search(r"Location:\s*(.+)", text, re.IGNORECASE)
    if match:
        location = match.group(1).strip()
        location = location.split("\n")[0].strip()
        return location

    return None


def extract_requirements(text: str) -> list[str]:
    """
    Look for requirement-style sentences.
    """
    results = []

    for sentence in split_sentences(text):
        lowered = sentence.lower()
        if any(keyword in lowered for keyword in [
            "requirements", "required", "must have", "qualifications", "you have"
        ]):
            results.append(sentence)

    return results


def extract_responsibilities(text: str) -> list[str]:
    """
    Look for responsibility-style sentences.
    """
    results = []

    for sentence in split_sentences(text):
        lowered = sentence.lower()
        if any(keyword in lowered for keyword in [
            "responsibilities", "you will", "what you'll do", "what you will do",
            "duties", "role includes", "include"
        ]):
            results.append(sentence)

    return results


def extract_skills(text: str) -> list[str]:
    """
    Detect common skills using whole-word matching
    to avoid false positives like detecting 'C' inside 'collaborate'.
    """

    found = []

    lower_text = text.lower()

    for skill in COMMON_SKILLS:
        skill_lower = skill.lower()
        escaped_skill = re.escape(skill_lower)
        pattern = rf"\b{escaped_skill}\b"

        if re.search(pattern, lower_text):
            found.append(skill)

    return sorted(set(found))


def parse_job_text(job_text: str) -> dict[str, Any]:
    """
    Convert raw job text into a structured dictionary.
    """
    title = extract_title(job_text)
    company = extract_company(job_text)
    location = extract_location(job_text)
    requirements = extract_requirements(job_text)
    responsibilities = extract_responsibilities(job_text)
    detected_skills = extract_skills(job_text)

    return {
        "title": title,
        "company": company,
        "location": location,
        "requirements_text": json.dumps(requirements),
        "responsibilities_text": json.dumps(responsibilities),
        "detected_skills_text": json.dumps(detected_skills),
    }