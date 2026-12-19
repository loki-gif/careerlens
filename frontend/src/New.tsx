import { useRef, useState } from "react";
import {
  ArrowRight,
  FileText,
  BriefcaseBusiness,
  CloudUpload,
  ShieldCheck,
  SlidersHorizontal,
  Trash2,
  FileCheck2,
} from "lucide-react";
import { api, type Input, type S, type Report } from "./api";
import { Waiting, useTask, Message, Check } from "./ui";
export function invalid(file: File, c: S["Configuration"]) {
  if (!c.supported_formats.some((x) => file.name.toLowerCase().endsWith(x)))
    return "Choose a PDF, DOCX or TXT file.";
  if (!file.size) return "This file is empty.";
  if (file.size > c.max_file_bytes)
    return "This file exceeds the upload limit.";
}
function Upload({
  name,
  c,
  file,
  set,
}: {
  name: string;
  c: S["Configuration"];
  file?: File;
  set: (f?: File) => void;
}) {
  const ref = useRef<HTMLInputElement>(null);
  const [over, hover] = useState(false);
  return (
    <div
      className={"drop " + (over ? "over" : "")}
      onDragOver={(e) => {
        e.preventDefault();
        hover(true);
      }}
      onDragLeave={() => hover(false)}
      onDrop={(e) => {
        e.preventDefault();
        hover(false);
        set(e.dataTransfer.files[0]);
      }}
    >
      <input
        hidden
        aria-label={name}
        type="file"
        ref={ref}
        accept={c.supported_formats.join(",")}
        onChange={(e) => {
          if (e.target.files?.length) set(e.target.files[0]);
          e.target.value = "";
        }}
      />
      <div className="cloud">{file ? <FileCheck2 /> : <CloudUpload />}</div>
      <strong>{file ? file.name : "Drop your " + name + " here"}</strong>
      <small>
        {file
          ? file.size.toLocaleString() + " bytes"
          : "PDF, DOCX or TXT · Up to " + c.max_file_bytes / 1048576 + " MB"}
      </small>
      {file && invalid(file, c) && <span role="alert">{invalid(file, c)}</span>}
      <div className="flex gap-2 mt-3">
        <button onClick={() => ref.current?.click()}>
          {file ? "Replace" : "Browse files"}
        </button>
        {file && (
          <button aria-label={"Remove " + name} onClick={() => set()}>
            <Trash2 />
          </button>
        )}
      </div>
    </div>
  );
}
export default function New({
  c,
  done,
}: {
  c: S["Configuration"];
  done: (r: Report, name: string) => void;
}) {
  const [resume, set] = useState<File>(),
    [job, file] = useState<File>(),
    [text, edit] = useState(""),
    [paste, toggle] = useState(true);
  const [mode, select] = useState<Input["mode"]>(c.taxonomy_available ? "local" : "curated"),
    [allow, approve] = useState(false);
  const t = useTask(),
    count = Array.from(text).length;
  const ok =
    resume &&
    !invalid(resume, c) &&
    (paste
      ? text.trim() && count <= c.max_job_chars
      : job && !invalid(job, c)) &&
    (mode !== "dynamic" || allow);
  if (t.busy)
    return (
      <Waiting
        external={allow}
        cancel={() => {
          approve(false);
          t.cancel();
        }}
      />
    );
  return (
    <>
      <header className="hero">
        <div>
          <div className="eyebrow">Evidence review</div>
          <h1>New analysis</h1>
          <p>
            See which requirements your resume supports, what needs clarification and where to focus your practice.
          </p>
        </div>
        <img src="/review.svg" alt="" />
      </header>
      <div className="grid md:grid-cols-2 gap-5 intake">
        <section className="panel">
          <h2>
            <span className="step">1</span><FileText />
            Resume
          </h2>
          <Upload name="resume" c={c} file={resume} set={set} />
        </section>
        <section className="panel">
          <h2>
            <span className="step">2</span><BriefcaseBusiness />
            Job description
          </h2>
          <div className="switch">
            {["Paste text", "Upload file"].map((v, i) => (
              <button
                key={v}
                aria-pressed={paste === !i}
                onClick={() => {
                  toggle(!i);
                  approve(false);
                }}
              >
                {v}
              </button>
            ))}
          </div>
          {paste ? (
            <div className="writing">
              <textarea
                aria-label="Job description"
                aria-invalid={count > c.max_job_chars}
                placeholder="Paste the full job description here…"
                value={text}
                onChange={(e) => {
                  edit(e.target.value);
                  approve(false);
                }}
              />
              <small role={count > c.max_job_chars ? "alert" : undefined}>
                {count.toLocaleString()} / {c.max_job_chars.toLocaleString()}{" "}
                characters {count > c.max_job_chars && " · Shorten the text before continuing."}
              </small>
            </div>
          ) : (
            <Upload
              name="job description"
              c={c}
              file={job}
              set={(f) => {
                file(f);
                approve(false);
              }}
            />
          )}
        </section>
      </div>
      <section className="panel mt-5">
        <div className="row">
          <div>
            <h2>
              <span className="step">3</span><SlidersHorizontal />
              Analysis settings
            </h2>
            <p>
              {mode === "local" ? "Recommended for private analysis. Identify skills and qualifications on this device, then review uncertain wording."
                : mode === "hybrid" ? "Local first. Only with permission, selected job statements about unknown tools can go to Groq. Without approval or service access, local results remain available."
                : mode === "curated"
                ? "Local only · 15 skills. Technical and specialist requirements may be missed."
                : mode === "dynamic"
                  ? "With approval, send eligible job text to Groq for broader extraction. Provider limits and omissions are possible."
                  : "Uses Groq only if configured and authorized. Otherwise uses the limited local vocabulary. Check the reported method and fallback."}
            </p>
          </div>
          <select
            aria-label="Extraction mode"
            value={mode}
            onChange={(e) => {
              select(e.target.value as Input["mode"]);
              approve(false);
            }}
          >
            <option value="curated">Legacy curated · 15 skills</option>
            <option value="local" disabled={!c.taxonomy_available}>Local NLP</option>
            <option value="hybrid" disabled={!c.taxonomy_available}>Hybrid NLP + AI</option>
            <option
              value="dynamic"
              disabled={!c.external_extraction_configured}
            >
              Dynamic AI · Groq
            </option>
            <option value="auto">Auto</option>
          </select>
        </div>
        <details className="advanced"><summary>Compare modes and advanced settings</summary>
          <p>Local NLP uses the bundled skill catalog. Legacy curated checks 15 skills. Hybrid starts locally and can request help with selected job statements. Dynamic uses Groq for eligible job text. Auto falls back to the small curated list.</p>
          <p>Provider use requires separate approval. Local taxonomy {c.taxonomy_version || "unavailable"}.</p>
        </details>
        {mode !== "curated" && mode !== "local" && c.external_extraction_configured && (
          <Check value={allow} set={approve}>
            I reviewed the job description for personal details and authorize
            sending eligible job text to Groq.
          </Check>
        )}
      </section>
      <Message error={t.error} />
      {t.error != null && (
        <p>
          Review the job input or choose local extraction. No request will be
          resubmitted automatically.
        </p>
      )}
      <div className="row mt-6 submit-bar">
        <strong>4 · Run analysis</strong>
        <span className="flex items-center gap-2 text-sm">
          <ShieldCheck />
          {allow
            ? "Only job text authorized for Groq"
            : "No external processing authorized for the next request"}
        </span>
        <button
          className="primary"
          disabled={!ok}
          onClick={() => {
            if (ok && resume)
              t.run(
                (s) =>
                  api.create(
                    { resume, job: paste ? text : job!, mode, allow },
                    s,
                  ),
                (r) => done(r, resume.name),
                () => approve(false),
              );
          }}
        >
          Analyze resume <ArrowRight />
        </button>
      </div>
    </>
  );
}
