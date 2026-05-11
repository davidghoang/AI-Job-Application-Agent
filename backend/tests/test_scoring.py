from app.scoring import compute_fit_score


def test_compute_fit_score_matches_skills():
    result = compute_fit_score(
        profile_skills="Python, SQL, Docker",
        resume_latex="Built APIs using Python and Docker.",
        detected_skills_text='["python", "sql", "docker", "react"]',
        requirements_text='["Python", "Docker"]',
        responsibilities_text='["Build APIs"]',
        job_text="Software job requiring Python, SQL, Docker, React."
    )

    assert result["overall_score"] > 0
    assert "python" in result["matched_skills_text"]
    assert "react" in result["missing_skills_text"]