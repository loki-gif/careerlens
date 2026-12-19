import { afterAll, afterEach, beforeAll, expect, it, vi } from "vitest";
import {
  render,
  screen,
  fireEvent,
  cleanup,
  waitFor,
} from "@testing-library/react";
import { http, HttpResponse, delay } from "msw";
import { setupServer } from "msw/node";
import { MemoryRouter } from "react-router";
import { QueryClientProvider } from "@tanstack/react-query";
import App from "./App";
import { api, client } from "./api";
import { pct } from "./ui";
const base = "http://127.0.0.1:8000",
  root = base + "/api/v1",
  url = root + "/analyses",
  id = url + "/demo",
  rec = id + "/recommendations";
const json = (data: object) =>
  HttpResponse.json({ api_version: "v1", ...data });
const fail = (code: string, status = 409) =>
  HttpResponse.json(
    {
      error: {
        code,
        message: "Please check",
        request_id: "ref-1",
        retryable: false,
      },
    },
    { status },
  );
const config = {
  supported_formats: [".pdf", ".txt", ".docx"],
  max_file_bytes: 20,
  max_job_chars: 25,
  ttl_seconds: 900,
  taxonomy_available: true,
  external_extraction_configured: true,
  external_recommendations_configured: true,
};
const statement = {
  evidence: "Built Bee.",
  source_type: "Project",
  section: "Projects",
};
const gap = {
  category: "REQUIRED_EVIDENCE_GAP",
  priority: "REQUIRED",
  text: "SQL",
  constraints: [],
  evidence_ids: [],
  requirement_id: "r1",
};
const report = {
  analysis_id: "demo",
  metadata: {
    warnings: [],
    extraction: {
      method: "curated",
      status: "LIMITED_VOCABULARY",
      sections: { "1": "local" },
      diagnostics: [],
      uncovered_lines: [],
      warnings: ["Limited terms"],
    },
  },
  alignment: {
    assessable_alignment: 0.7,
    lower: 0.35,
    upper: 0.85,
    coverage: 0.5,
    coverage_by_priority: { REQUIRED: 0.5 },
    counts: { SUPPORTED: 1 },
    warnings: [],
    policy: {},
    contributions: [],
    gaps: [
      gap,
      { ...gap, category: "ALTERNATIVE_SATISFIED", text: "Unused option" },
    ],
    requirement_count: 1,
  },
  results: [
    {
      requirement: {
        id: "r1",
        text: "SQL",
        priority: "REQUIRED",
        relationship: "ANY_OF",
        sources: [],
      },
      members: [
        {
          text: "SQL",
          constraints: [{ status: "UNVERIFIED", kind: "years" }],
          candidates: [],
          evidence_quality: "CONTEXTUAL",
        },
      ],
    },
  ],
  evidence: [{ evidence_id: "E1", statement }],
};
const preview = {
  analysis_id: "demo",
  preview_token: "temporary",
  provider: "Groq",
  model: "controlled",
  warnings: [],
  contexts: [
    { constraints: [], requirement: "SQL", guidance: [], evidence: [] },
  ],
};
const item = {
  id: "advice-1",
  title: "Actual advice",
  validation: "VALIDATED",
  suggested_bullet: "Built Bee.",
  evidence_refs: ["E1"],
  guidance_refs: ["G1"],
  limitations: [],
};
const result = {
  analysis_id: "demo",
  actual_mode: "rule-based",
  warnings: [],
  recommendations: [item, { ...item, title: "Unsafe", validation: "REJECTED" }],
  decisions: [],
  abstentions: [{ reason: "No source" }],
};
const server = setupServer(
  http.get(base + "/health", () => json({ status: "ok" })),
  http.get(root + "/configuration", () => json(config)),
  http.get(id, () => json(report)),
  http.post(rec + "/preview", () => json(preview)),
  http.post(rec, () => json(result)),
);
beforeAll(() => {
  window.scrollTo = vi.fn();
  server.listen({ onUnhandledRequest: "error" });
});
afterAll(() => server.close());
afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  client.clear();
  server.resetHandlers();
  vi.restoreAllMocks();
});
function start(page = "") {
  render(
    <QueryClientProvider client={client}>
      <MemoryRouter initialEntries={[page ? "/analysis/demo/" + page : "/"]}>
        <App />
      </MemoryRouter>
    </QueryClientProvider>,
  );
}
const find = (s: string | RegExp) => screen.findByText(s);
const button = (name: string) => screen.getByRole("button", { name });
const click = async (name: string) =>
  fireEvent.click(await screen.findByRole("button", { name }));
const change = (name: string | RegExp, value: string) =>
  fireEvent.change(screen.getByLabelText(name), { target: { value } });
const upload = (name: string, file = "demo.txt", size = 2) =>
  fireEvent.change(screen.getByLabelText(name), {
    target: { files: [new File(["a".repeat(size)], file)] },
  });
it("keeps hybrid optional and clears permission on local selection", async () => {
  await input();
  change("Extraction mode","hybrid");
  expect(button("Analyze resume").hasAttribute("disabled")).toBe(false);
  fireEvent.click(screen.getByRole("checkbox"));
  change("Extraction mode","local");
  expect(screen.queryByRole("checkbox")).toBeNull();
  change("Extraction mode","hybrid");
  expect((screen.getByRole("checkbox") as HTMLInputElement).checked).toBe(false);
});
async function input() {
  start();
  await find("Browse files");
  upload("resume");
  change("Job description", "SQL");
}
it("reads health and limits, disables incomplete submissions", async () => {
  start();
  await find("Backend connected");
  await find("Browse files");
  expect(button("Analyze resume").hasAttribute("disabled")).toBe(true);
});
it.each([
  ["bad.zip", 1, /Choose a PDF/],
  ["big.txt", 21, /exceeds/],
  ["empty.txt", 0, /file is empty/],
] as const)("rejects %s", async (n, size, msg) => {
  await input();
  upload("resume", n, size);
  await find(msg);
  expect(button("Analyze resume").hasAttribute("disabled")).toBe(true);
});
it("replaces and removes files and switches job input", async () => {
  await input();
  upload("resume", "new.docx");
  await find("new.docx");
  await click("Upload file");
  expect(screen.queryByRole("textbox")).toBeNull();
  upload("job description", "job.pdf");
  expect(button("Analyze resume").hasAttribute("disabled")).toBe(false);
  await click("Remove resume");
  expect(button("Analyze resume").hasAttribute("disabled")).toBe(true);
});
it("resets job consent on edit and never persists job text", async () => {
  const write = vi.fn();
  vi.stubGlobal("localStorage", { setItem: write });
  await input();
  change("Extraction mode", "dynamic");
  const c = screen.getByRole("checkbox") as HTMLInputElement;
  expect(c.checked).toBe(false);
  fireEvent.click(c);
  change("Job description", "Changed");
  expect(c.checked).toBe(false);
  expect(write).not.toHaveBeenCalled();
});
it("posts exact multipart fields once and renders the created analysis", async () => {
  const fields: string[] = [];
  server.use(
    http.post(url, async ({ request }) => {
      fields.push(
        ...Array.from(
          (await request.text()).matchAll(/; name="([^"]+)"/g),
          (m) => m[1],
        ),
      );
      return json(report);
    }),
  );
  await input();
  fireEvent.click(button("Analyze resume"));
  await find("Analysis overview");
  expect(fields).toEqual([
    "resume",
    "job_text",
    "extraction_mode",
    "allow_external_job",
  ]);
});
it("cancels waiting and ignores late response", async () => {
  let calls = 0;
  server.use(
    http.post(url, async () => {
      calls++;
      await delay(180);
      return json(report);
    }),
  );
  await input();
  const b = button("Analyze resume");
  fireEvent.click(b);
  fireEvent.click(b);
  await find(/first analysis/);
  await click("Stop waiting");
  await delay(220);
  expect(calls).toBe(1);
  expect(screen.queryByText("Analysis overview")).toBeNull();
});
it("formats fractions and nulls", () => {
  expect(pct(0.354)).toBe("35.4%");
  expect(pct(null)).toBe("Not assessable");
});
it("shows alignment, uncertainty, counts and extraction limits", async () => {
  start("overview");
  await find("70%");
  for (const s of ["35%", "85%", "Limited terms", "1 requirement groups"])
    screen.getByText(s);
  expect(screen.getAllByText("50%").length).toBe(2);
});
it("shows alternative semantics and unverified qualifications, filters rows", async () => {
  start("requirements");
  await find(/Any one alternative/);
  await find(/Years · Unverified/);
  change("Search requirements", "other");
  await find("No matching requirements.");
});
it("keeps required gaps and excludes satisfied alternatives", async () => {
  start("gaps");
  await find(/Required · required evidence gap/);
  expect(screen.queryByText("Unused option")).toBeNull();
});
it("shows safe missing citation error", async () => {
  server.use(
    http.get(id + "/evidence/E1", () => fail("EVIDENCE_NOT_FOUND", 404)),
  );
  start("evidence");
  await click("Evidence E1");
  await find(/EVIDENCE_NOT_FOUND.*ref-1/);
});
it("resolves exact evidence", async () => {
  server.use(
    http.get(id + "/evidence/E1", () =>
      json({ analysis_id: "demo", evidence_id: "E1", statement, links: [] }),
    ),
  );
  start("evidence");
  await click("Evidence E1");
  await waitFor(() =>
    expect(screen.getAllByText("Built Bee.")).toHaveLength(2),
  );
});
it("handles server offline", async () => {
  server.use(http.get(base + "/health", () => HttpResponse.error()));
  start();
  await find(/Cannot reach/);
});
it("renders only accepted advice and requires confirmation before copy", async () => {
  start("recommendations");
  await click("Generate recommendations");
  await find("Actual advice");
  await find(/Abstained/);
  expect(screen.queryByText("Unsafe")).toBeNull();
  expect(screen.queryByText("Copy statement")).toBeNull();
  fireEvent.click(screen.getByRole("checkbox"));
  await find("Copy statement");
});
async function review() {
  start("recommendations");
  await find("Generate recommendations");
  change("Recommendation mode", "rag");
  await click("Preview external context");
  await find("Review external processing");
}
it("cancels preview with no external request", async () => {
  const spy = vi.spyOn(api, "generate");
  await review();
  expect(button("Authorize and generate").hasAttribute("disabled")).toBe(true);
  await click("Cancel");
  expect(spy).not.toHaveBeenCalled();
});
it("sends only approved token with distinct resume consent", async () => {
  let body;
  server.use(
    http.post(rec, async ({ request }) => {
      body = await request.json();
      return json(result);
    }),
  );
  await review();
  fireEvent.click(screen.getByRole("checkbox"));
  await click("Authorize and generate");
  await find("Actual advice");
  expect(body).toEqual({
    mode: "rag",
    allow_external_resume_context: true,
    preview_token: "temporary",
  });
});
it("requests fresh approval after stale preview", async () => {
  server.use(http.post(rec, () => fail("STALE_PREVIEW")));
  const spy = vi.spyOn(api, "preview");
  await review();
  fireEvent.click(screen.getByRole("checkbox"));
  await click("Authorize and generate");
  await waitFor(() => expect(spy).toHaveBeenCalledTimes(2));
  await find("Review external processing");
  expect((screen.getByRole("checkbox") as HTMLInputElement).checked).toBe(
    false,
  );
});
it("labels auto fallback", async () => {
  server.use(
    http.post(rec, () =>
      json({ ...result, fallback: true, fallback_reason: "No permission" }),
    ),
  );
  start("recommendations");
  await find("Generate recommendations");
  change("Recommendation mode", "auto");
  await click("Use auto without external consent (local fallback)");
  await find(/Local fallback.*No permission/);
});
it("clears expired report", async () => {
  server.use(http.get(id, () => fail("ANALYSIS_NOT_FOUND", 404)));
  start("overview");
  await find(/Analysis missing/);
  await waitFor(() =>
    expect(client.getQueryData(["private", "demo"])).toBeUndefined(),
  );
});
it("navigates then confirms deletion and clears cache", async () => {
  server.use(http.delete(id, () => new HttpResponse(null, { status: 204 })));
  start("overview");
  await find("70%");
  fireEvent.click(screen.getByText("Requirements"));
  await find(/Any one/);
  await click("Delete");
  await click("Confirm deletion");
  await find("Analysis deleted.");
  await waitFor(() =>
    expect(client.getQueryData(["private", "demo"])).toBeUndefined(),
  );
});
it("downloads the export and revokes its URL", async () => {
  server.use(http.get(id + "/export", () => json(report)));
  URL.createObjectURL = vi.fn(() => "blob:test");
  URL.revokeObjectURL = vi.fn();
  vi.spyOn(HTMLAnchorElement.prototype, "click").mockImplementation(() => {});
  await api.download("demo");
  await waitFor(() => expect(URL.revokeObjectURL).toHaveBeenCalled(), {
    timeout: 2000,
  });
});
it("renders unavailable alignment without fabricating zero", async () => {
  server.use(
    http.get(id, () =>
      json({
        ...report,
        alignment: { ...report.alignment, assessable_alignment: null },
      }),
    ),
  );
  start("overview");
  await find("Not assessable");
  expect(screen.queryByText("0%")).toBeNull();
});
it("rejects mismatched analysis identities", async () => {
  server.use(http.get(id, () => json({ ...report, analysis_id: "different" })));
  start("overview");
  await find(/Unexpected API response/);
  expect(screen.queryByText("70%")).toBeNull();
});
it("inspects an approved guidance citation", async () => {
  server.use(
    http.get(root + "/guidance/G1", () =>
      json({
        guidance: {
          title: "Approved source",
          content: "Specific guidance",
          categories: ["Writing"],
        },
      }),
    ),
  );
  start("recommendations");
  await click("Generate recommendations");
  await click("Guidance G1");
  await find("Specific guidance");
});
it.each([
  "RATE_LIMIT",
  "BUSY",
  "PROVIDER_TIMEOUT",
  "INVALID_PROVIDER_RESPONSE",
  "NO_PDF_TEXT",
])("shows %s and request ID without a retry", async (code) => {
  let calls = 0;
  server.use(
    http.post(url, () => {
      calls++;
      return fail(code, 422);
    }),
  );
  await input();
  await click("Analyze resume");
  await find(new RegExp(code + ".*ref-1"));
  expect(calls).toBe(1);
});
it.each([1.01, -0.01, "70%", undefined])(
  "rejects invalid coverage %s",
  async (coverage) => {
    server.use(
      http.get(id, () =>
        json({ ...report, alignment: { ...report.alignment, coverage } }),
      ),
    );
    start("overview");
    await find(/Unexpected API response/);
  },
);
it("renders local conflicts and review terms separately from scored groups",async () => {
  server.use(http.get(id,()=>json({...report,metadata:{warnings:[],extraction:{
    ...report.metadata.extraction,method:"local",requested_mode:"hybrid",
    local:{version:"1.0.0",enrichment:"not authorized",conflicts:["Priority conflict"],
      statements:[{line:1,decision:"review",source:{text:"NimbusForge",start:0,end:11},
      examples:[],unknown:["NimbusForge"],reason:"unknown technology",plan:"manual review"}]}
  }}})));
  start("overview");
  fireEvent.click(await find(/Local NLP · 1.0.0/));
  await find("Priority conflict");
  await find(/Unknown terms for review/);
  await find(/not authorized/);
});
it("prioritizes partial processing and offers review without submission", async () => {
  const spy = vi.spyOn(api, "create");
  server.use(
    http.get(id, () =>
      json({
        ...report,
        metadata: {
          warnings: ["Limited terms"],
          extraction: {
            ...report.metadata.extraction,
            status: "PARTIAL_EXTRACTION",
            method: "dynamic",
            sections: { 1: "failed" },
          },
        },
      }),
    ),
  );
  start("overview");
  await find(/Partial extraction/);
  expect(screen.getAllByText("Limited terms")).toHaveLength(1);
  await find("Review extracted requirements");
  expect(spy).not.toHaveBeenCalled();
});
it("hides empty charts and keeps submitted evidence accessible", async () => {
  server.use(
    http.get(id, () =>
      json({
        ...report,
        alignment: { ...report.alignment, assessable_alignment: null },
      }),
    ),
  );
  start("overview");
  await find(/Insufficient extracted/);
  expect(screen.queryByText("Coverage by priority")).toBeNull();
});

const source = {start:0,end:12,text:"SQL required",priority:"REQUIRED"};
function reviewing(status="UNREVIEWED") {
  const current = {...report.results[0].requirement,relationship:"SINGLE",skills:["SQL"],
    method:"local_taxonomy",category:"TECHNICAL_SKILL",sources:[source]};
  const review = {analysis_id:"demo",revision:0,active:1,added:0,excluded:0,dismissed:[],
    sources:[source],items:[{original:current,current,status,grounding:"machine"}],history:[]};
  const local = {version:"1",conflicts:[],enrichment:"disabled",statements:[{
    source,decision:"review",examples:[],unknown:["SlateOrbit"],mentions:[],reason:"Unknown",plan:"local",line:1}]};
  const a = {...report,review,metadata:{...report.metadata,extraction:{...report.metadata.extraction,method:"local",local}}};
  const next={...review,revision:1,history:[{number:1,created:"2026-01-01",changes:["Confirm r1"]}]};
  server.use(http.get(id,()=>json(a)),http.post(id+"/requirements/validate",()=>json(next)),
    http.post(id+"/requirements/revise",async()=>{
      await delay(180);
      return json({...a,review:next,alignment:{...report.alignment,gaps:[],assessable_alignment:1}});
    }));
  start("review");
}
it("shows original sources and requires explicit apply after preview", async()=>{
  reviewing();
  fireEvent.click(await find("Original and source statements"));
  expect(screen.getByText("SQL required",{selector:"details[open] > blockquote"})).toBeTruthy();
  await click("Confirm");
  await find(/Draft changes/);
  expect(screen.queryByText("Apply changes")).toBeNull();
  await click("Review changes");
  await find("Check proposed revision");
  await click("Apply changes");
  await find(/Recalculating/);
  await find("Revision applied");
  await find(/70%.*100%/);
  await find(/Removed from gaps.*SQL/);
  await find(/previews are invalidated/);
});
it("edits group fields and discards a draft without submitting",async()=>{
  reviewing();
  await click("Edit");
  change("Display label","SQL or Python");
  fireEvent.change(screen.getByRole("combobox",{name:"Relationship"}),{target:{value:"ANY_OF"}});
  fireEvent.change(screen.getByRole("combobox",{name:"Priority"}),{target:{value:"PREFERRED"}});
  change(/Skills or qualifications/,"SQL\nPython");
  await click("Save draft");
  await find(/SQL or Python.*Preferred.*Any of/);
  await click("Discard changes");
  expect(screen.queryByText(/Draft changes/)).toBeNull();
});
it("offers local taxonomy and accepts custom interpretations",async()=>{
  reviewing();
  server.use(http.get(root+"/taxonomy/search",()=>json({items:[
    {id:"p",label:"PostgreSQL",category:"TOOL_OR_PLATFORM",aliases:["Postgres"]}]})));
  await click("Add requirement");
  fireEvent.click(await find("Find a canonical skill"));
  change("Search local taxonomy","Postgres");
  await click("Find skills");
  await click("PostgreSQL · Tool or platform Postgres");
  expect((screen.getByLabelText("Display label") as HTMLInputElement).value).toBe("PostgreSQL");
  await click("Save draft");
  await find(/Add.*PostgreSQL/);
  fireEvent.click(await find("Unresolved requirements and decisions"));
  await click("Use SlateOrbit");
  await click("Save draft");
  await find(/Add.*SlateOrbit.*SQL required/);
});
it.each([["UNREVIEWED","Exclude"],["EXCLUDED","Restore"]])("draft status %s",async(status,action)=>{
  reviewing(status);
  await click(action);
  await find("Pending · "+action);
  await click("Undo");
  expect(screen.queryByText(/Draft changes/)).toBeNull();
});
it.each(["INVALID_REVIEW","STALE_REVISION"])("retains draft after %s",async(code)=>{
  reviewing();
  server.use(http.post(id+"/requirements/validate",()=>fail(code,code==="INVALID_REVIEW"?422:409)));
  await click("Confirm");
  await click("Review changes");
  await find(new RegExp(code));
  await find(/Draft changes/);
  expect(screen.queryByText("Apply changes")).toBeNull();
});
it("closes review with Escape and restores keyboard focus",async()=>{
  reviewing();
  const edit=await screen.findByRole("button",{name:"Edit"});
  edit.focus();
  fireEvent.click(edit);
  await screen.findByRole("dialog");
  fireEvent.keyDown(document,{key:"Escape"});
  await waitFor(()=>expect(document.activeElement).toBe(edit));
  expect(screen.queryByText(/Draft changes/)).toBeNull();
});

const planUrl = id + "/roadmap";
const emptyPlan = {analysis_id:"demo", revision:0, version:0, plan_id:null, stale:false, plan:null, progress:null};
function proposed(done=false){
  return {...emptyPlan,plan_id:"p",plan:{
    id:"p",revision:0,preferences:{weeks:4,hours:5,format:"project",level:"unsure",role:"",choices:{}},
    goals:[{skill:"SQL",priority:"REQUIRED",kind:"LEARNING_GAP",disposition:"schedule",requirements:["r1"],evidence:[]}],
    tasks:[{id:"T1",week:1,status:done?"COMPLETED":"NOT_STARTED",hours:2,studied:0,note:"",requirements:["r1"],milestone:"portfolio"}],
    resources:[{id:"portfolio",title:"Practice project",requires:[],instructions:"Join the tables",check:"Compare counts",deliverable:"Query",provenance:"Local",cost:"Included"}]
  },progress:{percent:done?100:0,completed:done?1:0,remaining:done?0:1,milestones:0,planned:2,studied:0}};
}
it("opens learning navigation, validates hours and schedules on explicit submission",async()=>{
  const post=vi.fn();
  server.use(http.get(planUrl,()=>json(emptyPlan)),http.post(planUrl,async({request})=>{
    post(await request.json());return json(proposed());
  }));
  start("overview");
  fireEvent.click(await screen.findByRole("link",{name:"Learning Roadmap"}));
  await find("Plan your practice");
  change("Hours per week","0");
  expect(button("Generate roadmap").hasAttribute("disabled")).toBe(true);
  change("Hours per week","5");
  expect(post).not.toHaveBeenCalled();
  await click("Generate roadmap");
  await find("Week 1");
  expect(post).toHaveBeenCalledWith(expect.objectContaining({preferences:expect.objectContaining({hours:5})}));
  await find("Join the tables");
  await find(/Prerequisites: None/);
  await find(/Resource portfolio/);
  change("Duration","8");
  await click("Regenerate roadmap");
  await waitFor(()=>expect(post).toHaveBeenCalledTimes(2));
});
it("saves self-reported task progress and offers export",async()=>{
  server.use(http.get(planUrl,()=>json(proposed())),http.patch(planUrl+"/tasks/T1",()=>json(proposed(true))));
  start("roadmap");
  await find("Week 1");
  fireEvent.click(screen.getByText(/Practice project/));
  change("Status","COMPLETED");
  await click("Save progress");
  await find(/100% complete/);
  const download=vi.spyOn(api,"exportPlan").mockResolvedValue();
  button("Export roadmap").focus();
  expect(document.activeElement).toBe(button("Export roadmap"));
  await click("Export roadmap");
  expect(download).toHaveBeenCalledOnce();
});
it("hides stale learning sessions",async()=>{
  server.use(http.get(planUrl,()=>json({...emptyPlan,stale:true})));
  start("roadmap");
  await find(/Roadmap outdated/);
  expect(screen.queryByText("Export roadmap")).toBeNull();
});
it("handles an empty learning scope",async()=>{
  const data=proposed();
  server.use(http.get(planUrl,()=>json({...data,plan:{...data.plan,goals:[],tasks:[]}})));
  start("roadmap");
  await find(/No learning gaps/);
});
it("handles a missing analysis during roadmap loading",async()=>{
  server.use(http.get(planUrl,async()=>{await delay(150);return fail("ANALYSIS_NOT_FOUND",404)}));
  start("roadmap");
  await find(/Loading roadmap/);
  await find(/missing or expired/i);
});

it("offers private PDF defaults and announces a failed download",async()=>{
  start("overview");
  await click("Alignment PDF");
  expect(screen.getAllByRole("checkbox").every(e=>!(e as HTMLInputElement).checked)).toBe(true);
  fireEvent.click(screen.getByLabelText("Original job statements"));
  server.use(http.post(id+"/reports/alignment",async({request})=>{
    expect(await request.json()).toEqual({analysis_id:"demo",revision:0,sources:true,evidence:false,advice:false});
    await delay(150);
    return fail("REPORT_FAILED",500);
  }));
  await click("Download PDF");
  await find(/Preparing PDF/);
  await find(/REPORT_FAILED/);
  expect(button("Download PDF").hasAttribute("disabled")).toBe(false);
});
it("keeps private notes out of the roadmap download unless chosen",async()=>{
  server.use(http.get(planUrl,()=>json(proposed())));
  start("roadmap");
  await click("Roadmap PDF");
  expect((screen.getByLabelText("Private study notes") as HTMLInputElement).checked).toBe(false);
  expect((screen.getByLabelText("Exercises and project instructions") as HTMLInputElement).checked).toBe(true);
  fireEvent.keyDown(document,{key:"Escape"});
  await waitFor(()=>expect(screen.queryByRole("dialog")).toBeNull());
});
it("offers category and review filters",async()=>{
  start("requirements");
  await find("Review extracted requirements");
  change("Review status","UNREVIEWED");
  expect(screen.getByLabelText("Category")).toBeTruthy();
  await find("1 of 1 requirements");
});
it("filters evidence statements by title or text",async()=>{
  start("evidence");
  await find("Review extracted requirements");
  change("Search evidence","unknown term");
  await find("No matching evidence.");
  change("Search evidence","Bee");
  await find(/1 of 1 statements/);
  expect(screen.getByLabelText("Match method")).toBeTruthy();
});
