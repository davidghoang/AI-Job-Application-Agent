# app/screening.py

"""
Utilities for generating screening answer drafts
for job applications.
"""

import json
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


def build_interest_answer(
    job_title: Optional[str],
    company: Optional[str],
    matched_skills_text: Optional[str],
    tailored_summary_text: Optional[str]
) -> str:
    """
    Draft answer for 'Why are you interested in this role?'
    """
    job_title = job_title or "this role"
    company = company or "your company"
    matched_skills = safe_json_loads(matched_skills_text)

    skill_phrase = ", ".join(matched_skills[:4]) if matched_skills else "software development and technical problem-solving"

    base = (
        f"I am interested in the {job_title} role at {company} because it aligns well with my background "
        f"and the type of work I want to continue building toward. I am particularly interested in opportunities "
        f"where I can apply and grow skills in {skill_phrase} while contributing to meaningful technical projects."
    )

    if tailored_summary_text:
        base += f" More specifically, {tailored_summary_text}"

    return base


def build_fit_answer(
    matched_skills_text: Optional[str],
    strengths_text: Optional[str],
    overall_score: float
) -> str:
    """
    Draft answer for 'Why are you a good fit?'
    """
    matched_skills = safe_json_loads(matched_skills_text)
    strengths = safe_json_loads(strengths_text)

    skill_phrase = ", ".join(matched_skills[:5]) if matched_skills else "technical and analytical work"

    answer = (
        f"I believe I am a strong fit because my experience already overlaps with several of the role's core needs, "
        f"including {skill_phrase}. Through past projects and technical work, I have built practical experience in "
        f"developing solutions, working with data, and adapting quickly to new tools and problem settings."
    )

    if strengths:
        answer += f" One of my main strengths is that {strengths[0][0].lower() + strengths[0][1:]}" if strengths[0] else ""

    if overall_score >= 75:
        answer += " Overall, my background already aligns quite closely with this role."
    elif overall_score >= 60:
        answer += " Overall, I believe my background is reasonably aligned, with room for targeted tailoring."
    else:
        answer += " Overall, I believe I can contribute meaningfully, though I would continue refining how I present the most relevant experience."

    return answer


def build_experience_answer(
    matched_skills_text: Optional[str],
    missing_skills_text: Optional[str]
) -> str:
    """
    Draft answer for 'Describe your relevant experience.'
    """
    matched_skills = safe_json_loads(matched_skills_text)
    missing_skills = safe_json_loads(missing_skills_text)

    matched_phrase = ", ".join(matched_skills[:5]) if matched_skills else "technical project work"

    answer = (
        f"My relevant experience comes from a combination of academic, project, and technical work where I have used "
        f"skills such as {matched_phrase}. In these settings, I have worked on building software, solving technical problems, "
        f"and translating ideas into practical deliverables."
    )

    if missing_skills:
        answer += (
            f" While some areas such as {', '.join(missing_skills[:3])} may not always be stated explicitly in the same wording, "
            f"I would highlight related transferable work where appropriate and truthful."
        )

    return answer


def build_work_auth_answer(work_authorization: Optional[str]) -> str:
    """
    Draft answer for work authorization.
    """
    if work_authorization and work_authorization.strip():
        return work_authorization.strip()

    return "I would confirm my work authorization details directly based on the role's location and requirements."


def generate_screening_answers(
    full_name: str,
    work_authorization: Optional[str],
    job_title: Optional[str],
    company: Optional[str],
    matched_skills_text: Optional[str],
    missing_skills_text: Optional[str],
    strengths_text: Optional[str],
    tailored_summary_text: Optional[str],
    overall_score: float
) -> str:
    """
    Generate a JSON string of common screening-answer drafts.
    """

    answers = [
        {
            "question": "Why are you interested in this role?",
            "draft_answer": build_interest_answer(
                job_title=job_title,
                company=company,
                matched_skills_text=matched_skills_text,
                tailored_summary_text=tailored_summary_text
            )
        },
        {
            "question": "Why do you think you are a good fit for this role?",
            "draft_answer": build_fit_answer(
                matched_skills_text=matched_skills_text,
                strengths_text=strengths_text,
                overall_score=overall_score
            )
        },
        {
            "question": "Describe your relevant experience.",
            "draft_answer": build_experience_answer(
                matched_skills_text=matched_skills_text,
                missing_skills_text=missing_skills_text
            )
        },
        {
            "question": "Are you authorized to work in this location?",
            "draft_answer": build_work_auth_answer(
                work_authorization=work_authorization
            )
        }
    ]

    return json.dumps(answers, indent=2)