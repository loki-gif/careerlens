if __name__ == '__main__':
    from match_classifier import classify_similarity

    test_scores = [
        0.85,
        0.62,
        0.35,
        0.71,
        0.48
    ]

    print("===== MATCH CLASSIFICATION =====")

    for score in test_scores:

        result = classify_similarity(score)

        print(f"Similarity: {score} -> {result}")