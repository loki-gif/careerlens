# CareerLens status • 14 December 2026

## Phase 4 completed

Local hybrid retrieval is optional. Semantic remains the default. Hybrid evaluates individual members, exact terms and aliases, evidence claims, explicit qualifications and logical groups. No overall score. See the [Phase 4 report](PHASE_04_HYBRID_MATCHING_REPORT.md) and [README](../README.md).

## Verified

205 offline tests passed with two opt-in skips. The separate cached MiniLM regression passed. Hybrid recall@3 was 96.97% on 32 synthetic development cases and 100% on 14 holdout cases. Quality accuracy was 33/34 and 15/16 on retrieved pairs. All group outcomes matched labels. The 0.45 hybrid cutoff was selected on development only.

## Risks and next work

These small structured fixtures do not evaluate full resume parsing or establish production accuracy. Duty paraphrases, mixed clauses, qualifications and extraction omissions need review. Expand independently annotated full-document tests before Phase 5 scoring and gap analysis. Keep uncertain cases reviewable.

## Phase 3 closed

Replayed both live synthetic checkpoints against f801468 and verified all identity fields locally. Groq extracted 43/44 correct groups on development and 13/15 on holdout, with combined micro F1 95.73%. No rate limits across 20 jobs. See the [Phase 3.2 report](PHASE_03_2_PROVIDER_RESILIENCE_REPORT.md) for original fingerprints. SQL capabilities, Swift AND Kotlin, Advanced DAX, unfamiliar categories and wrapped statements remain limitations. These small synthetic datasets do not establish generalization.

Baseline 139 offline tests and the cached MiniLM regression passed. Preserve semantic defaults and keep resume matching local.
