if __name__ == '__main__':

    from extract_text import extract_text
    from evidence_classifier import detect_sections

    resume_path = "data/sample_resumes/ai_ml.pdf"

    resume_text = extract_text(resume_path)

    sections = detect_sections(resume_text)

    for section, content in sections.items():

        print("\n" + "=" * 60)
        print("SECTION:", section.upper())
        print("=" * 60)

        print(content[:2000])
