import { useEffect, useState } from "react";
import { api, client, Problem, type S, type Report } from "./api";
import { Citation } from "./Views";
import { Check, Dialog, Message, pretty, useTask, Waiting } from "./ui";
function Highlight({ text }: { text: string }) {
  const [yes, set] = useState(false),
    [status, tell] = useState("");
  return (
    <>
      <blockquote>{text}</blockquote>
      <Check value={yes} set={set}>
        I verified this original statement for factual accuracy.
      </Check>
      {yes && (
        <button
          onClick={async () => {
            try {
              await navigator.clipboard.writeText(text);
              tell("Copied");
            } catch {
              tell("Clipboard unavailable. Select the original text manually.");
            }
          }}
        >
          Copy statement
        </button>
      )}
      <span role="status">{status}</span>
    </>
  );
}
function Approval({
  p,
  close,
  send,
  enabled,
}: {
  p: S["Preview"];
  close: () => void;
  send: () => void;
  enabled: boolean;
}) {
  const [yes, set] = useState(false);
  return (
    <Dialog title="Review external processing" close={close}>
      <p>
        Selected job details, resume evidence and guidance below will go to{" "}
        {p.provider} · {p.model}. Filtering cannot guarantee anonymity.
      </p>
      <p>{p.excluded}</p>
      {p.warnings.map((w) => (
        <p key={w}>{w}</p>
      ))}
      {p.contexts.map((c, i) => (
        <article key={i}>
          <h3>
            {c.requirement} · {c.priority}
          </h3>
          <p>
            {c.scope} · {c.relationship} · {c.gap}
          </p>
          {c.evidence.map((v) => (
            <blockquote key={v.id}>
              {v.id} · {v.section} · {v.text}
            </blockquote>
          ))}
          {c.guidance.map((v) => (
            <p key={v.id}>
              {v.id} · {v.content}
            </p>
          ))}
          <details>
            <summary>All fields and qualification constraints</summary>
            <pre>{JSON.stringify(c, null, 2)}</pre>
          </details>
        </article>
      ))}
      {!enabled ? (
        <p>Provider unavailable. Choose local guidance.</p>
      ) : !p.contexts.length ? (
        <p>No eligible external context.</p>
      ) : (
        <>
          <Check value={yes} set={set}>
            I authorize sending the selected resume context to {p.provider} for
            this request.
          </Check>
          <button disabled={!yes} className="primary" onClick={send}>
            Authorize and generate
          </button>
        </>
      )}{" "}
      <button onClick={close}>Cancel</button>
    </Dialog>
  );
}
export default function Recommendations({
  a,
  c,
  expired,
}: {
  a: Report;
  c: S["Configuration"];
  expired: () => void;
}) {
  const [mode, choose] = useState<S["Generate"]["mode"]>("rule-based"),
    [p, set] = useState<S["Preview"]>(),
    [external, mark] = useState(false);
  const t = useTask(),
    id = a.analysis_id,
    r = a.recommendations;
  useEffect(() => {
    if (p) {
      set(undefined);
      preview();
    }
  }, [r]);
  function failed(e: unknown) {
    if (e instanceof Problem) {
      if (e.code === "ANALYSIS_NOT_FOUND") expired();
      if (["STALE_PREVIEW", "ANALYSIS_CHANGED"].includes(e.code)) {
        client.invalidateQueries({ queryKey: ["private", id] });
        queueMicrotask(() => preview());
      }
    }
  }
  function preview() {
    mark(false);
    t.run(
      (s) => api.preview(id, s),
      (v) => {
        if (v.analysis_id === id) set(v);
      },
      (e) => {
        if (e instanceof Problem && e.code === "ANALYSIS_NOT_FOUND") expired();
      },
    );
  }
  function generate(token?: string) {
    set(undefined);
    mark(!!token);
    t.run(
      (s) =>
        api.generate(
          id,
          {
            mode,
            allow_external_resume_context: !!token,
            preview_token: token,
          },
          s,
        ),
      (report) => {
        if (report.analysis_id !== id) return;
        client.cancelQueries({ queryKey: ["private", id] });
        client.setQueryData<Report>(["private", id], (old) =>
          old && old.review?.revision === report.revision ? { ...old, recommendations: report } : old,
        );
      },
      failed,
    );
  }
  if (t.busy) return <Waiting external={external} cancel={t.cancel} />;
  return (
    <>
      <section className="panel">
        <div className="row">
          <select
            aria-label="Recommendation mode"
            value={mode}
            onChange={(e) => choose(e.target.value as typeof mode)}
          >
            <option value="rule-based">Local · Rule-based</option>
            <option value="rag">RAG · External</option>
            <option value="auto">Auto</option>
          </select>
          <button
            className="primary"
            onClick={() => (mode === "rule-based" ? generate() : preview())}
          >
            {mode === "rule-based"
              ? "Generate recommendations"
              : "Preview external context"}
          </button>
        </div>
        {mode !== "rule-based" && (
          <p>
            Preview runs locally. External generation requires separate
            approval.
            {!c.external_recommendations_configured && " Provider unavailable."}
          </p>
        )}
        {mode === "auto" && (
          <button onClick={() => generate()}>
            Use auto without external consent (local fallback)
          </button>
        )}
        <Message error={t.error} />
      </section>
      {p && (
        <Approval
          p={p}
          enabled={c.external_recommendations_configured}
          close={() => set(undefined)}
          send={() => generate(p.preview_token)}
        />
      )}
      {!r ? (
        <p>
          Generate guidance to review suggested actions, sources and
          limitations. Check each citation before editing your resume.
        </p>
      ) : (
        <div key={r.generation_ms}>
          <p>
            Latest report · {r.requested_mode} → {r.actual_mode}{" "}
            {r.fallback && " · Local fallback · " + r.fallback_reason}
          </p>
          {r.warnings.map((w) => (
            <p key={w} className="notice">
              {w}
            </p>
          ))}
          {r.recommendations
            .filter((v) =>
              ["VALIDATED", "GUIDANCE_ONLY"].includes(v.validation),
            )
            .map((v) => (
              <article className="panel my-4" key={v.id}>
                <small>
                  {v.requirement_id} · {v.priority} · {pretty(v.category)} ·{" "}
                  {v.mode} · {pretty(v.validation)}
                </small>
                <h2>{v.title}</h2>
                <p>{v.explanation}</p>
                <strong className="advice-step">{v.suggested_action}</strong>
                {v.limitations.map((l) => (
                  <p key={l}>{l}</p>
                ))}
                {v.evidence_refs.map((k) => (
                  <Citation key={k} a={a} id={k} />
                ))}
                {v.guidance_refs.map((k) => (
                  <Citation key={k} a={a} id={k} guide />
                ))}
                {v.requires_confirmation && (
                  <p>Verify before using this advice.</p>
                )}
                {v.validation === "VALIDATED" &&
                  v.suggested_bullet &&
                  a.evidence.some(
                    (e) =>
                      v.evidence_refs.includes(e.evidence_id) &&
                      e.statement.evidence === v.suggested_bullet,
                  ) && (
                    <Highlight
                      key={v.suggested_bullet}
                      text={v.suggested_bullet}
                    />
                  )}
              </article>
            ))}
          {r.abstentions.map((v, i) => (
            <p className="notice" key={i}>
              Abstained · {v.requirement_id} · {v.reason}
            </p>
          ))}
          {r.decisions.map((d, i) => (
            <p key={i}>
              {d.requirement_id} · {d.mode} · {pretty(d.status)} {d.code}
            </p>
          ))}
        </div>
      )}
    </>
  );
}
