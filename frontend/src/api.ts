import { validReport, validAdvice, validPreview } from "./validate";
import { QueryClient } from "@tanstack/react-query";
import type { components } from "./schema";
export type S = components["schemas"];
export type Report = S["Analysis"];
export const client = new QueryClient({
  defaultOptions: {
    queries: { retry: false, gcTime: 0, refetchOnWindowFocus: false },
    mutations: { retry: false, gcTime: 0 },
  },
});
const base = new URL(
  import.meta.env.PROD && !import.meta.env.TEST
    ? window.location.origin
    : import.meta.env.VITE_API_URL || "http://127.0.0.1:8000",
);
if (
  !["localhost", "127.0.0.1"].includes(base.hostname) ||
  base.protocol !== "http:"
)
  throw Error("Use a local API address.");
export class Problem extends Error {
  constructor(
    message: string,
    public code = "NETWORK",
  ) {
    super(message);
  }
}
const root = "/api/v1",
  encode = encodeURIComponent;
export const path = (id: string) => root + "/analyses/" + encode(id);
async function request<T>(
  url: string,
  signal?: AbortSignal,
  init: RequestInit = {},
  blob = false,
): Promise<T> {
  const timeout = AbortSignal.timeout(
    Number(import.meta.env.VITE_DEADLINE_MS) || 240000,
  );
  try {
    const response = await fetch(base.origin + url, {
      ...init,
      signal: signal ? AbortSignal.any([signal, timeout]) : timeout,
      credentials: "omit",
      cache: "no-store",
      redirect: "error",
      referrerPolicy: "no-referrer",
    });
    if (response.status === 204) return undefined as T;
    const invalid = new Problem(
      "Unexpected API response. Check the local backend version.",
      "INVALID",
    );
    if (blob && response.ok && url.includes("/reports/")) {
      if (response.headers.get("Content-Type") !== "application/pdf") throw invalid;
      return (await response.blob()) as T;
    }
    if (!response.headers.get("Content-Type")?.includes("application/json"))
      throw invalid;
    if (blob && response.ok) return (await response.blob()) as T;
    const data = await response.json().catch(() => null);
    if (!data || typeof data !== "object") throw invalid;
    if (!response.ok) {
      const e: S["ErrorDetail"] = data.error;
      if (
        typeof e?.message !== "string" ||
        typeof e.code !== "string" ||
        typeof e.request_id !== "string" ||
        typeof e.retryable !== "boolean"
      )
        throw invalid;
      throw new Problem(
        e.message + " · " + e.code + " · Request " + e.request_id,
        e.code,
      );
    }
    if (data.api_version !== "v1") throw invalid;
    if (url === "/health" && data.status !== "ok") throw invalid;
    if (
      url === root + "/configuration" &&
      (!Array.isArray(data.supported_formats) ||
        !Number.isFinite(data.max_job_chars))
    )
      throw invalid;
    if (url.startsWith(root + "/taxonomy/search") &&
        (!Array.isArray(data.items) || data.items.some((item:S["Suggestion"]) =>
          !item?.label || !item.id || !Array.isArray(item.aliases)))) throw invalid;
    if (url.startsWith(root + "/analyses")) {
      if (typeof data.analysis_id !== "string" || !data.analysis_id)
        throw invalid;
      if (
        url !== root + "/analyses" &&
        url.split("/")[4] !== encode(data.analysis_id)
      )
        throw invalid;
      if (url.includes("/roadmap")) {
        if (typeof data.stale !== "boolean" || !Number.isInteger(data.revision) ||
            (data.plan && (data.stale || data.plan.id !== data.plan_id ||
             data.plan.revision !== data.revision || !Array.isArray(data.plan.tasks) ||
             !Array.isArray(data.plan.goals) || !Array.isArray(data.plan.resources) || !data.progress)))
          throw invalid;
      } else if (url.endsWith("/requirements/validate")) {
        if (!Array.isArray(data.items) || !data.history?.length) throw invalid;
      } else if (url.endsWith("/preview")) {
        if (!validPreview(data)) throw invalid;
      } else if (url.endsWith("/recommendations")) {
        if (!Array.isArray(data.recommendations) || !validAdvice(data))
          throw invalid;
      } else if (
        !url.includes("/evidence/") &&
        (!data.metadata ||
          !data.alignment ||
          !Array.isArray(data.results) ||
          !Array.isArray(data.evidence) ||
          !validReport(data))
      )
        throw invalid;
    }
    if (
      url.includes("/evidence/") &&
      (!Array.isArray(data.links) ||
        !data.statement?.evidence ||
        encode(data.evidence_id) !== url.split("/").pop())
    )
      throw invalid;
    if (
      url.includes("/guidance/") &&
      (!data.guidance?.content || !Array.isArray(data.guidance.categories))
    )
      throw invalid;
    return data;
  } catch (e) {
    if (e instanceof Problem) throw e;
    if (e instanceof TypeError && !/fetch|network/i.test(e.message))
      throw new Problem(
        "Unexpected API response. Check the local backend version.",
        "INVALID",
      );
    throw new Problem(
      timeout.aborted
        ? "Request timed out. Processing may continue. Check before resubmitting."
        : "Cannot reach CareerLens. Check the local server on " +
            base.origin +
            ".",
    );
  }
}
const post = (body?: S["Generate"] | S["Draft"] | S["PlanRequest"] | S["TaskRequest"]) =>
  body
    ? {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      }
    : { method: "POST" };
export type Input = {
  resume: File;
  job: string | File;
  mode: "dynamic" | "curated" | "auto" | "hybrid" | "local";
  allow: boolean;
};
export const api = {
  pdf: async (kind:"alignment"|"roadmap", body:S["AlignmentOptions"]|S["RoadmapOptions"],s:AbortSignal)=>{
    const data=await request<Blob>(path(body.analysis_id)+"/reports/"+kind,s,{
      method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(body)
    },true);
    if(s.aborted)return;
    const link=document.createElement("a");
    link.href=URL.createObjectURL(data);
    link.download="CareerLens-"+kind+".pdf";
    link.click();
    setTimeout(()=>URL.revokeObjectURL(link.href),1000);
  },
  plan: (id:string,s:AbortSignal) => request<S["RoadmapView"]>(path(id)+"/roadmap",s),
  createPlan: (body:S["PlanRequest"],s:AbortSignal) =>
    request<S["RoadmapView"]>(path(body.analysis_id)+"/roadmap",s,post(body)),
  updateTask: (body:S["TaskRequest"],task:string,s:AbortSignal) =>
    request<S["RoadmapView"]>(path(body.analysis_id)+"/roadmap/tasks/"+encode(task),s,{...post(body),method:"PATCH"}),
  exportPlan: async (v:S["RoadmapView"],s:AbortSignal) => {
    const url=path(v.analysis_id)+"/roadmap/export?plan_id="+encode(v.plan_id || "")+"&revision="+v.revision+"&version="+v.version;
    const file=await request<Blob>(url,s,{},true);
    if(s.aborted)return;
    const link=document.createElement("a");
    link.href=URL.createObjectURL(file);
    link.download="roadmap.json";
    link.click();
    setTimeout(()=>URL.revokeObjectURL(link.href),1000);
  },
  validate: (draft: S["Draft"], s: AbortSignal) =>
    request<S["Review"]>(path(draft.analysis_id) + "/requirements/validate", s, post(draft)),
  revise: (draft: S["Draft"], s: AbortSignal) =>
    request<Report>(path(draft.analysis_id) + "/requirements/revise", s, post(draft)),
  taxonomy: (q: string, s: AbortSignal) =>
    request<S["Suggestions"]>(root + "/taxonomy/search?q=" + encode(q), s),
  health: (s?: AbortSignal) => request<S["Health"]>("/health", s),
  config: (s?: AbortSignal) =>
    request<S["Configuration"]>(root + "/configuration", s),
  create: ({ resume, job, mode, allow }: Input, s: AbortSignal) => {
    const body = new FormData();
    body.set("resume", resume);
    body.set(typeof job === "string" ? "job_text" : "job_file", job);
    body.set("extraction_mode", mode);
    body.set("allow_external_job", String(allow));
    return request<Report>(root + "/analyses", s, { method: "POST", body });
  },
  get: (id: string, s?: AbortSignal) => request<Report>(path(id), s),
  remove: (id: string, s?: AbortSignal) =>
    request<void>(path(id), s, { method: "DELETE" }),
  preview: (id: string, s?: AbortSignal) =>
    request<S["Preview"]>(path(id) + "/recommendations/preview", s, post()),
  generate: (id: string, body: S["Generate"], s?: AbortSignal) =>
    request<S["Recommendations"]>(path(id) + "/recommendations", s, post(body)),
  evidence: (id: string, key: string, s?: AbortSignal) =>
    request<S["EvidenceView"]>(path(id) + "/evidence/" + encode(key), s),
  guidance: (key: string, s?: AbortSignal) =>
    request<S["Guidance"]>(root + "/guidance/" + encode(key), s),
  download: async (id: string, s?: AbortSignal, revision?: number) => {
    const file = await request<Blob>(path(id) + "/export" + (revision == null ? "" : "?revision="+revision), s, {}, true);
    if (s?.aborted) return;
    const a = document.createElement("a");
    a.href = URL.createObjectURL(file);
    a.download = "CareerLens-analysis.json";
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 1000);
  },
};
