# Resume parsing and normalization

## From document to evidence

TXT uses UTF-8. DOCX extraction reads paragraphs. PDF uses pypdf text objects in stream order. For diagnostics, `pdf_page_text(page)` returns the original decoder output and spacing-adjusted text. No input document is rewritten. The CLI and API consume the adjusted string. The normal application does not store both raw and normalized resume text or a character-level edit map. The synthetic evaluation retains the decoder baseline and normalized output separately.

### Positioning and whitespace

A PDF can represent word gaps as offsets between text fragments. In the positioned fixture a negative adjustment of 120 text units between words fell below the installed decoder's synthetic-space trigger. Two phrases were already concatenated before cleaning. The second pass checks short alternating TJ arrays of ASCII alphabetic words and numeric offsets. It requires gaps of at least 100 units in the spacing direction, fragments of at least three letters, and five letters each for isolated pairs. A unique literal concatenation with word boundaries must also appear exactly once in the decoded text. Conflicting segmentations are ignored. This heuristic can still misinterpret kerning. It cannot recover an arbitrary concatenation with no position evidence.

### Line wraps

A lowercase continuation previously caused every trailing hyphen to disappear. The cleaner now removes the hyphen for a limited set of likely word endings and retains it otherwise. The fixture tests both prioritization and Kafka-compatible. Spaces before a dot followed by a word character are preserved for names such as .NET. Some genuine hyphenations and literal compounds remain ambiguous. Check the original document.

Hybrid evidence construction joins a skills continuation after a comma unless a heading, bullet, new label or contact boundary intervenes. It skips explicit page counters and recognizes selected metadata prefixes beneath titles. Separate project bullets are split independently. Comma-ended bullets can continue through capitalized product names. A short title-cased line can start a new project. These are layout heuristics. Event names without a recognizable prefix, repeating headers and complex column orders can still lead to incorrect titles or merged records.

## Reproduction

The synthetic fixture definitions and expected claims are in scripts/evaluate83.py. The positioned PDF uses TJ offsets to simulate typeset spacing. It was generated with pypdf, without a LaTeX engine. The separate columns probe places the two pages side by side in known reading order. It does not validate interleaved columns. Scanned images, OCR, DOCX tables and arbitrary visual layouts remain outside the verified scope. See the [evaluation report](PHASE_08_3_REAL_WORLD_GENERALIZATION_REPORT.md).
