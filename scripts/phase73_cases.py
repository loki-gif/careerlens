"""Frozen synthetic cases. Each tuple is source, expected terms, category and optional constraints."""
TOOL, TECH = "TOOL_OR_PLATFORM", "TECHNICAL_SKILL"
GROUP = ("Worked with Docker-based services, Prometheus, Grafana, Alertmanager, and GitHub Actions "
         "for monitoring, automated tests, vulnerability checks and notifications.")
RESUME = "Projects\nService console\n- " + GROUP
SHORT = ["Docker", "Prometheus", "Grafana", "GitHub Actions", "Kubernetes", "AWS", "Terraform", "Jenkins"]
LONG = [
    ("Experience required: 0–2 years.", "Experience", "EXPERIENCE", "0–2 years"),
    ("Fresh graduates in Computer Science or IT are welcome.", "Computer Science|IT", "EDUCATION"),
    ("Immediate full-time availability is required.", "Immediate full-time availability", "OTHER"),
    ("Maintain Linux services and review operating metrics during a shift.", "Maintain Linux services and review operating metrics", "RESPONSIBILITY"),
    ("Use Docker and Kubernetes to reproduce container failures in a sandbox.", "Docker&Kubernetes", TOOL),
    ("Deploy workloads with Terraform or CloudFormation.", "Terraform|CloudFormation", TOOL),
    ("Support AWS services such as ECS, Fargate, DynamoDB and SNS.", "AWS", TOOL),
    ("Monitor GCP applications, e.g. GKE, GAR, CloudSQL and Cloud Run.", "GCP", TOOL),
    ("Use CloudWatch or Prometheus to investigate sudden changes in service latency.", "CloudWatch|Prometheus", TOOL),
    ("Build dashboards in Grafana and configure alert routing with Alertmanager.", "Grafana&Alertmanager", TOOL),
    ("Review logs in Loki or Splunk before escalating an incident to the service owner.", "Loki|Splunk", TOOL),
    ("Diagnose failed deployments with logs and metrics.", "Diagnose failed deployments with logs and metrics", "RESPONSIBILITY"),
    ("Maintain CI/CD pipelines using GitHub Actions or Jenkins.", "GitHub Actions|Jenkins", TOOL),
    ("Use ArgoCD to reconcile deployments after a rollback.", "ArgoCD", TOOL),
    ("Troubleshoot reverse proxies such as NGINX and Traefik.", "reverse proxies", TECH),
    ("Explain how DNS and HTTPS affect a request passing through a gateway.", "DNS&HTTPS", TECH),
    ("Inspect load balancers such as ALB and NLB.", "load balancers", TECH),
    ("Review firewalls and security groups before publishing services.", "firewalls&security groups", TECH),
    ("Apply IAM policies to restrict access to compute resources.", "IAM", TOOL),
    ("Support EC2 and document changes for the next shift.", "EC2", TOOL),
    ("Document incident timelines and root cause analysis.", "Document incident timelines and root cause analysis", "RESPONSIBILITY"),
    ("Clear communication is essential during incidents.", "communication", "SOFT_SKILL"),
    ("Demonstrate problem solving during cross-functional reviews.", "problem solving", "SOFT_SKILL"),
    ("Participate in on-call rotations.", "Participate in on-call rotations", "RESPONSIBILITY"),
    ("Basic gRPC knowledge for debugging gateway issues.", "gRPC", TECH, None, "Basic"),
    ("Investigate SSL termination failures.", "Investigate SSL termination failures", "RESPONSIBILITY"),
    ("Track changes in Jira and Confluence.", "Jira&Confluence", TOOL),
    ("Share progress through Slack or Google Workspace.", "Slack|Google Workspace", TOOL),
    ("Use ArgoCD to reconcile deployments after a rollback.", "ArgoCD", TOOL),
]
DOMAINS = [
    ("Data engineer", ["Apache Airflow", "dbt", "Snowflake", "Apache Spark"]),
    ("Backend developer", ["FastAPI", "PostgreSQL", "Redis", "RabbitMQ"]),
    ("Cloud engineer", ["Azure", "Terraform", "Pulumi", "Grafana"]),
    ("Data analyst", ["Power BI", "Tableau", "Excel", "Looker"]),
    ("ML engineer", ["TensorFlow", "PyTorch", "MLflow", "Ray"]),
    ("QA engineer", ["Playwright", "Selenium", "Cypress", "Jenkins"]),
]


def build(title, rows, required, target):
    lines, labels = [title, "Required qualifications:"], {}
    for i, (text, terms, category, *extras) in enumerate(rows):
        if i == required:
            lines.append("Preferred qualifications:")
        skills = terms.replace("|", "&").split("&")
        labels[text] = dict(skills=skills, priority="REQUIRED" if i < required else "PREFERRED",
                            relationship="ANY_OF" if "|" in terms else "ALL_OF" if "&" in terms else "SINGLE",
                            category=category, duration=extras[0] if extras else None,
                            proficiency=extras[1] if len(extras)>1 else None)
        lines.append(text)
    lines.extend(["Location: Remote", "Salary: Competitive"])
    if target > 300:
        lines.append("About us")
        for i in range(200):
            if len("\n".join(lines)) >= target-70:
                break
            lines.append(f"Regional office {i+1} supports the {title} program. Our teams share a library of "
                         "case studies, host monthly open houses and publish quarterly service updates.")
    return "\n".join(lines), labels


def cases():
    yield "development", "short", build("Junior DevOps Engineer", [(s+".",s,TOOL) for s in SHORT],5,200)
    # The repeated ArgoCD mention has the same required priority.
    yield "development", "devops", build("Junior DevOps Engineer", LONG[:24]+[LONG[-1]]+LONG[24:-1],25,4406)
    for i,(title,tools) in enumerate(DOMAINS):
        a,b,c,d = tools
        rows = [(f"Work with {a} or {b}.", a+"|"+b, TOOL),
                (f"Maintain {c} and {d}.",c+"&"+d, TOOL),
                ("Write change reports for service owners.", "Write change reports", "RESPONSIBILITY"),
                ("Advanced Linux administration.", "Linux", TECH, None, "Advanced"),
                ("3 years of operational experience.", "operational experience", "EXPERIENCE", "3 years")]
        for size in (200,1000,2500,4500,8000,15000):
            yield ("development" if i<3 else "holdout"), f"role{i}-{size}", build(title,rows,3,size)


class Scripted:
    """Line replay tests plumbing, never extraction accuracy."""
    name = model = "controlled"

    def __init__(self, labels):
        self.labels = labels
        self.calls = []

    def extract(self, lines):
        self.calls.append(lines)
        return {"requirements": [dict(self.labels[text],line=n) for n,text in lines.items() if text in self.labels]}
