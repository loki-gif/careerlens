if __name__ == '__main__':

    from pypdf import PdfReader

    from evidence_classifier import classify_skill_evidence


    # Path to your resume
    resume_path = "data/sample_resumes/ai_ml.pdf"


    # Extract text from PDF
    reader = PdfReader(resume_path)

    resume_text = ""

    for page in reader.pages:
        resume_text += page.extract_text() or ""


    # Skills we want to test
    test_skills = [
        "python",
        "sql",
        "machine learning",
        "tensorflow",
        "flask",
        "tableau",
        "power bi"
    ]


    # Classify evidence for each skill
    for skill in test_skills:

        result = classify_skill_evidence(resume_text, skill)

        print("\n" + "=" * 50)
        print("SKILL:", result["skill"])

        print("Skills section:", result["skills_section"])
        print("Project evidence:", result["project_evidence"])
        print("Experience evidence:", result["experience_evidence"])

        print("Evidence count:", result["evidence_count"])
