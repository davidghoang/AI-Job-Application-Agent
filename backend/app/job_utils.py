# app/job_utils.py

"""
Utility functions for handling job posting text extraction and normalization.
"""

import re
from typing import Optional

import requests
from bs4 import BeautifulSoup


def fetch_url_text(url: str, timeout: int = 10) -> str:
    """
    Download a webpage and extract readable text.

    This is a basic first version.
    It works best on normal server-rendered pages.

    It may fail on:
    - heavily JavaScript-driven job boards
    - sites that block automated requests
    - pages that require login
    """

    # Use a browser-like User-Agent because some websites reject
    # requests that look too obviously like bots/scripts.
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/124.0.0.0 Safari/537.36"
        )
    }

    response = requests.get(url, headers=headers, timeout=timeout)
    response.raise_for_status()

    html = response.text
    soup = BeautifulSoup(html, "html.parser")

    # Remove elements that are almost never useful for job text
    for tag in soup(["script", "style", "noscript", "svg", "img", "footer", "nav"]):
        tag.decompose()

    # Extract visible text
    text = soup.get_text(separator="\n")

    # Normalize whitespace
    text = normalize_job_text(text)

    return text


def normalize_job_text(text: str) -> str:
    """
    Clean up raw extracted or pasted job text.

    This helps make the text more consistent before saving it.
    """
    if not text:
        return ""

    # Convert Windows/Mac line endings to Unix style
    text = text.replace("\r\n", "\n").replace("\r", "\n")

    # Remove repeated spaces/tabs
    text = re.sub(r"[ \t]+", " ", text)

    # Collapse too many blank lines
    text = re.sub(r"\n{3,}", "\n\n", text)

    # Trim leading/trailing whitespace
    text = text.strip()

    return text


def choose_best_job_text(
    extracted_text: Optional[str],
    raw_text: Optional[str]
) -> str:
    """
    Decide which job text to store.

    Priority:
    1. extracted URL text if it looks usable
    2. manually pasted text if available
    3. otherwise return empty string
    """

    if extracted_text and len(extracted_text.strip()) >= 100:
        return normalize_job_text(extracted_text)

    if raw_text and raw_text.strip():
        return normalize_job_text(raw_text)

    return ""