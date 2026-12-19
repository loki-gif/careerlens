# Learning roadmap architecture

## Workflow

```mermaid
flowchart LR
  A[Resume and job] --> B[Local analysis]
  B --> C[Active revision]
  C --> D[Member assessments]
  D --> E[User requests roadmap]
  F[Preferences] --> E
  E --> G[Local planner]
  G --> H[Weekly practice]
  H --> I[Self-reported progress and export]
```

The explicit request reads AnalysisResult.alignment.contributions. These are the same scored members and qualification states used by gap analysis. The planner does not parse displayed gap text or feed results back into scoring. It uses active requirement IDs to recover categories and stores evidence IDs for inspection. The analysis API still returns its existing contract. Local and external recommendations remain separate. No model, secret, consent or provider is needed by the planner.

## Prerequisites

```mermaid
flowchart LR
  A[Skill or alias] --> B{Reviewed exercise?}
  B -- No --> C[Explain missing resource]
  B -- Yes --> D[Collect required ancestors]
  D --> E[Skip covered or assumed nodes]
  E --> F{Deferred dependency?}
  F -- Yes --> G[Defer path]
  F -- No --> H[Topological schedule]
  I[Optional background] -.-> H
```

The graph has fixed stable IDs, validated by graphlib. Reverse topological traversal collects prerequisite closure without recursion. Forward filtering orders the remaining nodes. A demonstrated active member or an explicit already-known selection may supply background. No inference from neighboring technologies. A deferred prerequisite blocks the path. This algorithm does not search for skills outside active assessments.

## Scheduling

```mermaid
flowchart TD
  A[Scored groups] --> B[Choose unmet members]
  B --> C[Classify and merge objectives]
  C --> D[Sort by priority, focus, shortfall, context, effort and name]
  D --> E[Resolve path and trim optional depth]
  E --> F{Complete path fits?}
  F -- No --> G[Explain deferral]
  F -- Yes --> H[Split work at weekly boundaries]
  H --> I[Add project when compatible and affordable]
```

career-roadmap/v1 handles mandatory members separately and skips satisfied alternatives. For unsatisfied alternatives the deterministic order considers deferral, explicit choice, direct evidence, resource availability, prerequisite count and name. Illustrative examples stay with the extracted parent. Duplicate targets of a common disposition class merge references. Conflicting or incomplete groups without usable members need requirement review first.

- LEARNING_GAP means affirmative support was not retrieved. Check existing knowledge.
- PRACTICAL_EXPERIENCE_GAP covers mentions or familiarity.
- DOCUMENTATION_GAP covers unclear context or contradictions. Review first. A contextual claim can receive requested practice.
- PROFICIENCY_GAP covers explicit lower levels. The estimate covers a practice sample only.
- QUALIFICATION_UNVERIFIED asks for level, date or credential confirmation. Duration, degree and credential questions remain manual. A skill with unresolved level can receive suggested practice.
- RELATED_EXPERIENCE uses a directional context or compatibility reference as a possible starting point. Qualification uncertainty takes precedence when applicable.
- ADMINISTRATIVE_REVIEW keeps local administrative conditions outside the schedule.

Within required, unspecified and preferred tiers the sort favors user focus, explicit shortfalls, evidence with an unverified level, then shorter lessons and stable names. A compact plan can leave out an optional depth extension. Explicit advanced objectives retain their own paths. The scheduler is greedy and does not optimize global utility. Hours are approximate whole-hour budgets. Split sessions share a deliverable. One optional two-hour integration project follows compatible scheduled work. Once enough core outputs exist, project mode reserves two hours ahead of preferred extras. Required paths always take precedence over this reservation. The matching policy, thresholds and weights are untouched.

## Progress lifecycle

```mermaid
stateDiagram-v2
  [*] --> NOT_STARTED
  NOT_STARTED --> IN_PROGRESS
  IN_PROGRESS --> COMPLETED
  COMPLETED --> NOT_STARTED
  IN_PROGRESS --> SKIPPED
  IN_PROGRESS --> DEFERRED
  SKIPPED --> IN_PROGRESS
  DEFERRED --> IN_PROGRESS
```

Typical transitions shown. Users may correct any status directly. Only COMPLETED contributes to the rounded percentage of sessions. All remaining states stay in the denominator. A milestone needs all its sessions complete. Hours studied are independently reported. No completion prerequisite lock or assessment is implied.

## Revisions

```mermaid
flowchart LR
  A[Stored plan] --> B{Revision and versions current?}
  B -- Yes --> C[Compare plan ID and write version]
  C --> D[Atomic progress write or explicit replacement]
  B -- No --> E[Stale marker only]
  E --> F[Explicit regeneration without old progress]
  A --> G[Delete or expiry]
  G --> H[Analysis and plan inaccessible]
```

An envelope binds the plan to its analysis. Each replacement has a fresh identity and a fingerprint of the sorted preferences. Identical inputs yield the same schedule, excluding the random identity. Updates compare the immutable store entry at publication. Existing recommendation writes retain the plan. Any applied revision, including confirmation, invalidates it. Regeneration on a current revision can retain only matching exercise IDs, requirement references, session ranges and assumed background. Project progress never transfers. The original fixed expiry and shared storage limit remain in force. Export includes user notes and IDs. No browser persistence or import is implemented.
