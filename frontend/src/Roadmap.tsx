import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Download, CalendarDays, Flag } from "lucide-react";
import { api, client, Problem, type Report, type S } from "./api";
import { Message, pretty, useTask } from "./ui";
import { Citation } from "./Views";
import "./roadmap.css";
import ReportDownload from "./ReportDownload";

type Pref = S["Preferences"];
type View = S["RoadmapView"];
const initial: Pref = {
  weeks: 4,
  hours: 5,
  level: "unsure",
  format: "project",
  role: "",
  choices: {},
};

export default function Roadmap({ a }: { a: Report }) {
  const key = ["roadmap", a.analysis_id, a.review?.revision];
  const query = useQuery({
    queryKey: key,
    queryFn: ({ signal }) => api.plan(a.analysis_id, signal),
  });
  if (query.error) return <Message error={query.error} />;
  if (!query.data) return <p role="status">Loading roadmap…</p>;
  if (query.data.revision !== (a.review?.revision ?? 0))
    return <p role="alert">Requirements changed. Reload the analysis.</p>;
  return (
    <Planner
      a={a}
      view={query.data}
      save={(v) => client.setQueryData(key, v)}
    />
  );
}

function Planner({
  a,
  view: v,
  save,
}: {
  a: Report;
  view: View;
  save: (v: View) => void;
}) {
  const plan = v.plan,
    p = v.progress;
  const [pref, set] = useState<Pref>(plan?.preferences ?? initial);
  const { busy, error, run } = useTask();
  const token = {
    analysis_id: a.analysis_id,
    revision: v.revision,
    plan_id: v.plan_id,
    version: v.version,
  };
  const skills = [
    ...new Set(a.results.flatMap((r) => (r.members ?? []).map((m) => m.text))),
  ];
  const invalid =
    !Number.isInteger(pref.hours) || pref.hours < 1 || pref.hours > 20;
  function recover(e: unknown) {
    if (
      e instanceof Problem &&
      [
        "ANALYSIS_NOT_FOUND",
        "PLAN_CHANGED",
        "ANALYSIS_CHANGED",
        "STALE_PLAN",
      ].includes(e.code)
    ) {
      void client.invalidateQueries({ queryKey: ["roadmap", a.analysis_id] });
      void client.invalidateQueries({ queryKey: ["private", a.analysis_id] });
    }
  }
  return (
    <div className="road">
      {v.stale && (
        <p role="alert" className="notice">
          Roadmap outdated. Requirements changed. Regenerate for this revision.
          Previous progress cannot transfer.
        </p>
      )}
      <section className="panel">
        <h2>Plan your practice</h2>
        <p>
          Based on {a.results.length} active requirement groups. Your choices
          are self-reported and never change your alignment.
        </p>
        <form
          onSubmit={(e) => {
            e.preventDefault();
            if (!invalid)
              void run(
                (s) => api.createPlan({ ...token, preferences: pref }, s),
                save,
                recover,
              );
          }}
        >
          <fieldset disabled={busy} className="road-fields">
            <label>
              Target role (optional)
              <input
                value={pref.role}
                maxLength={80}
                placeholder="Application support"
                onChange={(e) => set({ ...pref, role: e.target.value })}
              />
            </label>
            <label>
              Duration
              <select
                value={pref.weeks}
                onChange={(e) =>
                  set({
                    ...pref,
                    weeks: Number(e.target.value) as Pref["weeks"],
                  })
                }
              >
                {[2, 4, 8, 12].map((n) => (
                  <option value={n} key={n}>
                    {n} weeks
                  </option>
                ))}
              </select>
            </label>
            <label>
              Hours per week
              <input
                type="number"
                required
                min={1}
                max={20}
                value={pref.hours || ""}
                onChange={(e) =>
                  set({ ...pref, hours: Number(e.target.value) })
                }
              />
            </label>
            <label>
              Experience (self-reported)
              <select
                value={pref.level}
                onChange={(e) =>
                  set({ ...pref, level: e.target.value as Pref["level"] })
                }
              >
                {["unsure", "beginner", "intermediate", "experienced"].map(
                  (x) => (
                    <option value={x} key={x}>
                      {pretty(x)}
                    </option>
                  ),
                )}
              </select>
            </label>
            <label>
              Practice format
              <select
                value={pref.format}
                onChange={(e) =>
                  set({ ...pref, format: e.target.value as Pref["format"] })
                }
              >
                <option value="project">Include a project if feasible</option>
                <option value="practice">Exercises only</option>
              </select>
            </label>
          </fieldset>
          {invalid && <p role="alert">Choose 1 to 20 whole hours per week.</p>}
          <details>
            <summary>Skill choices and alternatives</summary>
            <p>
              Choose one preferred option per alternative group. Already
              supported groups stay out of the schedule.
            </p>
            <div className="road-fields">
              {skills.map((skill) => (
                <label key={skill}>
                  {skill}
                  <select
                    value={pref.choices?.[skill] ?? ""}
                    onChange={(e) => {
                      const choices = { ...pref.choices };
                      if (e.target.value)
                        choices[skill] = e.target.value as NonNullable<
                          Pref["choices"]
                        >[string];
                      else delete choices[skill];
                      set({ ...pref, choices });
                    }}
                  >
                    <option value="">Use analysis</option>
                    <option value="know">I already know this</option>
                    <option value="strengthen">Strengthen</option>
                    <option value="begin">Start from basics</option>
                    <option value="prefer">Prefer this alternative</option>
                    <option value="defer">Defer</option>
                  </select>
                </label>
              ))}
            </div>
          </details>
          <p>
            Temporary plan and notes expire with this analysis. Export before
            editing requirements. Only unchanged exercise sessions can retain
            progress on regeneration.
          </p>
          <button className="primary" disabled={busy || invalid}>
            <CalendarDays />
            {plan || v.stale ? "Regenerate roadmap" : "Generate roadmap"}
          </button>
        </form>
      </section>
      {busy && <p role="status">Updating roadmap…</p>}
      {error != null && <Message error={error} />}
      {plan && p && (
        <>
          <section className="panel road-progress">
            <div className="row">
              <h2>{plan.preferences.role || "Your practice plan"}</h2>
              <ReportDownload a={a} roadmap={v}/>
              <button
                disabled={busy}
                onClick={() =>
                  run(
                    (s) => api.exportPlan(v, s),
                    () => {},
                    recover,
                  )
                }
              >
                <Download />
                Export roadmap
              </button>
            </div>
            <p>
              {plan.preferences.weeks} weeks · {plan.preferences.hours} h/week ·{" "}
              {p.planned} h planned · {p.studied} h reported
            </p>
            <progress
              aria-label="Learning progress"
              value={p.percent}
              max="100"
            />
            <p aria-live="polite">
              {p.percent}% complete · {p.completed}{" "}
              {p.completed === 1 ? "session" : "sessions"} done · {p.remaining}{" "}
              remaining · {p.milestones} milestones complete
            </p>
            <p>{plan.notice}</p>
          </section>
          <section className="panel">
            <h2>Priorities and evidence</h2>
            <p>
              Required objectives come first. Within each priority, your focus,
              level gaps, evidence and shorter exercises guide the order. Open
              an objective for its sources.
            </p>
            {!plan.goals.length && (
              <p>No learning gaps identified in this scope.</p>
            )}
            {plan.goals.map((g, i) => (
              <details key={i}>
                <summary>
                  {g.skill} · {pretty(g.priority)} · {pretty(g.disposition)}
                </summary>
                <p>
                  {pretty(g.kind)} · {g.reason}
                </p>
                <p>
                  Requirements {g.requirements.join(", ")}{" "}
                  {g.evidence.map((id) => (
                    <Citation key={id} a={a} id={id} />
                  ))}
                </p>
              </details>
            ))}
            {!!plan.goals.length && !plan.tasks.length && (
              <p>
                No practice scheduled. Check review items, deferred objectives
                and available time.
              </p>
            )}
          </section>
          {!!plan.tasks.length && (
            <section>
              <h2>Weekly schedule</h2>
              <p>
                Use fictional data only. Complete each prerequisite first. If a
                session is split, continue the same deliverable.
              </p>
              {Array.from(
                { length: plan.preferences.weeks },
                (_, i) => i + 1,
              ).map((week) => {
                const tasks = plan.tasks.filter((t) => t.week === week);
                return (
                  <article className="panel road-week" key={week}>
                    <div className="row">
                      <h3>Week {week}</h3>
                      <strong>
                        {tasks.reduce((n, t) => n + t.hours, 0)} h planned
                      </strong>
                    </div>
                    <meter aria-label={"Week "+week+" capacity"} max={plan.preferences.hours} value={tasks.reduce((n,t)=>n+t.hours,0)}/>
                    <small>Weekly budget · {plan.preferences.hours} h</small>
                    {!tasks.length && <p>Open for review or catch-up.</p>}
                    {tasks.map((t) => {
                      const r = plan.resources.find(
                        (x) => x.id === t.milestone,
                      )!;
                      return (
                        <details className={r.id==="portfolio"?"integration":""} key={plan.id + t.id}>
                          <summary>
                            {r.id === "portfolio" && <Flag size={16} />}{" "}
                            {r.title} · {t.hours} h · {pretty(t.status)}
                          </summary>
                          <p className="eyebrow">
                            {r.id === "portfolio"
                              ? "Portfolio project"
                              : "Practical exercise"}{" "}
                            · {t.session}
                          </p>
                          <p>
                            Prerequisites:{" "}
                            {r.requires
                              .map(
                                (k) =>
                                  plan.resources.find((x) => x.id === k)
                                    ?.title ?? k + " (background)",
                              )
                              .join(", ") || "None"}
                          </p>
                          <p>{r.instructions}</p>
                          <p>
                            <b>Deliverable</b> · {r.deliverable}
                          </p>
                          <p>
                            <b>Check</b> · {r.check}
                          </p>
                          <p>
                            Resource {r.id} · {r.provenance} · {r.cost} ·{" "}
                            {t.requirements.join(", ")}
                          </p>
                          <form
                            onSubmit={(e) => {
                              e.preventDefault();
                              const d = new FormData(e.currentTarget);
                              const change = {
                                status: d.get(
                                  "status",
                                ) as S["SessionTask"]["status"],
                                studied: Number(d.get("studied")),
                                note: String(d.get("note")),
                              };
                              void run(
                                (s) =>
                                  api.updateTask({ ...token, change }, t.id, s),
                                save,
                                recover,
                              );
                            }}
                          >
                            <div className="road-fields">
                              <label>
                                Status
                                <select name="status" defaultValue={t.status}>
                                  {[
                                    "NOT_STARTED",
                                    "IN_PROGRESS",
                                    "COMPLETED",
                                    "SKIPPED",
                                    "DEFERRED",
                                  ].map((k) => (
                                    <option key={k} value={k}>
                                      {pretty(k)}
                                    </option>
                                  ))}
                                </select>
                              </label>
                              <label>
                                Hours studied
                                <input
                                  name="studied"
                                  type="number"
                                  min={0}
                                  max={999}
                                  required
                                  defaultValue={t.studied}
                                />
                              </label>
                              <label>
                                Notes (avoid private data)
                                <input
                                  name="note"
                                  maxLength={400}
                                  defaultValue={t.note}
                                />
                              </label>
                            </div>
                            <button disabled={busy}>Save progress</button>
                          </form>
                        </details>
                      );
                    })}
                  </article>
                );
              })}
            </section>
          )}
        </>
      )}
    </div>
  );
}
