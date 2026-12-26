"""Local-only real browser UI tests. No external site requests."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import json, time
root=Path(__file__).resolve().parent
out=root/'evidence'; out.mkdir(exist_ok=True)
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path="/usr/bin/chromium",headless=True,args=["--no-sandbox"])
    page=browser.new_page(viewport={"width":1440,"height":1000},accept_downloads=True)
    errors=[]; page.on("pageerror",lambda e:errors.append(str(e)))
    page.goto((root/"index.html").as_uri(),wait_until="load")
    assert page.locator("#approved").inner_text().startswith("$")
    page.screenshot(path=str(out/"desktop.png"),full_page=True)
    initial=(page.locator("#approved").inner_text(),page.locator("#held").inner_text())
    page.locator("#fresh").click();page.get_by_role("button",name="Add and reconcile").click()
    assert "fresh-1 — Approved" in page.locator("#feedback").inner_text(),page.locator("#feedback").inner_text()
    after=(page.locator("#approved").inner_text(),page.locator("#held").inner_text())
    assert sum(float(v[1:]) for v in after)>sum(float(v[1:]) for v in initial)
    page.locator("#fresh").click();page.get_by_role("button",name="Ambiguous",exact=True).click()
    page.get_by_role("button",name="Add and reconcile").click()
    assert "fresh-2 — Held" in page.locator("#feedback").inner_text(),page.locator("#feedback").inner_text()
    page.get_by_role("button",name="Inspect receipt fresh-2").click()
    assert "Signed contribution to model log-odds" in page.locator("#inspectBody").inner_text()
    page.screenshot(path=str(out/"review.png"),full_page=False)
    page.locator("#approve").click()
    assert "Reviewer marked fresh-2 approve" in page.locator("#feedback").inner_text()
    assert "Approved" in page.get_by_role("row").filter(has_text="fresh-2").inner_text()
    page.locator("#fresh").click();page.get_by_role("button",name="Retry existing").click();page.get_by_role("button",name="Add and reconcile").click()
    assert "Duplicate" in page.locator("#feedback").inner_text()
    page.locator("#cap").fill("0.00");page.locator("#set").click()
    assert page.locator("#approved").inner_text()=="$0.00" and page.locator("#held").inner_text()=="$0.00"
    page.locator("#reset").click()
    assert (page.locator("#approved").inner_text(),page.locator("#held").inner_text())==initial
    page.locator("#lessonAnswer").select_option("official");page.get_by_role("button",name="Verify activity locally").click()
    assert "Lesson completed." in page.locator("#lessonStatus").inner_text()
    lesson_before=(page.locator("#approved").inner_text(),page.locator("#held").inner_text())
    page.get_by_role("button",name="Verify activity locally").click()
    assert "Duplicate" in page.locator("#lessonStatus").inner_text()
    assert lesson_before==(page.locator("#approved").inner_text(),page.locator("#held").inner_text())
    page.locator("#mode").select_option("rule");page.locator("#set").click()
    assert "Matched ML policy" in page.locator("#policyLabel").inner_text()
    page.locator("#ecoCap").fill("0");assert page.locator("#gross").inner_text()=="$0.00"
    page.locator("#ecoCap").fill("150");assert page.locator("#gross").inner_text()=="$100.00"
    with page.expect_download() as info: page.locator("#csv").click()
    csv=info.value.path().read_text(); assert "Receipt ID,Actor ID" in csv and "approved" in csv
    perf=page.evaluate("""() => {
      const model=PAWPLEDGE_DATA.model, event=PAWPLEDGE_DATA.demo[0];
      let checksum=0, n=20000; const batches=[];
      for (let b=0;b<5;b++) {let t=performance.now();for(let i=0;i<n;i++)checksum+=PawLedger.risk(event,model).score;batches.push((performance.now()-t)/n*1000)}
      return {microseconds_per_score_batches:batches,checksum,model_json_bytes:new TextEncoder().encode(JSON.stringify(model)).length,user_agent:navigator.userAgent};
    }""")
    perf["measured_utc"]=time.strftime("%Y-%m-%dT%H:%M:%SZ",time.gmtime());perf["browser_errors"]=errors;perf["initial_ledger"]=initial;perf["after_good_faith"]=after
    (out/"browser_metrics.json").write_text(json.dumps(perf,indent=2)+"\n")
    assert not errors,errors
    mobile=browser.new_page(viewport={"width":390,"height":844},is_mobile=True,has_touch=True,device_scale_factor=1)
    mobile.goto((root/"index.html").as_uri(),wait_until="load")
    mobile.screenshot(path=str(out/"mobile.png"),full_page=True)
    assert mobile.evaluate("document.documentElement.scrollWidth <= window.innerWidth"),"Mobile page overflow"
    mobile.locator("#fresh").click();assert mobile.locator("#addDialog").is_visible()
    assert mobile.evaluate("document.documentElement.scrollWidth <= window.innerWidth"),"Mobile dialog overflow"
    browser.close()
    print("PASS: 9 real browser UI workflows, mobile fresh-input dialog, no JS exceptions; browser perf recorded")
