import { chromium, firefox } from "playwright-core";
import { createRequire } from "node:module";
import {
  readFileSync,
  writeFileSync,
  appendFileSync,
  existsSync,
} from "node:fs";
import assert from "node:assert/strict";
const [mode, web, port, ttl, permission] = process.argv.slice(2);
const reviewSuite = mode === "nlp" && process.env.CAREERLENS_BROWSER_SUITE === "82";
const design = mode==="nlp" && process.env.CAREERLENS_BROWSER_SUITE?.startsWith("10-") ? process.env.CAREERLENS_BROWSER_SUITE.slice(3) : "";
const roadmap = mode === "nlp" && process.env.CAREERLENS_BROWSER_SUITE === "9";
const correction = mode === "nlp" && process.env.CAREERLENS_BROWSER_SUITE === "831";
const generalization = correction || (mode === "nlp" && process.env.CAREERLENS_BROWSER_SUITE === "83");
const containerRun = design && process.env.CAREERLENS_RUN112 === "docker";
const out = containerRun ? "../outputs/phase112/browser/docker/" :
  design && process.env.CAREERLENS_RUN112 === "native" ? "../outputs/phase112/browser/native/" :
  design && process.env.CAREERLENS_RUN111 === "1" ? "../outputs/phase111/browser/" : design ? "../outputs/phase10/" : roadmap ? "../outputs/phase9/" : correction ? "../outputs/phase831/" : generalization ? "../outputs/phase83/" : reviewSuite ? "../outputs/phase82/" : mode === "nlp" ? (process.env.CAREERLENS_BROWSER_SUITE === "811" ? "../outputs/phase811/" : "../outputs/phase81/") : "../outputs/phase74/",
  base = "http://127.0.0.1:" + web,
  api = "http://127.0.0.1:" + port + "/api/v1/analyses";
const fixture = (name) => out + "fixtures/" + name;
const calls = (kind) =>
  readFileSync(out + "reports/calls.log", "utf8")
    .split(/\s+/)
    .filter((x) => x === kind).length;
const log = (name, ms) =>
  appendFileSync(
    out + "performance/" + mode + ".jsonl",
    JSON.stringify([name, ms]) + "\n",
  );
const matrix = {},
  results = out + "reports/" + (design || mode) + (mode === "live" ? "-" + permission : "") + "-browser.json";
const save = () => writeFileSync(results, JSON.stringify(matrix, null, 2));
let failures = 0;
for (const channel of mode === "local"
  ? ["msedge", "chrome", "firefox"]
  : ["msedge"]) {
  const entry = (matrix[channel] = { steps: [], axe: {} });
  if (mode === "live") entry.identity = JSON.parse(process.env.CAREERLENS_FIXTURES);
  let browser;
  try {
    browser =
      channel === "firefox"
        ? await firefox.launch()
        : await chromium.launch({ channel });
  } catch {
    entry.status = "unavailable";
    save();
    if (channel === "msedge") failures++;
    continue;
  }
  const context = await browser.newContext({
    viewport: { width: 1440, height: 940 },
  });
  if (containerRun) {
    // Inject the local test library before page scripts without relaxing the site's CSP.
    await context.addInitScript({path:createRequire(import.meta.url).resolve("axe-core/axe.min.js")});
    entry.blockedOrigins = 0;
    await context.route("**/*",route=>{
      if (new URL(route.request().url()).origin === base) return route.continue();
      entry.blockedOrigins++;
      return route.abort();
    });
  }
  const page = await context.newPage();
  if (mode !== "live")
    await context.tracing.start({ screenshots: true, snapshots: true });
  const active = new Set();
  let stage = "startup";
  page.setDefaultTimeout(mode === "nlp" ? 90000 : 15000);
  const button = (name) =>
    page.getByRole("button", { name, exact: true }).first();
  const text = (name) => page.getByText(name, { exact: true }).first();
  const response = (path, method = "POST") =>
    page.waitForResponse(
      (r) => r.url() === path && r.request().method() === method,
      { timeout: 250000 },
    );
  const check = (name) => {
    entry.steps.push(name);
    console.log(channel, name);
    save();
  };
  const wait = (ms) => new Promise((r) => setTimeout(r, ms));
  async function shot(name) {
    if (channel !== "msedge" || mode === "live") return;
    if (!(await page.evaluate(() => !!window.axe)))
      await page.addScriptTag({
        path: createRequire(import.meta.url).resolve("axe-core/axe.min.js"),
      });
    for (const width of (design ? [1920,1440,1024,768,375] : [1440,1024,768,375])) {
      await page.setViewportSize({ width, height: width === 375 ? 812 : 940 });
      await wait(140);
      assert.equal(
        await page.evaluate(
          () => document.documentElement.scrollWidth - innerWidth,
        ),
        0,
      );
      await page.screenshot({
        path: out + "screenshots/" + (design ? design+"/" : "") + name + "-" + width + ".png",
        fullPage: !(await page.getByRole("dialog").count()),
      });
      if (width === 375 || width === 1440)
        entry.axe[name + width] = await page.evaluate(async () =>
          (await window.axe.run()).violations.map((v) => [
            v.id,
            v.nodes[0].target,
          ]),
        );
    }
    await page.setViewportSize({ width: 1440, height: 940 });
  }
  const job = (key) => readFileSync(fixture(key + ".txt"), "utf8");
  async function form(resume, source, dynamic = false) {
    await page.goto(base + "/#/");
    await button("Browse files").waitFor();
    await page
      .getByLabel("resume", { exact: true })
      .setInputFiles(typeof resume === "string" ? fixture(resume) : resume);
    if (
      source.endsWith(".pdf") ||
      source.endsWith(".docx") ||
      source.endsWith(".txt")
    ) {
      await button("Upload file").click();
      await page
        .getByLabel("job description", { exact: true })
        .setInputFiles(fixture(source));
    } else await page.getByRole("textbox").fill(source);
    if (dynamic) {
      await page.getByLabel("Extraction mode").selectOption("dynamic");
      assert.ok(await button("Analyze resume").isDisabled());
      await page.getByRole("checkbox").check();
    }
  }
  async function submit(expected = 201) {
    const pending = response(api),
      start = performance.now();
    await button("Analyze resume").click();
    const res = await pending,
      data = await res.json();
    assert.equal(res.status(), expected, data.error?.code);
    if (expected !== 201) {
      await page.getByRole("alert").waitFor();
      return data.error;
    }
    active.add(data.analysis_id);
    const rendered = performance.now();
    await text("Analysis overview").waitFor();
    log("render", performance.now() - rendered);
    log(stage, performance.now() - start);
    if (mode === "controlled")
      entry[stage] = {
        initial: data.metadata.extraction.initial_accepted,
        recovered: data.metadata.extraction.recovered_lines,
        rejected: data.metadata.extraction.remaining_rejected,
        uncovered: data.metadata.extraction.uncovered_lines,
        chunks: data.metadata.extraction.chunks,
        requests: data.metadata.extraction.requests,
        diagnostics: data.metadata.extraction.diagnostics,
      };
    entry.last = {
      requirements: data.results.length,
      method: data.metadata.extraction.method,
      status: data.metadata.extraction.status,
    };
    return data;
  }
  const path = (a) => api + "/" + a.analysis_id;
  async function remove(a) {
    await button("Delete").click();
    await button("Confirm deletion").click();
    await text("Analysis deleted.").waitFor();
    assert.equal((await fetch(path(a))).status, 404);
    active.delete(a.analysis_id);
  }
  async function advice(a, external = false) {
    const url = path(a) + "/recommendations";
    const start = performance.now();
    await text("Recommendations").click();
    await button("Generate recommendations").waitFor();
    log("navigation", performance.now() - start);
    if (!external) {
      let t = performance.now();
      const pending = response(url);
      await button("Generate recommendations").click();
      const r = await (await pending).json();
      log("local guidance", performance.now() - t);
      assert.equal(r.actual_mode, "rule-based");
      await page.getByText(/Latest report/).waitFor();
      await page
        .locator(".cite")
        .filter({ hasText: "Guidance" })
        .first()
        .click();
      await page.getByRole("dialog").locator("blockquote").waitFor();
      await page.keyboard.press("Escape");
      if (await page.getByRole("checkbox").count()) {
        await page.getByRole("checkbox").first().check();
        await button("Copy statement").click();
        await page.getByRole("status").first().waitFor();
      }
      await shot("local-recommendations");
    }
    await page.getByLabel("Recommendation mode").selectOption("rag");
    const preview = async () => {
      const start = performance.now(),
        pending = response(url + "/preview");
      await button("Preview external context").click();
      const p = await (await pending).json();
      await text("Review external processing").waitFor();
      log("preview", performance.now() - start);
      assert.ok(p.contexts.length && p.preview_token);
      return p;
    };
    const n = mode === "controlled" ? calls("rag") : 0;
    const p = await preview();
    await shot("privacy");
    await button("Cancel").click();
    if (mode === "controlled") assert.equal(calls("rag"), n);
    if (!external) return;
    if (mode === "controlled") {
      for (const body of [
        { mode: "rag", preview_token: p.preview_token },
        {
          mode: "rag",
          allow_external_resume_context: true,
          preview_token: "tampered",
        },
      ]) {
        const res = await fetch(url, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(body),
        });
        assert.equal(
          res.status,
          body.allow_external_resume_context ? 409 : 403,
        );
      }
      assert.equal(calls("rag"), n);
    }
    const approved = await preview();
    const dialog = page.getByRole("dialog");
    assert.equal(await dialog.getByRole("checkbox").isChecked(), false);
    await dialog.getByRole("checkbox").check();
    const pending = response(url);
    await button("Authorize and generate").click();
    const res = await pending,
      r = await res.json();
    assert.equal(res.status(), 200, r.error?.code);
    assert.equal(r.actual_mode, "rag");
    assert.ok(!r.fallback);
    for (const item of r.recommendations) {
      assert.ok(item.guidance_refs.every((k) => r.guidance_sources[k]));
      assert.ok(
        item.evidence_refs.every((k) =>
          a.evidence.some((e) => e.evidence_id === k),
        ),
      );
      if (item.suggested_bullet)
        assert.ok(
          a.evidence.some(
            (e) =>
              item.evidence_refs.includes(e.evidence_id) &&
              e.statement.evidence === item.suggested_bullet,
          ),
        );
    }
    if (mode === "controlled") {
      assert.ok(calls("rag") > n);
      assert.ok(r.recommendations.length > 0);
    }
    entry.generation = {
      mode: r.actual_mode,
      model: r.model,
      fallback: r.fallback,
      reasons: r.abstentions.map((v) => v.code),
      review: r.recommendations.map((item) => {
        const ctx = approved.contexts.find((c) => c.requirement_id === item.requirement_id);
        const eligible = ctx?.eligible_highlight_ids || [];
        const matches = item.suggested_bullet == null ? null :
          ctx?.evidence.some((e) => eligible.includes(e.id) &&
            item.evidence_refs.includes(e.id) && e.text === item.suggested_bullet);
        assert.ok(matches === null || matches === true);
        return {
          id: item.id, requirement: item.requirement_id, category: item.category,
          evidence: item.evidence_refs, guidance: item.guidance_refs,
          validation: item.validation, highlight_allowed: eligible.length > 0,
          highlight_matches: matches,
        };
      }),
      accepted: r.recommendations.length,
      abstained: r.abstentions.length,
      requests: r.requests,
      usage: r.usage,
    };
  }
  try {
    const start = performance.now();
    await page.goto(base);
    await button("Browse files").waitFor();
    log("ready", performance.now() - start);
    for (let i = 0; i < 5; i++) {
      const t = performance.now();
      assert.ok((await fetch("http://127.0.0.1:" + port + "/health")).ok);
      log("health", performance.now() - t);
    }
    if (design) {
      const { run } = await import("./phase10.mjs");
      await run({design,containerRun,out,page,form,submit,remove,button,text,response,path,check,log,shot,wait,entry,calls});
    } else if (roadmap) {
      page.setDefaultTimeout(22000);
      const open = async () => {
        if (page.viewportSize().width < 500) await button("Open navigation").click();
        await page.getByRole("link",{name:"Learning Roadmap",exact:true}).filter({visible:true}).first().click();
      };
      async function createPlan(a,regen=false) {
        const pending=response(path(a)+"/roadmap");
        const start=performance.now();
        await button(regen?"Regenerate roadmap":"Generate roadmap").click();
        const res=await pending;
        assert.equal(res.status(),200);
        log("plan",performance.now()-start);
        await button("Export roadmap").waitFor();
        return (await res.json()).plan;
      }
      async function setup(resume,job) {
        await form(resume,job);
        await page.getByLabel("Extraction mode").selectOption("local");
        const a=await submit();
        await open();
        return a;
      }
      const support=await setup("wrapped.pdf","support.txt");
      const first=await createPlan(support);
      assert.equal(first.preferences.weeks,4);
      assert.equal(first.preferences.hours,5);
      assert.ok(first.tasks.some(t=>t.milestone==="ticket"));
      check("1 support");
      assert.ok(first.goals.some(g=>g.kind==="ADMINISTRATIVE_REVIEW"&&g.disposition==="review"));
      check("10 eligibility");
      await page.locator(".road-week summary").first().click();
      await page.getByText(/CareerLens original exercise/).first().waitFor();
      await shot("practice");
      check("6 resources");
      const complete=async a=>{
        const url=path(a)+"/roadmap/tasks/T1";
        const pending=response(url,"PATCH");
        await page.locator(".road-week select").first().selectOption("COMPLETED");
        await button("Save progress").click();
        const v=await (await pending).json();
        assert.equal(v.progress.completed,1);
        await page.getByText(/1 session done/).waitFor();
      };
      await complete(support);
      check("7 progress");
      await page.getByRole("combobox",{name:"Duration"}).selectOption("8");
      const longer=await createPlan(support,true);
      assert.equal(longer.preferences.weeks,8);
      check("8 regeneration");
      const download=page.waitForEvent("download");
      await button("Export roadmap").click();
      assert.equal((await download).suggestedFilename(),"roadmap.json");
      check("11 download");
      await remove(support);

      const dev=await setup("lab.txt","Required:\nDocker\nKubernetes\nPreferred:\nGrafana");
      const devPlan=await createPlan(dev);
      const keys=devPlan.resources.map(r=>r.id);
      assert.ok(keys.includes("docker") && keys.indexOf("docker")<keys.indexOf("kube"));
      check("2 prerequisites");
      await page.getByRole("spinbutton",{name:"Hours per week"}).fill("1");
      const short=await createPlan(dev,true);
      assert.ok(short.goals.some(g=>g.disposition==="defer" && g.priority==="PREFERRED"));
      check("5 deferral");
      await remove(dev);

      const data=await setup("wrapped.pdf","Required:\nSQL\nPython\nData engineering");
      const engineering=await createPlan(data);
      assert.ok(["Python","SQL"].every(k=>engineering.goals.some(g=>g.skill===k)));
      check("3 data engineering");
      await remove(data);

      await page.setViewportSize({width:375,height:812});
      const b=await setup("lab.txt","Required:\nPython or Java\nSQL and RiverBrick\nSpreadsheets");
      const plan=await createPlan(b);
      assert.ok(b.results.some(r=>r.requirement.relationship==="ANY_OF"&&r.outcome==="SUPPORTED"));
      assert.ok(plan.goals.every(g=>!["Python","Java"].includes(g.skill)));
      check("4 supported alternative");
      await page.locator(".road-week summary").first().click();
      await complete(b);
      check("12 mobile");
      await shot("tracked");
      await text("Review requirements").click();
      await page.locator("summary").filter({hasText:/Unresolved requirements/}).click();
      await button("Use RiverBrick").click();
      await button("Save draft").click();
      await button("Review changes").click();
      const revision=response(path(b)+"/requirements/revise");
      await button("Apply changes").click();
      assert.equal((await revision).status(),200);
      await text("Revision applied").waitFor();
      await open();
      await page.getByText(/Roadmap outdated/).waitFor();
      assert.equal(await button("Export roadmap").count(),0);
      await shot("outdated");
      check("9 stale plan");
      await remove(b);
      assert.equal(calls("job")+calls("rag"),0);
    } else if (generalization) {
      page.setDefaultTimeout(18000);
      stage="support";
      await form("wrapped.pdf","support.txt");
      await page.getByLabel("Extraction mode").selectOption("local");
      const a=await submit();
      const req=term=>a.results.find(g=>g.requirement.skills.includes(term));
      assert.ok(req("data modeling") && req("log analysis") && req("command-line tools"));
      await page.getByText(/Original statements inspected/).first().waitFor();
      await shot("support");
      check("1 support scope");
      assert.equal(req("Python").requirement.relationship,"ANY_OF");
      assert.equal(req("Python").requirement.skills.length,4);
      check("2 scripting alternatives");
      assert.equal(req("ticketing systems").requirement.priority,"REQUIRED");
      assert.equal(req("Jira").requirement.priority,"PREFERRED");
      check("3 preferred tool");
      assert.ok(a.evidence.some(e=>e.statement.evidence.includes("MongoDB, Redis")));
      await text("Requirements").click();
      await page.locator("summary").filter({hasText:/Kafka/}).first().click();
      await page.getByText(/Compatibility reference only/).first().waitFor();
      assert.equal(req("Kafka").members[0].candidates.find(v=>v.method==="RELATED").assessment.quality,"INSUFFICIENT");
      await shot("related");
      check("6 wrapped PDF and 7 related Kafka evidence");
      assert.equal(a.results.find(g=>g.requirement.category==="OTHER").outcome,"NOT_ASSESSABLE");
      await page.getByText(/Eligibility or other/).first().waitFor({state:"attached"});
      check("10 administrative uncertainty");
      if (correction) {
        assert.ok(a.evidence.some(e=>e.statement.source_title==="Orbit Relay"));
        assert.ok(a.evidence.some(e=>e.statement.evidence.includes("Data Manipulation")));
        await page.getByText(/Reviewing the requirement does not confirm/).first().waitFor({state:"attached"});
        assert.match(req("Java").members[0].explanation,/No affirmative/);
        assert.match(req("SQL").members[0].explanation,/Skill evidence/);
        check("13 qualification distinctions and project identity");
      }
      await remove(a);
      stage="long";
      await form("group.txt","devops.txt");
      await page.getByLabel("Extraction mode").selectOption("local");
      const long=await submit();
      assert.equal(long.metadata.extraction.local.statements.filter(s=>s.examples.length).length,4);
      await remove(long);
      check("4 long DevOps");
      stage="analytics";
      await form("lab.txt","Required:\nPython\nSQL and RiverBrick\nData modelling\nSpreadsheets");
      await page.getByLabel("Extraction mode").selectOption("local");
      const b=await submit();
      assert.ok(b.results.some(g=>g.requirement.skills.includes("spreadsheets")));
      assert.ok(b.results.some(g=>g.requirement.skills.includes("data modeling")));
      check("5 analytics");
      await text("Inspect unresolved statements").click();
      await page.locator("summary").filter({hasText:/Unresolved requirements/}).click();
      await shot("partial");
      await page.setViewportSize({width:375,height:812});
      await button("Use RiverBrick").click();
      await button("Save draft").click();
      await button("Review changes").click();
      const revision=response(path(b)+"/requirements/revise");
      await button("Apply changes").click();
      const c=await (await revision).json();
      await text("Revision applied").waitFor();
      assert.deepEqual(b.evidence,c.evidence);
      assert.ok(c.alignment.gaps.some(g=>g.text==="RiverBrick"));
      assert.ok(c.alignment.assessable_alignment<b.alignment.assessable_alignment);
      assert.deepEqual((await (await fetch(path(c))).json()).alignment,c.alignment);
      await shot("revision");
      check("8 partial correction, 9 atomic gaps and 12 mobile review");
      await text("Recommendations").click();
      const pending=response(path(c)+"/recommendations");
      await button("Generate recommendations").click();
      const report=await (await pending).json();
      assert.equal(report.actual_mode,"rule-based");
      assert.equal(report.revision,1);
      assert.ok(report.recommendations.length);
      assert.ok(report.recommendations.every(r=>r.evidence_refs.every(id=>c.evidence.some(e=>e.evidence_id===id))));
      await page.getByText(/Latest report/).waitFor();
      await shot("advice");
      await remove(c);
      assert.equal(calls("job")+calls("rag"),0);
      check("11 current local guidance and valid evidence references");
    } else if (reviewSuite) {
      page.setDefaultTimeout(15000);
      const open = async () => page.getByRole("link",{name:"Review requirements",exact:true}).click();
      const apply = async a => {
        await button("Review changes").click();
        const pending=response(path(a)+"/requirements/revise");
        await button("Apply changes").click();
        const res=await pending;
        assert.equal(res.status(),200);
        const next=await res.json(), start=performance.now();
        await text("Revision applied").waitFor();
        await page.getByText(new RegExp("Revision "+next.review.revision+"$")).first().waitFor();
        log("revision render",performance.now()-start);
        assert.deepEqual(next.evidence,a.evidence);
        return next;
      };
      for (const name of ["short","devops","analyst","advice"]) {
        stage=name;
        const analyst=name==="analyst";
        await form(analyst?{name:"analyst.txt",mimeType:"text/plain",buffer:Buffer.from("Projects\nMetrics\n- Built Tableau dashboards for sales teams.")}:name==="advice"?"lab.txt":"group.txt",
          analyst?"Required:\nTableau and Power BI":name==="advice"?"Required:\nPython\nSQL":name+".txt");
        await page.getByLabel("Extraction mode").selectOption("local");
        const a=await submit();
        let token;
        if(name==="advice"){
          const pending=response(path(a)+"/recommendations/preview");
          await advice(a);
          token=(await (await pending).json()).preview_token;
        }
        await open();
        if(name==="short"){
          await button("Confirm").focus();
          await page.keyboard.press("Enter");
          const b=await apply(a);
          assert.deepEqual(b.alignment,a.alignment);
          check("1 keyboard confirmation preserves alignment");
          await shot("review");
          await page.setViewportSize({width:375,height:812});
          await button("Add requirement").click();
          await page.getByLabel("Display label").fill("ZetaLoom");
          await page.getByLabel(/Skills or qualifications/).fill("ZetaLoom");
          await page.getByRole("dialog").getByRole("combobox",{name:"Priority"}).selectOption("REQUIRED");
          await button("Save draft").click();
          const d=await apply(b);
          assert.ok(d.alignment.gaps.some(g=>g.text.includes("ZetaLoom")));
          check("4 and 11 mobile addition creates new gap");
          await page.getByLabel("Search requirements").fill("ZetaLoom");
          await button("Exclude").click();
          const e=await apply(d);
          assert.deepEqual(e.alignment,b.alignment);
          check("5 exclusion restores scope");
          await button("Restore").click();
          assert.deepEqual((await apply(e)).alignment,d.alignment);
          check("6 restoration recovers original gap");
          await page.setViewportSize({width:1440,height:940});
        }else if(name==="advice"){
          await button("Exclude").click();
          const b=await apply(a);
          assert.equal(b.recommendations,null);
          check("7 local guidance cleared");
          const post=(suffix,body)=>fetch(path(a)+suffix,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(body)});
          assert.equal((await post("/recommendations",{mode:"rag",allow_external_resume_context:true,preview_token:token})).status,409);
          check("8 stale approval blocked");
          assert.equal((await post("/requirements/revise",{analysis_id:a.analysis_id,expected_revision:0,changes:[{action:"confirm",target:a.results[0].requirement.id}]})).status,409);
          check("9 stale writer rejected");
        }else{
          if(!analyst)await page.getByLabel("Search requirements").fill("Argo");
          await button("Edit").click();
          if(analyst){
            assert.equal(a.results[0].requirement.relationship,"ALL_OF");
            await page.getByRole("dialog").getByRole("combobox",{name:"Relationship"}).selectOption("ANY_OF");
            await page.getByLabel("Display label").fill("Tableau or Power BI");
            await shot("editor");
          }else await page.getByRole("dialog").getByRole("combobox",{name:"Priority"}).selectOption("PREFERRED");
          await button("Save draft").click();
          const b=await apply(a);
          if(analyst){
            assert.equal(b.results[0].requirement.relationship,"ANY_OF");
            assert.equal(b.results[0].outcome,"SUPPORTED");
            check("3 alternative supported by Tableau");
            await shot("comparison");
          }else{
            assert.notDeepEqual(a.alignment,b.alignment);
            assert.notDeepEqual(a.alignment.gaps,b.alignment.gaps);
            check("2 long DevOps correction and gap comparison");
          }
        }
        await remove(a);
        assert.equal((await fetch(path(a)+"/requirements")).status,404);
      }
      check("10 deletion removes review history");
      assert.equal(calls("job")+calls("rag"),0);
    } else if (mode === "nlp") {
      for (const key of ["short","devops","analytics","review","approved"]) {
        stage = key;
        const hybrid = ["review","approved"].includes(key);
        await form(hybrid || key === "analytics" ? "lab.txt" : "group.txt",
          hybrid ? "Required:\nPython\nExperience with NimbusForge" :
          key === "analytics" ? "Required:\nPython\nSQL" : key + ".txt");
        await page.getByLabel("Extraction mode").selectOption(hybrid ? "hybrid" : "local");
        if (key === "approved") await page.getByRole("checkbox").check();
        const a = await submit(), e = a.metadata.extraction;
        assert.equal(e.method, key === "approved" ? "hybrid" : "local");
        assert.equal(calls("job"),key === "approved" ? 1 : 0);
        assert.equal(calls("rag"),0);
        await page.locator("summary").filter({hasText:/Local NLP/}).first().click();
        if (key === "short") {
          assert.equal(a.results.length,8);
          assert.ok(Math.abs(a.alignment.assessable_alignment-1/3)<1e-6);
        }
        if (key === "devops") {
          assert.equal(e.local.statements.filter(s=>s.examples.length).length,4);
          await text("Requirements").click();
          await page.locator("summary").filter({hasText:/argo/i}).first().click();
        }
        if (key === "analytics") {
          await text("Evidence explorer").click();
          await page.locator(".cite").first().click();
          await page.getByRole("dialog").locator("blockquote").waitFor();
          await shot("evidence");
          await page.keyboard.press("Escape");
          await text("Gap analysis").click();
          await page.locator("article a").filter({hasText:/SQL/i}).first().waitFor();
          await shot("gaps");
          await advice(a);
          const dl=page.waitForEvent("download");
          await button("Export JSON").click();
          const exported=JSON.parse(readFileSync(await (await dl).path(),"utf8"));
          assert.deepEqual(exported.alignment,a.alignment);
          assert.ok(!JSON.stringify(exported).includes("preview_token"));
        }
        await shot(key);
        await remove(a);
        check(key+" · "+a.results.length+" groups · "+e.method);
      }
    } else if (mode === "local") {
      for (const [resume, role] of [
        ["txt", "txt"],
        ["pdf", "pdf"],
        ["docx", "docx"],
        ["pdf", "docx"],
      ]) {
        stage = resume + "-" + role;
        await form("lab." + resume, "role." + role);
        const a = await submit();
        assert.equal(a.alignment.assessable_alignment, 0.5);
        assert.equal(a.results.length, 2);
        assert.equal(a.alignment.coverage, 1);
        await text("50%").waitFor();
        if (resume === "txt") {
          await text("Evidence explorer").click();
          await page.locator(".cite").first().click();
          await page.getByRole("dialog").locator("blockquote").waitFor();
          await page.keyboard.press("Escape");
          await advice(a);
          const dl = page.waitForEvent("download"),
            t = performance.now();
          await button("Export JSON").click();
          const exported = JSON.parse(
            readFileSync(await (await dl).path(), "utf8"),
          );
          assert.deepEqual(exported.alignment, a.alignment);
          assert.equal(exported.analysis_id, a.analysis_id);
          assert.ok(
            exported.recommendations &&
              !JSON.stringify(exported).includes("preview_token"),
          );
          log("export", performance.now() - t);
        }
        await remove(a);
        check(stage);
      }
      if (channel === "msedge") {
        for (const [file, code] of [
          ["scan.pdf", "NO_PDF_TEXT"],
          ["encrypted.pdf", "ENCRYPTED_PDF"],
        ]) {
          stage = file;
          if (file === "encrypted.pdf") await button("Remove resume").click();
          await form(file, "role.txt");
          assert.equal((await submit(422)).code, code);
          check(file);
        }
      }
    } else if (mode === "live") {
      if (permission === "job") {
        for (const key of ["short", "devops"]) {
          stage = key;
          await form("group.txt", job(key), true);
          const a = await submit();
          assert.equal(a.metadata.extraction.method, "dynamic");
          if (key === "short") assert.equal(a.results.length, 8);
          writeFileSync(
            out + "live/" + key + ".json",
            JSON.stringify({
              identity: JSON.parse(process.env.CAREERLENS_FIXTURES)[key],
              extraction: a.metadata.extraction,
              requirements: a.results.map((v) => v.requirement),
            }),
          );
          await remove(a);
          check(key);
          if (key === "short") await wait(12000);
        }
      } else if (permission === "resume") {
        stage = "resume";
        await form("lab.txt", "role.txt");
        const a = await submit();
        await advice(a, true);
        writeFileSync(
          out + "live/resume.json",
          JSON.stringify({ ...entry.generation, identity: JSON.parse(process.env.CAREERLENS_FIXTURES).resume }),
        );
        await remove(a);
        check("live RAG");
      }
    } else {
      stage = "inadequate";
      await form("group.txt", job("devops"));
      const local = await submit();
      assert.equal(local.results.length, 2);
      assert.equal(local.alignment.assessable_alignment, null);
      await page.getByText(/Insufficient extracted/).waitFor();
      assert.equal(calls("job"), 0);
      await shot(stage);
      await remove(local);
      check(stage);
      for (const key of ["short", "devops", "recovery", "partial"]) {
        stage = key;
        const source =
          key === "partial"
            ? job("devops").replace("Use ArgoCD", "FAIL SECTION\nUse ArgoCD")
            : key === "recovery" ? job("devops").replace("Junior DevOps Engineer", "CORRECTION LAB Engineer") : job(key);
        await form("group.txt", source, true);
        const a = await submit();
        assert.equal(a.metadata.extraction.method, "dynamic");
        if (key === "short") {
          assert.equal(a.results.length, 8);
          assert.ok(Math.abs(a.alignment.assessable_alignment - 1 / 3) < 1e-6);
          await text("Requirements").click();
          await page
            .locator("summary")
            .filter({ hasText: /docker/i })
            .first()
            .click();
          await shot("quality");
        } else if (key === "devops" || key === "recovery") {
          const argo = a.results.filter((r) => r.requirement.skills.includes("argocd"));
          assert.equal(argo.length, 1);
          assert.equal(argo[0].requirement.sources.length, 2);
          if (key === "recovery") {
            assert.equal(a.metadata.extraction.semantic_requests, 1);
            assert.equal(a.metadata.extraction.recovered, 1);
            await page.getByText("Processing details and limitations").first().click();
            await page.getByText(/recovered rows 1/).first().waitFor();
          }
          assert.equal(a.results.length, 28);
          assert.equal(
            a.metadata.extraction.status,
            "ALL_PLANNED_SECTIONS_PROCESSED",
          );
        } else {
          assert.equal(a.metadata.extraction.status, "PARTIAL_EXTRACTION");
          await page
            .getByText(/Partial extraction/)
            .first()
            .waitFor();
        }
        await shot(key);
        await remove(a);
        check(key);
      }
      stage = "malformed";
      await form("lab.txt", "MALFORMED", true);
      assert.equal((await submit(502)).code, "PROVIDER_INVALID_JSON");
      await shot("provider-error");
      check(stage);
      stage = "cancel";
      await page.reload();
      await form("lab.txt", "SLOW\n" + job("short"), true);
      await button("Analyze resume").click();
      await button("Stop waiting").click();
      await page.getByLabel("Extraction mode").selectOption("curated");
      await page.getByRole("textbox").fill("Required: Python and SQL");
      const newer = await submit();
      await wait(2300);
      assert.ok(page.url().includes(newer.analysis_id));
      await remove(newer);
      check(stage);
      stage = "controlled RAG";
      await page.reload();
      await form("lab.txt", "role.txt");
      const a = await submit();
      await advice(a, true);
      await remove(a);
      check(stage);
      stage = "expiry";
      if (Number(ttl) <= 60) {
        await form("lab.txt", "role.txt");
        const b = await submit();
        await page
          .getByText(/Analysis missing or expired/)
          .first()
          .waitFor({ timeout: (Number(ttl) + 40) * 1000 });
        assert.equal((await fetch(path(b))).status, 404);
        await button("Browse files").waitFor();
        active.delete(b.analysis_id);
        check(stage);
      }
    }
    assert.equal(
      await page.evaluate(() => localStorage.length + sessionStorage.length),
      0,
    );
    if (mode !== "live") await context.tracing.stop();
    if (mode === "controlled")
      entry.invocations = { job: calls("job"), rag: calls("rag") };
    if(containerRun) assert.equal(entry.blockedOrigins,0);
    if(design!=="before") assert.ok(Object.values(entry.axe).every((v) => v.length === 0));
    entry.status = "passed";
  } catch (e) {
    entry.status = "failed";
    entry.stage = stage;
    entry.error = e.name;
    failures++;
    if(design)console.log(String(e).slice(0,420));
    console.log("Failure", stage, e.name, e.stack?.match(/e2e.mjs:\d+/g));
    if (mode !== "live") {
      await page.screenshot({
        path: out + "screenshots/failure-" + channel + ".png",
      });
      if (reviewSuite || generalization || roadmap || design) await context.tracing.stop();
      else await context.tracing.stop({ path: out + "traces/" + channel + ".zip" });
    }
  } finally {
    for (const key of active)
      await fetch(api + "/" + key, { method: "DELETE" });
    save();
    await browser.close();
  }
}
if (failures) process.exitCode = 1;
