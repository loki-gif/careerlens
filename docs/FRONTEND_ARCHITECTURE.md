# CareerLens browser architecture

## Phase 8.1 processing

New.tsx uses taxonomy availability and clears job approval when mode changes. Scope.tsx shows method, counts, local decisions, conflicts and unknowns. Views.tsx retains sources, groups, illustrative members and contributions. validate.ts checks local decisions and filtered spans before rendering. No client-side scoring or automatic external resubmission. Configuration and reports use regenerated OpenAPI types. [Verification](PHASE_08_1_LOCAL_HYBRID_EXTRACTION_REPORT.md).

## Phase 7.3 | Local verification

Scope.tsx renders eligible line processing separately from scored coverage and groups warnings behind disclosure. New.tsx requests job permission independently of recommendation approval. Views.tsx preserves source context for review. validate.ts checks runtime HTTP responses before consumption. [Browser verification](FULL_STACK_TESTING_GUIDE.md) covers retained uploads, late replies and expiry.

[Start locally](../frontend/README.md) · [HTTP contract](API_CONTRACT.md)

## From an input to a report

A React component is a function that describes part of the screen. Props are values passed into it, such as configuration or a report. State remembers a changing selection, draft or pending operation. In New.tsx the form owns File objects and job text. A user can switch input methods. Only the active method is submitted. Replacing the job or changing its mode clears job authorization.

[Vite](https://vite.dev/guide/) serves the app in development and bundles it for production. main.tsx mounts the router and TanStack Query. [React Router](https://reactrouter.com/start/declarative/installation) selects the view from the fragment after # without requesting a new HTML document. The fragment stays out of HTTP requests to Vite. It can appear in browser history.

| Route | Component |
|---|---|
| #/ | New |
| #/analysis/:id/overview | Overview and lazy Contribution |
| #/analysis/:id/requirements | Requirements, optional ?ref= requirement ID |
| #/analysis/:id/evidence | Evidence and Citation |
| #/analysis/:id/gaps | Gaps |
| #/analysis/:id/recommendations | Recommendations, Approval and Highlight |

App.tsx provides navigation and retention actions. Privacy settings, source inspection, external preview and deletion use Radix dialogs. Analysis pages wait for a valid backend report. A filename is known only during in-app submission. There is no history list.

## Boundary and state

TypeScript interfaces describe the shape of an object at development time. [openapi-typescript](https://openapi-ts.dev/cli) generates those descriptions in schema.ts from the backend snapshot. api.ts uses schema types for all ten operations, plus a local input union for mutually exclusive pasted text or File. HTTP requests carry fields to FastAPI and return JSON or a download. FormData creates multipart sections for files and text and lets the browser set the boundary. The client checks file type, size and pasted code points for quick feedback. Backend parsing and content limits remain authoritative. The client checks status, media type, API version, key report fields and record identity. It does not exhaustively validate every nested value at runtime.

[TanStack Query](https://tanstack.com/query/latest/docs/framework/react/installation) tracks server data, loading and errors. Inactive entries have zero retention. Report and citation keys include the analysis ID. Health and active report reads refresh every 30 seconds, subject to browser throttling. Reads do not prolong retention. Only a TTL is available. The server supplies no timestamp for an accurate countdown. Missing records and deletion clear the report and related queries and close the workflow. Destroying pages releases local drafts, approvals and confirmation state. No storage adapter, service worker or telemetry.

useTask guards concurrent submissions and ignores aborted responses. Stopping a wait cannot cancel work already started by the backend. No automatic submission retries. Server-generated messages and request IDs are shown without raw response bodies. File export uses a temporary object URL revoked after the download starts.

## Interpretation and consent

Views.tsx formats returned fractions, bounds, outcome counts, assessment coverage and weighted contributions. Quality counts describe requirement members, not unique resume lines. Backend order guides gap review. Satisfied alternatives are excluded. Source panels fetch the original record or approved guidance. React escapes the text. An exact validated highlight must match a cited statement before manual confirmation unlocks copying.

Local curated analysis and rule-based advice are the defaults. External extraction can send eligible job text when separately approved. RAG and external auto generation use a local preview showing selected data and detailed context fields. Only the confirmation action sends both the preview token and affirmative permission. Closing the dialog discards the preview. Stale approval triggers a fresh local preview and requires another decision. Auto can explicitly run with consent withheld. Provider availability is a configuration signal, not a successful call. Read mode, fallback, decision and abstention labels together. Filtering can miss personal details. Local deletion cannot retract a transmission.
