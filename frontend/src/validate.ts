import type { Report, S } from "./api";
const text = (v: unknown) => typeof v === "string" && v.trim().length > 0;
const strings = (v: unknown) => Array.isArray(v) && v.every(text);
const fraction = (n: unknown) =>
  n === null || (typeof n === "number" && n >= 0 && n <= 1);
const id = (v: string) => text(v) && /^[\w-]+$/.test(v);
const object = (v: unknown) =>
  !!v && typeof v === "object" && !Array.isArray(v);
export function validAdvice(r: S["Recommendations"]) {
  return (
    id(r.analysis_id) &&
    strings(r.warnings) &&
    Array.isArray(r.decisions) &&
    Array.isArray(r.abstentions) &&
    Array.isArray(r.recommendations) &&
    r.recommendations.every(
      (i) =>
        ["VALIDATED", "GUIDANCE_ONLY", "REJECTED"].includes(i.validation) &&
        text(i.title) &&
        strings(i.evidence_refs) &&
        strings(i.guidance_refs) &&
        strings(i.limitations),
    )
  );
}
export function validPreview(p: S["Preview"]) {
  return (
    text(p.provider) &&
    text(p.model) &&
    text(p.preview_token) &&
    strings(p.warnings) &&
    Array.isArray(p.contexts) &&
    p.contexts.every(
      (c) =>
        text(c.requirement) &&
        Array.isArray(c.constraints) &&
        Array.isArray(c.evidence) &&
        c.evidence.every((e) => id(e.id) && text(e.text)) &&
        Array.isArray(c.guidance) &&
        c.guidance.every((g) => id(g.id) && text(g.content)),
    )
  );
}
export function validReport(a: Report) {
  const e = a.metadata?.extraction,
    x = a.alignment;
  if (
    !id(a.analysis_id) ||
    (a.review != null && (
      a.review.analysis_id !== a.analysis_id ||
      !Number.isInteger(a.review.revision) ||
      !Array.isArray(a.review.history) || !Array.isArray(a.review.sources) ||
      !Array.isArray(a.review.dismissed) || !Array.isArray(a.review.items) ||
      !a.review.items.every(i=>id(i.current?.id) && text(i.current.text) &&
          Array.isArray(i.current.sources) && Array.isArray(i.current.skills)) ||
      a.review.active !== a.results.length
    )) ||
    !e ||
    !["dynamic", "curated", "local", "hybrid"].includes(e.method) ||
    (["local", "hybrid"].includes(e.method) && !e.local) ||
    (e.local && (!text(e.local.version) || !strings(e.local.conflicts) ||
      !text(e.local.enrichment) || !Array.isArray(e.local.statements) ||
      !e.local.statements.every(s => Number.isInteger(s.line) && s.source?.start >= 0 &&
        ((s.decision === "excluded" && s.source.text === "" && s.source.start === s.source.end) ||
          (text(s.source.text) && s.source.end > s.source.start)) && strings(s.examples) &&
        strings(s.unknown) && text(s.reason) && text(s.plan) &&
        ["accepted","excluded","review"].includes(s.decision)))) ||
    ![
      "LIMITED_VOCABULARY",
      "REVIEW_RECOMMENDED",
      "PARTIAL_EXTRACTION",
      "ALL_PLANNED_SECTIONS_PROCESSED",
    ].includes(e.status) ||
    !strings(e.warnings) ||
    !strings(a.metadata.warnings) ||
    !object(e.sections) ||
    !Array.isArray(e.diagnostics) ||
    !e.diagnostics.every(
      (d) =>
        Number.isInteger(d.first_line) &&
        Number.isInteger(d.last_line) &&
        text(d.status),
    ) ||
    !Array.isArray(e.uncovered_lines) ||
    !e.uncovered_lines.every(Number.isInteger)
  )
    return false;
  if (
    !x ||
    ![x.lower, x.upper, x.coverage, x.assessable_alignment].every(fraction) ||
    !object(x.coverage_by_priority) ||
    !Object.values(x.coverage_by_priority).every(fraction) ||
    !strings(x.warnings) ||
    !object(x.counts) ||
    !object(x.policy) ||
    !Array.isArray(x.gaps) ||
    !x.gaps.every(
      (g) =>
        id(g.requirement_id) &&
        strings(g.evidence_ids) &&
        Array.isArray(g.constraints),
    ) ||
    !Array.isArray(x.contributions) ||
    !x.contributions.every(
      (c) => strings(c.requirement_ids) && fraction(c.score),
    )
  )
    return false;
  const ids = new Set(a.evidence.map((v) => v.evidence_id));
  return (
    ids.size === a.evidence.length &&
    a.evidence.every((v) => id(v.evidence_id) && text(v.statement.evidence)) &&
    a.results.every(
      ({ requirement: r, members }) =>
        id(r.id) &&
        text(r.text) &&
        ["ALL_OF", "ANY_OF", "SINGLE"].includes(r.relationship) &&
        Array.isArray(r.sources) &&
        Array.isArray(members) &&
        members.every(
          (m) =>
            m.constraints.every((q) =>
              [
                "ONGOING",
                "MET",
                "UNVERIFIED",
                "COMPLETED",
                "UNKNOWN",
                "BELOW",
              ].includes(q.status),
            ) &&
            m.candidates.every(
              (c) => ids.has(c.evidence_id) && text(c.assessment.quality),
            ),
        ),
    ) &&
    (a.recommendations == null ||
      (a.recommendations.analysis_id === a.analysis_id &&
        (!a.review || a.recommendations.revision === a.review.revision) &&
        validAdvice(a.recommendations)))
  );
}
