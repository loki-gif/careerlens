# How CareerLens builds evidence-grounded recommendations

Phase 10 [alignment downloads](PDF_REPORT_GENERATION_GUIDE.md) can include current validated or guidance-only suggestions with resolvable references. Details require opt-in. Export reads saved results without contacting a provider. Revision changes invalidate previous suggestions.

## Phase 8.2 | Current scope

Every published revision clears advice and invalidates the signed preview even when confirmation leaves all matches unchanged. The backend selects local targets and builds the full context only upon request. An active job member is never a resume citation. Edited labels and members pass through the sensitive-context guard. Private review notes stay out of prompts. A new external request requires a new disclosure and explicit approval. See [revision boundaries](RECOMPUTATION_AND_REVISION_ARCHITECTURE.md).

## Phase 7.3 | Local verification

Partial extraction limits recommendation scope to accepted requirements. Postal address detection extends the sensitive-context guard. Treat all filters as heuristics. Controlled Edge replay returns local selections through the provider interface and tests authorization and references. Real generation is pending separate permission. [Verification guide](FULL_STACK_TESTING_GUIDE.md).

Retrieval-augmented generation (RAG) means finding relevant source material before asking a model to produce an answer. In CareerLens a model can generate a small structured plan. The application checks the plan and assembles advice from approved passages. The default workflow has generation switched off.

## Follow a requirement through the system

Suppose a job requires SQL. The resume has a skills section listing SQL, with no example of practical use.

1. The file reader extracts text from TXT, PDF or DOCX. The resume parser keeps the skills entry as one statement, for example E1. The job extractor gives the SQL requirement its own ID, R1.
2. Hybrid matching combines exact terms, recognized aliases and embedding similarity. The statement is a mention. Scoring assigns .25 under the default policy and identifies a demonstration gap. These conclusions describe the supplied text.
3. Recommendation selection finds R1's gap. It reuses the hybrid results and checks the other statements for direct mentions. This check can find a denial below the normal retrieval cutoff. A conflict changes the recommendation to a review request.
4. The guidance index retrieves G2, the approved section about technical skill lists. That document explains how to improve a list entry. Only E1 is evidence about this resume.
5. A context contains R1, the relevant E1 statement, the gap and limitations, G2 and an opaque request identifier. Unrelated sections, raw files and project titles are left out. The application preserves the evidence link to the original source locally.
6. Rule-based mode selects G2 locally. In authorized RAG mode a language model generates a plan specifying the advice references and their order. It can also select a supported statement to quote in eligible highlight cases. SQL here has no demonstrated usage, so the bullet must be null.
7. The validator checks the request identifier, R1, allowed category, E1 and G2 against this exact context. The renderer uses the approved guidance to ask for an example only if SQL was genuinely used. A generated claim about managing a database would be rejected.

## What happens inside retrieval

A chunk is a retrievable unit. Resume statements keep their section and attribution through E IDs. Each guidance heading has an original stable G ID. The chunker combines complete paragraphs within the size limit and numbers overflow sections. It refuses an oversized single instruction to preserve its conditions.

An embedding converts text into a list of numbers. Similar meanings often produce vectors that point in similar directions. Cosine similarity divides the dot product by the lengths of the two vectors. It measures direction, so a high value can indicate related wording even if one sentence denies the other. It cannot verify that someone did the work.

The knowledge base uses a category filter, semantic similarity and shared terms. For example, the mere word learning in the reason for a Docker gap should not select a machine learning exercise. Domain-specific practice material requires a topic in the actual requirement. Resume retrieval is more conservative. A semantic association alone cannot authorize sending or quoting a statement.

The existing MiniLM model already produces embeddings. No training is needed to embed another guidance paragraph. Twenty vectors fit comfortably in memory. A matrix comparison searches them all without a separate service or vector database. The cache stores only public guidance vectors and is lost on process exit.

## Why separate guidance from a factual quote?

The old provider form had a text box even for advice about an unknown qualification. A non-null value, even an empty string, caused the whole response to fail. Plan-v2 removes that box. In the SQL example the provider can select guidance and cite the list entry. The strict conditional schema has no highlight field. For an eligible practical example the model selects an evidence identifier or null. Only CareerLens can copy the original statement into the report.

The validator first checks context, requirement, category, all evidence references and one or two approved guidance references. If an otherwise coherent plan selects a cited statement that cannot be highlighted, the renderer can keep guidance alone and records the rejected component. Invented references, replay, extra text and unapproved actions invalidate the plan. A contradictory pair requires both references. A partial group shows outcomes for each member. Provider failure in auto mode produces labeled local advice. [Phase 6.1 verification](PHASE_06_1_LIVE_RAG_STABILIZATION_REPORT.md) separates these outcomes.

## Where trust stops

Authorized generation sends a system instruction and one bounded JSON context to a provider. Retrieved strings are data. There are no tools or commands. The model has no way to write the resume or change alignment. Strict JSON constrains the shape. Local validation separately checks citations and candidate claims. An existing identifier could point to an unrelated statement, so existence alone is insufficient. The validator requires an exact cited demonstration for an optional factual bullet. Contexts have fresh IDs to prevent reusing plans across requests.

If the resume instead reports three months of SQL while the role requires three years, the response asks for qualification review. It cannot turn months into years. If extraction omitted another requirement, that omission remains outside the score. Check the original job description before acting on recommendations.

External use requires explicit consent and a separate generation mode. Pattern checks can miss private details and prompt attacks. Review and de-identify the input first. Every recommendation needs confirmation. Use the [Phase 6 report](PHASE_06_RAG_IMPLEMENTATION_REPORT.md) for commands, measurements and limitations.
