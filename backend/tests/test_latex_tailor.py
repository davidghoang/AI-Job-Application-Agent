from app.latex_tailor import extract_resume_blocks, generate_tailored_latex


SAMPLE_LATEX = r"""
\documentclass{resume}
\begin{document}

\projectItem[
    title={Slack Automation Bot},
    duration={November 2025},
]
\begin{itemize}
    \item Built a Slack bot in Go.
    \item Added event logging.
\end{itemize}

\projectItem[
    title={Face App},
    duration={May 2025},
]
\begin{itemize}
    \item Built face recognition with Python.
\end{itemize}

\end{document}
"""


def test_extract_resume_blocks():
    blocks = extract_resume_blocks(SAMPLE_LATEX)

    assert len(blocks) == 2
    assert blocks[0].entry_label == "Slack Automation Bot"
    assert blocks[0].block_type == "project"
    assert len(blocks[0].bullets) == 2


def test_generate_tailored_latex_replaces_block_bullets():
    tailored = """
    {
      "Slack Automation Bot": [
        "Developed a Go-based Slack automation bot.",
        "Added asynchronous event logging."
      ]
    }
    """

    result = generate_tailored_latex(
        original_latex=SAMPLE_LATEX,
        tailored_bullets_text=tailored,
        tailored_summary_text="Test summary.",
        matched_skills_text='["go"]',
        detected_skills_text='["go"]',
        missing_skills_text="[]",
        job_title_text="Software Intern",
    )

    assert "Developed a Go-based Slack automation bot." in result
    assert "Added asynchronous event logging." in result
    assert "Built a Slack bot in Go." not in result
    assert "Built face recognition with Python." in result