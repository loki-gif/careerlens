if __name__ == '__main__':
    from extract_text import extract_text
    from text_cleaning import clean_text
    from skill_extraction import extract_skills


    job_path = "data/sample_job_descriptions/sample_job.txt"

    job_text = extract_text(job_path)
    cleaned_job_text = clean_text(job_text)

    job_skills = extract_skills(cleaned_job_text)

    print("===== SKILLS REQUIRED OR MENTIONED IN JOB DESCRIPTION =====")

    for skill in job_skills:
        print("-", skill)