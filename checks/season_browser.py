"""Optional regression checks for an exported fictional demo.

Install Playwright and Chromium in a test environment. Run
python3 checks/season_browser.py Kona-Season-Lab.html [--chromium PATH]
No local server, network or athlete files are needed.
"""
import argparse
from pathlib import Path

from playwright.sync_api import sync_playwright


def viewport(page):
    return page.evaluate("()=>[innerWidth,document.documentElement.scrollWidth,getComputedStyle(document.documentElement).zoom]")


def fits(page):
    width, content, _ = viewport(page)
    assert content <= width+1, (width,content)


def budget_test(p):
    scope=p.locator('[data-budget]')
    hours=scope.locator('[data-hours]')
    hard=scope.locator('[data-hard]')
    recovery=scope.locator('[data-recovery]')
    output=scope.locator('[data-output]')
    status=scope.get_by_role('status')
    hours.focus()
    p.keyboard.press("Tab")
    assert hard.evaluate("e=>e===document.activeElement")
    p.keyboard.press("Tab")
    assert recovery.evaluate("e=>e===document.activeElement")
    p.keyboard.press("End")
    assert "High strain" in status.inner_text() and "-3.2 W" in status.inner_text(),status.inner_text()
    assert status.get_attribute("aria-live")=="polite"
    p.keyboard.press("Tab")
    assert output.locator("summary").evaluate("e=>e===document.activeElement")
    p.keyboard.press("Enter")
    assert output.locator('details').evaluate("e=>e.open")
    for h,n in [("8.5",4),("7",3),("8.5",4),("6.5",0),("7",3),("10",4)]:
        hours.select_option(label=h)
        assert output.locator("article:visible").count()==n,(h,output.inner_text())
        if h=="6.5":
            assert all(x not in output.inner_text() for x in ("still fits","same order","stable ordering"))
            assert "Review the limits" in output.inner_text()
        if h=="10":assert "Insufficient evidence" in output.inner_text() and "No overall ranking" in output.inner_text()
        fits(p)
    hours.select_option(label="7")
    hard.select_option(label="1")
    assert "Hard-day cap exceeded" in output.inner_text() and "Fewer than two" in output.inner_text()
    hard.select_option(label="0")
    assert "still fits" not in output.inner_text() and "same order" not in output.inner_text()
    hard.select_option(label="2")
    recovery.select_option(label="Typical")
    assert not scope.locator('[role=alert],button').count()
    print("Budget PASS",viewport(p))


def open_extra(page, name):
    menu = page.locator("nav details summary")
    menu.focus()
    page.keyboard.press("Enter")
    fits(page)
    option = page.locator(f'[data-demo="{name}"]')
    assert option.is_visible()
    option.focus()
    page.keyboard.press("Enter")
    assert page.locator("#"+name).is_visible() and page.locator("#planner").is_hidden()
    fits(page)


def separate_examples(p):
    open_extra(p,"trail")
    trail = p.locator("#trail")
    assert trail.locator("li").count()==4
    assert "km" not in trail.inner_text()
    assert all(word in trail.inner_text() for word in ("on feet","ascent","technical descent","fueling","Travel"))
    open_extra(p,"race-section")
    keys = p.locator(".race-keys").inner_text()
    assert "9:15–9:25" in keys and "9:30–9:40" in keys
    open_extra(p,"forecast-card")
    card = p.locator("#forecast-card")
    def text(s):return card.locator(s).text_content()
    evidence = card.locator("#forecast-facts")
    assert "14:00" in text("#past-result") and "5:00 faster" in text("#goal-gap")
    assert text("#goal-answer") == "9:00 is a goal; current evidence does not support it for this race date."
    assert not card.locator("[data-estimate],table:visible").count()
    assert "No finish or split forecast yet" in text("#forecast-next")
    assert "Provenance" in text("#forecast-output")
    html = evidence.inner_html()
    card.locator("#forecast-goal").focus()
    p.keyboard.press("End")
    assert "1:00 faster" in text("#goal-gap") and evidence.inner_html()==html
    card.locator("#forecast-goal").select_option("9:00")
    assert evidence.inner_html()==html
    card.locator("summary").click()
    assert "Log missing" in text("#time-sample")
    for i,reason in enumerate(("mechanical","course differs","Incomplete","Outside","No comparable"),1):
        card.locator("#forecast-context").select_option(str(i))
        assert reason in text("#past-result") and "14:00" not in text("#past-result")
        assert "No comparable" in text("#goal-gap") and text("#forecast-next")
        assert not card.locator("[data-estimate]").count()
        assert "No finish or split forecast yet" in text("#forecast-next")
        fits(p)
    card.locator("#forecast-context").select_option("0")
    card.locator("summary").click()


def season_test(p,errors):
    pane=p.locator("#planner")
    def text(s):return pane.locator(s).text_content()
    def click(s):pane.locator(s).click()
    def week(n):pane.locator("#choose-week").select_option(str(n))
    assert pane.is_visible() and p.locator("#strategy").is_hidden()
    assert pane.locator("#week-preview span").all_text_contents()==["Planned8 h","Available7 h","Proposed7 h"]
    assert "3 h 45 min" in text(".weekly-data") and "unchanged until coach approval" in text("#why")
    assert "This week" in text("#strip-title") and "5 Dec 2026" in text("#latest-gap")
    assert pane.locator(".decision-strip").evaluate("""e=>e.getBoundingClientRect().bottom <=
        document.querySelector(".timeline").getBoundingClientRect().top &&
        [e, ...e.querySelectorAll("*")].every(k=>!k.offsetWidth ||
          (k.getBoundingClientRect().right<=innerWidth+1 && k.getBoundingClientRect().left>=-1))""")
    assert not pane.locator("#sources").evaluate("n=>n.open")
    assert pane.locator("#season-rows button").count()==3
    assert pane.locator("[role=status]").get_attribute("aria-live")=="polite"
    pane.locator('[data-path="1"]').focus()
    p.keyboard.press("Enter")
    assert "Week 25" in text("#week-number") and "Week 25" in text("[role=status]")
    assert "8 h planned. 7 h available. 7 h proposed" in text("[role=status]")
    assert "Jump to first changed week · W29" in text("#first-change")
    p.keyboard.press("Tab")
    assert pane.locator("#first-change").evaluate("e=>e===document.activeElement")
    p.keyboard.press("Enter")
    assert "Week 29" in text("#week-number")
    click("#checkin")
    assert pane.locator('[data-path="0"]').get_attribute("aria-pressed")=="true"
    assert "Week 25" in text("#week-number") and pane.locator("#first-change").is_hidden()
    assert "Current schedule" in text("[role=status]") and "Week 25" in text("[role=status]")
    assert pane.locator("#choice").evaluate("e=>e===document.activeElement")
    assert "18 s/km" in text("#latest-gap") and "8 s/km" in text("#gap-note")
    assert "19 Dec 2026" in text("#next")
    fits(p)
    assert pane.locator(".draft-days li").count()==7
    assert pane.locator(".draft-days .changed").count()==1
    assert "Wed 16" in text(".draft-days .changed") and "30 min" in text(".draft-days .changed")
    assert "No accounts" in text("#source-panel")
    assert not pane.locator("#forecast-card,#race-section,#trail").count()
    assert not p.locator('[data-demo="strategy"]').is_visible()
    assert p.locator(".kona-mark img").evaluate("img=>img.complete && img.naturalWidth>0")
    pane.locator("#week-shortcut").focus()
    p.keyboard.press("Enter")
    assert pane.locator("#week-title").evaluate("e=>e===document.activeElement")
    p.keyboard.press("Tab")
    assert pane.locator("#earlier").evaluate("e=>e===document.activeElement")
    p.keyboard.press("Enter")
    assert "Week 24" in text("[role=status]") and "18 s/km" in text("#coach-check")
    pane.locator("#week-slider").focus()
    p.keyboard.press("ArrowLeft")
    assert "Week 23" in text("#week-number") and "unavailable" in text("#coach-check") and "Retest" in text("#choice"),(text("#week-number"),text("#coach-check"),text("#choice"))
    click("#earlier")
    assert "missing" in text("#why") and "Log missing" in text(".week-grid")
    click("#sources summary")
    click("#source-panel summary")
    assert "14 Nov 2026" in text("#latest-gap") and "20 s/km" in text("#latest-gap")
    assert "18 s/km" not in pane.inner_text() and "150 distinct" not in pane.inner_text()
    assert not pane.locator("#friday-review").is_visible()
    week(1)
    assert "13 Jun 2026" in text("#latest-gap") and "27 s/km" in text("#latest-gap")
    assert "5 Dec 2026" not in pane.inner_text() and "7 h proposed" not in pane.inner_text()
    assert not pane.locator('#milestones [data-week="25"]').count()
    assert pane.locator(".week-bars em").evaluate_all("es=>es.slice(1).every(e=>e.style.height==='0%')")
    click("#source-panel summary")
    click("#sources summary")
    click('[data-row="2"]')
    assert "Week 2" in text("#week-number")
    click("#checkin")
    click(".milestone-jump summary")
    fits(p)
    click('[data-week="27"]')
    assert "Travel" in text("#week-number") and pane.locator("#week-title").evaluate("n=>n===document.activeElement")
    click('[data-path="1"]')
    assert "Week 27" in text("#week-number")
    click("#first-change")
    assert "Week 29" in text("#week-number") and "Confirm time" in text("#choice") and "9 h" in text(".weekly-data")
    assert "4 h" in text(".week-grid") and "3 h" in text(".week-grid")
    fits(p)
    click('[data-path="0"]')
    assert "Week 29" in text("#week-number") and "9 h" not in text(".weekly-data")
    click('[data-role-choice="athlete"]')
    assert not pane.locator(".coach-only:visible").count() and "Working hypothesis" not in pane.inner_text()
    assert "Granola" not in pane.inner_text() and not pane.locator("#friday-review").is_visible()
    click("#checkin")
    assert "Check Saturday" in text("#choice") and "Draft 2 h" not in text(".week-grid")
    assert "Why this week" in text("#coach-check")
    assert "8 h planned" in text("#week-peak") and "8 h planned" in text("[role=status]")
    assert "draft" not in pane.inner_text().lower()
    assert "9:15" not in pane.inner_text() and not pane.locator("#race-section").is_visible()
    assert "Proposed" not in text("#week-preview") and "three-hour ride" in text("#why")
    week(26)
    assert "5 h 30 min planned" in text("#week-peak") and "Confirm Wednesday" in text("#choice")
    assert "Draft 30 min" not in text(".week-grid")
    click("#checkin")
    fits(p)
    click('[data-role-choice="coach"]')
    click("#sources summary")
    assert "150 distinct" in text("#source-data") and "1 duplicate" in text("#source-data")
    fits(p)
    for selector,expected in [('[data-phase="3"]',"Travel"),('[data-phase="6"]',"Taper")]:
        click(selector)
        assert expected in text("#week-number")
    week(52)
    assert "A race" in text(".week-grid") and pane.locator("#later").is_disabled()
    click("#checkin")
    width=p.evaluate("innerWidth")
    if width in (320,1240):
        check=pane.evaluate("""root=>{
          const weeks=root.querySelector('#choose-week');
          let errors=[], n=0;
          for (const path of [0,1]){
            root.querySelector('[data-path="'+path+'"]').click();
            for (let i=1;i<=52;i++){
              weeks.value=i;
              weeks.dispatchEvent(new Event("change"));
              const week = JSON.parse(document.querySelector("#season-fixture").textContent).paths[path].weeks[i-1];
              if (!root.querySelector("#latest-gap").textContent.includes(week.latest.change+" s/km") ||
                  (i<25 && (root.querySelector("#friday-review").offsetHeight>0 ||
                  Array.from(root.querySelectorAll(".week-bars em")).slice(i).some(e=>e.style.height!=="0%"))) ||
                  root.querySelectorAll('.day-box').length!==7 ||
                  !root.querySelector('#week-number').textContent.includes('Week '+i+' ·') ||
                  document.documentElement.scrollWidth>innerWidth+1 ||
                  /NaN|undefined|Invalid Date/.test(root.innerText))
                  errors.push([path,i]);
              n++;
            }
          }
          return {errors,n};
        }""")
        assert check==dict(errors=[],n=104),check
        print("Checked 104 calendar states",width)
        click('[data-path="0"]')
        click("#checkin")
    assert not errors,errors
    print("Season PASS",viewport(p))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("demo", type=Path)
    parser.add_argument("--chromium")
    args = parser.parse_args()
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=args.chromium, headless=True,
                                     args=["--disable-gpu", "--disable-background-networking"])
        for zoom,width in [(1,320),(1,390),(2,640),(2,780),(1,1240)]:
            ctx = browser.new_context(offline=True, viewport={"width":width,"height":860})
            page = ctx.new_page()
            page.set_default_timeout(5000)
            errors = []
            page.on("pageerror",lambda e: errors.append(str(e)))
            page.on("request",lambda req: errors.append(req.url) if req.url.startswith("http") else None)
            page.goto(args.demo.resolve().as_uri())
            if zoom == 2:
                page.evaluate("document.documentElement.style.zoom='200%'")
                assert viewport(page)[2]=="2"
            season_test(page,errors)
            separate_examples(page)
            open_extra(page,"strategy")
            budget_test(page)
            open_extra(page,"profile-a")
            recovery = page.locator('#profile-a [data-recovery-choice]')
            recovery.focus()
            page.keyboard.press("End")
            assert "Lower HRV" in page.locator("#profile-a [data-recovery-status]").inner_text()
            assert "0.85" in page.locator("#profile-a [data-recovery-case]:visible").inner_text()
            assert not errors, errors
            print("HRV profile PASS")
            ctx.close()
        browser.close()


if __name__ == "__main__":
    main()
