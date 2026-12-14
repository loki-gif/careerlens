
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

    text = re.sub(
        r"(?<=[A-Za-z])-\s*\n\s*(?=[a-z])",
        "",
        text
    )

    # Remove spaces before punctuation
    text = re.sub(r"[ \t]+([,.;:!?])", r"\1", text)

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
