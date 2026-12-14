import re


SKILL_LIST = [
    "python",
    "sql",
    "machine learning",
    "deep learning",
    "pandas",
    "numpy",
    "tableau",
    "power bi",
    "excel",
    "data analysis",
    "data cleaning",
    "exploratory data analysis",
    "communication",
    "problem solving",
    "data visualization",
]


def extract_skills(text):
    """
    Find skills from a curated list.
    Returns the skills found in the text.
    """
    text_lower = text.lower()
    text_lower = text_lower.replace("-", " ")
    text_lower = text_lower.replace("–", " ")
    text_lower = text_lower.replace("—", " ")
    found_skills = []

    for skill in SKILL_LIST:
        pattern = r"\b" + re.escape(skill) + r"\b"

        if re.search(pattern, text_lower):
            found_skills.append(skill)

    return found_skills


if __name__ == "__main__":
    from extract_text import extract_text
    from text_cleaning import clean_text

    resume_path = "data/sample_resumes/ai_ml.pdf"

    resume_text = extract_text(resume_path)
    cleaned_resume = clean_text(resume_text)

    skills = extract_skills(cleaned_resume)

    print("===== SKILLS FOUND IN RESUME =====")
    for skill in skills:
        print("-", skill)