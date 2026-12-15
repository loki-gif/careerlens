"""Single-claim gold labels, including conservative borderline interpretations."""
from collections import Counter
import json
from pathlib import Path
from src.evidence_quality import LEVELS, assess
from src.exact_matching import find_terms
from src.schemas import ResumeEvidence
from .phase73_cases import GROUP

D,C,M,L,N,I = LEVELS
GOLD = [
    (M, "Docker", "Docker, Grafana, Prometheus."),
    (M, "Linux", "Linux and Bash"),
    (L, "Docker", "Familiar with Docker."),
    (L, "Kubernetes", "Currently learning Docker and Kubernetes."),
    (L, "Terraform", "Currently learning Terraform. Another team manages production."),
    (C, "Docker", "Worked with Docker-based infrastructure."),
    *((C,t,GROUP) for t in ("Docker","Grafana","Prometheus","GitHub Actions")),
    (D, "Docker", "Contributed to containerizing backend services using Docker."),
    (D, "Prometheus", "Configured Prometheus to collect service metrics."),
    (D, "Grafana", "Built Grafana dashboards to visualize API latency and error rates."),
    (D, "GitHub Actions", "Implemented GitHub Actions workflows for automated testing."),
    (D, "Docker", "Configured Docker containers."),
    (D, "Python", "I wrote Python tools for parsing invoices."),
    (C, "Kubernetes", "The team implemented Kubernetes-based deployment infrastructure."),
    (C, "Terraform", "The project uses Terraform and AWS."),
    (C, "AWS", "The platform deployed services on AWS."),
    (N, "Kubernetes", "I have not deployed applications using Kubernetes."),
    (N, "Docker", "No practical Docker experience."),
    (I, "Kafka", "Used Kafka-compatible Redpanda for event streaming."),
    (I, "Java", "Used JavaScript for the client."),
    (I, "Excel", "Possibly used Excel for finance."),
    (C, "AWS", "AWS certification planned."),
]


def evaluate():
    matrix = {v:Counter() for v in LEVELS}
    errors = []
    for i,(label,term,text) in enumerate(GOLD):
        record = ResumeEvidence(text,"skills" if i in (0,1) else "projects",None,None)
        hits = find_terms(term,text)
        actual = assess(record,hits[0] if hits else None,
                        "CERTIFICATION" if "certification" in text else "TOOL_OR_PLATFORM")
        matrix[label][actual.quality] += 1
        if label!=actual.quality:
            errors.append(dict(case=i,expected=label,actual=actual.quality,reason=actual.reason))
    stats = {}
    for k in LEVELS:
        tp = matrix[k][k]
        predicted = sum(row[k] for row in matrix.values())
        expected = sum(matrix[k].values())
        stats[k] = dict(precision=tp/predicted if predicted else None,
                        recall=tp/expected, f1=2*tp/(predicted+expected))
    return dict(n=len(GOLD), agreement=1-len(errors)/len(GOLD), errors=errors,
                confusion=matrix, classes=stats, macro_f1=sum(v["f1"] for v in stats.values())/len(stats),
                false_demonstrated=sum(e["actual"]==D for e in errors),
                negation_errors=sum(e["expected"]==N for e in errors),
                learning_upgrade=matrix[L][D], substitution=sum(e["case"] in (21,22) for e in errors),
                attribution=sum(e["case"] in (16,17,18) for e in errors),
                credential_false_positive=sum(e["case"]==24 and e["actual"]==D for e in errors))


if __name__=="__main__":
    result=evaluate()
    folder = Path("outputs/phase74/evidence-quality")
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "results.json").write_text(json.dumps(result,indent=2))
    print(result["agreement"],result["errors"])
