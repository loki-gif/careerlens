"""Flat requirement logic. Abstain on unrepresentable grouping."""
import re
from .schemas import Source

EXAMPLE=re.compile(r"\b(?:such as|e\.g\.|for example|including but not limited to|including|like)\s*[:,]?",re.I)
CUE=re.compile(r"\b(?:and/or|and|or|either|both|one of|any of|plus|also required|including)\b|[&]",re.I)
NEST=re.compile(r"\b(?:and|plus)\s+\(?(?:either|(?:at least )?one of)\b|\band\s+\(",re.I)


def partition(st,hits):
    src=st.source
    text=src.text
    for cue in CUE.finditer(text):
        st.cues.append(Source(cue[0],src.start+cue.start(),src.start+cue.end(),src.priority))
    marker=EXAMPLE.search(text)
    if marker:
        head=[m for m in hits if m.end<=src.start+marker.start()]
        children=[m for m in hits if m.start>=src.start+marker.end()]
        explicit=marker[0].strip(" ,:").lower()=="including" and re.search(
            r"\b(?:must|required|mandatory|essential)\b",text,re.I)
        if marker[0].strip(" ,:").lower()=="including" and not children:
            st.reason="unresolved included capabilities"
            return []
        if not explicit:
            if re.search(r"\b(?:must|required|mandatory)\b",text[marker.end():],re.I):
                st.reason="example list with explicit qualifications"
                return []
            st.examples=[m.surface for m in children] or [text[marker.end():].strip()]
            if not head:
                st.reason="unrecognized example parent"
                return []
            hits=head
            text=text[:marker.start()]
    if re.search(r"\bor (?:similar|equivalent)|\band/or\b|\b(?:two|three|\d+) of\b|"
                 r"\b(?:one|two|three) \w+ platforms? and\b",text,re.I):
        st.reason="open or ambiguous choice"
        return []
    if not hits:
        return []
    def group(members,relation):
        unique=list({m.concept_id:m for m in members}.values())
        if len(unique)==1 and relation=="ANY_OF" and len(members)==1:
            st.reason="missing alternative"
            return []
        return [(unique,relation if len(unique)>1 else "SINGLE")]

    split=NEST.search(text)
    if split and re.search(r"\bor\b",text[split.end():],re.I):
        left=[h for h in hits if h.end<=src.start+split.start()]
        right=[h for h in hits if h.start>=src.start+split.end()]
        if len(left)==1 and len(right)>=2 and not re.search(r"\band\b",text[split.end():],re.I):
            return group(left,"SINGLE")+group(right,"ANY_OF")
        st.reason="nested requirement"
        return []
    if len(hits)==3 and re.search(r"\bor\b.+,\s*with\b.+also required",text,re.I):
        return group(hits[:2],"ANY_OF")+group(hits[2:],"SINGLE")
    choice=re.search(r"\b(?:or|either|one of|any of)\b",text,re.I)
    if choice:
        # "Manage pipelines using A or B" makes the tools alternatives, not the pipeline.
        using=re.search(r"\b(?:using|via|with)\b(?=[^,]*\bor\b)",text,re.I)
        if using and not re.search(r"\b(?:and|or)\b",text[:using.start()],re.I):
            options=[h for h in hits if h.start>=src.start+using.end()]
            if len(options)>=2:
                hits=options
        if re.search(r"\band\b",text,re.I) and not re.search(r"\b(?:one|any) of\b",text,re.I):
            st.reason="mixed relationship"
            return []
        return group(hits,"ANY_OF")
    if len(hits)>1 and re.match(r"use\b",text,re.I):
        purpose=re.search(r"\bfor\b",text,re.I)
        if purpose and hits[0].end<=src.start+purpose.start():
            hits=[h for h in hits if h.end<=src.start+purpose.start()]
    if re.search(r"\b(?:and|(?<!a )plus)\s*[.]?$",text,re.I) or (len(hits)==1 and re.search(r"\bboth\b",text,re.I)):
        st.reason="missing mandatory operand"
        return []
    if len(hits)>1 and not (re.search(r"\band\b|\bplus\b|&|\bincluding\b|^all of",text,re.I)
                            or "," in text and (src.priority!="UNSPECIFIED" or re.search(r"skills|experience",text,re.I))):
        st.reason="multiple mentions without a clear relationship"
        return []
    return group(hits,"ALL_OF")
