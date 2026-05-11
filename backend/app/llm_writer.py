# app/llm_writer.py

import json
import requests
from typing import Optional


OLLAMA_URL = "http://localhost:11434/api/generate"
OLLAMA_MODEL = "llama3.2"


def safe_json_loads(text: Optional[str]) -> list[str]:
    if not text:
        return []

    try:
        parsed = json.loads(text)
        if isinstance(parsed, list):
            return [str(x).strip() for x in parsed if str(x).strip()]
    except Exception:
        pass

    return []


def extract_json_from_text(text: str) -> dict:
    """
    Extract the first valid JSON object from model output.
    Handles cases where the model adds extra text before/after JSON.
    """
    cleaned = text.strip()

    cleaned = cleaned.replace("```json", "").replace("```", "").strip()

    # First try direct JSON parse
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        pass

    # Then try extracting from first { to last }
    start = cleaned.find("{")
    end = cleaned.rfind("}")

    if start != -1 and end != -1 and end > start:
        json_part = cleaned[start:end + 1]

        try:
            return json.loads(json_part)
        except json.JSONDecodeError as e:
            return {
                "error": "Could not parse extracted JSON",
                "raw_output": text,
                "json_part": json_part,
                "parse_error": str(e),
            }

    return {
        "error": "Could not find JSON object in model output",
        "raw_output": text,
    }


def call_llm_json(prompt: str) -> dict:
    response = requests.post(
        OLLAMA_URL,
        json={
            "model": OLLAMA_MODEL,
            "prompt": prompt,
            "stream": False
        }
    )

    if response.status_code != 200:
        return {
            "error": "Ollama request failed",
            "raw_output": response.text
        }

    result = response.json()
    text = result.get("response", "")

    return extract_json_from_text(text)


def generate_llm_tailored_bullets(
    original_bullets: list[str],
    job_text: str,
    matched_skills_text: Optional[str],
    missing_skills_text: Optional[str],
) -> list[str]:

    matched_skills = safe_json_loads(matched_skills_text)
    missing_skills = safe_json_loads(missing_skills_text)

    prompt = f"""
You are an expert resume editor.

Rewrite each resume bullet to better match the job posting.

Rules:
- Do NOT invent facts, metrics, tools, employers, dates, or outcomes.
- Keep the original meaning truthful.
- Make each bullet stronger, more specific, and more recruiter-friendly.
- Use job-relevant wording where it fits naturally.
- Do not include phrases like "Consider rewording".
- Do not explain your edits.
- Return exactly the same number of bullets as the input.
- Return ONLY valid JSON in this exact shape:
- Each rewritten bullet must be meaningfully different from the original while staying truthful.
- Do not simply copy the original bullet.

{{
  "bullets": ["...", "..."]
}}

Original bullets:
{json.dumps(original_bullets, indent=2)}

Job posting:
{job_text}

Matched skills:
{matched_skills}

Missing or weakly visible skills:
{missing_skills}
"""
    result = call_llm_json(prompt)
    bullets = result.get("bullets", [])

    if isinstance(bullets, list) and bullets:
        cleaned = [str(b).strip() for b in bullets if str(b).strip()]

        # If model returned something useful, use it
        if cleaned and cleaned != original_bullets:
            return cleaned

    # fallback: return original bullets only if LLM failed
    return original_bullets


def generate_llm_cover_letter(
    full_name: str,
    profile_context: str,
    job_title: Optional[str],
    company: Optional[str],
    job_text: str,
    matched_skills_text: Optional[str],
) -> dict:

    matched_skills = safe_json_loads(matched_skills_text)

    prompt = f"""
Write a concise professional cover letter.

Return ONLY valid JSON:

{{
  "cover_letter_text": "..."
}}

Candidate:
{full_name}

Profile:
{profile_context}

Job title:
{job_title}

Company:
{company}

Matched skills:
{matched_skills}

Job:
{job_text}
"""

    return call_llm_json(prompt)


def generate_llm_screening_answers(
    profile_context: str,
    job_title: Optional[str],
    company: Optional[str],
    job_text: str,
    matched_skills_text: Optional[str],
    missing_skills_text: Optional[str],
) -> dict:

    matched_skills = safe_json_loads(matched_skills_text)
    missing_skills = safe_json_loads(missing_skills_text)

    prompt = f"""
Generate realistic screening question answers.

Rules:
- Do NOT invent facts.
- Sound natural and human.
- Be concise but professional.
- Avoid repeating the same phrases.
- Do not mention “matched skills” or “tailored summary.”
- Return ONLY valid JSON:
- Do not say the candidate has used FastAPI, Docker, or any tool unless it appears in the candidate profile or resume context.
{{
  "answers": [
    {{
      "question": "...",
      "draft_answer": "..."
    }}
  ]
}}

Candidate profile:
{profile_context}

Job title:
{job_title}

Company:
{company}

Job posting:
{job_text}

Matched skills:
{matched_skills}

Missing skills:
{missing_skills}
"""

    return call_llm_json(prompt)

def generate_llm_tailored_block(
    entry_label: str,
    original_bullets: list[str],
    job_text: str,
    matched_skills_text: Optional[str],
    missing_skills_text: Optional[str],
) -> list[str]:
    """
    Use Ollama to rewrite bullets for ONE resume entry only.
    This prevents mixing details across different projects.
    """
    matched_skills = safe_json_loads(matched_skills_text)
    missing_skills = safe_json_loads(missing_skills_text)

    prompt = f"""
You are rewriting resume bullets for ONE resume entry.

Entry title:
{entry_label}

Rules:
- Rewrite ONLY these bullets.
- Do NOT use details from other projects.
- Do NOT invent tools, metrics, dates, employers, or outcomes.
- Do NOT mention a tool unless it appears in the original bullets.
- Keep the same number of bullets.
- Make each bullet stronger and more aligned with the job.
- Return ONLY valid JSON:

{{
  "bullets": ["...", "..."]
}}

Original bullets:
{json.dumps(original_bullets, indent=2)}

Job posting:
{job_text}

Matched skills:
{matched_skills}

Missing or weakly visible skills:
{missing_skills}
"""

    result = call_llm_json(prompt)

    bullets = result.get("bullets", [])

    if isinstance(bullets, list) and len(bullets) == len(original_bullets):
        return [str(b).strip() for b in bullets if str(b).strip()]

    return original_bullets