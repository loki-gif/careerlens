import { useState } from "react";
import { FileDown } from "lucide-react";
import { api, client, Problem, type Report, type S } from "./api";
import { Check, Dialog, Message, useTask } from "./ui";

export default function ReportDownload({
  a,
  roadmap,
}: {
  a: Report;
  roadmap?: S["RoadmapView"];
}) {
  const [open, set] = useState(false);
  return (
    <>
      <button className="primary" onClick={() => set(true)}>
        <FileDown />
        {roadmap ? "Roadmap PDF" : "Alignment PDF"}
      </button>
      {open && (
        <Options
          key={roadmap?.plan_id ?? a.review?.revision}
          a={a}
          roadmap={roadmap}
          close={() => set(false)}
        />
      )}
    </>
  );
}

function Options({
  a,
  roadmap,
  close,
}: {
  a: Report;
  roadmap?: S["RoadmapView"];
  close: () => void;
}) {
  const [evidence, setEvidence] = useState(false),
    [sources, setSources] = useState(false),
    [advice, setAdvice] = useState(false),
    [exercises, setExercises] = useState(true),
    [notes, setNotes] = useState(false);
  const { busy, error, run, cancel } = useTask();
  const kind = roadmap ? "roadmap" : "alignment";
  const revision = a.review?.revision ?? 0;
  const id = a.analysis_id;
  function download() {
    const body = roadmap
      ? {
          analysis_id: id,
          revision,
          plan_id: roadmap.plan_id,
          version: roadmap.version,
          exercises,
          notes,
        }
      : { analysis_id: id, revision, evidence, sources, advice };
    void run(
      (s) => api.pdf(kind, body, s),
      close,
      (e) => {
        if (
          e instanceof Problem &&
          [
            "ANALYSIS_CHANGED",
            "PLAN_CHANGED",
            "ANALYSIS_NOT_FOUND",
            "STALE_PLAN",
          ].includes(e.code)
        ) {
          void client.invalidateQueries({ queryKey: ["private", id] });
          void client.invalidateQueries({ queryKey: ["roadmap", id] });
        }
      },
    );
  }
  return (
    <Dialog
      title={
        roadmap ? "Learning roadmap report" : "Resume and job alignment report"
      }
      close={() => {
        cancel();
        close();
      }}
    >
      <p>
        Revision {revision} · Generated locally. Your PDF stays on this device
        after the analysis expires.
      </p>
      <fieldset className="report-options" disabled={busy}>
        <legend>Include in the PDF</legend>
        {roadmap ? (
          <>
            <Check value={exercises} set={setExercises}>
              Exercises and project instructions
            </Check>
            <Check value={notes} set={setNotes}>
              Private study notes
            </Check>
          </>
        ) : (
          <>
            <Check value={evidence} set={setEvidence}>
              Matched evidence and source titles
            </Check>
            <Check value={sources} set={setSources}>
              Original job statements
            </Check>
            {a.recommendations ? (
              <Check value={advice} set={setAdvice}>
                Current recommendation details
              </Check>
            ) : (
              <p>No recommendations generated for this revision.</p>
            )}
          </>
        )}
      </fieldset>
      <p>
        Requirement labels and reference IDs are included. Check for personal
        information before sharing.
      </p>
      <Message error={error} />
      {busy && <p role="status">Preparing PDF…</p>}
      <button className="primary" disabled={busy} onClick={download}>
        <FileDown />
        Download PDF
      </button>
    </Dialog>
  );
}
