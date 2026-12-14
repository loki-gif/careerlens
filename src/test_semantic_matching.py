if __name__ == '__main__':
    from semantic_matching import SemanticMatcher

    job_requirements = [
        "Dashboard development using Power BI",
        "Data analysis and data preprocessing",
        "Machine learning experience",
        "SQL including joins and aggregations"
    ]

    resume_evidence = [
        "I have experience creating dashboards using Tableau.",
        "I have worked on data cleaning and exploratory data analysis.",
        "I have developed machine learning classification models.",
        "I have experience writing SQL queries using joins."
    ]

    matcher = SemanticMatcher()

    results = matcher.calculate_similarity(
        job_requirements,
        resume_evidence
    )

    print("\n===== TOP 3 SEMANTIC MATCHES =====")

    for result in results:

        print("\nJob Requirement:", result["requirement"])

        for index, match in enumerate(result["matches"], start=1):

            print(f"\nMatch {index}:")
            print("Evidence:", match["evidence"])
            print("Similarity:", match["similarity_score"])