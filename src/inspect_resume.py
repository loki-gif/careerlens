if __name__ == '__main__':

    from extract_text import extract_text

    resume_path = "data/sample_resumes/ai_ml.pdf"

    resume_text = extract_text(resume_path)

    print("===== RESUME PROJECTS AND EXPERIENCE =====")

    lines = resume_text.splitlines()

    for i, line in enumerate(lines):
        line = line.strip()

        if line:
            print(f"{i}: {line}")
