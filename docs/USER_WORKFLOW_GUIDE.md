# Using CareerLens locally

```mermaid
flowchart TD
 A[Resume and job] --> B[Check privacy and analyze]
 B --> C[Overview and coverage]
 C --> D[Requirements and evidence]
 D --> E{Scope correct?}
 E -->|Edit| F[Draft and preview]
 F -->|Apply revision| C
 E -->|Yes| G[Gaps]
 G --> H[Recommendations]
 G --> I[Generate roadmap]
 I --> J[Save progress]
 J --> K[Roadmap PDF or JSON]
 C --> L[Alignment PDF or JSON]
 H --> L
```

1. Start the local API and frontend as described in the README. Upload a text-based resume and paste or upload the job. Check the filenames, extraction mode and settings. Use local NLP for offline work. Permission to process a job externally is separate from permission for external advice.
2. Analyze and wait for the overview. Check warnings first if extraction is incomplete. Alignment summarizes assessed work. Low coverage means substantial uncertainty even with high alignment. The bounds illustrate possible unresolved credit. No active requirements calls for checking the job and extraction mode.
3. Open Requirements. Filter to required items and expand the source. AND needs all members and OR permits alternatives. Inspect related matches in Evidence explorer. Similarity alone cannot confirm experience. Clear filters if the list is empty.
4. Correct an inaccurate group in Review requirements. Save the draft, inspect the change preview and apply only if correct. Recheck updated gaps. Generate fresh recommendations and a new roadmap after changing scope.
5. Use gap explanations to choose between documenting real work and learning. Check each recommendation against its references. Never claim a suggested project as completed.
6. Set weekly capacity and duration in Learning Roadmap. Generate, expand a week, mark a session and save progress. Review deferred goals. Progress cannot change evidence or scores.
7. Use Alignment PDF or Roadmap PDF, inspect the options and download. JSON remains available for structured data and may contain additional private details. See the [PDF guide](PDF_REPORT_GENERATION_GUIDE.md). Delete downloaded files separately.

If an export fails, check the current revision, refresh the active plan or try fewer details. A missing or expired analysis requires starting again. Restarting the API clears temporary state. On a phone, open navigation to switch sections.
