# CareerLens design system

## Reading order

The first decision is whether the comparison covers the right work. Give scope and evidence more prominence than diagnostics. The magnifier and check identify CareerLens. Keep charts next to their numeric labels and use explicit outcome words. Avoid success gauges that imply a hiring verdict.

Use locally packaged Inter Variable with system fallback, 15px body text and 1.55 leading. In frontend/src/style.css the ink is #132733, secondary copy #526573, teal #06776e, dividers #dce3e7 and canvas #f6f8f9. Shared panels use 16px corners, subtle shadows and a 24px spacing token. Reserve strong fills for primary actions. Keep related metadata inside its panel. Preserve visible focus, native inputs, labelled meters, named buttons, text alternatives and the dialog focus boundary. Use small screens to test long technology names, filenames and error messages. Let grids stack, filters wrap and navigation collapse into the menu.

## Audit and decisions

| Screen | Friction in baseline | Main action and change |
| --- | --- | --- |
| New analysis | Mode choice competes with documents | Follow the steps, start with local NLP where available and inspect mode help before running |
| Privacy and settings | External scope easy to overlook | Read privacy context in the flow and keep separate explicit permissions |
| Overview | Diagnostics precede interpretation | Compare alignment with coverage and bounds first, then inspect priorities, strengths and next actions |
| Requirements | Large lists hide review state | Combine category, review, priority and text filters. Inspect AND versus OR and source details |
| Review | Consequences of revision easy to miss | Edit drafts, preview and apply together with guidance on dependent results |
| Evidence | Match origin hard to isolate | Search, filter by method and expand linked assessments, constraints and similarity |
| Gaps | Hard to get from finding to action | Follow the action to check requirements, get suggestions or plan practice |
| Recommendations | Actions blend into context | Highlight the next action while retaining evidence, references and limitations |
| Roadmap | Weekly capacity hard to compare | Compare meters, inspect sessions and project status and save progress |
| Export | JSON alone for sharing | Choose a report, review disclosure options and download a dated revision |

## Implementation and checks

App owns navigation and the current analysis. New, Views, Review, Recommendations and Roadmap consume the existing API. Keep shared controls in ui.tsx. ReportDownload uses the existing dialog and task lifecycle. Options exist only for the mounted form. The typed API adapter handles binary success separately from JSON errors. Keep the existing lazy Recharts contribution view and text values. No additional browser library is required.

Use the [verification report](PHASE_10_UI_UX_AND_REPORT_EXPORT_REPORT.md) for the screenshot matrix and measurements. Inspect the 375px view as well as desktop. Browser automation checks page overflow and axe rules. Keyboard checks cover dialog use. Screen reader and physical mobile testing remain open.
