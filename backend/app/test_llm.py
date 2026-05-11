from app.llm_writer import generate_llm_tailored_bullets

original_bullets = [
    "Built an interactive Slack bot in Go that automates workflows.",
    "Developed a machine learning model to predict match outcomes."
]

job_text = """
We are hiring a backend software engineer with experience in APIs,
Python, data analysis, and cloud systems.
"""

result = generate_llm_tailored_bullets(
    original_bullets=original_bullets,
    job_text=job_text,
    matched_skills_text='["Python"]',
    missing_skills_text='["APIs", "Cloud"]'
)

print(result)