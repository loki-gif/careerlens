import { chromium } from "playwright-core";
import assert from "node:assert/strict";
import { createRequire } from "node:module";
const browser = await chromium.launch({ channel: "msedge", headless: true });
try {
  const page = await browser.newPage({
    viewport: { width: 1440, height: 960 },
  });
  page.setDefaultTimeout(15000);
  const errors = [];
  page.on("pageerror", (e) => errors.push(e.name));
  page.on("request", (r) => {
    if (r.url().endsWith("/recommendations") && r.method() === "POST")
      assert.equal(r.postDataJSON().mode, "rule-based");
  });
  const txt = (s) => page.getByText(s, { exact: true }).first();
  const btn = (s) => page.getByRole("button", { name: s, exact: true }).first();
  async function shot(name) {
    for (const width of [1440, 1024, 768, 375]) {
      await page.setViewportSize({ width, height: width === 375 ? 812 : 960 });
      await page.waitForTimeout(170);
      const overflow = await page.evaluate(
        () => document.documentElement.scrollWidth - innerWidth,
      );
      if (overflow) errors.push([name, width, overflow]);
      await page.screenshot({
        path: "../outputs/phase72/screenshots/" + name + "-" + width + ".png",
        fullPage: !(await page.getByRole("dialog").count()),
      });
    }
    await page.setViewportSize({ width: 1440, height: 960 });
    if (!(await page.evaluate(() => !!window.axe)))
      await page.addScriptTag({
        path: createRequire(import.meta.url).resolve("axe-core/axe.min.js"),
      });
    const violations = await page.evaluate(async () =>
      (await window.axe.run()).violations.map((v) => [v.id, v.nodes[0].target]),
    );
    console.log(name, JSON.stringify(violations));
    if (violations.length) errors.push([name, violations]);
  }
  await page.goto("http://127.0.0.1:5173");
  await btn("Browse files").waitFor();
  await shot("new");
  const upload = page.getByLabel("resume", { exact: true });
  await upload.setInputFiles({
    name: "example.zip",
    mimeType: "application/zip",
    buffer: Buffer.from("invalid"),
  });
  await shot("error");
  await upload.setInputFiles({
    name: "Sample Analyst.txt",
    mimeType: "text/plain",
    buffer: Buffer.from(
      "Projects\nInvoice Explorer\n- Built Python services for invoices.\n- Created dashboards in Tableau for monthly revenue.\nSkills\nSQL, Excel",
    ),
  });
  await page
    .getByRole("textbox")
    .fill(
      "Required: Python, SQL, Power BI and machine learning.\nPreferred: Excel and Tableau.",
    );
  await shot("ready");
  await btn("Analyze resume").click();
  if (await txt("Processing request").isVisible())
    await page.screenshot({
      path: "../outputs/phase72/screenshots/loading.png",
    });
  await txt("Analysis overview").waitFor({ timeout: 240000 });
  await shot("overview");
  await txt("Requirements").click();
  await page.locator("summary").first().click();
  await shot("requirements");
  await txt("Evidence explorer").click();
  await shot("evidence");
  await page.locator(".cite").first().click();
  await page.getByRole("dialog").locator("blockquote").waitFor();
  await shot("source");
  await page.keyboard.press("Escape");
  await txt("Gap analysis").click();
  await shot("gaps");
  await txt("Recommendations").click();
  await btn("Generate recommendations").click();
  await page.getByText(/Latest report/).waitFor();
  await shot("recommendations");
  await page.locator(".cite").filter({ hasText: "Guidance" }).first().click();
  await page.getByRole("dialog").locator("blockquote").waitFor();
  await shot("guidance");
  await page.keyboard.press("Escape");
  await page.getByLabel("Recommendation mode").selectOption("rag");
  await btn("Preview external context").click();
  await txt("Review external processing").waitFor();
  await shot("preview");
  await btn("Cancel").click();
  const download = page.waitForEvent("download");
  await btn("Export JSON").click();
  assert.match((await download).suggestedFilename(), /^analysis-.*json$/);
  await btn("Delete").click();
  await btn("Confirm deletion").click();
  await txt("Analysis deleted.").waitFor();
  await page.setViewportSize({ width: 375, height: 812 });
  await btn("Open navigation").focus();
  await page.keyboard.press("Enter");
  await page.getByRole("dialog").waitFor();
  assert.ok(
    await page.evaluate(() =>
      document
        .querySelector('[role="dialog"]')
        .contains(document.activeElement),
    ),
  );
  await page.keyboard.press("Escape");
  await page.getByRole("dialog").waitFor({ state: "hidden" });
  await upload.setInputFiles({
    name: "lab.txt",
    mimeType: "text/plain",
    buffer: Buffer.from(
      "Projects\nTools\n- Built Python services for invoices.",
    ),
  });
  await btn("Upload file").click();
  await page.getByLabel("job description", { exact: true }).setInputFiles({
    name: "job.txt",
    mimeType: "text/plain",
    buffer: Buffer.from("Required: Python and SQL"),
  });
  await btn("Analyze resume").click();
  await txt("Analysis overview").waitFor();
  await txt("50%").waitFor();
  await btn("Delete").click();
  await btn("Confirm deletion").click();
  await txt("Analysis deleted.").waitFor();
  assert.equal(
    await page.evaluate(() => localStorage.length + sessionStorage.length),
    0,
  );
  assert.deepEqual(errors, []);
  console.log("Local browser workflow passed");
} finally {
  await browser.close();
}
