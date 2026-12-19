import { Link } from "react-router";
import type { Report } from "./api";
import { pretty } from "./ui";

export function Scope({ a }: { a: Report }) {
  const e = a.metadata.extraction;
  if (!e) return null;
  const statements=e.local?.statements??[];
  const candidates=statements.filter(s=>s.decision!=="excluded");
  const partialCount=candidates.filter(s=>s.reason.startsWith("partial:")).length;
  const accepted=candidates.filter(s=>s.decision==="accepted").length;
  const states = Object.values(e.sections ?? {});
  const processed = states.filter(
    (v) => v === "processed" || v === "local",
  ).length;
  const partial = e.status === "PARTIAL_EXTRACTION";
  const limited = (!a.review?.revision && e.inadequate) || a.alignment.assessable_alignment == null;
  const warnings = [
    ...new Set([
      ...a.metadata.warnings,
      ...(e.warnings ?? []),
      ...a.alignment.warnings,
    ]),
  ].filter((w) => w !== e.fallback_reason);
  return (
    <section className={"panel scope " + (partial || limited ? "review" : "")}>
      <h2>
        {limited
          ? a.review?.revision ? "No assessable alignment in the active scope." : "Insufficient extracted requirements for a meaningful overall assessment."
          : partial
            ? "Partial extraction · review before using this report"
            : e.method === "curated"
              ? "Limited extraction · 15-skill vocabulary"
              : "Review extraction scope"}
      </h2>
      <p>
        <strong>{a.results.length} {a.review?.revision ? "active" : "extracted"} requirements</strong> ·{" "}
        {e.requested_mode} requested · {e.method} used
      </p>
      {!!a.review?.revision && <p>Extraction diagnostics refer to the original job. Review decisions and active sources are available under Review requirements.</p>}
      {e.local && (
        <details>
          <summary>Local NLP · {e.local.version} · {e.local.detected} mentions · {e.local.local_groups} local groups · {e.local.enriched} AI additions</summary>
          <p>Enrichment · {e.local.enrichment}. Review uncertain statements and examples before relying on alignment.</p>
          {e.local.conflicts?.map((c,i) => <p key={i}>{c}</p>)}
          {e.local.statements?.map((s,i) => (
            <p key={i}><strong>Line {s.line} · {s.decision}</strong> · {s.source.text}
              <br/>{s.reason} · {s.plan}
              {!!s.unknown?.length && " · Unknown terms for review: " + s.unknown.join(", ")}
              {!!s.examples?.length && " · Examples only: " + s.examples.join(", ")}
            </p>
          ))}
        </details>
      )}
      {e.fallback && (
        <p>
          <b>Fallback · {e.fallback_reason}</b>
        </p>
      )}
      {limited && (
        <p>
          This result reflects only the active requirements. It does not
          establish that your resume is unsuitable for this job.
        </p>
      )}
      {partial && (
        <p>
          Some lines or generated rows could not be processed. Scores and
          recommendations cover only the accepted subset.
        </p>
      )}
      <p>
        {e.local ? <>Original statements inspected · {statements.length}. Candidates · {candidates.length}.
          {" "}Accepted without flags · {accepted}. Partially interpreted · {partialCount}.
          {" "}Unresolved · {candidates.length-accepted-partialCount}. Excluded · {statements.length-candidates.length}.
          {" "}Original accepted groups · {e.accepted}.</> : <>Source lines processed · {processed} of {states.length}.</>}
        {" "}Extraction completeness is unknown. Assessment coverage only concerns active groups.
      </p>
      <div className="flex flex-wrap gap-3">
        <Link
          to={
            "/analysis/" + encodeURIComponent(a.analysis_id) + "/requirements"
          }
        >
          Review extracted requirements
        </Link>
        {a.review && <Link to={"/analysis/"+encodeURIComponent(a.analysis_id)+"/review"}>Inspect unresolved statements</Link>}
        <Link to="/">Resubmit documents or change mode</Link>
      </div>
      <details>
        <summary>Processing details and limitations</summary>
        <p>
          {e.chunks} chunks · {e.requests} requests · {e.rejected} rejected rows
          · {e.duplicates} merged duplicates · {e.retries} retries
        </p>
        {e.method === "dynamic" && (
          <p>
            Initial accepted rows {e.initial_accepted} · recovered rows {e.recovered}
            {" "}· unresolved rejections {e.remaining_rejected} · category conflicts {e.category_conflicts}
            <br />
            Truncation splits {e.corrective} · correction batches {e.semantic_requests}
            {" "}· omission batches {e.omission_requests}
            <br />
            Original batches processed {e.planned_processed ? "yes" : "no"}
            {" "}· recovered lines {e.recovered_lines?.join(", ") || "none"}
          </p>
        )}
        {!!e.uncovered_lines?.length && (
          <p>
            Possible omissions · no accepted source on eligible job lines{" "}
            {e.uncovered_lines.join(", ")}
          </p>
        )}
        {e.diagnostics?.map((d, i) => (
          <p key={i}>
            Lines {d.first_line}–{d.last_line} · {pretty(String(d.status))}{" "}
            {d.code} · {d.ms ?? 0} ms
          </p>
        ))}
        {warnings.map((w) => (
          <p key={w}>{w}</p>
        ))}
      </details>
    </section>
  );
}
