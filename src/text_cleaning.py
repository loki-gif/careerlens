
import re


def clean_text(text):
    """
    Clean extracted PDF text while preserving line structure.
    Repairs words split by PDF line-end hyphenation.
    """

    # Normalize line endings
    text = text.replace("\r\n", "\n")
    text = text.replace("\r", "\n")

    # Repair words split across PDF lines.
    # Example:
    # prioritiza-
    # tion
    # becomes:
    # prioritization

    # Keep compound boundaries unless the continuation is a recognizable suffix.
    def join(match):
        stem, suffix = match.groups()
        if (stem + suffix).casefold() in {"engineering", "statistical", "preparation", "debezium"}:
            return stem + suffix
        repair = re.fullmatch(r"(?:[isz]?ation|[sz]ation|tion|sion|ment|ments|ing|ity|ities|"
                              r"ology|ance|ence|able|menting|tions|tional|opment|ware)", suffix)
        return stem + ("" if repair else "-") + suffix

    text = re.sub(r"\b([A-Za-z]+)-[ \t]*\n[ \t]*([a-z]+)\b", join, text)

    # Remove spaces before punctuation
    text = re.sub(r"[ \t]+([,;:!?]|\.(?!\w))", r"\1", text)

    # Normalize repeated spaces without removing line breaks
    text = re.sub(r"[ \t]+", " ", text)

    # Normalize excessive blank lines
    text = re.sub(r"\n{3,}", "\n\n", text)

    return text.strip()


if __name__ == "__main__":

    test_text = """Planning a geographic food safety map to visualize restaurant
locations and support risk-based inspection prioritiza-
tion.

Developed a machine learning model."""

    cleaned = clean_text(test_text)

    print("===== CLEANED TEXT =====")
    print(cleaned)
