from unittest.mock import Mock
import pytest

from scripts.evaluate83 import CONFIG, jobs
from src.analysis_service import analyze_texts
from src.evaluate_documents import ZeroEncoder
from src.extraction import extract_job


def local(job):
    provider=Mock()
    rows,meta=extract_job(job,"local",provider)
    provider.extract.assert_not_called()
    assert all(job[s.start:s.end]==s.text for row in rows for s in row.sources)
    return rows,meta.local.statements


def test_support_scope():
    rows,statements=local(next(jobs("development"))[1])
    by_skill={s:r for r in rows for s in r.skills}
    assert by_skill["SQL"].proficiency=="Excellent"
    assert by_skill["data modeling"].proficiency=="deep understanding"
    assert by_skill["log analysis"].proficiency=="Hands-on"
    assert by_skill["command-line tools"].priority=="REQUIRED"
    assert by_skill["Python"].relationship=="ANY_OF"
    assert by_skill["Python"].skills==("Python","Perl","PHP","Bash")
    assert "Non-exhaustive" in by_skill["Python"].limitation
    assert by_skill["ticketing systems"].priority=="REQUIRED"
    for name in ("Jira","Java","code repositories","Kafka","Apache Cassandra"):
        assert by_skill[name].priority=="PREFERRED"
    assert by_skill["spreadsheets"].skills==("spreadsheets","office productivity tools")
    assert by_skill["Kafka"].relationship=="ALL_OF"
    assert rows[-1].category=="OTHER" and rows[-1].priority=="PREFERRED"
    assert all(s.decision=="excluded" for s in statements[10:14])


@pytest.mark.parametrize("heading,priority",[
    ("### Key Skills & Requirements","REQUIRED"),("Technical requirements:","REQUIRED"),
    ("What You Will Need","REQUIRED"),("Minimum Qualifications","REQUIRED"),
    ("Must-Have Skills","REQUIRED"),("Qualifications","UNSPECIFIED"),
    ("What we are looking for","UNSPECIFIED"),("Key responsibilities","UNSPECIFIED"),
    ("Bonus skills","PREFERRED"),("Additional advantages","PREFERRED")])
def test_headings(heading,priority):
    rows,_=local("Benefits\nFree SQL training\n"+heading+"\n- Technical documentation")
    assert len(rows)==1 and rows[0].priority==priority


@pytest.mark.parametrize("cue",["is a plus","would be an added advantage","is highly desirable",
                                "is advantageous","would be beneficial","is preferred but not required"])
def test_override(cue):
    rows,_=local("Required:\nJava "+cue+".")
    assert len(rows)==1 and rows[0].priority=="PREFERRED"


@pytest.mark.parametrize("text",["Interview process: Python quiz","Work arrangement: Hybrid",
    "No Java required","We offer software testing training","About the company\nDebugging"])
def test_exclusion(text):
    assert not local(text)[0]


def test_purpose_and_degree():
    rows,_=local("Basic Java knowledge for debugging services.\nAdvanced spreadsheet proficiency.")
    assert [(r.skills,r.proficiency) for r in rows]==[(("Java",),"Basic"),(("spreadsheets",),"Advanced")]


def test_diagnostics():
    rows,st=local("Required\nSQL and RiverBrick\nMystery devices such as AWS and GCP")
    assert rows[0].skills==("SQL",) and st[1].reason.startswith("partial:")
    assert st[1].decision==st[2].decision=="review"
    assert st[2].reason=="unrecognized example parent"


@pytest.mark.parametrize("term,claim",[
    ("Kafka","Built Kafka-compatible Redpanda systems."),
    ("SQL","Created PostgreSQL dashboards for payments."),
    ("code repositories","Managed GitHub repositories."),
    ("ticketing systems","Used Jira to triage requests."),
    ("performance monitoring","Set up Prometheus alerts.")])
def test_context_is_not_proof(term,claim):
    result=analyze_texts("Projects\nLab\n- "+claim,"Required:\n"+term,config=CONFIG,model=ZeroEncoder())
    m=result.results[0].members[0]
    candidate,=m.candidates
    assert candidate.method=="RELATED" and not candidate.hits
    assert m.evidence_quality=="INSUFFICIENT" and m.outcome!="SUPPORTED"
    assert result.alignment.assessable_alignment==0


def test_levels_are_unverified():
    a=analyze_texts("Skills\nSQL","Excellent knowledge of SQL",config=CONFIG,model=ZeroEncoder())
    assert a.results[0].members[0].constraints[0].status=="UNVERIFIED"
    assert a.alignment.assessable_alignment is None


def test_direct_priority():
    a=analyze_texts("Projects\nRelay\n- Built Kafka-compatible Redpanda applications.\n"
                    "- Deployed Kafka clusters for events.\nSkills\nKafka fundamentals",
                    "Required:\nKafka",config=CONFIG,model=ZeroEncoder())
    assert a.results[0].members[0].candidates[0].assessment.quality=="DEMONSTRATED"
    assert a.metadata.config.hybrid_min_similarity==0.45 and a.metadata.config.top_k==3
