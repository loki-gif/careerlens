import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Link, useSearchParams } from "react-router";
import { lazy, Suspense } from "react";
const Contribution = lazy(() => import("./Contribution"));
import { api, type Report, type S } from "./api";
import { pretty, pct, Dialog, Message } from "./ui";
import { Scope } from "./Scope";
import { route } from "./App";

type Props = { a: Report };
function Distribution({
  title,
  data,
}: {
  title: string;
  data: Record<string, number>;
}) {
  const rows = Object.entries(data).map(([key, value]) => ({
    label: pretty(key),
    value,
  }));
  return (
    <section className="panel">
      <h2>{title}</h2>
      {rows.map((r) => (
        <div
          className="distribution"
          data-tone={
            /negated/i.test(r.label)
              ? "negative"
              : /supported$|demonstrated/i.test(r.label) &&
                  !/partial/i.test(r.label)
                ? "support"
                : "review"
          }
          key={r.label}
        >
          <span>{r.label}</span>
          <meter
            aria-label={r.label}
            value={r.value}
            max={rows.reduce((n, v) => n + v.value, 0) || 1}
          />
          <b>{r.value}</b>
        </div>
      ))}
      {!rows.length && <p>No assessments.</p>}
    </section>
  );
}
export function Overview({ a }: Props) {
  const x = a.alignment,
    empty = x.assessable_alignment == null;
  const qualities: Record<string, number> = {};
  for (const r of a.results)
    for (const m of r.members ?? [])
      qualities[m.evidence_quality] = (qualities[m.evidence_quality] || 0) + 1;
  return (
    <div className="grid gap-5">
      <Scope a={a} />
      <section className="panel">
        <h2>Evidence alignment over {a.review?.revision ? "active" : "extracted"} job requirements</h2>
        <p>
          Assessment coverage measures the weight of active groups we could
          assess. Bounds are unresolved scoring scenarios, not statistical
          confidence intervals.
        </p>
        <div className="metrics" data-empty={empty}>
          {[
            ["Assessable alignment", x.assessable_alignment],
            ["Assessment coverage", x.coverage],
            ["Lower bound", x.lower],
            ["Upper bound", x.upper],
          ].map(([k, v]) => (
            <div key={k}>
              <small>{k}</small>
              <strong>
                {pct(
                  v as number,
                  x.upper != null &&
                    x.lower != null &&
                    x.upper - x.lower > 0 &&
                    x.upper - x.lower < 0.001
                    ? 6
                    : 2,
                )}
              </strong>
              {!empty && v != null && (
                <meter
                  aria-label={String(k)}
                  min={0}
                  max={1}
                  value={Number(v)}
                />
              )}
            </div>
          ))}
        </div>
        <p>
          Alignment applies only to assessed requirements. Bounds include
          unresolved groups. Missing documentation differs from a qualification
          that could not be verified.
        </p>
        <details>
          <summary>Scoring policy · {x.policy_version}</summary>
          {Object.entries(x.policy).map(([key, v]) => (
            <p key={key}>
              {pretty(key)} · {v}
            </p>
          ))}
        </details>
      </section>
      {!empty && (
        <>
          <div className="grid md:grid-cols-2 gap-5">
            <section className="panel">
              <h2>Coverage by priority</h2>
              {Object.entries(x.coverage_by_priority).map(([k, v]) => (
                <div key={k}>
                  <div className="row">
                    <span>{pretty(k)}</span>
                    {pct(v)}
                  </div>
                  {v != null && <meter aria-label={k} value={v} />}
                </div>
              ))}
            </section>
            <Distribution
              title={x.requirement_count + " requirement groups"}
              data={x.counts}
            />
          </div>
          <Distribution title="Evidence quality by member" data={qualities} />
          <section className="panel">
            <h2>Requirement contributions</h2>
            <p>
              Weighted points · solid lower bound and light unresolved range
            </p>
            {x.contributions.map((r) => (
              <div key={r.requirement_ids.join()} className="row">
                <Link to={req(a, r.requirement_ids[0])}>{r.text}</Link>
                <div>
                  <Suspense fallback={null}>
                    <Contribution r={r} />
                  </Suspense>
                  {r.weighted_lower}
                  {r.weighted_upper !== r.weighted_lower &&
                    "–" + r.weighted_upper}{" "}
                  of {r.weight}
                </div>
              </div>
            ))}
          </section>
        </>
      )}
    </div>
  );
}
function req(a: Report, id: string) {
  return (
    route(a.analysis_id, "requirements") + "?ref=" + encodeURIComponent(id)
  );
}
function Filter({
  label,
  items,
  value,
  set,
}: {
  label: string;
  items: string[];
  value: string;
  set: (s: string) => void;
}) {
  return (
    <select
      aria-label={label}
      value={value}
      onChange={(e) => set(e.target.value)}
    >
      <option value="">{label}</option>
      {[...new Set(items)].filter(Boolean).map((i) => (
        <option key={i} value={i}>
          {pretty(i)}
        </option>
      ))}
    </select>
  );
}
function Constraints({ list }: { list: S["QualificationAssessment"][] }) {
  return list.map((c, i) => (
    <p key={i}>
      {pretty(c.kind)} · {pretty(c.status)} · Required {c.required} · Observed{" "}
      {c.observed ?? "unknown"}
      {c.status === "UNVERIFIED" && " · Reviewing the requirement does not confirm this qualification."}
      {c.status === "BELOW" && " · The stated qualification is below the requested level."}
    </p>
  ));
}
export function Citation({
  a,
  id,
  guide = false,
  label,
}: {
  a: Report;
  id: string;
  guide?: boolean;
  label?: string;
}) {
  const [open, set] = useState(false);
  const q = useQuery<S["EvidenceView"] | S["Guidance"]>({
    queryKey: ["private", a.analysis_id, guide ? "guide" : "evidence", id],
    enabled: open,
    queryFn: ({ signal }) =>
      guide
        ? api.guidance(id, signal)
        : api.evidence(a.analysis_id, id, signal),
  });
  const d = q.data;
  return (
    <>
      <button className="cite" onClick={() => set(true)}>
        {label || (guide ? "Guidance " : "Evidence ") + id}
      </button>
      {open && (
        <Dialog
          title={(guide ? "General guidance · " : "Resume evidence · ") + id}
          close={() => set(false)}
        >
          <Message error={q.error} />
          {!d ? (
            q.isPending && "Loading source…"
          ) : "guidance" in d ? (
            <>
              <h3>{d.guidance.title}</h3>
              <blockquote>{d.guidance.content}</blockquote>
              <p>
                {d.guidance.categories.join(", ")} · {d.guidance.version} ·{" "}
                {d.guidance.author} · {d.guidance.provenance}
              </p>
              <p>General advice cannot establish a candidate’s skill.</p>
            </>
          ) : (
            <>
              <Statement s={d.statement} />
              {d.links.map((l, i) => (
                <div key={i}>
                  <Link
                    to={req(a, l.requirement_id)}
                    onClick={() => set(false)}
                  >
                    {l.requirement_id} · {l.member}
                  </Link>
                  <p>
                    {pretty(l.assessment.quality)} · {l.assessment.explanation}
                  </p>
                  <Constraints list={l.constraints} />
                </div>
              ))}
            </>
          )}
        </Dialog>
      )}
    </>
  );
}
function Statement({ s }: { s: S["ResumeEvidence"] }) {
  return (
    <>
      <blockquote>{s.evidence}</blockquote>
      <p>
        {[s.section, s.source_type, s.source_title].filter(Boolean).join(" · ")}
      </p>
    </>
  );
}
export function Requirements({ a }: Props) {
  const [params, update] = useSearchParams(),
    ref = params.get("ref");
  const [text, search] = useState(""),
    [p, priority] = useState(""),
    [o, outcome] = useState(""),
    [q, quality] = useState(""),
    [s, status] = useState(""),
    [order, sort] = useState("priority");
  const members = a.results.flatMap((r) => r.members ?? []);
  const rank = (r: S["RequirementResult"]) =>
    order === "priority"
      ? ["REQUIRED", "PREFERRED", "UNSPECIFIED"].indexOf(r.requirement.priority)
      : a.alignment.gaps.findIndex(
          (g) => g.requirement_id === r.requirement.id,
        );
  const rows = a.results
    .filter(
      ({ requirement: r, outcome, members: m = [] }) =>
        (!ref || ref === r.id) &&
        r.text.toLowerCase().includes(text.toLowerCase()) &&
        (!p || p === r.priority) &&
        (!o || o === outcome) &&
        (!q || m.some((v) => v.evidence_quality === q)) &&
        (!s || m.some((v) => v.constraints.some((c) => c.status === s))),
    )
    .sort(
      (l, r) =>
        (rank(l) < 0 ? Infinity : rank(l)) - (rank(r) < 0 ? Infinity : rank(r)),
    );
  return (
    <>
      <div className="mb-4">
        <Scope a={a} />
      </div>
      <div className="filters">
        {ref && <button onClick={() => update({})}>Show all</button>}
        <input
          aria-label="Search requirements"
          placeholder="Search requirements"
          value={text}
          onChange={(e) => search(e.target.value)}
        />
        <Filter
          label="Priority"
          value={p}
          set={priority}
          items={a.results.map((x) => x.requirement.priority)}
        />
        <Filter
          label="Outcome"
          value={o}
          set={outcome}
          items={a.results.map((x) => x.outcome || "")}
        />
        <Filter
          label="Quality"
          value={q}
          set={quality}
          items={members?.map((m) => m.evidence_quality)}
        />
        <Filter
          label="Qualification"
          value={s}
          set={status}
          items={members.flatMap((m) => m.constraints.map((c) => c.status))}
        />
        <select aria-label="Sort" onChange={(e) => sort(e.target.value)}>
          <option value="priority">Priority first</option>
          <option value="review">Review first</option>
        </select>
      </div>
      {!rows.length && <p>No matching requirements.</p>}
      {rows.map(({ requirement: r, outcome, members, explanation }) => {
        const score = a.alignment.contributions.find((v) =>
          v.requirement_ids.includes(r.id),
        );
        return (
          <details className="panel mb-3" key={r.id} open={!!ref}>
            <summary>
              {r.text} · {pretty(r.priority)}{" "}
              <span className="tag">{pretty(outcome)}</span>
            </summary>
            <p>
              {r.id} · {r.method} · {r.category==="OTHER"?"Eligibility or other · manual review":pretty(r.category)} ·{" "}
              {r.relationship === "ANY_OF"
                ? "Any one alternative"
                : r.relationship === "ALL_OF"
                  ? "All members required"
                  : "Single"}{" "}
              · Contribution {pct(score?.score)} · Weight {score?.weight}
            </p>
            {a.metadata.extraction?.local && <p>Members · {r.skills?.join(", ")}
              {a.metadata.extraction.local.statements?.filter(s => s.examples?.length &&
                r.sources.some(ref => ref.start === s.source.start)).map(s =>
                <span key={s.source.start}> · Examples only · {s.examples?.join(", ")}</span>)}</p>}
            <blockquote>
              {r.sources.length
                ? r.sources
                    .map(
                      (s) =>
                        s.priority +
                        " · characters " +
                        s.start +
                        "–" +
                        s.end +
                        " · " +
                        s.text,
                    )
                    .join("\n")
                : r.source_text || (r.method?.startsWith("user_") ? "User specified without a job source" : "")}
            </blockquote>
            <p>
              {explanation} {r.limitation} {score?.limitation}
            </p>
            {members?.map((m, i) => (
              <article key={i}>
                <h2>
                  {m.text} · {pretty(m.outcome)}
                </h2>
                <p>
                  {pretty(m.evidence_quality)} · {m.explanation}
                </p>
                <Constraints list={m.constraints} />
                {m.candidates.map((v) => (
                  <div key={v.evidence_id}>
                    <Citation a={a} id={v.evidence_id} /> {pretty(v.method)} · {v.explanation}{" "}
                    {v.assessment.explanation}
                  </div>
                ))}
              </article>
            ))}
          </details>
        );
      })}
    </>
  );
}
export function Evidence({ a }: Props) {
  const [s, section] = useState(""),
    [t, type] = useState(""),
    [q, quality] = useState(""),
    [r, requirement] = useState("");
  const links = a.results.flatMap((x) =>
    (x.members ?? []).flatMap((m) =>
      m.candidates.map((c) => ({
        id: c.evidence_id,
        text: x.requirement.text,
        ...c.assessment,
      })),
    ),
  );
  const rows = a.evidence.filter(
    ({ statement: v, evidence_id: id }) =>
      (!s || s === v.section) &&
      (!t || t === v.source_type) &&
      ((!q && !r) ||
        links.some(
          (l) => l.id === id && (!q || q === l.quality) && (!r || r === l.text),
        )),
  );
  return (
    <>
      <div className="mb-4">
        <Scope a={a} />
      </div>
      <div className="filters">
        <Filter
          label="Section"
          items={a.evidence.map((v) => v.statement.section)}
          value={s}
          set={section}
        />
        <Filter
          label="Source type"
          items={a.evidence.map((v) => v.statement.source_type || "")}
          value={t}
          set={type}
        />
        <Filter
          label="Quality"
          items={links.map((l) => l.quality)}
          value={q}
          set={quality}
        />
        <Filter
          label="Requirement"
          items={links.map((l) => l.text)}
          value={r}
          set={requirement}
        />
      </div>
      {!rows.length && <p>No matching evidence.</p>}
      {rows.map(({ statement, evidence_id: id }) => (
        <section className="panel mb-3" key={id}>
          <Citation a={a} id={id} />
          <Statement s={statement} />
          {links
            .filter((l) => l.id === id)
            .map((l, i) => (
              <p key={i}>
                {l.text} · {pretty(l.quality)} · {l.explanation}
              </p>
            ))}
        </section>
      ))}
    </>
  );
}
export function Gaps({ a }: Props) {
  const gaps = a.alignment.gaps.filter(
    (g) => g.category !== "ALTERNATIVE_SATISFIED",
  );
  return (
    <>
      <p>
        Backend review order. A gap describes the supplied documentation.
        Potential alignment changes do not predict hiring outcomes.
      </p>
      {!gaps.length && <p>No review gaps returned.</p>}
      {[...new Set(gaps.map((g) => g.priority + " · " + g.category))].map(
        (group) => (
          <section key={group} className="panel mt-4">
            <h2>{pretty(group)}</h2>
            {gaps
              .filter((g) => g.priority + " · " + g.category === group)
              .map((g, i) => (
                <article key={i}>
                  <Link to={req(a, g.requirement_id)}>
                    {g.text} {g.member}
                  </Link>
                  <p>
                    {g.explanation} {g.action}
                  </p>
                  <Constraints list={g.constraints} />
                  <small>
                    Potential group contribution · {pct(g.group_headroom)}
                  </small>
                  {g.evidence_ids.map((id) => (
                    <Citation a={a} id={id} key={id} />
                  ))}
                </article>
              ))}
          </section>
        ),
      )}
    </>
  );
}
