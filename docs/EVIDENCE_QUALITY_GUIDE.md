# Reading evidence quality

Attribution connects an action to the candidate, the relevant skill and the source project or experience. A technology in a project is useful context. It may describe the team, environment or a compatible product.

“Worked with Docker-based services, Prometheus, Grafana, Alertmanager, and GitHub Actions” placed each term in project context without a specific candidate action. The original action rule could not find a qualifying verb before the term and comma boundaries limited propagation. CONTEXTUAL was justified. The revised exposure explanation makes this visible across the list. Adding more tools does not increase the strength of this claim.

| Synthetic evidence | Interpretation |
|---|---|
| Configured Docker containers | DEMONSTRATED for the specific action |
| Our team implemented the platform | CONTEXTUAL without personal contribution |
| Skills list | MENTION_ONLY |
| Learning Kubernetes | LEARNING_OR_FAMILIARITY |
| No experience with Terraform | NEGATED |
| A Kafka-compatible replacement | INSUFFICIENT for operating Kafka |

Limited contribution and container configuration patterns now recognize concrete work. Team or platform actions and substitutes receive more conservative treatment. Read the original snippet before drawing conclusions. Rules can misunderstand pronouns, negation scope and multiline lists.

The scoring formula did not change. With eight short-job requirements and four contextual links, the regression fixture yields 6 of 18 weighted points, or 33.33%. Credit may change when the underlying evidence label changes. Neither similarity nor alignment verifies proficiency, credentials or probability of hiring. Null means no assessable denominator.

Run `python -m scripts.quality73` for the 25-case regression. Rows of the confusion matrix are expected classes and columns are predictions. Precision measures correctness among predictions, recall measures recovery of expected labels and macro F1 averages the harmonic means equally across classes. The cases informed the fixes and do not measure generalization.
