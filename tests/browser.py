"""Optional local integration test. Chrome and Playwright are only for development."""
import json
import os
import shutil
import sys
import tempfile
import threading
from pathlib import Path
from unittest.mock import patch

from playwright.sync_api import sync_playwright
from claim_check import models, run, server
from claim_check.sources import pause
from tests.replay import HERE, replay

CLAIM = json.loads((HERE/"fake.json").read_text())["claim"]
MARKUP = '<img src="https://example.org/" onerror="throw 1">'


def exercise(browser, base, width, height, out):
    page = browser.new_page(viewport={"width":width, "height":height}, reduced_motion="reduce")
    problems = []
    page.on("pageerror", lambda e: problems.append(str(e)))
    page.on("request", lambda r: None if r.url.startswith(base+"/") else problems.append(r.url))
    def capture(name):
        if name in ("elbow", "saved", "controlled", "markup"):
            limits = page.locator("#result #limits")
            assert limits.is_visible()
            assert limits.inner_text()=="This doesn't check side effects. Finding no study doesn't show that it works, or that it doesn't."
        page.evaluate("document.fonts.ready")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), name
        if out:
            page.screenshot(path=str(Path(out)/f"{width}-{name}.png"))
    page.goto(base)
    page.wait_for_selector(".saved a")
    capture("start")
    page.locator(".saved a").filter(has_text="BPC-157 helps a sore elbow").click()
    assert page.locator("#mode").inner_text()==""
    assert page.locator("#label").inner_text()=="No study in people found for this"
    assert page.locator("#dots i").count()==127
    assert page.locator("#dots i.people").count()==4
    assert page.locator("article a").count()==4
    assert "food or a mixture" not in page.locator("#papers").inner_text()
    assert page.locator("#key b").all_inner_texts()==["0","4","68","55"]
    capture("elbow")
    for selector in ["#label","#dots","#key"]:
        box = page.locator(selector).bounding_box()
        assert width < 720 or box["y"]+box["height"] <= height, box
    page.locator("#again").click()
    page.locator(".saved a").filter(has_text=CLAIM).first.click()
    assert page.locator("#stamp").inner_text().startswith("Checked on ")
    capture("saved")
    assert page.locator("#dots i").count()==41
    assert page.locator("#dots i.people").count()==3
    assert page.locator("#key b").all_inner_texts()==["0","1","2","37","1"]
    assert page.locator("#papers h2").all_inner_texts()==[
        "Reviews of many studies", "Given in a food or a mixture", "Other studies in people"]
    assert page.locator("#papers h2 + p").inner_text()=="They measured this effect, but not of the substance alone, so they don't count here."
    assert page.locator("#papers article").count()==4
    assert page.locator("#papers h2 + p + article a").inner_text()=="A fish diet and balance"
    assert page.locator("#papers h2 + article a").last.inner_text()=="Vellune-9 and recall"
    for selector in ["#label","#dots","#key"]:
        box = page.locator(selector).bounding_box()
        assert width < 720 or box["y"]+box["height"] <= height, box
    page.locator("#method summary").click()
    page.locator("article summary").first.click()
    page.locator("article").first.scroll_into_view_if_needed()
    capture("rows")
    page.evaluate("""async ()=>{
      const r=(await (await fetch('/runs')).json()).find(r=>r.fake)
      r.label='Tested in randomised trials in people'
      r.tally='We read 45 papers on randomised trials. 29 supported the claim, 12 did not and 4 had mixed or unclear results. Several papers can describe the same trial.'
      r.sorts={claim:52,people:14,other:11,lab:3}
      show(r,true)
    }""")
    capture("controlled")
    box=page.locator("#key").bounding_box()
    assert width < 720 or box["y"]+box["height"] <= height, box
    page.locator("#again").click()
    page.locator("input").fill("How much should I take?")
    page.locator(".primary").click()
    page.wait_for_selector("#notice:not(:empty)")
    assert "pharmacist" in page.locator("#notice").inner_text()
    page.locator("input").fill("long "*2000)
    page.locator(".primary").click()
    page.wait_for_selector("#notice:text('Please keep')")
    assert page.locator("#notice").inner_text()=="Please keep the claim under 500 characters."
    page.locator("input").fill(CLAIM)
    with tempfile.TemporaryDirectory() as empty, patch.dict(os.environ, PATH=empty), patch.object(models, "model", "claude-cli:test"):
        page.locator(".primary").click()
        page.wait_for_selector("#notice:text('Install the missing')")
        assert page.locator("#notice").inner_text()=="Install the missing claude program or use an Anthropic API key or Ollama on this computer."
    page.locator(".primary").click()
    page.wait_for_selector("#progress")
    capture("reading")
    page.wait_for_selector("#live i")
    capture("dots")
    page.locator("#stop").click()
    page.wait_for_selector("#notice:text('Check stopped.')")
    page.locator(".primary").click()
    page.wait_for_selector("#result")
    assert page.locator("#stamp").inner_text()=="Checked just now"
    assert "7 of 7" in page.locator("#confirmed").inner_text()
    link = page.locator("#facts a").last.get_attribute("href")
    assert link=="https://clinicaltrials.gov/search?intr=%22Vellune-9%22+OR+%22Vellune9%22", link
    page.evaluate("""async markup=>{
      const r=(await (await fetch('/runs')).json()).find(r=>r.fake)
      r.claim=markup
      for(const s of [r.studies[0],r.reviews[0]]){s.title=markup; s.pmid='123'}
      r.counts.registry_url='https://clinicaltrials.gov.example.org/'
      show(r,true)
    }""",MARKUP)
    assert page.locator("#claim").inner_text()==MARKUP
    assert [a for a in page.locator("article a").all_inner_texts() if a==MARKUP]==[MARKUP]*2
    hosts = page.locator("a[href],img[src]").evaluate_all(
        "nodes => nodes.map(n => new URL(n.href || n.src).hostname)")
    assert not any(h=="example.org" or h.endswith(".example.org") for h in hosts), hosts
    capture("markup")
    assert not problems, problems
    print(width,height,"OK",flush=True)
    page.close()


def main(out=None):
    models.model="fake:"+str(HERE/"fake.json")
    original=run.execute
    answer=models.ask
    def ask(prompt):
        if '"papers"' in prompt:
            pause(models.stop,1)
        return answer(prompt)
    def get(url,stop):
        if "retmax=400" in url:
            stop.wait(.5)
        return replay(url,stop)
    with tempfile.TemporaryDirectory() as tmp, server.ThreadingHTTPServer(("127.0.0.1",8171),server.Handler) as http:
        shutil.copytree(run.ROOT/"examples", Path(tmp)/"examples")
        folder = Path(tmp)/"runs"
        assert original(CLAIM, lambda *_: None, folder, replay)["status"] == "done"
        def execute(claim,emit):
            return original(claim,emit,folder,get)
        with patch.object(run,"ROOT",Path(tmp)), patch.object(run,"execute",execute), \
                 patch.object(models,"ask",ask), patch.object(server.Handler,"log_message",lambda *_:None):
            threading.Thread(target=http.serve_forever,daemon=True).start()
            try:
                with sync_playwright() as p:
                    browser=p.chromium.launch(channel="chrome",args=["--use-mock-keychain","--password-store=basic"])
                    for w,h in [(1280,720),(1920,1080),(390,844)]:
                        exercise(browser,f"http://127.0.0.1:{http.server_port}",w,h,out)
                    browser.close()
            finally:
                http.shutdown()


if __name__=="__main__":
    main(*sys.argv[1:])
