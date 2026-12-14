
import re

if __package__:
    from .evidence_classifier import detect_sections, normalize_text
else:  # Direct script execution
    from evidence_classifier import detect_sections, normalize_text




def split_into_sentences(text):
    text = text.replace("•", "\n")

    lines = text.splitlines()
    merged_lines = []
    current_line = ""

    for line in lines:
        line = line.strip()

        if not line:
            continue

        if not current_line:
            current_line = line

        # Join a line if it continues a sentence
        elif current_line.endswith("-"):
            current_line = current_line[:-1] + line

        elif line[0].islower():
            current_line += " " + line

        else:
            merged_lines.append(current_line)
            current_line = line

    if current_line:
        merged_lines.append(current_line)

    results = []

    for line in merged_lines:
        parts = re.split(r"(?<=[.!?])\s+", line)

        for part in parts:
            part = part.strip()

            if part:
                results.append(part)

    return results




def find_skill_evidence(resume_text, skill):
    """
    Return specific evidence statements containing a skill.
    """

    normalized_skill = normalize_text(skill)

    pattern = (
        r"(?<![a-z0-9])"
        + re.escape(normalized_skill)
        + r"(?![a-z0-9])"
    )

    sections = detect_sections(resume_text)

    evidence_results = []

    for section_name, section_text in sections.items():

        sentences = split_into_sentences(section_text)

        for sentence in sentences:

            normalized_sentence = normalize_text(sentence)

            if re.search(pattern, normalized_sentence):

                evidence_results.append({
                    "section": section_name,
                    "evidence": sentence
                })

    return evidence_results
