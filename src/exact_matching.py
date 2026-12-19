"""Conservative lexical matches. Offsets refer to the original evidence statement."""
import re

from .schemas import TermHit

EQUIVALENTS = (("postgres", "postgresql"), ("aws", "amazon web services"),
               ("eda", "exploratory data analysis"), ("ci", "continuous integration"),
               ("kafka", "apache kafka"), ("cassandra", "apache cassandra"),
               ("data modeling", "data modelling"))


def _technical_context(term, match, text, section):
    if term not in ("c", "r", "go"):
        return True
    before, after = text[:match.start()], text[match.end():]
    if re.match(r"&|[+#]", after) or re.search(r"\b(?:vitamin|grade|plan|drive)\s+$", before, re.I):
        return False
    if section == "skills" and re.fullmatch(r"(?:.*[,|:/]\s*)?", before):
        return True
    if (section == "skills" and match.group() == "Go" and not after.strip()
            and re.fullmatch(r"(?:beginner|basic|intermediate|advanced|expert)\s+", before, re.I)):
        return True
    if match.group().islower():
        return False
    return bool(re.search(r"\b(?:in|using|with|programming|used|learned|learning|use)\s+$", before, re.I)
                or re.match(r"\s+(programming|language|code|compiler|scripts?|libraries|packages?|developer)\b",
                            after, re.I))


def find_terms(term, text, section=""):
    key = " ".join(term.casefold().split())
    if not key:
        return []
    alternatives = next((pair for pair in EQUIVALENTS if key in pair), (key,))
    hits = []
    for candidate in alternatives:
        expression = r"[\s-]+".join(map(re.escape, candidate.split()))
        if candidate == "react":
            expression += r"(?![\s-]+native\b)"
        if candidate == "c":
            expression += r"(?!\s*(?:\+\+|#))"
        pattern = r"(?<![\w+#])" + expression + r"(?![\w+#])"
        for match in re.finditer(pattern, text, re.I):
            if _technical_context(candidate, match, text, section):
                hits.append(TermHit(match.start(), match.end(), match.group(), candidate != key))
    ordered = sorted(hits, key=lambda h: (h.start, -h.end))
    return [h for i,h in enumerate(ordered) if not i or h.start >= ordered[i-1].end]
