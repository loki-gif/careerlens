import { useEffect, useState } from "react";
import { Link, useLocation, useNavigate, useMatch } from "react-router";
import { useQuery } from "@tanstack/react-query";
import {
  ScanSearch,
  Plus,
  LayoutDashboard,
  ListChecks,
  Files,
  ChartNoAxesColumn,
  Lightbulb,
  ShieldCheck,
  Menu,
  Download,
  Trash2,
  Clock3,
  PanelLeft,
} from "lucide-react";
import { api, client, Problem, type S } from "./api";
import { Dialog, Message, useTask } from "./ui";
import New from "./New";
import { Overview, Requirements, Evidence, Gaps } from "./Views";
import Review from "./Review";
import ReportDownload from "./ReportDownload";
import Roadmap from "./Roadmap";
import { CalendarDays } from "lucide-react";
import Recommendations from "./Recommendations";
const pages = [
  ["overview", "Overview", LayoutDashboard],
  ["requirements", "Requirements", ListChecks],
  ["review", "Review requirements", ScanSearch],
  ["evidence", "Evidence explorer", Files],
  ["gaps", "Gap analysis", ChartNoAxesColumn],
  ["recommendations", "Recommendations", Lightbulb],
  ["roadmap", "Learning Roadmap", CalendarDays],
] as const;
export const route = (id: string, page = "overview") =>
  "/analysis/" + encodeURIComponent(id) + "/" + page;
export default function App() {
  const match = useMatch("/analysis/:id/:page");
  const loc = useLocation(),
    go = useNavigate();
  const { id = "", page = "" } = match?.params || {};
  const [menu, toggle] = useState(false),
    [settings, show] = useState(false),
    [confirm, ask] = useState(false);
  const [notice, tell] = useState(""),
    [filename, name] = useState<{ id: string; name: string }>();
  const health = useQuery({
    queryKey: ["health"],
    queryFn: ({ signal }) => api.health(signal),
    refetchInterval: 30000,
  });
  const config = useQuery({
    queryKey: ["config"],
    queryFn: ({ signal }) => api.config(signal),
  });
  const active = useQuery({
    queryKey: ["private", id],
    queryFn: ({ signal }) => api.get(id, signal),
    enabled: !!id,
    refetchInterval: 30000,
    refetchIntervalInBackground: true,
    refetchOnWindowFocus: true,
  });
  const a = active.data,
    c = config.data,
    t = useTask(id);
  function handleMissing(e: unknown) {
    if (e instanceof Problem && e.code === "ANALYSIS_NOT_FOUND")
      reset("Analysis missing or expired. Start a new analysis.");
  }
  function reset(msg: string) {
    client.cancelQueries({ queryKey: ["private"] });
    name(undefined);
    ask(false);
    show(false);
    tell(msg);
    go("/", { replace: true });
  }
  useEffect(() => {
    toggle(false);
    ask(false);
    window.scrollTo(0, 0);
    document.querySelector("main")?.focus();
  }, [loc.pathname]);
  useEffect(() => {
    client.removeQueries({
      predicate: (q) => q.queryKey[0] === "private" && q.queryKey[1] !== id,
    });
    if (filename?.id !== id) name(undefined);
    if (match && !pages.some(([k]) => k === page))
      go(route(id), { replace: true });
    if (!match && loc.pathname !== "/") go("/", { replace: true });
  }, [id, loc.pathname]);
  useEffect(() => {
    function expired(e: unknown) {
      if (id && e instanceof Problem && e.code === "ANALYSIS_NOT_FOUND")
        reset("Analysis missing or expired. Start a new analysis.");
    }
    expired(active.error);

    return client.getQueryCache().subscribe((event) => {
      if (
        event.type === "updated" &&
        event.query.queryKey[1] === id &&
        event.action.type === "error"
      )
        expired(event.action.error);
    });
  }, [id, active.error]);
  const online = !!health.data && !health.error;
  const nav = (
    <>
      <div className="brand">
        <svg aria-hidden="true" viewBox="0 0 40 40" fill="none">
          <circle cx="17" cy="17" r="13" stroke="currentColor" strokeWidth="4"/>
          <path d="M27 27L36 36M10 17L15 22L24 12" stroke="white" strokeWidth="4" strokeLinecap="round" strokeLinejoin="round"/>
        </svg>
        CareerLens
      </div>
      <Link
        className={"new " + (!id ? "selected" : "")}
        to="/"
        onClick={() => {
          toggle(false);
          tell("");
        }}
      >
        <Plus />
        New analysis
      </Link>
      <div className="eyebrow">Analysis</div>
      {pages.map(([key, label, Icon]) =>
        a ? (
          <Link
            key={key}
            aria-current={page === key ? "page" : undefined}
            to={route(id, key)}
            onClick={() => toggle(false)}
          >
            <Icon />
            {label}
          </Link>
        ) : (
          <span key={key}>
            <Icon />
            {label}
          </span>
        ),
      )}
      <div className="spacer" />
      <button
        onClick={() => {
          toggle(false);
          show(true);
        }}
      >
        <ShieldCheck />
        Privacy & settings
      </button>
      <div className="connection">
        <i className={online ? "online" : ""} />
        {online
          ? "Backend connected"
          : health.isPending
            ? "Connecting…"
            : "Backend offline"}
      </div>
    </>
  );
  return (
    <>
      <aside>{nav}</aside>
      <div className="mobile" role="banner">
        <button aria-label="Open navigation" onClick={() => toggle(true)}>
          <Menu />
        </button>
        CareerLens
      </div>
      {menu && (
        <Dialog title="Navigation" close={() => toggle(false)}>
          <nav>{nav}</nav>
        </Dialog>
      )}
      <main tabIndex={-1}>
        <div className="wrap">
          <div className="crumb">
            <PanelLeft /> CareerLens <span>/</span>{" "}
            {id ? "Analysis" : "New analysis"}
            <strong className="ml-auto">Private workspace</strong>
          </div>
          {notice && !id && (
            <p role="status" className="notice">
              {notice}
            </p>
          )}
          <Message
            error={health.error || config.error || active.error || t.error}
          />
          {(config.error || health.error || active.error) && (
            <button onClick={() => client.refetchQueries({ type: "active" })}>
              Reconnect
            </button>
          )}
          {!c || (!online && !a) ? (
            health.isPending || config.isPending ? (
              <p role="status">Connecting to local server…</p>
            ) : null
          ) : !id ? (
            <div onChangeCapture={() => tell("")}>
            <New
              c={c}
              done={(r, n) => {
                name({ id: r.analysis_id, name: n });
                tell("");
                client.setQueryData(["private", r.analysis_id], r);
                go(route(r.analysis_id));
              }}
            />
            </div>
          ) : !a ? (
            <p>Checking analysis…</p>
          ) : (
            <div key={id}>
              <div className="row mb-4 page-title">
                <div>
                  <h1>
                    {page === "overview"
                      ? "Analysis overview"
                      : pages.find((x) => x[0] === page)?.[1]}
                  </h1>
                  <p>
                    {filename?.id === id && filename.name + " · "}
                    {a.metadata.extraction?.method} extraction
                    {a.review && " · Revision " + a.review.revision}
                  </p>
                </div>
                <div className="flex gap-2 flex-wrap">
                  <ReportDownload a={a}/>
                  <button
                    disabled={t.busy}
                    onClick={() =>
                      t.run(
                        (s) => api.download(id, s, a.review?.revision),
                        () => {},
                        handleMissing,
                      )
                    }
                  >
                    <Download />
                    Export JSON
                  </button>
                  <button disabled={t.busy} onClick={() => ask(true)}>
                    <Trash2 />
                    Delete
                  </button>
                </div>
              </div>
              <p className="flex gap-2 items-center mb-6 text-sm">
                <Clock3 />
                Expires {c.ttl_seconds / 60} min after creation. Export before
                expiry. Downloads stay on your device.
              </p>
              {page === "roadmap" ? (
                <Roadmap key={a.review?.revision} a={a} />
              ) : page === "review" ? (
                a.review ? <Review a={a} review={a.review} /> : <p>Review unavailable on this backend.</p>
              ) : page === "requirements" ? (
                <Requirements a={a} />
              ) : page === "evidence" ? (
                <Evidence a={a} />
              ) : page === "gaps" ? (
                <Gaps a={a} />
              ) : page === "recommendations" ? (
                <Recommendations key={a.review?.revision}
                  a={a}
                  c={c}
                  expired={() => reset("Analysis expired. Start again.")}
                />
              ) : (
                <>{a.review && <Link className="review-link" to={route(id,"review")}>Review requirements and correct scope</Link>}<Overview a={a} /></>
              )}
              {confirm && (
                <Dialog title="Delete analysis?" close={() => ask(false)}>
                  <p>
                    This removes the local record. Downloads and previously
                    transmitted data remain outside this session.
                  </p>
                  <Message error={t.error} />
                  <button onClick={() => ask(false)}>Cancel</button>{" "}
                  <button
                    disabled={t.busy}
                    className="danger"
                    onClick={() =>
                      t.run(
                        (s) => api.remove(id, s),
                        () => reset("Analysis deleted."),
                        handleMissing,
                      )
                    }
                  >
                    Confirm deletion
                  </button>
                </Dialog>
              )}
            </div>
          )}
        </div>
      </main>
      {settings && (
        <Dialog title="Privacy & settings" close={() => show(false)}>
          {c ? <Privacy c={c} /> : <p>Configuration unavailable.</p>}
        </Dialog>
      )}
    </>
  );
}
function Privacy({ c }: { c: S["Configuration"] }) {
  return (
    <>
      <p>
        Trusted single-user workspace. Records expire {c.ttl_seconds / 60}{" "}
        minutes after creation or when the server stops. Reading a record does
        not extend its lifetime.
      </p>
      <p>{c.privacy}</p>
      <h3>External processing</h3>
      <p>
        Groq extraction{" "}
        {c.external_extraction_configured ? "configured" : "unavailable"} ·
        External recommendations{" "}
        {c.external_recommendations_configured ? "configured" : "unavailable"}
      </p>
      <p>
        Provider authentication and availability are unverified. A configured
        key does not authorize transmission. {c.extraction_model} · Strict
        schema support {c.strict_schema_support}
      </p>
      <details><summary>Model and document limits</summary>
      <p>Embedding model · {c.embedding_model}</p>
      <p>
        Resume limit {c.max_resume_chars} characters · PDF limit 60 pages.
        Downloads remain on your device.
      </p></details><p>Downloaded reports remain on your device after the analysis expires.</p>
    </>
  );
}
