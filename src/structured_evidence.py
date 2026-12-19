import re

if __package__:
    from .evidence_classifier import detect_sections, detect_heading
    from .evidence_extraction import split_into_sentences
    from .evidence_attribution import parse_project_and_experience
    from .text_cleaning import clean_text
else:  # Direct script execution
    from evidence_classifier import detect_sections, detect_heading
    from evidence_extraction import split_into_sentences
    from evidence_attribution import parse_project_and_experience
    from text_cleaning import clean_text


# --------------------------------------------------
# IDENTIFY NON-PROFESSIONAL HEADER INFORMATION
# --------------------------------------------------

EMAIL_PATTERN = re.compile(
    r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"
)

PHONE_PATTERN = re.compile(
    r"(?<!\w)(?:\+?\d[\d\s().-]{8,}\d)(?!\w)"
)

URL_PATTERN = re.compile(
    r"(?:https?://|www\.|linkedin\.com/)\S*",
    re.IGNORECASE
)


def is_header_or_contact_information(sentence):

    text = sentence.strip()

    # Remove contact information
    if EMAIL_PATTERN.search(text):
        return True

    if PHONE_PATTERN.search(text):
        return True

    if URL_PATTERN.search(text):
        return True

    # Skip short, all-uppercase name/header lines
    if (
        text.isupper()
        and len(text.split()) <= 5
        and any(char.isalpha() for char in text)
    ):
        return True

    # Skip short resume taglines such as:
    # Computer Science Graduate | AI/ML Engineer
    if "|" in text and len(text.split()) <= 10:
        return True

    return False


# --------------------------------------------------
# STRUCTURED EVIDENCE EXTRACTION
# --------------------------------------------------

def continues(section, previous, line):
    if section in ("education", "summary"):
        return bool(re.search(r"\b(?:in|with|of|and|for|using)$", previous, re.I))
    if section != "skills":
        return False
    return (previous.endswith(",")
            or bool(re.match(r"^\([A-Z]{2,8}\)(?:,|$)", line))
            or bool(re.search(r"(?:Data (?:Manipulation|Analysis|Processing)|API Validation|"
                              r"\([A-Z]{2,8}\) Architecture|Machine Learning)\b",
                              previous.split()[-1] + " " + line.split()[0], re.I)))


def reconstruct_lines(text):
    section = ""
    lines = []
    for raw in text.splitlines():
        line = raw.strip()
        if re.fullmatch(r"page \d+ (?:of|/) \d+", line, re.I):
            continue
        heading = detect_heading(line, include_training=True)
        if heading:
            section = heading
        elif (lines and lines[-1] and line and continues(section, lines[-1], line)
              and not re.match(r"[-*\u2022]|[^,]{1,40}:", line)
              and not any(p.search(line) for p in (EMAIL_PATTERN, PHONE_PATTERN, URL_PATTERN))):
            lines[-1] += " " + line
            continue
        lines.append(line)
    return "\n".join(lines)


def extract_structured_evidence(resume_text, *, include_short=False):

    if include_short:
        resume_text = reconstruct_lines(resume_text)
    sections = detect_sections(resume_text, include_training=include_short)

    # Parse project and experience records once
    attributed_records = parse_project_and_experience(resume_text, include_training=include_short)

    structured_evidence = []

    for section_name, section_text in sections.items():

        if not section_text.strip():
            continue

        # --------------------------------------------------
        # PROJECT AND EXPERIENCE EVIDENCE
        # --------------------------------------------------

        if section_name in ["projects", "experience"]:

            expected_type = (
                "PROJECT"
                if section_name == "projects"
                else "EXPERIENCE"
            )

            relevant_records = [
                record
                for record in attributed_records
                if record["type"] == expected_type
            ]

            for record in relevant_records:

                sentences = [sentence for bullet in record["content"].splitlines()
                             for sentence in split_into_sentences(bullet)]

                for sentence in sentences:

                    sentence = sentence.strip()

                    if not include_short and len(sentence.split()) < 3:
                        continue

                    if include_short and any(p.search(sentence) for p in (EMAIL_PATTERN, PHONE_PATTERN, URL_PATTERN)):
                        continue
                    structured_evidence.append({
                        "section": section_name,
                        "evidence": sentence,
                        "source_title": record["title"],
                        "source_type": record["type"]
                    })

        # --------------------------------------------------
        # OTHER RESUME SECTIONS
        # --------------------------------------------------

        else:

            sentences = split_into_sentences(section_text)

            for sentence in sentences:

                sentence = sentence.strip()

                if (not include_short or section_name == "summary") and len(sentence.split()) < 3:
                    continue

                if include_short and any(pattern.search(sentence) for pattern in (EMAIL_PATTERN, PHONE_PATTERN, URL_PATTERN)):
                    continue
                # Header/contact filtering applies to summary
                if section_name == "summary":

                    if is_header_or_contact_information(sentence):
                        continue

                structured_evidence.append({
                    "section": section_name,
                    "evidence": sentence,
                    "source_title": None,
                    "source_type": None
                })

    return structured_evidence


# --------------------------------------------------
# TEST STRUCTURED EVIDENCE EXTRACTION
# --------------------------------------------------

if __name__ == "__main__":

    from extract_text import extract_text

    resume_path = "data/sample_resumes/ai_ml.pdf"

    raw_resume_text = extract_text(resume_path)

    resume_text = clean_text(raw_resume_text)

    results = extract_structured_evidence(resume_text)

    print("\n===== STRUCTURED RESUME EVIDENCE =====")

    for index, item in enumerate(results, start=1):

        print("\n" + "=" * 60)
        print(f"EVIDENCE ID: {index}")
        print("=" * 60)

        print("Section:", item["section"])

        if item["source_title"]:
            print("Source Type:", item["source_type"])
            print("Source Title:", item["source_title"])

        print("Evidence:", item["evidence"])

    print("\nTotal structured evidence records:", len(results))
