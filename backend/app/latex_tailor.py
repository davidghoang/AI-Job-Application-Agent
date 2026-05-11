# app/latex_tailor.py

"""
Utilities for generating a LaTeX-aware tailored resume draft.

This version supports:
- structured resume blocks like \\projectItem[...] and \\experienceItem[...]
- block-level LLM rewrites stored as a dictionary
- fallback global bullet replacement for simple resumes
"""

import json
import re
from dataclasses import dataclass
from typing import Optional


@dataclass
class ResumeBlock:
    start_index: int
    end_index: int
    header_line: str
    block_text: str
    bullets: list[str]
    block_type: str
    entry_label: str


def safe_json_loads(text: Optional[str]) -> list[str]:
    if not text:
        return []

    try:
        value = json.loads(text)
        if isinstance(value, list):
            return [str(item).strip() for item in value if str(item).strip()]
    except Exception:
        pass

    return []


def normalize_text(text: str) -> str:
    text = text.lower()
    text = re.sub(r"\s+", " ", text).strip()
    return text


def extract_between_braces(text: str, field_name: str) -> str:
    pattern = rf"{re.escape(field_name)}=\{{([^}}]+)\}}"
    match = re.search(pattern, text)
    if match:
        return match.group(1).strip()
    return ""


def extract_entry_label(header_text: str, block_type: str) -> str:
    if block_type == "project":
        title = extract_between_braces(header_text, "title")
        return title or "Untitled Project"

    company = extract_between_braces(header_text, "company")
    position = extract_between_braces(header_text, "position")

    if company and position:
        return f"{position} at {company}"
    if position:
        return position
    if company:
        return company

    return "Untitled Experience"


def extract_resume_blocks(latex_source: str) -> list[ResumeBlock]:
    lines = latex_source.splitlines()
    blocks: list[ResumeBlock] = []

    i = 0
    while i < len(lines):
        stripped = lines[i].strip()

        is_project = stripped.startswith(r"\projectItem[")
        is_experience = stripped.startswith(r"\experienceItem[")

        if not (is_project or is_experience):
            i += 1
            continue

        block_type = "project" if is_project else "experience"
        start_index = i

        header_lines = [lines[i]]
        j = i + 1

        while j < len(lines):
            header_lines.append(lines[j])
            if "]" in lines[j]:
                break
            j += 1

        header_text = "\n".join(header_lines)
        entry_label = extract_entry_label(header_text, block_type)

        k = j
        while k < len(lines) and r"\begin{itemize}" not in lines[k]:
            k += 1

        if k >= len(lines):
            block_text = "\n".join(lines[start_index:j + 1])
            blocks.append(
                ResumeBlock(
                    start_index=start_index,
                    end_index=j,
                    header_line=lines[start_index],
                    block_text=block_text,
                    bullets=[],
                    block_type=block_type,
                    entry_label=entry_label,
                )
            )
            i = j + 1
            continue

        m = k
        while m < len(lines) and r"\end{itemize}" not in lines[m]:
            m += 1

        end_index = m if m < len(lines) else k
        block_lines = lines[start_index:end_index + 1]
        block_text = "\n".join(block_lines)

        bullets = []
        for line in block_lines:
            line_stripped = line.strip()
            if line_stripped.startswith(r"\item "):
                bullets.append(line_stripped.replace(r"\item ", "", 1).strip())

        blocks.append(
            ResumeBlock(
                start_index=start_index,
                end_index=end_index,
                header_line=lines[start_index],
                block_text=block_text,
                bullets=bullets,
                block_type=block_type,
                entry_label=entry_label,
            )
        )

        i = end_index + 1

    return blocks


def score_entry_label(entry_label: str, detected_skills: list[str], job_title_text: str = "") -> int:
    label = normalize_text(entry_label)
    score = 0

    if job_title_text:
        job_title_norm = normalize_text(job_title_text)
        for token in job_title_norm.split():
            if len(token) >= 4 and token in label:
                score += 2

    for skill in detected_skills:
        s = normalize_text(skill)
        if s and s in label:
            score += 3

    keyword_boosts = [
        "automation", "bot", "api", "backend", "software",
        "machine learning", "predictor", "computer vision",
        "attendance", "routing", "system"
    ]

    for kw in keyword_boosts:
        if kw in label:
            score += 2

    return score


def score_block(
    block: ResumeBlock,
    detected_skills: list[str],
    matched_skills: list[str],
    job_title_text: str = ""
) -> int:
    text = normalize_text(block.block_text)
    score = 0

    score += score_entry_label(block.entry_label, detected_skills, job_title_text)

    for skill in detected_skills:
        s = normalize_text(skill)
        if s and s in text:
            score += 3

    for skill in matched_skills:
        s = normalize_text(skill)
        if s and s in text:
            score += 2

    if block.block_type == "project":
        score += 2

    action_keywords = [
        "built", "developed", "implemented", "designed",
        "automated", "trained", "engineered", "api", "model",
        "python", "sql", "react", "docker", "go", "java"
    ]

    for kw in action_keywords:
        if kw in text:
            score += 1

    return score


def choose_blocks_to_rewrite(
    blocks: list[ResumeBlock],
    detected_skills: list[str],
    matched_skills: list[str],
    job_title_text: str = "",
    max_blocks: int = 2
) -> list[ResumeBlock]:
    scored = [
        (score_block(block, detected_skills, matched_skills, job_title_text), block)
        for block in blocks
    ]

    scored.sort(key=lambda x: x[0], reverse=True)

    selected = [block for score, block in scored[:max_blocks] if score > 0]
    return selected


def rebuild_block_with_new_bullets(block: ResumeBlock, new_bullets: list[str]) -> str:
    block_lines = block.block_text.splitlines()
    rebuilt_lines = []
    bullet_index = 0

    for line in block_lines:
        stripped = line.strip()

        if stripped.startswith(r"\item ") and bullet_index < len(new_bullets):
            indent = line[: len(line) - len(line.lstrip())]
            rebuilt_lines.append(f"{indent}\\item {new_bullets[bullet_index]}")
            bullet_index += 1
        else:
            rebuilt_lines.append(line)

    return "\n".join(rebuilt_lines)


def inject_tailored_summary_comment(latex_text: str, tailored_summary: Optional[str]) -> str:
    if not tailored_summary:
        return latex_text

    return f"% AI tailored summary: {tailored_summary}\n" + latex_text


def fallback_global_bullet_replacement(
    original_latex: str,
    tailored_bullets: list[str],
    tailored_summary_text: Optional[str],
) -> str:
    lines = original_latex.splitlines()
    rebuilt_lines = []
    bullet_index = 0

    for line in lines:
        stripped = line.strip()

        if stripped.startswith(r"\item ") and bullet_index < len(tailored_bullets):
            indent = line[: len(line) - len(line.lstrip())]
            rebuilt_lines.append(f"{indent}\\item {tailored_bullets[bullet_index]}")
            bullet_index += 1
        else:
            rebuilt_lines.append(line)

    updated_latex = "\n".join(rebuilt_lines)
    return inject_tailored_summary_comment(updated_latex, tailored_summary_text)


def generate_tailored_latex(
    original_latex: str,
    tailored_bullets_text: Optional[str],
    tailored_summary_text: Optional[str],
    matched_skills_text: Optional[str] = None,
    detected_skills_text: Optional[str] = None,
    missing_skills_text: Optional[str] = None,
    job_title_text: Optional[str] = None,
) -> str:
    if not original_latex:
        return original_latex

    matched_skills = safe_json_loads(matched_skills_text)
    detected_skills = safe_json_loads(detected_skills_text)

    try:
        tailored_data = json.loads(tailored_bullets_text or "[]")
    except Exception:
        tailored_data = []

    if isinstance(tailored_data, dict):
        tailored_bullets_by_block = tailored_data
        tailored_bullets = []
    elif isinstance(tailored_data, list):
        tailored_bullets_by_block = {}
        tailored_bullets = [str(item).strip() for item in tailored_data if str(item).strip()]
    else:
        tailored_bullets_by_block = {}
        tailored_bullets = []

    print("DEBUG tailored data type =", type(tailored_data).__name__)
    print("DEBUG tailored flat bullets count =", len(tailored_bullets))
    print("DEBUG tailored block keys =", list(tailored_bullets_by_block.keys()))

    blocks = extract_resume_blocks(original_latex)

    print("DEBUG blocks:", len(blocks))
    for block in blocks:
        print("DEBUG block:", block.entry_label, block.block_type, len(block.bullets))

    if not blocks:
        print("DEBUG no blocks found, using fallback global bullet replacement")
        return fallback_global_bullet_replacement(
            original_latex=original_latex,
            tailored_bullets=tailored_bullets,
            tailored_summary_text=tailored_summary_text,
        )

    selected_blocks = choose_blocks_to_rewrite(
        blocks=blocks,
        detected_skills=detected_skills,
        matched_skills=matched_skills,
        job_title_text=job_title_text or "",
        max_blocks=2,
    )

    print("DEBUG selected blocks count =", len(selected_blocks))
    for block in selected_blocks:
        print("DEBUG selected block:", block.entry_label, block.start_index, block.end_index)

    if not selected_blocks:
        print("DEBUG no selected blocks, using fallback global bullet replacement")
        return fallback_global_bullet_replacement(
            original_latex=original_latex,
            tailored_bullets=tailored_bullets,
            tailored_summary_text=tailored_summary_text,
        )

    block_replacements: dict[tuple[int, int], str] = {}
    tailored_index = 0

    for block in selected_blocks:
        if not block.bullets:
            continue

        if block.entry_label in tailored_bullets_by_block:
            new_bullets = tailored_bullets_by_block[block.entry_label]
        else:
            new_bullets = []

        if not new_bullets:
            for original_bullet in block.bullets:
                if tailored_index < len(tailored_bullets):
                    new_bullets.append(tailored_bullets[tailored_index])
                    tailored_index += 1
                else:
                    new_bullets.append(original_bullet)

        replacement_text = rebuild_block_with_new_bullets(
            block=block,
            new_bullets=new_bullets,
        )

        block_replacements[(block.start_index, block.end_index)] = replacement_text

    if not block_replacements:
        print("DEBUG no block replacements created, using fallback global bullet replacement")
        return fallback_global_bullet_replacement(
            original_latex=original_latex,
            tailored_bullets=tailored_bullets,
            tailored_summary_text=tailored_summary_text,
        )

    lines = original_latex.splitlines()
    rebuilt_parts = []
    i = 0

    while i < len(lines):
        replacement_found = False

        for (start_idx, end_idx), replacement_text in block_replacements.items():
            if i == start_idx:
                rebuilt_parts.append(replacement_text)
                i = end_idx + 1
                replacement_found = True
                break

        if not replacement_found:
            rebuilt_parts.append(lines[i])
            i += 1

    updated_latex = "\n".join(rebuilt_parts)
    return inject_tailored_summary_comment(updated_latex, tailored_summary_text)