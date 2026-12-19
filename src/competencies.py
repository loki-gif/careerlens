"""Reviewed local English phrase rules v1. No automatic additions to the technology index."""
import re

from .schemas import Mention
from .taxonomy import norm

# Inflection and task patterns, not evidence equivalences.
PATTERNS = {
    "data modeling": r"data model(?:s|l?ing)?",
    "log analysis": r"(?:(?:application|system|server) )?log (?:file )?analysis|"
                    r"analy[sz](?:e|ing) (?:(?:application|system|server)(?: and system)? )?log(?: files?|s)",
    "command-line tools": r"command[- ]line(?: (?:tools?|interfaces?|utilities))?|CLI tools?",
    "ticketing systems": r"(?:ticketing|issue[- ]tracking) (?:systems?|tools?|software|platforms?)",
    "spreadsheets": r"spreadsheets?(?: software)?",
    "office productivity tools": r"office productivity (?:tools|software|suites?)",
    "version control": r"(?:source|version) control(?: systems?)?",
    "code repositories": r"(?:source )?code repositor(?:y|ies)",
    "incident investigation": r"incident investigation|investigat(?:e|ing) incidents",
    "performance monitoring": r"performance monitoring|monitoring (?:application |system )?performance",
    "technical documentation": r"technical documentation",
    "stakeholder communication": r"stakeholder communication|communication with stakeholders",
    "data transformation": r"data transformations?",
    "debugging": r"debugging",
    "software testing": r"software testing",
    **{f"{kind} troubleshooting": rf"{kind} troubleshooting|troubleshoot(?:ing)? {kind} (?:issues|problems)"
       for kind in ("network","database")},
}
RULE = re.compile(r"\b(?:"+"|".join(f"(?P<p{i}>{pattern})" for i,pattern in enumerate(PATTERNS.values()))+r")\b",re.I)


def extend(statement,index):
    src=statement.source
    for hit in RULE.finditer(src.text):
        label=list(PATTERNS)[int(hit.lastgroup[1:])]
        start,end=src.start+hit.start(),src.start+hit.end()
        # A purpose phrase after a named tool explains its use, not another obligation.
        if any(m.end<=start for m in statement.mentions) and re.search(
                r"\b(?:for|to help with)\s+$",src.text[:hit.start()],re.I):
            continue
        overlap=[m for m in statement.mentions if m.start<end and m.end>start]
        if any(m.start<start or m.end>end or norm(m.label)==norm(label) for m in overlap):
            continue
        statement.mentions=[m for m in statement.mentions if m not in overlap]
        concept=index.names.get(norm(label))
        category="SOFT_SKILL" if label=="stakeholder communication" else "TECHNICAL_SKILL"
        statement.mentions.append(Mention(concept.id if concept else "phrase:"+norm(label),
            label,hit[0],start,end,concept.category if concept else category))
    statement.mentions.sort(key=lambda m:m.start)
    return [m for m in statement.mentions if not m.ambiguous]
