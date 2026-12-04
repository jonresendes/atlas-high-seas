"""Headless check of High Seas Phase 1: no page errors, qMake sound for every country/type/level, The Harbour renders."""
import sys, json, subprocess, time
from playwright.sync_api import sync_playwright

ROOT = sys.argv[1] if len(sys.argv) > 1 else "/home/claude/jonresendes/atlas-explorers"
srv = subprocess.Popen([sys.executable, "-m", "http.server", "8765", "-d", ROOT], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
errors = []
try:
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
        pg = b.new_page(viewport={"width": 430, "height": 900})
        pg.on("pageerror", lambda e: errors.append("pageerror: " + str(e)))
        pg.on("console", lambda m: m.type == "error" and errors.append("console: " + m.text))
        pg.goto("http://localhost:8765/index.html#highseas", wait_until="load")
        pg.wait_for_timeout(2500)
        res = pg.evaluate("""() => {
          const out = { bad: [], counts: {}, none: [], total: 0, nolinks: [] };
          for (const lv of ["easy", "hard"]) for (const c of GEO) {
            let any = 0;
            for (const t of Object.keys(QMAKE)) {
              for (let k = 0; k < 4; k++) {
                const q = qMake(t, c.id, lv); if (!q) break;
                any++; out.total++; out.counts[t] = (out.counts[t] || 0) + 1;
                const keys = q.options.map(o => (o.t || "") + "|" + (o.f || "") + "|" + (o.s || ""));
                const prob = [];
                if (q.options.length !== 4) prob.push("not 4 options");
                if (new Set(keys).size !== 4) prob.push("duplicate options");
                if (new Set(q.options.map(o => o.t)).size !== 4) prob.push("duplicate option text");
                if (!(q.answer >= 0 && q.answer < 4)) prob.push("bad answer index");
                if (!q.prompt.includes(c.n)) prob.push("country not named");
                if (q.options.some(o => !o.t)) prob.push("empty option");
                const pub = qPublic(q); if ("answer" in pub || "fact" in pub) prob.push("answer leaks");
                if (prob.length) out.bad.push([lv, c.id, t, prob.join(","), q.prompt, q.options.map(o => o.t)]);
              }
            }
            if (!any) out.none.push(lv + ":" + c.id);
            if (!HS_NEUTRAL.has(c.id) && !hsLinks(c.id).length) out.nolinks.push(c.id);
          }
          // a few correctness spot checks
          out.spot = {
            peruCap: qMake("capitals", "PE", "easy").options.map(o => o.t),
            egyptClimate: qMake("climate", "EG", "hard"),
            reachFromPeru: [...hsReach(["PE"], 1)].sort(),
            reach2Iceland: [...hsReach(["IS"], 2)].sort(),
            neutralClaim: [hsCanClaim("TW"), hsCanClaim("PE")],
            seas: HS_SEAS.map(s => [s.k, hsSeaIds(s.k).length]),
            cargoChile: hsCargo("CL").map(x => x.n + ":" + x.amt + " " + x.why)
          };
          return out;
        }""")
        print(json.dumps({k: v for k, v in res.items() if k != "bad"}, indent=1, ensure_ascii=False)[:3000])
        print("BAD", len(res["bad"])); [print(x) for x in res["bad"][:25]]
        # menu entry and The Harbour
        pg.evaluate("() => { try { renderMenu(); show('s-menu'); } catch (e) { console.error(e.message) } }")
        pg.wait_for_timeout(300)
        print("entry visible:", pg.is_visible("#hs-entry"))
        pg.screenshot(path="/home/claude/hs/shot_menu.png", full_page=False)
        pg.click("#hs-entry"); pg.wait_for_timeout(700)
        pg.screenshot(path="/home/claude/hs/shot_harbour_top.png")
        pg.evaluate("() => document.querySelector('#hs-chart').scrollIntoView()"); pg.wait_for_timeout(200)
        pg.screenshot(path="/home/claude/hs/shot_chart_world.png")
        pg.click('[data-sea="americas"]'); pg.wait_for_timeout(500)
        pg.evaluate("() => document.querySelector('#hs-chart').scrollIntoView()")
        pg.click('#hs-chart [data-id="PE"]'); pg.wait_for_timeout(400)
        pg.evaluate("() => document.querySelector('#hs-chart').scrollIntoView()"); pg.wait_for_timeout(200)
        pg.screenshot(path="/home/claude/hs/shot_chart_americas.png")
        pg.evaluate("() => document.querySelector('#hs-card').scrollIntoView()"); pg.wait_for_timeout(200)
        pg.screenshot(path="/home/claude/hs/shot_card_peru.png")
        pg.evaluate("() => document.querySelector('#hs-practice').scrollIntoView({block:'center'})"); pg.wait_for_timeout(300)
        pg.screenshot(path="/home/claude/hs/shot_practice.png")
        # answer wrong on purpose → becalmed
        wrong = pg.evaluate("() => { const q = HS.q; return [0,1,2,3].find(i => i !== q.answer); }")
        pg.click(f'#hs-practice .hs-plaque[data-i="{wrong}"]'); pg.wait_for_timeout(400)
        calm = pg.evaluate("() => { const b = document.querySelector('#hs-next'); return b && [b.disabled, b.textContent]; }")
        pg.screenshot(path="/home/claude/hs/shot_wrong.png")
        pg.wait_for_timeout(3300)
        calm2 = pg.evaluate("() => { const b = document.querySelector('#hs-next'); return b && [b.disabled, b.textContent]; }")
        print("becalmed:", calm, "→", calm2)
        pg.click("#hs-back"); pg.wait_for_timeout(300)
        print("back to menu:", pg.is_visible("#s-menu"), "harbour hidden:", pg.is_hidden("#s-hs"))
        # main game look unchanged: a game screen font family
        print("menu title font:", pg.evaluate("() => getComputedStyle(document.querySelector('#m-name')).fontFamily"))
        b.close()
finally:
    srv.terminate()
print("ERRORS", len(errors)); [print(e) for e in errors[:20]]
