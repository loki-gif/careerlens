if __name__ == '__main__':
    from semantic_matching import SemanticMatcher
    from sklearn.metrics.pairwise import cosine_similarity

    model = SemanticMatcher().model

    resume_statements = [
        "I have experience creating dashboards using Tableau.",
        "I have worked on data cleaning and exploratory data analysis.",
        "I have developed machine learning classification models.",
        "I have experience writing SQL queries using joins."
    ]

    job_requirements = [
        "Dashboard development using Power BI.",
        "Data analysis and data preprocessing.",
        "Machine learning experience.",
        "SQL including joins and aggregations."
    ]

    resume_embeddings = model.encode(resume_statements)
    job_embeddings = model.encode(job_requirements)

    similarity_matrix = cosine_similarity(
        job_embeddings,
        resume_embeddings
    )

    for i, requirement in enumerate(job_requirements):

        print("\nJOB REQUIREMENT:", requirement)

        best_match_index = similarity_matrix[i].argmax()

        print("CLOSEST RESUME EVIDENCE:")
        print(resume_statements[best_match_index])

        print(
            "SIMILARITY:",
            round(similarity_matrix[i][best_match_index], 4)
        )