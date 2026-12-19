"""Segment original input without converting offsets to normalized coordinates."""
import re
from .dynamic_requirement_extraction import HEADING, REQUIRED, source_lines
from .schemas import Mention, Priority, Source, Statement
from .taxonomy import norm

EXCLUDE = re.compile(r"^(?:about (?:us|the company)|company (?:overview|profile)|benefits|perks|"
                     r"what we offer|application instructions|how to apply|compensation|our culture)\b",re.I)
SECTION = re.compile(r"^(responsibilities|duties|technical skills|eligibility|skills|qualifications|"
                     r"experience|education|certifications?|what you.ll do|job description)\s*[:.]?$",re.I)
IGNORE = re.compile(r"\b(?:we (?:use|offer|provide)|our (?:company|stack|team uses)|"
                    r"our (?:team|company|platform|engineers?) (?:uses?|runs?|works? with)|"
                    r"support (?:requests|tickets|hours|services) (?:peak|are|vary|include)|"
                    r"no (?:prior )?.*required|not (?:a )?(?:require|necessary|needed|mandatory)|"
                    r"not required|optional|no need for|without prior|not essential|not necessary|will (?:receive|learn|be trained)|training (?:in|on|provided)|"
                    r"freshers? welcome|apply (?:at|to|via)|salary|location:|equal opportunity)\b",re.I)
CHOICE = re.compile(r"\b(?:(?:at least )?one of(?: the following)?|either|any of)\s*:?\s*$",re.I)
BULLET = re.compile(r"^\s*(?:[•●▪*–-]|\d+[.)])\s*")
REQUIRED_SECTION = re.compile(r"^(?:key skills (?:&|and) requirements|technical requirements|what you will need)(?:\s*:\s*|$)",re.I)
NEUTRAL_SECTION = re.compile(r"^(?:key responsibilities|what we are looking for|work location|work arrangement|"
                             r"work location (?:&|and) interview process)[:.]?$",re.I)
PREFERRED_SECTION = re.compile(r"^(?:additional advantages|bonus skills)[:.]?$",re.I)
PROCESS = re.compile(r"^(?:interview process|work arrangement|work location|interview format)\s*:",re.I)
PREFERENCE_EXCEPTION = re.compile(r"\bpreferred\s*(?:,?\s*but\s+)?not required\b",re.I)
PRIORITY = re.compile(r"\b(required|mandatory|must|essential|preferred|desirable|a plus|an (?:added )?advantage|advantageous|would be beneficial|nice[- ]to[- ]have|bonus|ideally|minimum|at least one)\b",re.I)


def wrapped_phrase(job, start, end, following, index):
    if not index or BULLET.match(following.text):
        return False
    left=max(start,end-80)
    return any(hit.start()<end-left<hit.end() for hit,_ in index.find(job[left:following.end][:160]))


def units(job,index=None):
    raw = list(source_lines(job,filtered=False))
    i = 0
    while i < len(raw):
        n, item = raw[i]
        start,end=item.start,item.end
        i += 1
        listing=CHOICE.search(item.text)
        while i<len(raw):
            line,s=raw[i]
            if line!=raw[i-1][0]+1 or HEADING.match(s.text) or SECTION.match(s.text):
                break
            if not (listing and BULLET.match(s.text) or wrapped_phrase(job,start,end,s,index) or
                    re.search(r"(?:\b(?:or|and|with|using|either|such as|in)|,)$",job[start:end],re.I)
                    or re.match(r"^(?:and|or)\b",s.text,re.I)
                    or re.search(r"[a-zA-Z]-$",job[start:end]) and s.text[0].islower()):
                break
            end=s.end
            i+=1
        block=job[start:end]
        breaks=[] if listing else list(re.finditer(r";\s*|(?<!\be\.g\.)(?<=\.)\s+(?=[A-Z])",block))
        a=0
        for match in breaks+[None]:
            b=match.start() if match else len(block)
            value=block[a:b]
            if value.strip():
                left=start+a+len(value)-len(value.lstrip())
                yield n,left,left+len(value.strip()),value.strip()
            if match:
                a=match.end()


def statements(job,index=None):
    priority=Priority.UNSPECIFIED
    section="general"
    for n,start,end,text in units(job,index):
        plain=BULLET.sub("",text).strip("*# ")
        heading=HEADING.match(plain)
        required=REQUIRED_SECTION.match(plain)
        if required:
            section="technical requirements"
            priority=Priority.REQUIRED
            plain=plain[required.end():]
        elif PREFERRED_SECTION.fullmatch(plain):
            section="preferred"
            priority=Priority.PREFERRED
            plain=""
        elif NEUTRAL_SECTION.fullmatch(plain):
            section=plain.lower().rstrip(":.")
            priority=Priority.UNSPECIFIED
            plain=""
        elif re.fullmatch(r"interview process[:.]?",plain,re.I):
            section="interview"
            priority=Priority.UNSPECIFIED
            plain=""
        elif heading:
            section=heading["label"].lower()
            priority=Priority.REQUIRED if re.fullmatch(REQUIRED,section,re.I) else Priority.PREFERRED
            plain=plain[heading.end():]
        elif SECTION.fullmatch(plain):
            section=plain.lower().rstrip(":.")
            priority=Priority.UNSPECIFIED
            plain=""
        elif EXCLUDE.match(plain):
            section="excluded"
        plain=PREFERENCE_EXCEPTION.sub("preferred",plain)
        signals=list(PRIORITY.finditer(plain))
        priorities={Priority.REQUIRED if re.fullmatch(r"required|mandatory|must|essential|minimum|at least one",m[0],re.I)
                    else Priority.PREFERRED for m in signals}
        p=next(iter(priorities)) if len(priorities)==1 else priority
        st=Statement(n,section,Source(text,start,end,p))
        if not all(list(source_lines(PREFERENCE_EXCEPTION.sub("preferred",t))) for t in text.splitlines() if t.strip()):
            st.source=Source("",start,start,p)
            st.decision,st.reason="excluded","filtered input"
        elif (section in ("excluded","interview") or not plain or IGNORE.search(plain) or PROCESS.match(plain)
              or re.search(r"^(?:join our|we are hiring|our company|our products?|we are looking for a new team)\b", plain,re.I)):
            st.decision,st.reason="excluded","heading, optional or non-requirement"
        elif len(priorities)>1:
            st.reason="mixed inline priorities"
        yield st


def ambiguous(surface,concept,text,section,count):
    if norm(surface) not in {norm(v) for v in concept.ambiguous}:
        return False
    if surface.casefold() in ("c","r","it","ml","rag","ci") and not surface.isupper():
        return True
    if re.search(r"\b(?:go (?:to|ahead|live|through)|react (?:to|quickly)|excel (?:at|in)|rust (?:on|removal)|"
                 r"grade [cr]|vitamin c|in spring|spring (?:season|semester)|spark (?:a|interest)|"
                 r"swift (?:response|action)|ray of)\b",text,re.I):
        return True
    return not (count>1 or (section!="general" and norm(text.strip(" .-*•"))==norm(surface))
                or re.search(r"\b(?:language|programming|framework|developer|coding|scripts?|"
                             r"experience|using|proficiency|software|degree|knowledge|skills?|"
                             r"required|preferred|code|analysis|spreadsheets?|written in|built in)\b",text,re.I))


def mentions(st,index,filter_context=True):
    source=st.source
    hits=list(index.find(source.text))
    for hit,c in hits:
        if filter_context and c.label=="Information Technology" and hit[0].lower()=="it" and hit[0]!="IT":
            continue
        if filter_context and c.label=="networking" and len(hits)>1 and re.search(
                r"\b(?:configure|troubleshoot|manage|deploy)\b",source.text,re.I):
            continue
        if filter_context and c.label=="routing" and re.search(
                r"\b(?:alert|call|message|ticket|order|request|url)\s+$",source.text[:hit.start()],re.I):
            continue
        uncertain=filter_context and ambiguous(hit[0],c,source.text,st.section,len(hits))
        if re.match(r"[- ]compatible\b",source.text[hit.end():],re.I):
            uncertain=True
        st.mentions.append(Mention(c.id,c.label,hit[0],source.start+hit.start(),
                                   source.start+hit.end(),c.category,uncertain))
    return [m for m in st.mentions if not m.ambiguous]
