import re

if __package__:
    from .extract_text import extract_text
    from .text_cleaning import clean_text
    from .skill_extraction import extract_skills
else:  # Direct script execution
    from extract_text import extract_text
    from text_cleaning import clean_text
    from skill_extraction import extract_skills


job_path = "data/sample_job_descriptions/sample_job.txt"


def extract_requirements(job_text):
    """
    Categorize detected skills as required, preferred, or unspecified.

    If the job description has no clear priority headings,
    detected skills are categorized as unspecified.
    """

    text = clean_text(job_text)

    required_skills = []
    preferred_skills = []
    unspecified_skills = []

    # Recognize common variations of section headings.
    required_pattern = (
        r"(?:required|requirements|must[- ]have|essential)"
        r"(?:\s+(?:skills|qualifications|requirements))?\s*:"
    )

    preferred_pattern = (
        r"(?:preferred|desired|nice[- ]to[- ]have|"
        r"good[- ]to[- ]have)"
        r"(?:\s+(?:skills|qualifications))?\s*:"
    )

    required_match = re.search(
        required_pattern,
        text,
        flags=re.IGNORECASE,
    )

    preferred_match = re.search(
        preferred_pattern,
        text,
        flags=re.IGNORECASE,
    )

    # If neither heading exists, do not assume priority.
    if not required_match and not preferred_match:
        unspecified_skills = extract_skills(text)

    else:
        # Extract the required section, if present.
        if required_match:
            start = required_match.end()

            # Stop at the preferred section if it comes after required.
            if preferred_match and preferred_match.start() > start:
                end = preferred_match.start()
            else:
                end = len(text)

            required_section = text[start:end]
            required_skills = extract_skills(required_section)

        # Extract the preferred section, if present.
        if preferred_match:
            preferred_section = text[preferred_match.end():]
            preferred_skills = extract_skills(preferred_section)

    # Remove duplicates while preserving order.
    required_skills = list(dict.fromkeys(required_skills))
    preferred_skills = list(dict.fromkeys(preferred_skills))
    unspecified_skills = list(dict.fromkeys(unspecified_skills))

    return required_skills, preferred_skills, unspecified_skills


if __name__ == "__main__":
    job_text = extract_text(job_path)

    required, preferred, unspecified = extract_requirements(job_text)

    print("===== REQUIRED SKILLS =====")
    for skill in required:
        print("-", skill)

    print("\n===== PREFERRED SKILLS =====")
    for skill in preferred:
        print("-", skill)

    print("\n===== UNSPECIFIED-PRIORITY SKILLS =====")
    for skill in unspecified:
        print("-", skill)