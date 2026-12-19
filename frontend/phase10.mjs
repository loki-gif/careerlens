import assert from "node:assert/strict";
export async function run({design,page,form,submit,remove,button,text,response,path,check,log,shot,wait,entry,calls}){
  const nav=async name=>{
    if(page.viewportSize().width<600) await button("Open navigation").click();
    const start=performance.now();
    await page.getByRole("link",{name,exact:true}).filter({visible:true}).first().click();
    await page.getByRole("heading",{name:name==="Overview"?"Analysis overview":name,exact:true,level:1}).waitFor();
    log("navigate "+name,performance.now()-start);
  };
  if(design==="expiry"){
    await form("lab.txt","Required: SQL");
    await submit();
    await wait(5000);
    await button("Alignment PDF").focus();
    await page.keyboard.press("Enter");
    await page.getByRole("dialog").waitFor();
    await page.keyboard.press("Tab");
    assert.ok(await page.evaluate(()=>document.activeElement.closest('[role="dialog"]')!==null));
    await button("Download PDF").focus();
    await page.keyboard.press("Enter");
    await page.getByText(/missing or expired|Analysis expired/i).first().waitFor({timeout:40000});
    check("14 expiry");
    return;
  }
  const after=design==="after";
  const download=async (kind,filename)=>{
    await button(kind+" PDF").click();
    const dialog=page.getByRole("dialog");
    await dialog.waitFor();
    if(kind==="Alignment"){
      assert.equal(await dialog.locator("input:checked").count(),0);
      await dialog.getByLabel("Matched evidence and source titles").check();
      await dialog.getByLabel("Current recommendation details").check();
      check("12 private defaults");
      await shot("export");
    } else assert.equal(await dialog.getByLabel("Private study notes").isChecked(),false);
    const start=performance.now(),pending=page.waitForEvent("download");
    await button("Download PDF").click();
    const file=await pending;
    assert.equal(file.suggestedFilename(),"CareerLens-"+filename+".pdf");
    await file.saveAs("../outputs/phase10/reports/browser-"+filename+".pdf");
    log(kind+" download",performance.now()-start);
    await dialog.waitFor({state:"hidden"});
  };
  await shot("start");
  await button("Privacy & settings").click();
  await shot("privacy");
  await page.keyboard.press("Escape");
  await form("wrapped.pdf","support.txt");
  await page.getByLabel("Extraction mode").selectOption("local");
  const chartStart=performance.now();
  const a=await submit();
  if(after){
    await page.locator(".recharts-surface").first().waitFor({state:"visible"});
    log("submit through first chart",performance.now()-chartStart);
  }
  check("1 upload");
  await wait(500);
  await shot("overview");
  check("2 overview");
  await nav("Requirements");
  if(after){
    const start=performance.now();
    for(const key of ["REQUIRED","PREFERRED"]){
      await page.getByLabel("Priority",{exact:true}).selectOption(key);
      assert.equal(await page.locator("details.panel").count(),a.results.filter(r=>r.requirement.priority===key).length);
    }
    log("priority filters",performance.now()-start);
    await page.getByLabel("Priority",{exact:true}).selectOption("");
    check("3 priority filters");
  }
  await shot("requirements");
  await nav("Evidence explorer");
  if(after){
    const start=performance.now();
    await page.getByLabel("Match method").selectOption("RELATED");
    await page.getByText(/compatible Redpanda/).first().waitFor();
    await page.locator("details.advanced summary").filter({hasText:/Related/}).first().click();
    log("evidence filter",performance.now()-start);
    check("4 related evidence");
  }
  await shot("evidence");
  await nav("Review requirements");
  await shot("review");
  await nav("Gap analysis");
  await shot("gaps");
  await nav("Recommendations");
  await button("Generate recommendations").click();
  await page.getByText(/Latest report/).waitFor();
  await shot("advice");
  if(after){
    check("7 local advice");
    await download("Alignment","alignment");
    check("10 alignment PDF");
  }
  await nav("Learning Roadmap");
  const pending=response(path(a)+"/roadmap");
  const planStart=performance.now();
  await button("Generate roadmap").click();
  const v=await (await pending).json();
  assert.equal(v.plan.preferences.weeks,4);
  await button("Export roadmap").waitFor();
  log("generate through roadmap controls",performance.now()-planStart);
  if(after){
    check("8 four weeks");
    await page.locator(".road-week summary").first().click();
    await page.locator(".road-week select").first().selectOption("COMPLETED");
    await button("Save progress").click();
    await page.getByText(/1 session done/).waitFor();
    check("9 progress");
    await download("Roadmap","roadmap");
    check("11 roadmap PDF");
  }
  await shot("roadmap");
  if(after){
    await nav("Review requirements");
    await button("Edit").click();
    await page.getByRole("dialog").getByRole("combobox",{name:"Priority",exact:true}).selectOption("PREFERRED");
    await button("Save draft").click();
    await button("Review changes").click();
    const pending=response(path(a)+"/requirements/revise");
    await button("Apply changes").click();
    const revised=await (await pending).json();
    assert.equal(revised.review.revision,1);
    await text("Revision applied").waitFor();
    check("5 revision");
    await nav("Overview");
    await nav("Gap analysis");
    assert.ok(revised.alignment.gaps.length);
    check("6 updated gaps");
    await nav("Learning Roadmap");
    await page.getByText(/Roadmap outdated/).waitFor();
    assert.equal(await button("Roadmap PDF").count(),0);
    check("13 stale roadmap");
  }
  await remove(a);
  if(after){
    await page.setViewportSize({width:375,height:812});
    await form("lab.txt","Required: Python and SQL");
    const mobile=await submit();
    await nav("Requirements");
    await remove(mobile);
    check("15 mobile");
  }
  assert.equal(calls("job")+calls("rag"),0);
}
