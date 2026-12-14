
import re


# Map actual resume headings to section categories

SECTION_HEADINGS = {
    "skills": [
        "technical skills",
        "skills",
        "core competencies",
        "technical expertise",
    ],

    "projects": [
        "projects",
        "academic projects",
        "personal projects",
        "key projects",
    ],

    "experience": [
        "experience",
        "work experience",
        "professional experience",
        "internship experience",
    ],

    "summary": [
        "professional summary",
        "summary",
        "profile",
        "career objective",
    ],

    "education": [
        "education",
        "academic background",
    ],

    "certifications": [
        "certifications achievements",
        "certifications and achievements",
        "certifications",
        "achievements",
    ],

    "additional": [
        "additional information",
        "professional strengths",
        "languages",
    ],
}



def normalize_text(text):
    """Normalize text for reliable matching."""

    text = text.lower()

    text = text.replace("-", " ")
    text = text.replace("–", " ")
    text = text.replace("—", " ")
    text = text.replace("&", " and ")

    text = re.sub(r"\s+", " ", text)

    return text.strip()


def detect_heading(line, *, include_training=False):
    """Identify whether a line is a resume section heading."""

    normalized_line = normalize_text(line)

    # Remove trailing punctuation
    normalized_line = normalized_line.rstrip(" :.")
    if include_training and normalized_line in ("training", "courses", "professional training"):
        return "training"

    for section, headings in SECTION_HEADINGS.items():

        for heading in headings:

            if normalized_line == normalize_text(heading):
                return section

    return None



def detect_sections(resume_text, *, include_training=False):
    sections = {
        "skills": "",
        "projects": "",
        "experience": "",
        "summary": "",
        "education": "",
        "certifications": "",
        "additional": "",
    }

    current_section = "summary"

    for line in resume_text.splitlines():
        clean_line = line.strip()

        if not clean_line:
            continue

        detected_section = detect_heading(clean_line, include_training=include_training)

        if detected_section:
            current_section = detected_section
            sections.setdefault(current_section, "")
        else:
            sections[current_section] += "\n" + clean_line

    return sections



def contains_skill(text, skill):
    """Check whether a skill appears in a section."""

    normalized_text = normalize_text(text)
    normalized_skill = normalize_text(skill)

    pattern = (
        r"(?<![a-z0-9])"
        + re.escape(normalized_skill)
        + r"(?![a-z0-9])"
    )

    return bool(re.search(pattern, normalized_text))



def classify_skill_evidence(resume_text, skill):
    sections = detect_sections(resume_text)

    result = {
        "skill": skill,
        "skills_section": contains_skill(sections["skills"], skill),
        "project_evidence": contains_skill(sections["projects"], skill),
        "experience_evidence": contains_skill(sections["experience"], skill),
        "summary_evidence": contains_skill(sections["summary"], skill),
        "education_evidence": contains_skill(sections["education"], skill),
        "certification_evidence": contains_skill(sections["certifications"], skill),
        "additional_evidence": contains_skill(sections["additional"], skill),
    }

    result["evidence_count"] = sum(
        value for key, value in result.items()
        if key != "skill"
    )

    return result

