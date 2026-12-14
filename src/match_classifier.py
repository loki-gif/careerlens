if __package__:
    from .config import DEFAULT_CONFIG
else:  # Direct script execution
    from config import DEFAULT_CONFIG


def classify_similarity(score, config=DEFAULT_CONFIG):

    if score >= config.strong_match_threshold:
        return "STRONG SEMANTIC MATCH"

    elif score >= config.moderate_match_threshold:
        return "MODERATE SEMANTIC MATCH"

    else:
        return "WEAK SEMANTIC MATCH"