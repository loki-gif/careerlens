"""Frozen Phase 7.4 role split. Each tuple names two responsibilities,
a paired stack, alternatives, an illustrative family and qualification cues."""
from .phase73_cases import build, TOOL, TECH

ROLES = [
    ("Release engineer", "Argo Rollouts", "Helm", "Buildkite", "CircleCI",
     "container registries", "Harbor", "Quay", "Bash",
     "Rehearse staged rollbacks before weekend releases", "Audit release manifests for drift"),
    ("Platform engineer", "Kubernetes", "Cilium", "Pulumi", "Crossplane",
     "service meshes", "Istio", "Linkerd", "Go",
     "Configure Kubernetes deployments for regional failover", "Troubleshoot Kubernetes networking during cutovers"),
    ("Payments backend", "Java", "PostgreSQL", "NATS", "Apache Kafka",
     "HTTP clients", "OkHttp", "Retrofit", "Kotlin",
     "Reconcile disputed payment events against the ledger", "Enforce idempotency on refund requests"),
    ("Web services developer", "JavaScript", "Node.js", "Express", "Fastify",
     "schema validators", "Zod", "Ajv", "TypeScript",
     "Version customer endpoints without breaking clients", "Measure cache hit rates under load"),
    ("Warehouse developer", "SQL", "dbt", "BigQuery", "Snowflake",
     "workflow tools", "Dagster", "Prefect", "Python",
     "Audit late records against source snapshots", "Rebuild historical balance partitions"),
    ("Streaming engineer", "Apache Flink", "Avro", "Pulsar", "Redpanda",
     "NoSQL databases", "Cassandra", "ScyllaDB", "Scala",
     "Tune watermark delays for out-of-order events", "Quarantine malformed events for replay"),
    ("Cloud migration engineer", "Azure", "Bicep", "Ansible", "Salt",
     "monitoring tools", "Datadog", "New Relic", "PowerShell",
     "Coordinate tenant migration windows", "Validate encrypted backups after regional moves"),
    ("Cloud operations analyst", "AWS", "CloudTrail", "Terraform", "OpenTofu",
     "cost tools", "Infracost", "Kubecost", "Linux",
     "Investigate unexpected spend across accounts", "Review temporary production access grants"),
    ("Insights analyst", "Power BI", "DAX", "R", "Julia",
     "survey tools", "Qualtrics", "Typeform", "Excel",
     "Define comparable retention cohorts", "Publish annotated forecasts for finance leads"),
    ("Applied ML engineer", "JAX", "Flax", "ONNX", "TensorRT",
     "experiment trackers", "MLflow", "Neptune", "NumPy",
     "Compare model drift across customer cohorts", "Profile memory during batch inference"),
    ("Automation tester", "Playwright", "Chromium", "Vitest", "Jest",
     "accessibility tools", "axe", "Lighthouse", "React",
     "Reproduce intermittent checkout failures", "Publish browser compatibility matrices"),
    ("Mobile QA engineer", "React Native", "Detox", "Appium", "Maestro",
     "device farms", "BrowserStack", "Sauce Labs", "Swift",
     "Verify offline sync after interrupted uploads", "Trace device crashes across OS versions"),
]


def samples():
    for i,(title,a,b,c,d,family,x,y,language,duty,second) in enumerate(ROLES):
        rows = [
            (f"Integrate {a} and {b} into the delivery workflow.",a+"&"+b,TOOL),
            (f"Use {c} or {d} for the next rollout.",c+"|"+d,TOOL),
            (duty+".",duty,"RESPONSIBILITY"),
            (f"Evaluate {family} such as {x} and {y}.",family,TOOL),
            ("2 years of production experience.","production experience","EXPERIENCE","2 years"),
            (f"Advanced {language} knowledge.",language,TECH,None,"Advanced"),
            (second+".",second,"RESPONSIBILITY"),
            ("A degree in Mathematics or Computing is preferred.","Mathematics|Computing","EDUCATION"),
            ("Present findings to engineering leads.","Present findings","SOFT_SKILL"),
        ]
        if i%3==0:
            rows.insert(6,rows[2])
        job,labels=build(title,rows,len(rows)-2,0)
        yield title,(job+"\nBenefits\nFlexible hours and a travel allowance.",labels)
