if __name__ == '__main__':
    from extract_text import extract_text
    from text_cleaning import clean_text


    resume_path = "data/sample_resumes/ai_ml.pdf"

    resume_text = extract_text(resume_path)
    cleaned_resume = clean_text(resume_text)

    print("===== ORIGINAL TEXT =====")
    print(resume_text)

    print("\n===== CLEANED TEXT =====")
    print(cleaned_resume)