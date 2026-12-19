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
      <section className="panel">
        <h2>Evidence alignment over {a.review?.revision ? "active" : "extracted"} job requirements</h2>
        <p>
          Alignment measures documented support among the requirements we could assess.
          Coverage shows how much of the total requirement weight that includes.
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
          {empty ? "There is no assessable score for this scope. Review the requirements first." :
          "The bounds show how the result could change if unresolved requirements receive zero or full credit."}
          {" "}These are scoring scenarios, not confidence intervals or hiring probabilities. Extraction completeness is unknown.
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
      <section className="panel">
        <h2>Where to focus</h2>
        {["REQUIRED","PREFERRED","UNSPECIFIED"].map(priority=>{
          const groups=x.contributions.filter(g=>g.priority===priority);
          if(!groups.length)return null;
          return <p key={priority}><b>{pretty(priority)}</b> · {groups.filter(g=>g.outcome==="SUPPORTED").length} supported of {groups.length} · {groups.filter(g=>g.outcome==="UNRESOLVED").length} unresolved</p>
        })}
        <div className="signal">
          <div><h3>Documented strengths</h3>
            {x.contributions.filter(g=>g.outcome==="SUPPORTED").slice(0,4).map(g=><Link key={g.requirement_ids[0]} to={req(a,g.requirement_ids[0])}>{g.text}</Link>)}
            {!x.counts.SUPPORTED&&<p>No fully supported group yet. Check individual evidence.</p>}
          </div>
          <div><h3>Check these first</h3>
          {x.gaps.filter(g=>g.category!=="ALTERNATIVE_SATISFIED").slice(0,3).map((g,i)=><Link key={i} to={req(a,g.requirement_id)}>{g.member||g.text} · {pretty(g.category)}</Link>)}
          {!x.gaps.length&&<p>No review items returned.</p>}</div>
        </div>
        <Next a={a}/>
      </section>
      <Scope a={a} />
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
function Next({a}:Props) {
  return <div className="actions10">{[["review","Check job scope"],["evidence","Inspect evidence"],["gaps","Explore gaps"],["recommendations","Get advice"],["roadmap","Plan practice"]].map(([key,label])=>
    <Link key={key} to={route(a.analysis_id,key)}>{label}</Link>)}</div>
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
    [category,setCategory]=useState(""),
    [review,setReview]=useState(""),
    [order, sort] = useState("priority");
  const members = a.results.flatMap((r) => r.members ?? []);
  const reviewed=(id:string)=>a.review?.items.find(i=>i.current.id===id)?.status??"UNREVIEWED";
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
        [r.text,...(r.skills??[])].join(" ").toLowerCase().includes(text.toLowerCase()) &&
        (!category || category===r.category) && (!review || reviewed(r.id)===review) &&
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
        <Filter label="Category" items={a.results.map(x=>x.requirement.category)} value={category} set={setCategory}/>
        <Filter label="Review status" items={a.results.map(x=>reviewed(x.requirement.id))} value={review} set={setReview}/>
        <select aria-label="Sort" onChange={(e) => sort(e.target.value)}>
          <option value="priority">Priority first</option>
          <option value="review">Review first</option>
        </select>
      </div>
      <p role="status" className="mb-3">{rows.length} of {a.results.length} requirements</p>
      {!rows.length && <p>No matching requirements.</p>}
      {rows.map(({ requirement: r, outcome, members, explanation }) => {
        const score = a.alignment.contributions.find((v) =>
          v.requirement_ids.includes(r.id),
        );
        return (
          <details className="panel mb-3" key={r.id} open={!!ref}>
            <summary>
              <b>{r.skills && r.skills.length>1?r.skills.join(r.relationship==="ANY_OF"?" OR ":" AND "):r.text}</b> · {pretty(r.priority)}{" "}
              <span className="tag" data-state={outcome}>{pretty(outcome)}</span>
              <small>{pretty(reviewed(r.id))}</small>
            </summary>
            <p>
              {r.id} · {r.text} · {r.method} · {r.category==="OTHER"?"Eligibility or other · manual review":pretty(r.category)} ·{" "}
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
  const [query,setQuery]=useState(""), [method,setMethod]=useState("");
  const [s, section] = useState(""),
    [t, type] = useState(""),
    [q, quality] = useState(""),
    [r, requirement] = useState("");
  const links = a.results.flatMap((x) =>
    (x.members ?? []).flatMap((m) =>
      m.candidates.map((c) => ({
        id: c.evidence_id,
        text: x.requirement.text,
        method:c.method, similarity:c.similarity, constraints:m.constraints, member:m.text,
        ...c.assessment,
      })),
    ),
  );
  const rows = a.evidence.filter(
    ({ statement: v, evidence_id: id }) =>
      (!s || s === v.section) &&
      (!t || t === v.source_type) &&
      [id,v.evidence,v.source_title].join(" ").toLowerCase().includes(query.toLowerCase()) &&
      ((!q && !r && !method) ||
        links.some(
          (l) => l.id === id && (!method||method===l.method) && (!q || q === l.quality) && (!r || r === l.text),
        )),
  );
  return (
    <>
      <div className="mb-4">
        <Scope a={a} />
      </div>
      <div className="filters">
        <input aria-label="Search evidence" placeholder="Search statements or projects" value={query} onChange={e=>setQuery(e.target.value)}/>
        <Filter label="Match method" items={links.map(l=>l.method)} value={method} set={setMethod}/>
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
      <p role="status" className="mb-3">{rows.length} of {a.evidence.length} statements · Related tools and semantic similarity alone cannot establish practical use.</p>
      {!rows.length && <p>No matching evidence.</p>}
      {rows.map(({ statement, evidence_id: id }) => (
        <section className="panel mb-3" key={id}>
          <Citation a={a} id={id} />
          <Statement s={statement} />
          {links
            .filter((l) => l.id === id)
            .map((l, i) => (
              <details key={i} className="advanced">
                <summary>{l.member} · {pretty(l.method)} · {pretty(l.quality)}</summary>
                <p>{l.text} · {l.explanation}</p><Constraints list={l.constraints}/>
                <small>Cosine similarity {l.similarity?.toFixed(3)} · retrieval signal only</small>
              </details>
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
        A gap means the documents leave a question open. Check the evidence before deciding what to practice.
      </p>
      <Next a={a}/>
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
                    {g.text} {g.member!==g.text && g.member}
                  </Link>
                  <p>
                    {g.explanation} <b>{g.action}</b>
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
