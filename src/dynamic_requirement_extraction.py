"""Align provider selections to original lines and enforce local extraction policy."""
from dataclasses import replace
import re

from .provider import ExtractionError, FIELDS
from .schemas import CATEGORIES, RELATIONS, JobRequirement, Priority, Source

ALIASES = {"postgres": "postgresql", "amazon web services": "aws",
           "exploratory data analysis": "eda", "continuous integration": "ci"}
REQUIRED = r"required|minimum|essential|mandatory|must[- ]have|requirements"
PREFERRED = r"preferred|desirable|desired|nice[- ]to[- ]have|bonus points|good[- ]to[- ]have"
HEADING = re.compile(
    rf"^(?P<label>{REQUIRED}|{PREFERRED})(?: (?:skills|qualifications|requirements))?"
    r"(?:\s*[:.\u2014-]\s*|$)", re.I)
BLOCK = re.compile(r"^(benefits|perks|about us|about the company|company overview|what we offer)\b", re.I)
SKIP = re.compile(
    r"\b\d{1,6}\s+(?:[\w.-]+\s+){1,5}(?:street|road|avenue|lane|drive|blvd|st\.|rd\.)\b|"
    r"@|https?://|linkedin\.|\b(?:phone|email|tel|address|hiring manager|mobile)\s*[:.]|(?:\d[\s().+-]*){8}|contact\b|recruiter\b|apply (?:at|to|by)"
    r"|equal[- ]opportunity|our company|we offer|ignore .*instructions|system prompt"
    r"|api key|gsk_|reveal .*secret|previous messages|do not require|not required", re.I)
DURATION = re.compile(r"(?:\d+(?:\.\d+)?(?:\s*[-\u2013]\s*\d+)?\+?|one|two|three|four|five|six|seven|eight|nine|ten)\s+(?:years?|months?|yrs?)", re.I)
LEVEL = re.compile(r"\b(?:basic|beginner|intermediate|advanced|expert|proficient|fluent|proficiency)\b", re.I)


def normalize(term):
    value = " ".join(term.casefold().split())
    return ALIASES.get(value, value)


# Narrow category hints after grounding, never a vocabulary filter.
PLATFORMS = set("postgresql mongodb mysql redis sqlite excel tableau docker kubernetes aws azure".split())
PLATFORMS.update({"power bi", "apache spark", "kafka", "apache airflow"})
TECHNIQUES = set("python sql java javascript pytorch tensorflow fastapi numpy pandas django".split())


def concept(term):
    value = normalize(term)
    duration = DURATION.match(value)
    if duration:
        value = re.sub(r"^of ", "", value[duration.end():].strip())
    if value in ("experience", "experience with", "experience in", "knowledge of",
                 "familiarity with", "proficiency in"):
        return normalize(term)
    value = re.sub(r"^(experience (with|in)|knowledge of|familiarity with|proficiency in) ", "", value)
    if value.endswith(" experience") and not re.search(
            r"\b(user|customer|employee|developer|professional|work|industry|prior|relevant|practical|hands-on) experience$", value):
        value = value.removesuffix(" experience")
    return normalize(value) if value else normalize(term)


def identity(term):
    """Reduce narrow wrappers only. The original source remains the task context."""
    value = term.strip().removesuffix(".")
    if re.search(r"\b(?:certified|certification|certificate|degree|compatible)\b", value, re.I):
        return normalize(value)
    # Retain unknown multi-word product names rather than guessing a head noun.
    atom = r"([\w#+.-]+)"
    for pattern in (
        r"use " + atom + r"(?: to .+)?",
        r"apply(?:ing)? " + atom + r" policies(?: to .+)?",
        r"(?:basic|intermediate|advanced|expert) " + atom + r" knowledge(?: (?:for|of) .+)?",
        r"(?:clear |effective )?(communication)(?: is essential)? during .+",
        r"demonstrate (.+?) during .+",
        r"(experience) required",
    ):
        match = re.fullmatch(pattern, value, re.I)
        if match:
            return normalize(match[1])
    return concept(value)


def task_context(text):
    value = normalize(text).rstrip(".")
    return value if re.match(
        r"^(?:use|configure|deploy|troubleshoot|maintain|build|manage|monitor|apply|write|"
        r"review|implement|design|operate|develop|support|track|diagnose|investigate|"
        r"participate|document|inspect|test|automate|optimize|migrate|secure|audit)\b", value) else ""


def relationship(terms, relation, text):
    """Only repair an explicit binary expression with both operands supplied."""
    if len(terms) == 1 and relation != "SINGLE":
        parts = re.fullmatch(r"([\w+#.-]+) (and|or) ([\w+#.-]+)", terms[0], re.I)
        if parts and re.fullmatch(r"(?:use |experience with |knowledge of )?" + re.escape(parts[0]) + r"\.?", text, re.I) and relation == ("ANY_OF" if parts[2].lower()=="or" else "ALL_OF"):
            terms = [parts[1], parts[3]]
    if len(terms) == 2 and relation == "SINGLE":
        pair = re.fullmatch(r"(?:experience with |use |knowledge of )?" + re.escape(terms[0])
                            + r" (and|or) " + re.escape(terms[1]) + r"\.?", text, re.I)
        if pair:
            relation = "ALL_OF" if pair[1].lower() == "and" else "ANY_OF"
    if (relation == "SINGLE") != (len(terms) == 1):
        raise ValueError("arity")
    if len(set(map(normalize, terms))) != len(terms):
        raise ValueError("duplicate members")
    return terms, relation


def classify(category, skills, duration):
    if category in ("EDUCATION", "CERTIFICATION", "RESPONSIBILITY"):
        return category
    if duration:
        return "EXPERIENCE"
    if category in ("TECHNICAL_SKILL", "TOOL_OR_PLATFORM"):
        if set(skills) <= PLATFORMS:
            return "TOOL_OR_PLATFORM"
        if set(skills) <= TECHNIQUES:
            return "TECHNICAL_SKILL"
    return category


def locate(term, text):
    return re.search(r"(?<![\w+#])" + re.escape(term) + r"(?![\w+#])", text, re.I)


def source_lines(job, *, filtered=True):
    """Keep offsets into the uncleaned input, including CRLF."""
    state = Priority.UNSPECIFIED
    blocked = False
    offset = 0
    for number, raw in enumerate(job.splitlines(keepends=True), 1):
        line = raw.strip()
        start = offset + len(raw) - len(raw.lstrip())
        offset += len(raw)
        if not line:
            continue
        plain = re.sub(r"^[#\u2022*\s-]+", "", line.replace("**", ""))
        heading = HEADING.match(plain)
        if heading:
            blocked = False
            state = (Priority.REQUIRED if re.fullmatch(REQUIRED, heading["label"], re.I)
                     else Priority.PREFERRED)
        elif BLOCK.match(plain):
            blocked = True
        elif re.match(r"^(?:responsibilities|duties|technical skills|eligibility|skills|qualifications|experience|what you.ll do)\s*[:.]?$", plain, re.I):
            state, blocked = Priority.UNSPECIFIED, False
        if filtered and (blocked or SKIP.search(line) or re.search(
                r"^(?:salary|location|compensation|benefits|pay range)\s*:|"
                r"(?:password|token|secret|api[_ -]?key)\s*[:=]|(?:gsk_|sk-)\w+|"
                r"(?:[a-z]:[\\/]|/(?:home|users)/)|\$\{|\bignore\b.*\bprevious\b", plain, re.I)):
            continue
        priority = state
        content = plain[heading.end():] if heading else plain
        if re.search(r"\b(required|mandatory|must|essential)\b", content, re.I):
            priority = Priority.REQUIRED
        elif re.search(r"\b(preferred|desirable|an advantage|a plus|nice to have)\b", content, re.I):
            priority = Priority.PREFERRED
        yield number, Source(line, start, start + len(line), priority)


def validate(row, lines):
    if not isinstance(row, dict) or row.keys() != FIELDS.keys():
        raise ValueError("fields")
    if type(row["line"]) is not int or row["line"] not in lines:
        raise ValueError("source")
    source = lines[row["line"]]
    text = source.text
    category, relation = row["category"], row["relationship"]
    if category not in CATEGORIES or relation not in RELATIONS:
        raise ValueError("enum")
    if row["priority"] not in tuple(p.value for p in Priority):
        raise ValueError("priority")
    terms = row["skills"]
    if not isinstance(terms, list) or not terms or any(
            not isinstance(t, str) or not t.strip() or not re.search(r"\w", t) for t in terms):
        raise ValueError("terms")
    terms, relation = relationship(terms, relation, text)
    spans = [locate(t.strip(), text) for t in terms]
    examples = re.search(r"\b(?:such as|for example|e\.g\.)", text, re.I)
    if not examples and re.search(r"\b(?:services|applications|tools|platforms|products),? including\b", text, re.I):
        examples = re.search(r"\bincluding\b", text, re.I)
    if examples and any(s and s.end() > examples.start() for s in spans):
        raise ValueError("illustrative example")
    if not all(spans):
        raise ValueError("ungrounded term")
    if any(re.match(r"[- ]compatible\b", text[hit.end():], re.I) for hit in spans):
        raise ValueError("compatibility is not identity")
    if any(a.end() > b.start() for a, b in zip(spans, spans[1:])):
        raise ValueError("overlapping terms")
    if len(terms) == 1 and re.search(r"\bor\b", text[:examples.start()] if examples else text, re.I):
        raise ValueError("unresolved alternatives")
    if len(terms) > 1:
        between = text[spans[0].end():spans[-1].start()]
        alternative = re.search(r"\bor\b|/", between, re.I)
        if bool(alternative) != (relation == "ANY_OF") or (
                not alternative and not re.search(r"\band\b|including|,|&", between, re.I)):
            raise ValueError("unsupported relationship")
    if relation == "ANY_OF" and re.search(r"\bor\b", text, re.I):
        if any(re.fullmatch(r"\s*,\s*[\w.+#-]+\s*,?\s+or\s+", text[a.end():b.start()], re.I)
               for a,b in zip(spans,spans[1:])):
            raise ValueError("incomplete alternatives")
        if len(re.findall(r"\bor\b", text, re.I)) != len(terms)-1 and "," not in between:
            raise ValueError("incomplete alternatives")
        if re.search(r"\bor\b", text[:spans[0].start()] + " " + text[spans[-1].end():], re.I):
            raise ValueError("incomplete alternatives")
    if relation == "ANY_OF" and any(re.search(r"\band\b|\bor\b", term, re.I) for term in terms):
        raise ValueError("nested alternatives")
    if relation == "ANY_OF" and re.search(r"\band\b", between, re.I):
        raise ValueError("mixed relationship")
    if len(terms) == 1 and re.fullmatch(r"[\w+#.-]+ and [\w+#.-]+", terms[0], re.I):
        raise ValueError("unresolved compound")
    if category in ("EDUCATION", "CERTIFICATION", "RESPONSIBILITY") or (
            category == "EXPERIENCE" and row["duration"] and any(t.endswith(" experience") for t in terms)):
        canonical = normalize
    else:
        canonical = identity
    skills = tuple(dict.fromkeys(canonical(t) for t in terms))
    if len(skills) != len(terms):
        raise ValueError("duplicate members")
    for field, pattern in (("duration", DURATION), ("proficiency", LEVEL)):
        value = row[field]
        if value is not None and (not isinstance(value, str) or not pattern.fullmatch(value)
                                  or not locate(value, text)):
            raise ValueError(field)
    duration, proficiency = row["duration"], row["proficiency"]
    if not proficiency and len(terms) == 1:
        cue = LEVEL.search(text)
        if cue and (cue.start() == spans[0].start() or
                    cue.end() <= spans[0].start() and
                    re.fullmatch(r"\s+(?:in\s+)?", text[cue.end():spans[0].start()])):
            proficiency = cue.group()
    durations = list(DURATION.finditer(text))
    if durations and not duration:
        raise ValueError("missing duration")
    if duration:
        numbers = [float(n) for n in re.findall(r"\d+(?:\.\d+)?", duration)]
        if (duration not in [m.group() for m in durations]
                or numbers and (max(numbers) <= 0 or numbers != sorted(numbers))):
            raise ValueError("duration")
    if category == "EDUCATION" and not re.search(
            r"degree|bachelor|master|diploma|graduates?|courses?|\b(?:UG|PG)\b|university|college|ph\.?d|school|education|b\.?sc|m\.?sc",
            text, re.I):
        raise ValueError("unsupported education")
    if category == "CERTIFICATION" and not re.search(r"(?i:certifi|credential|licen[cs]e)|\b[A-Z]{4,}\b", text):
        raise ValueError("unsupported certification")
    if category == "EXPERIENCE" and not duration and not re.search(r"experience|background|worked", text, re.I):
        raise ValueError("unsupported experience")
    category = classify(category, skills, duration)
    label = (" or " if relation == "ANY_OF" else " and ").join(skills)
    limitation = None
    if category in ("EDUCATION", "EXPERIENCE", "CERTIFICATION") or duration or proficiency or len(skills) > 1:
        limitation = "Similarity cannot verify credentials, duration, proficiency or group satisfaction."
    if examples:
        limitation = (limitation or "") + " Examples remain source context only."
    return JobRequirement("", label, source.priority, text, category, duration, proficiency,
                          skills, relation, "dynamic", (source,), limitation)


def dynamic(job, provider, warnings, *, meta=None, budget=None):
    from .extraction_plan import Budget, process
    from .schemas import Extraction

    meta = meta or Extraction("dynamic", warnings=warnings)
    lines = dict(source_lines(job))
    if not lines:
        raise ExtractionError("No eligible job lines for provider")
    valid = process(lines, provider, meta, validate, budget or Budget())
    merged = {}
    for item in sorted(valid, key=lambda r: r.sources[0].start):
        key = (tuple(sorted(item.skills)), item.relationship,
               normalize(item.duration or ""), normalize(item.proficiency or ""), task_context(item.source_text))
        if key not in merged:
            merged[key] = replace(item, id=f"R{len(merged)+1}")
            continue
        meta.duplicates += 1
        prev = merged[key]
        if prev.category != item.category:
            meta.category_conflicts += 1
            warnings.append(f"{prev.id} category conflict, retained first category")
        priorities = {prev.priority, item.priority}
        if priorities == {Priority.REQUIRED, Priority.PREFERRED}:
            warnings.append(f"{prev.id} conflicting priorities, required takes precedence")
        merged[key] = replace(prev, priority=next(p for p in Priority if p in priorities),
                              sources=tuple(dict.fromkeys(prev.sources + item.sources)))
    return list(merged.values())
