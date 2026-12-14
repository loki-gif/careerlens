# CareerLens visual and interaction guide

The workspace keeps input, evidence and actions visible together. On desktop a dark navigation column separates analysis views from the document canvas. At 950 CSS pixels or below the column becomes a keyboard-accessible navigation dialog. The upload grid collapses below the Tailwind medium breakpoint. Avoid fixed-width report tables on narrow screens.

| Token or component | Usage |
|---|---|
| Ink #132733 | Navigation and dark surfaces |
| Canvas #f6f8f9, surface white | Background and reports |
| Teal #06776e | Primary action, active marks and meters |
| Muted #526573, line #dce3e7 | Supporting labels and borders |
| Amber #804509 on #fff6e4 | Warnings with explicit text |
| Inter Variable | Local typography, 15px body, 19px section headings, 32px report title |
| Panel | 16px radius, 24px padding reducing to 19px, restrained shadow |
| Controls | 9px radius, visible blue focus outline, 42px standard minimum height |

Tokens and reusable classes live in frontend/src/style.css with [Tailwind's Vite integration](https://tailwindcss.com/docs/installation/using-vite). The local review.svg illustration is decorative. Lucide icons accompany text or accessible names. Native buttons, fields, details and meters provide keyboard semantics. Radix handles modal focus containment and Escape. Motion is disabled under reduced-motion preferences.

Read each meter alongside its label and numeric text. A null value omits the meter. Conditional alignment appears with coverage and both bounds. Teal indicates known weighted points in contribution bars, pale teal indicates unresolved range. Adjacent text conveys the same information. The chart is excluded from keyboard navigation. Avoid inferring employer selection likelihood from any color, bar or score. See [verification](PHASE_07_2_FRONTEND_IMPLEMENTATION_REPORT.md) for tested widths and remaining manual checks.
