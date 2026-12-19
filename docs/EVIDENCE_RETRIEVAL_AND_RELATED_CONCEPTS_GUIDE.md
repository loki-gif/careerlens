# Evidence retrieval and related concepts

The hybrid matcher uses the existing MiniLM encoder, 0.45 semantic retrieval threshold and top three candidates per member. It combines exact and canonical wording, directional related context, and semantic candidates. Direct matches sort first by assessment quality, section, similarity and evidence ID. Related context precedes purely semantic matches. There is no reserved project slot.

| Requirement | Inspectable context | Limitation |
|---|---|---|
| Kafka | Kafka-compatible products | No native Kafka inference |
| SQL | PostgreSQL, Postgres or MySQL | No query or proficiency inference |
| Code repositories | Git, GitHub, GitLab or Bitbucket | No assumed repository management |
| Version control | Git or Subversion | No assumed workflow scope |
| Performance monitoring | Prometheus or Grafana | No automatic log analysis |
| Ticketing systems | Jira, ServiceNow or Zendesk | No ticket resolution inference |
| Spreadsheets | Excel or Google Sheets | No proficiency inference |

Directional links apply to projects, experience and skill lists. In Phase 8.3.1 a separate ACTIVITY route checks an entire project or experience statement against a small set of tool, verb and object patterns. Explicit Git branching and merging can demonstrate version control. SQL row updates can demonstrate database operations. PostgreSQL foreign key design can demonstrate relational concepts. The reverse inferences are unsafe. Activity candidates rank alongside lexical matches and retain the original evidence ID. They do not manufacture lexical offsets or confirm a level. See the [evaluation](PHASE_08_3_1_EVIDENCE_AND_PARSING_RELIABILITY_REPORT.md).

 Compatibility suffix handling also works in other sections. Related-only candidates have no lexical hits and carry INSUFFICIENT assessment. Exact claims elsewhere in the statement are evaluated separately from compatibility mentions. A term such as Apache Kafka may match Kafka as a lexical alias. Product relationships never become synonyms.

Qualification matching requires affirmative lexical evidence with an appropriate constraint. Scoring and gap formulas remain unchanged. Related context does not independently add direct evidence credit. The local recommendation sweep excludes ordinary product-only links. Explicit compatibility statements can remain limited context with the existing citation and validation checks. External recommendations still require a separate current preview and permission.

These heuristics are directional and incomplete. A relationship in a job posting is separate from a candidate claim. Inspect the source before drawing conclusions. See [measured retrieval results](PHASE_08_3_REAL_WORLD_GENERALIZATION_REPORT.md).
