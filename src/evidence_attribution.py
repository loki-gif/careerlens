
import re

if __package__:
    from .evidence_classifier import detect_heading, normalize_text
    from .evidence_extraction import split_into_sentences
else:  # Direct script execution
    from evidence_classifier import detect_heading, normalize_text
    from evidence_extraction import split_into_sentences


# --------------------------------------------------
# BULLET DETECTION
# --------------------------------------------------

BULLET_PATTERN = re.compile(r"^\s*[•●▪◦‣*-]\s*")


def is_bullet_line(line):
    return bool(BULLET_PATTERN.match(line))


def remove_bullet(line):
    return BULLET_PATTERN.sub("", line).strip()


# --------------------------------------------------
# PARSE PROJECT AND EXPERIENCE RECORDS
# --------------------------------------------------

def subtitle(line):
    return re.fullmatch(r"(?:(?:[\w& ]{1,60} )?hackathon(?:\s*[-\u2013\u2014]\s*\w+ \d{4})?|"
                        r"(?:internship|(?:[A-Z]{2,12} )?final(?: year)?) project)", line, re.I)


def parse_project_and_experience(resume_text, *, include_training=False):

    records = []

    current_section = None
    current_record = None
    previous_was_bullet = False

    lines = resume_text.splitlines()
    for index, raw_line in enumerate(lines):

        line = raw_line.strip()

        if not line:
            continue

        # Detect major resume sections
        detected_section = detect_heading(line, include_training=include_training)

        if detected_section:
            current_section = detected_section
            current_record = None
            previous_was_bullet = False
            continue

        # Process only projects and experience
        if current_section not in ["projects", "experience"]:
            continue

        # Check whether this is a bullet point
        if is_bullet_line(line):

            content = remove_bullet(line)

            if current_record is not None and content:
                current_record["content"] += ("\n" if include_training else " ") + content

            previous_was_bullet = True
            continue

        # Handle wrapped PDF bullet descriptions
        if current_record is not None and previous_was_bullet:

            previous_content = current_record["content"].rstrip()

            is_continuation = (
                line[0].islower()
                or previous_content.endswith(("-", ","))
                or (
                    previous_content
                    and not previous_content.endswith((".", "!", "?"))
                    and len(line.split()) < 12
                    and not (include_training and line.istitle())
                )
            )

            next_line = lines[index+1].strip() if index+1 < len(lines) else ""
            new_entry = (include_training and line[0].isupper()
                         and (is_bullet_line(next_line) or subtitle(next_line))
                         and not previous_content.endswith((",", "-"))
                         and not line.endswith((".", "!", "?")))
            if is_continuation and not new_entry:

                current_record["content"] = (
                    previous_content
                    + ("" if previous_content.endswith("-") else " ")
                    + line
                )

                continue

        if (include_training and current_record and not previous_was_bullet
                and re.match(r"^(?:event|hackathon|sponsor|tech stack|subtitle)\s*:", line, re.I)):
            continue

        if include_training and current_section == "projects" and current_record and not previous_was_bullet:
            if subtitle(line):
                current_record["subtitle"] = line
                continue
            if re.search(r"\b(?:for|and|of|with|in)$", current_record["title"], re.I):
                current_record["title"] += " " + line
                continue

        # Otherwise, treat this as a new project or experience title
        record_type = (
            "PROJECT"
            if current_section == "projects"
            else "EXPERIENCE"
        )

        current_record = {
            "type": record_type,
            "title": line,
            "content": ""
        }

        records.append(current_record)

        previous_was_bullet = False

    return records


# --------------------------------------------------
# FIND EVIDENCE AND ATTRIBUTE ITS SOURCE
# --------------------------------------------------

def find_attributed_evidence(resume_text, skill):

    records = parse_project_and_experience(resume_text)

    normalized_skill = normalize_text(skill)

    pattern = (
        r"(?<![a-z0-9])"
        + re.escape(normalized_skill)
        + r"(?![a-z0-9])"
    )

    results = []

    for record in records:

        sentences = split_into_sentences(record["content"])

        for sentence in sentences:

            normalized_sentence = normalize_text(sentence)

            if re.search(pattern, normalized_sentence):

                results.append({
                    "type": record["type"],
                    "title": record["title"],
                    "evidence": sentence
                })

    return results


# --------------------------------------------------
# TEST THE ATTRIBUTION MODULE
# --------------------------------------------------

if __name__ == "__main__":

    from extract_text import extract_text

    resume_path = "data/sample_resumes/ai_ml.pdf"

    resume_text = extract_text(resume_path)

    records = parse_project_and_experience(resume_text)

    print("\n===== DETECTED PROJECTS AND EXPERIENCE =====")

    for record in records:

        print(f"\nType: {record['type']}")
        print(f"Title: {record['title']}")
        print(f"Content: {record['content']}")

    test_skills = [
        "machine learning",
        "CNN",
        "LSTM",
        "Python",
        "exploratory data analysis",
        "Logistic Regression",
    ]

    for skill in test_skills:

        print("\n" + "=" * 60)
        print(f"===== EVIDENCE FOR: {skill.upper()} =====")
        print("=" * 60)

        results = find_attributed_evidence(resume_text, skill)

        if not results:
            print("No project or experience evidence found.")
            continue

        for item in results:

            print(f"\nType: {item['type']}")
            print(f"Title: {item['title']}")
            print(f"Evidence: {item['evidence']}")
