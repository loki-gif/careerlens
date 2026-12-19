import { useState } from "react";
import { api, client, type Report, type S } from "./api";
import { Dialog, Message, pct, pretty, useTask } from "./ui";

type Row = S["ReviewItem"];
type State = S["Review"];
type Op = S["Change"];
type Ref = S["Source"];
type EditorState = { row?: Row; source?: Ref; candidate?: string };
const priorities = ["REQUIRED", "PREFERRED", "UNSPECIFIED"];
const categories = [
  "TECHNICAL_SKILL",
  "TOOL_OR_PLATFORM",
  "SOFT_SKILL",
  "EXPERIENCE",
  "CERTIFICATION",
  "EDUCATION",
  "DOMAIN_KNOWLEDGE",
  "RESPONSIBILITY",
  "OTHER",
];
const reference = ({ start, end, text }: Ref) => ({ start, end, text });
function describe(r: S["JobRequirement"] | S["Interpretation"]) {
  return [
    r.text,
    pretty(r.priority),
    pretty(r.category),
    pretty(r.relationship),
    r.skills?.join(" / "),
    r.duration,
    r.proficiency,
  ]
    .filter(Boolean)
    .join(" · ");
}

function Editor({
  edit,
  state,
  close,
  save,
}: {
  edit: EditorState;
  state: State;
  close: () => void;
  save: (op: Op) => void;
}) {
  const r = edit.row?.current,
    t = useTask();
  const [label, setLabel] = useState(r?.text ?? edit.candidate ?? "");
  const [members, setMembers] = useState(
    r?.skills?.length ? r.skills.join("\n") : label,
  );
  const [category, setCategory] = useState(r?.category ?? categories[0]);
  const [query, setQuery] = useState(""),
    [options, setOptions] = useState<S["Suggestion"][]>([]);
  const [relation, relate] = useState(r?.relationship ?? "SINGLE");
  return (
    <Dialog title={r ? "Edit requirement" : "Add requirement"} close={close}>
      <form
        className="editor"
        onSubmit={(e) => {
          e.preventDefault();
          const data = new FormData(e.currentTarget);
          const field = (name: string) => String(data.get(name) ?? "").trim();
          const source = state.sources.find(
            (s) => String(s.start) === field("source"),
          );
          save({
            confirmed: false,
            action: r ? "edit" : "add",
            target: r?.id,
            source: source ? reference(source) : undefined,
            value: {
              text: label,
              category,
              skills: members
                .split("\n")
                .map((x) => x.trim())
                .filter(Boolean),
              priority: field("priority") as S["Priority"],
              relationship: relation as S["Interpretation"]["relationship"],
              duration: field("duration") || null,
              proficiency: field("level") || null,
              note: field("note"),
            },
          });
        }}
      >
        <p>
          Only the members below are matched against resume evidence. Leave
          illustrative examples out.
        </p>
        {!r && (
          <label>
            Job statement
            <select name="source" defaultValue={edit.source?.start ?? ""}>
              <option value="">User specified · no source</option>
              {state.sources.map((s) => (
                <option key={s.start} value={s.start}>
                  {s.text}
                </option>
              ))}
            </select>
          </label>
        )}
        <label>
          Display label
          <input
            required
            maxLength={180}
            value={label}
            onChange={(e) => setLabel(e.target.value)}
          />
        </label>
        <div className="fields">
          <label>
            Priority
            <select
              name="priority"
              defaultValue={
                r?.priority ?? edit.source?.priority ?? "UNSPECIFIED"
              }
            >
              {priorities.map((p) => (
                <option value={p} key={p}>
                  {pretty(p)}
                </option>
              ))}
            </select>
          </label>
          <label>
            Category
            <select
              value={category}
              onChange={(e) => setCategory(e.target.value)}
            >
              {categories.map((c) => (
                <option value={c} key={c}>
                  {pretty(c)}
                </option>
              ))}
            </select>
          </label>
        </div>
        <label>
          Relationship
          <select value={relation} onChange={(e) => relate(e.target.value)}>
            <option value="SINGLE">Single</option>
            <option value="ALL_OF">All of · AND</option>
            <option value="ANY_OF">Any of · OR</option>
          </select>
        </label>
        <label>
          Skills or qualifications · one per line
          <textarea
            required
            value={members}
            onChange={(e) => setMembers(e.target.value)}
            placeholder="Enter a skill or the exact qualification"
          />
        </label>
        <details>
          <summary>Find a canonical skill</summary>
          <label>
            Search local taxonomy
            <input
              maxLength={180}
              value={query}
              onKeyDown={(e) => {
                if (e.key === "Enter") {
                  e.preventDefault();
                  e.currentTarget
                    .closest("details")
                    ?.querySelector("button")
                    ?.click();
                }
              }}
              onChange={(e) => {
                setQuery(e.target.value);
                setOptions([]);
              }}
              disabled={t.busy}
            />
          </label>
          <button
            type="button"
            disabled={!query.trim() || t.busy}
            onClick={() =>
              t.run(
                (s) => api.taxonomy(query, s),
                (x) => setOptions(x.items),
              )
            }
          >
            Find skills
          </button>
          <Message error={t.error} />
          {options.map((o) => (
            <button
              key={o.id}
              type="button"
              onClick={() => {
                if (!label) setLabel(o.label);
                if (relation === "SINGLE") {
                  setCategory(o.category);
                  setMembers(o.label);
                } else
                  setMembers([members, o.label].filter(Boolean).join("\n"));
              }}
            >
              {o.label} · {pretty(o.category)} {o.aliases.join(", ")}
            </button>
          ))}
        </details>
        <details open={!!(r?.duration || r?.proficiency || edit.row?.note)}>
          <summary>Experience, proficiency and notes</summary>
          <label>
            Duration
            <input
              name="duration"
              placeholder="2 years"
              defaultValue={r?.duration ?? ""}
            />
          </label>
          <label>
            Proficiency
            <input
              name="level"
              placeholder="Advanced"
              defaultValue={r?.proficiency ?? ""}
            />
          </label>
          <label>
            Interpretation note
            <textarea
              name="note"
              maxLength={500}
              defaultValue={edit.row?.note}
            />
          </label>
        </details>
        <button className="primary">Save draft</button>
      </form>
    </Dialog>
  );
}

function alignment(a: Report, p: string) {
  if (!p) return a.alignment.assessable_alignment;
  const groups = a.alignment.contributions.filter(
    (c) => c.priority === p && c.score != null,
  );
  const total = groups.reduce((sum, c) => sum + c.weight, 0);
  return total
    ? groups.reduce((sum, c) => sum + c.weighted_lower, 0) / total
    : null;
}
function Comparison({ before, after }: { before: Report; after: Report }) {
  const gaps = (r: Report) =>
    r.alignment.gaps
      .filter((g) => g.category !== "ALTERNATIVE_SATISFIED")
      .map((g) => (g.member || g.text) + " · " + pretty(g.category));
  const old = gaps(before),
    now = gaps(after);
  return (
    <section className="panel" role="status">
      <h2>Revision applied</h2>
      <p>
        Active requirements · {before.results.length} → {after.results.length}
      </p>
      {["", "REQUIRED", "PREFERRED"].map((p) => {
        const b = alignment(before, p),
          a = alignment(after, p);
        return (
          <p key={p}>
            <strong>{p ? pretty(p) : "Assessable"} alignment</strong> ·{" "}
            {pct(b, 2)} → {pct(a, 2)}{" "}
            {a != null &&
              b != null &&
              (a === b
                ? "(unchanged)"
                : "(" +
                  (a > b ? "+" : "") +
                  ((a - b) * 100).toFixed(2) +
                  " points)")}
          </p>
        );
      })}
      <p>
        New gaps · {now.filter((g) => !old.includes(g)).join(", ") || "None"}
      </p>
      <p>
        Removed from gaps ·{" "}
        {old.filter((g) => !now.includes(g)).join(", ") || "None"}
      </p>
      <p>
        Scope changes can change alignment. Resume evidence is unchanged.
        Previous recommendations and previews are invalidated. Regenerate any earlier roadmap.
      </p>
    </section>
  );
}

export default function Review({ a, review: r }: { a: Report; review: State }) {
  const [filter, setFilter] = useState(""),
    [search, setSearch] = useState("");
  const [edit, setEdit] = useState<EditorState & { revision: number }>(),
    [ops, setOps] = useState<Op[]>([]);
  const [base, setBase] = useState(r.revision),
    [proposal, preview] = useState<State>(),
    [before, setBefore] = useState<Report>();
  const [reset, ask] = useState<number>(),
    t = useTask();
  const key = ["private", a.analysis_id];
  const stale = !!ops.length && base !== r.revision;
  const draft = {
    analysis_id: a.analysis_id,
    expected_revision: base,
    changes: ops,
  };
  function stage(op: Op) {
    if (t.busy) return;
    if (!ops.length) setBase(edit?.revision ?? r.revision);
    setOps([...ops, op]);
    setEdit(undefined);
    preview(undefined);
  }
  function apply() {
    t.run(
      (s) => api.revise(draft, s),
      (next) => {
        client.cancelQueries({ queryKey: key });
        client.setQueryData<Report>(key, (old) =>
          old && (old.review?.revision ?? 0) <= base ? next : old,
        );
        setBefore(a);
        preview(undefined);
        setOps([]);
        window.scrollTo(0, 0);
        document.querySelector("main")?.focus();
      },
    );
  }
  const items = r.items.filter(
    ({ current: c }) =>
      (!filter || filter === c.priority) &&
      describe(c).toLowerCase().includes(search.toLowerCase()),
  );
  const statements = a.metadata.extraction?.local?.statements ?? [];
  return (
    <div className="review-work">
      {before && before.review?.revision === r.revision - 1 && (
        <Comparison before={before} after={a} />
      )}
      <section className="panel">
        <h2>
          {r.active} active · {r.added} added · {r.excluded} excluded
        </h2>
        <p>
          Confirm the job scope only. Review does not verify a candidate's skills. Drafts stay on this page until applied.
          Leaving discards them.
        </p>
        <div className="fields">
          <label>
            Search requirements
            <input value={search} onChange={(e) => setSearch(e.target.value)} />
          </label>
          <label>
            Filter priority
            <select value={filter} onChange={(e) => setFilter(e.target.value)}>
              <option value="">All priorities</option>
              {priorities.map((p) => (
                <option key={p} value={p}>
                  {pretty(p)}
                </option>
              ))}
            </select>
          </label>
        </div>
        <div className="actions">
          <button
            className="primary"
            onClick={() => setEdit({ revision: r.revision })}
          >
            Add requirement
          </button>
          <button disabled={!!ops.length} onClick={() => ask(r.revision)}>
            Reset all
          </button>
        </div>
        {!!r.history.length && (
          <details>
            <summary>Revision history</summary>
            {r.history
              .slice()
              .reverse()
              .map((h) => (
                <p key={h.number}>
                  Revision {h.number} · {new Date(h.created).toLocaleString()} ·{" "}
                  {h.changes.join(" / ")}
                </p>
              ))}
          </details>
        )}
      </section>
      {ops.length > 0 && (
        <section className="panel draft" tabIndex={-1} id="draft-summary">
          <h2 aria-live="polite">Draft changes · {ops.length}</h2>
          {ops.map((o, i) => (
            <div className="row" key={i}>
              <span>
                {pretty(o.action)} {o.target} {o.value && describe(o.value)}{" "}
                {o.source?.text}
              </span>
              <button
                disabled={t.busy}
                onClick={() => setOps(ops.filter((_, n) => i !== n))}
              >
                Undo
              </button>
            </div>
          ))}
          {stale && (
            <p role="alert">
              New revision loaded. Discard this outdated draft and reapply your
              changes.
            </p>
          )}
          {!proposal && <Message error={t.error} />}
          <div className="actions">
            <button
              className="primary"
              disabled={stale || t.busy}
              onClick={() => t.run((s) => api.validate(draft, s), preview)}
            >
              {t.busy ? "Checking…" : "Review changes"}
            </button>
            <button
              disabled={t.busy}
              onClick={() => {
                setOps([]);
                preview(undefined);
              }}
            >
              Discard changes
            </button>
            {!!t.error && (
              <button
                onClick={() => client.invalidateQueries({ queryKey: key })}
              >
                Reload revision
              </button>
            )}
          </div>
        </section>
      )}
      <details className="panel">
        <summary>Unresolved requirements and decisions</summary>
        {statements
          .filter((s) => s.decision === "review")
          .map((s) => {
            const source = reference(s.source),
              dismissed = r.dismissed.includes(source.start);
            const linked = r.items.filter(
              (i) =>
                i.status !== "EXCLUDED" &&
                i.current.sources?.some((v) => v.start === source.start),
            );
            return (
              <article key={source.start}>
                <blockquote>{source.text}</blockquote>
                <p>
                  {dismissed
                    ? "Dismissed"
                    : linked.length
                      ? (s.reason.startsWith("partial:")?"Partial interpretation · ":"Linked to ") +
                        linked.map((i) => i.current.text).join(", ")
                      : "Review"}{" "}
                  · {s.reason}
                </p>
                <div className="actions">
                  {!dismissed &&
                    [
                      ...new Set([
                        ...(s.unknown ?? []),
                        ...(s.mentions ?? []).map((m) => m.label),
                      ]),
                    ].map((candidate) => (
                      <button
                        key={candidate}
                        onClick={() =>
                          setEdit({
                            revision: r.revision,
                            source: s.source,
                            candidate,
                          })
                        }
                      >
                        Use {candidate}
                      </button>
                    ))}
                  {!dismissed && (
                    <button
                      onClick={() =>
                        setEdit({ revision: r.revision, source: s.source })
                      }
                    >
                      Interpret statement
                    </button>
                  )}
                  {!linked.length && (
                    <button
                      onClick={() =>
                        stage({
                          action: dismissed ? "reopen" : "dismiss",
                          source,
                          confirmed: false,
                        })
                      }
                    >
                      {dismissed ? "Reopen" : "Not a requirement"}
                    </button>
                  )}
                </div>
              </article>
            );
          })}
        {!statements.some((s) => s.decision === "review") && (
          <p>No unresolved statements reported.</p>
        )}
      </details>
      <section className="panel">
        <h2>Current requirements · {items.length}</h2>
        {items.map((i) => {
          const c = i.current,
            target = c.id,
            excluded = i.status === "EXCLUDED",
            pending = ops.find((o) => o.target === target);
          return (
            <article key={target}>
              <div className="row">
                <h3>{c.text}</h3>
                <strong>
                  {pending
                    ? "Pending · " + pretty(pending.action)
                    : pretty(i.status)}
                </strong>
              </div>
              <p>
                {pretty(c.priority)} · {c.category==="OTHER"?"Eligibility or other · manual review":pretty(c.category)} ·{" "}
                {pretty(c.relationship)} · {c.skills?.join(" / ")} {c.duration}{" "}
                {c.proficiency}
              </p>
              <p>
                {pretty(c.method)} ·{" "}
                {i.grounding === "unsourced"
                  ? "User specified without source"
                  : i.grounding === "selected"
                    ? "User selected source"
                    : c.method === "user_edited"
                      ? "Edited from machine extraction"
                      : "Machine extraction"}{" "}
                {i.note}
              </p>
              <details>
                <summary>Original and source statements</summary><p>Compare the machine extraction with the active interpretation above.</p>
                {i.original && (
                  <p>
                    {pretty(i.original.method)} · {describe(i.original)}
                  </p>
                )}
                {c.sources?.map((s) => (
                  <blockquote key={s.start}>{s.text}</blockquote>
                ))}
                {c.source_text && !c.sources?.length && (
                  <blockquote>{c.source_text}</blockquote>
                )}
                {statements
                  .filter(
                    (s) =>
                      s.examples?.length &&
                      c.sources?.some((v) => v.start === s.source.start),
                  )
                  .map((s) => (
                    <p key={s.line}>Examples only · {s.examples?.join(", ")}</p>
                  ))}
              </details>
              {pending && (
                <button
                  onClick={() =>
                    document.getElementById("draft-summary")?.focus()
                  }
                >
                  Go to draft changes
                </button>
              )}
              {!pending && (
                <div className="actions">
                  {!excluded && (
                    <>
                      <button
                        onClick={() =>
                          setEdit({ revision: r.revision, row: i })
                        }
                      >
                        Edit
                      </button>
                      <button
                        onClick={() =>
                          stage({ action: "confirm", target, confirmed: false })
                        }
                      >
                        Confirm
                      </button>
                    </>
                  )}
                  <button
                    onClick={() =>
                      stage({
                        action: excluded ? "restore" : "exclude",
                        target,
                        confirmed: false,
                      })
                    }
                  >
                    {excluded ? "Restore" : "Exclude"}
                  </button>
                  {i.original && (
                    <button
                      onClick={() =>
                        stage({ action: "reset", target, confirmed: false })
                      }
                    >
                      Reset
                    </button>
                  )}
                </div>
              )}
            </article>
          );
        })}
      </section>
      {edit && (
        <Editor
          edit={edit}
          state={r}
          save={stage}
          close={() => setEdit(undefined)}
        />
      )}
      {reset !== undefined && (
        <Dialog
          title="Restore original extraction?"
          close={() => ask(undefined)}
        >
          <p>
            This removes manual additions and clears decisions. Revision history
            stays available.
          </p>
          {reset !== r.revision && (
            <p role="alert">Revision changed. Close and review again.</p>
          )}
          <button
            disabled={reset !== r.revision}
            onClick={() => {
              ask(undefined);
              stage({ action: "reset_all", confirmed: true });
            }}
          >
            Draft reset
          </button>
        </Dialog>
      )}
      {proposal && (
        <Dialog
          title="Check proposed revision"
          close={() => {
            if (!t.busy) preview(undefined);
          }}
        >
          <p>
            {r.active} → {proposal.active} active requirements
          </p>
          {proposal.history.at(-1)?.changes.map((v, i) => (
            <p key={i}>{v}</p>
          ))}
          {ops.map(
            (o, i) =>
              o.value && (
                <p key={i}>
                  {o.source &&
                    statements.some(
                      (s) =>
                        s.source.start === o.source?.start &&
                        s.decision === "review",
                    ) &&
                    "Interpret unresolved statement · "}
                  {describe(o.value)} ·{" "}
                  {o.source?.text ??
                    (o.action === "add"
                      ? "User specified without source"
                      : "Original source retained")}
                </p>
              ),
          )}
          <p>
            Export any current roadmap before applying. Applying clears prior advice and authorization. The resume stays
            unchanged.
          </p>
          {stale && (
            <p role="alert">
              Revision changed. Return to the draft and review the current
              scope.
            </p>
          )}
          <Message error={t.error} />
          <button
            disabled={t.busy || stale}
            className="primary"
            onClick={apply}
          >
            {t.busy ? "Recalculating…" : "Apply changes"}
          </button>
          <button disabled={t.busy} onClick={() => preview(undefined)}>
            Back to draft
          </button>
        </Dialog>
      )}
    </div>
  );
}
