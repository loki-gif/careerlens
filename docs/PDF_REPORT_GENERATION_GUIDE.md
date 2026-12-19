# PDF reports for a temporary analysis

Choose **Alignment PDF** in the analysis or **Roadmap PDF** on a current plan. Review options each time. Files remain on your device after the local session ends. Anyone with a copy can read it.

```mermaid
flowchart TD
 A[React options] --> B[POST identity and flags]
 B --> C[FastAPI body limit and typed schema]
 C --> D[Read current temporary entry]
 D --> E{Identity and revision current?}
 E -->|No| X[Controlled error]
 E -->|Yes| F[Project alignment or check plan ID and version]
 F --> G[ReportLab A4 in memory]
 G --> H{Same live entry?}
 H -->|No| X
 H -->|Yes| I[PDF attachment and browser download]
```

## Contract

POST under /api/v1/analyses/{analysis_id}/reports/. All examples use placeholders. Supply the current IDs and numeric versions from the API.

**alignment**

```json
{"analysis_id":"example","revision":0,"evidence":false,"sources":false,"advice":false}
```

Includes summary, bounds, counts by priority and outcome, active requirements, review status, member assessments, constraints, evidence IDs, strengths, gaps, actions and policy limitations. Detailed mode is controlled by individual switches. Evidence adds linked statements and titles. Sources adds job excerpts. Advice adds current eligible suggestions with references. Missing suggestions are labelled. Inconsistent recommendation identity or revision blocks requested advice. References must resolve before inclusion.

**roadmap**

```json
{"analysis_id":"example","revision":0,"plan_id":"current-plan","version":0,"exercises":true,"notes":false}
```

Includes creation date, capacity, goal priorities and reasons, weekly work, progress, deferred items and limitations. Exercises adds resource provenance, instructions, prerequisites, deliverables and checks including project resources where present. Progress notes are opt-in. Use the latest version after saving progress.

Extra fields and invalid types are rejected. The 16 KiB request limit applies. A missing analysis returns 404, conflicting state 409 and oversized input 413. Render failure gives a generic 500 with JSON export as an alternative. Success returns application/pdf with a fixed CareerLens-alignment.pdf or CareerLens-roadmap.pdf filename. Generating a PDF does not generate advice, modify the analysis or renew expiry.

## Implementation and limits

ReportLab 5.1.3 adds a Python dependency for measured text and explicit A4 page control. No browser printing, remote services, PDF JavaScript bundle or HTML interpretation is needed. The renderer serializes access to shared font registration, wraps by measured width, breaks long tokens and repeats the brand, UTC export date, revision and page number. It limits output to 160 pages. It tries Windows Arial, DejaVu Sans and packaged Vera locally. Unsupported glyphs may prevent export. Test the font and script in use. PDF layout can differ across platforms. The tests use pypdf for text and development-only pypdfium2 for geometry and rendering. Recheck them when changing fonts or upgrading dependencies.

The API selects fields from its current entry. It accepts no client-supplied report body, template, filesystem path or URL. It excludes raw documents, internal IDs for the session, request logs and provider configuration. A pattern filter masks common contact and secret formats. It cannot identify every personal detail and may mask long numbers. Even minimal reports contain requirement and assessment details. Review all files before sharing. JSON has different disclosure rules. Analysis identifiers grant access in this local single-user application. Keep the server on loopback and identifiers private.

See [verification](PHASE_10_UI_UX_AND_REPORT_EXPORT_REPORT.md) for commands and synthetic examples.
