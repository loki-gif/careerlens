if __name__ == '__main__':

    from extract_text import extract_text
    from text_cleaning import clean_text
    from skill_extraction import extract_skills
    from requirement_extraction import extract_requirements
    from evidence_extraction import find_skill_evidence
    from evidence_classifier import classify_skill_evidence
    from evidence_attribution import find_attributed_evidence


    # --------------------------------------------------
    # 1. FILE PATHS
    # --------------------------------------------------

    resume_path = "data/sample_resumes/ai_ml.pdf"
    job_path = "data/sample_job_descriptions/sample_job.txt"


    # --------------------------------------------------
    # 2. EXTRACT AND CLEAN TEXT
    # --------------------------------------------------

    raw_resume_text = extract_text(resume_path)

    resume_text = clean_text(raw_resume_text)

    job_text = clean_text(extract_text(job_path))


    # --------------------------------------------------
    # 3. EXTRACT SKILLS AND REQUIREMENTS
    # --------------------------------------------------

    resume_skills = set(extract_skills(resume_text))

    required_skills, preferred_skills, unspecified_skills = (
        extract_requirements(job_text)
    )


    # --------------------------------------------------
    # 4. DISPLAY COMPARISON
    # --------------------------------------------------

    def print_comparison(category, skills):

        print(f"\n{'=' * 60}")
        print(f"===== {category} =====")
        print("=" * 60)

        if not skills:
            print("No skills detected.")
            return

        for skill in skills:

            print(f"\n- {skill.upper()}")

            # Find general resume evidence
            evidence_results = find_skill_evidence(
                raw_resume_text,
                skill
            )

            if not evidence_results:

                print("  Status: NOT FOUND IN RESUME")
                continue

            print("  Status: FOUND IN RESUME")

            # Display section-level evidence
            print("\n  GENERAL RESUME EVIDENCE")

            for item in evidence_results:

                print(f"\n  Section: {item['section'].upper()}")
                print(f"  Evidence: {item['evidence']}")

            # Display evidence classification
            classification = classify_skill_evidence(
                raw_resume_text,
                skill
            )

            print("\n  EVIDENCE CLASSIFICATION")

            for key, value in classification.items():

                if key not in ["skill", "evidence_count"]:

                    category_name = key.replace(
                        "_", " "
                    ).title()

                    print(f"  {category_name}: {value}")

            print(
                "  Total Evidence Categories:",
                classification["evidence_count"]
            )

            # Retrieve project and experience attribution
            attributed_results = find_attributed_evidence(
                raw_resume_text,
                skill
            )

            print("\n  PROJECT / EXPERIENCE ATTRIBUTION")

            if attributed_results:

                for item in attributed_results:

                    print(f"\n  Type: {item['type']}")
                    print(f"  Title: {item['title']}")
                    print(f"  Evidence: {item['evidence']}")

            else:

                print("  No project or experience evidence found.")


    # --------------------------------------------------
    # 5. RUN COMPARISON
    # --------------------------------------------------

    print_comparison(
        "REQUIRED SKILLS",
        required_skills
    )

    print_comparison(
        "PREFERRED SKILLS",
        preferred_skills
    )

    print_comparison(
        "UNSPECIFIED-PRIORITY SKILLS",
        unspecified_skills
    )
