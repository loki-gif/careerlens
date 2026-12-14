# CareerLens project status

## Phase 3 closed

Replayed both live synthetic checkpoints against f801468 and verified all identity fields locally. Groq extracted 43/44 correct groups on development and 13/15 on holdout, with combined micro F1 95.73%. No rate limits across 20 jobs. See the [Phase 3.2 report](PHASE_03_2_PROVIDER_RESILIENCE_REPORT.md) for original fingerprints. SQL capabilities, Swift AND Kotlin, Advanced DAX, unfamiliar categories and wrapped statements remain limitations. These small synthetic datasets do not establish generalization.

Baseline 139 offline tests and the cached MiniLM regression passed. Preserve semantic defaults and keep resume matching local.
