"""Frozen fictional cases. Vertical bars denote separately positioned fragments."""
PAGES = ["""Professional Summary
Support analyst with
Python experience and SQL knowledge.
Skills
Databases & Caching: PostgreSQL, MongoDB,
Redis, SQL Queries, Data
Manipulation
Event-Driven Systems: Kafka fundamentals, Redpanda, De-
bezium, PostgreSQL Write-Ahead Logging
(WAL), Publish/Subscribe, WebSockets
Backend & API Development: Flask, REST APIs, Backend-for-Frontend (BFF)
Architecture, API Validation
Languages: Python, SQL, C++, C#, .NET, Node.js, CI/CD, HTTP/HTTPS
Tools: Git, Prompt Engi-
neering
Education
Bachelor of Science in
Computer Science
Training
Practical Python and SQL training for data prepa-
ration and statis-
tical analysis.
Projects
Orbit Relay
Agentic AI & Skills Hackathon – December 2026
- Built a Kafka-
compatible Redpanda pipeline for analytics.
- Worked with Docker-based infrastructure, Prometheus, Grafana and GitHub Actions.
Harbor Atlas
Internship Project
- Queried relational|and|NoSQL|databases for reporting and|analytical|workflows.
- Automated data prepa-""",
"""ration for nightly reports.
Beacon for
Regional Alerts
LAB Final Project
- Built Application|Security checks for Role-Based|Access|Control|(RBAC),|Session|Management.
- Implemented Argon2id|Password protection.
Signal Bridge
Final Year Project
- Built Event-driven services for Human-in-the-loop review.
- Tested Client-server integration with PostgreSQL."""]
TOKENS = "Kafka-compatible Event-driven Human-in-the-loop Client-server Backend-for-Frontend C++ C# .NET Node.js CI/CD HTTP/HTTPS PostgreSQL Argon2id".split()
SPACE = ["relational and NoSQL databases", "and analytical workflows", "Application Security",
         "Role-Based Access Control (RBAC), Session Management", "Argon2id Password"]
WRAPS = ["Prompt Engineering", "Debezium", "statistical analysis", "data preparation for nightly reports"]
SKILLS = ["Databases & Caching: PostgreSQL, MongoDB, Redis, SQL Queries, Data Manipulation",
          "Event-Driven Systems: Kafka fundamentals, Redpanda, Debezium, PostgreSQL Write-Ahead Logging (WAL), Publish/Subscribe, WebSockets",
          "Backend & API Development: Flask, REST APIs, Backend-for-Frontend (BFF) Architecture, API Validation"]
PROSE = ["Support analyst with Python experience and SQL knowledge.", "Bachelor of Science in Computer Science"]
TITLES = {"Built a Kafka": "Orbit Relay", "Worked with": "Orbit Relay", "Queried": "Harbor Atlas",
          "Automated": "Harbor Atlas", "Built Application": "Beacon for Regional Alerts",
          "Implemented": "Beacon for Regional Alerts", "Built Event": "Signal Bridge", "Tested": "Signal Bridge"}
# term, target statement, section, expected quality, level, constraint, gap substring, relevant
DEV = [
    ("Python", "Developed Python services for dispatch.", "projects", "DEMONSTRATED", None, "-", "", True),
    ("Git", "Git", "skills", "MENTION_ONLY", None, "-", "mention", True),
    ("version control", "Used Git to manage branches and merge code changes.", "experience", "DEMONSTRATED", None, "-", "", True),
    ("code repositories", "Configured GitHub Actions pipelines.", "projects", "INSUFFICIENT", None, "-", "related", True),
    ("Kafka", "Used Kafka-compatible Redpanda.", "projects", "INSUFFICIENT", None, "-", "related", True),
    ("SQL", "Experience with SQL.", "experience", "CONTEXTUAL", "Excellent", "UNVERIFIED", "skill evidence", True),
    ("Java", "Built mobile interfaces.", "projects", "INSUFFICIENT", "Basic", "UNVERIFIED", "no affirmative", False),
    ("SQL", "Basic SQL", "skills", "LEARNING_OR_FAMILIARITY", "Advanced", "BELOW", "below", True),
    ("Python", "Developed services using advanced Python techniques.", "experience", "DEMONSTRATED", "advanced", "MET", "", True),
    ("work eligibility", "Maintained public records.", "projects", "INSUFFICIENT", None, "-", "eligibility", False),
]
HOLDOUT = [
    ("ticketing systems", "Resolved support tickets in Jira.", "experience", "DEMONSTRATED", None, "-", "", True),
    ("ticketing systems", "Jira", "skills", "INSUFFICIENT", None, "-", "related", True),
    ("code repositories", "Created repositories on GitHub.", "projects", "DEMONSTRATED", None, "-", "", True),
    ("spreadsheets", "Built Excel formulas for invoices.", "experience", "DEMONSTRATED", None, "-", "", True),
    ("performance monitoring", "Monitored latency using Grafana dashboards.", "experience", "DEMONSTRATED", None, "-", "", True),
    ("SQL", "Managed PostgreSQL backups.", "experience", "INSUFFICIENT", "Excellent", "UNVERIFIED", "related", True),
    ("command-line tools", "Used Docker-based infrastructure.", "projects", "INSUFFICIENT", None, "-", "no supporting", False),
    ("machine learning", "Statistical learning algorithms", "skills", "INSUFFICIENT", None, "-", "no supporting", False),
    ("Go", "Beginner Go", "skills", "LEARNING_OR_FAMILIARITY", "Expert", "BELOW", "below", True),
    ("Rust", "Built tools with advanced Rust macros.", "experience", "DEMONSTRATED", "advanced", "MET", "", True),
]
