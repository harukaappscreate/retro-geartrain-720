#!/usr/bin/env python3
"""Uses the finished page like a person: python3 test_page.py ../../docs/index.html [folder for pictures]     (needs playwright and Chrome)
Copyright (c) 2026 haruka_apps. MIT License."""
import asyncio, math, os, sys
from playwright.async_api import async_playwright
PAGE = 'file://' + os.path.abspath(sys.argv[1]); PIC = sys.argv[2] if len(sys.argv) > 2 else None
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=os.environ.get('CHROME', '/usr/bin/google-chrome'), args=['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
        bad = []
        def ok(what, c): print('OK ' if c else 'NG ', what); (None if c else bad.append(what))
        for size, phone in (((1100, 900), False), ((390, 844), True)):
            c = await b.new_context(viewport=dict(width=size[0], height=size[1]), is_mobile=phone, has_touch=phone, device_scale_factor=2 if phone else 1); g = await c.new_page(); err = []; ask = []
            g.on('pageerror', lambda e: err.append(str(e))); g.on('request', lambda r: ask.append(r.url) if not r.url.startswith(('file:', 'data:', 'blob:')) else None)
            st = lambda: g.evaluate('geartrain.state()'); pic = lambda n: g.screenshot(path=f"{PIC}/{'phone' if phone else 'desk'}_{n}.png") if PIC else asyncio.sleep(0)
            async def until(js, s=60):
                try: await g.wait_for_function(js, timeout=s * 1000); return True
                except Exception: return False
            now = lambda: g.evaluate('(() => { const d = new Date(); return d.getHours() % 12 * 60 + d.getMinutes(); })()')
            await g.goto(PAGE); await g.wait_for_function('window.geartrain'); await g.wait_for_timeout(700); print('----', size); await pic('first')
            ok('begins in English', await g.evaluate('document.documentElement.lang') == 'en' and 'Turn the crown' in await g.inner_text('main')); ok('nothing is wider than the page', await g.evaluate('document.documentElement.scrollWidth') <= size[0])
            tiny = await g.add_style_tag(content='#stage{height:90px!important;min-height:0!important}'); await g.evaluate("window.dispatchEvent(new Event('resize'))")        # a small picture, so that a computer without a graphics card keeps up
            ok('the hands run', (await st())['mode'] == 1); a = (await st())['cage']; t0 = (await st())['time']; ok('and arrive', await until('geartrain.state().mode === 2')); s = await st(); ok(f"two minutes a second or a little less: {(s['cage'] - a) % 720:.0f} minutes in {(s['time'] - t0) / 1000:.0f} s", 1.4 < ((s['cage'] - a) % 720) / ((s['time'] - t0) / 1000) < 2.2)
            ok('the time of this computer', abs(s['minutes'] - await now()) % 720 in (0, 1, 719)); 
            # the angles of the wheels against the teeth
            w = await g.evaluate('(() => { const a = geartrain.angles(1000), b = geartrain.angles(1001); return Object.fromEntries(Object.keys(a).map(k => [k, (a[k] - b[k]) / Math.PI / 2])); })()'); ok('one turn of the cage turns the wheels by 1/7.5, 1/60, 1/180, 1/720', all(abs(abs(w[k]) - v) < 1e-9 for k, v in dict(R=1, T=1 / 7.5, C=1 / 60, M=1 / 180, H=1 / 720, MH=1 / 60, HH=1 / 720).items()))
            m = (await st())['minutes']; await g.click('[data-c="1"]'); await g.click('[data-c="60"]'); ok('crown: 61 minutes more', await until(f'geartrain.state().mode === 2 && (geartrain.state().minutes - {m} + 720) % 720 >= 61', 60) and ((await st())['minutes'] - m) % 720 in (61, 62)); await g.click('[data-c="-1"]'); await g.click('[data-c="-60"]'); await until('geartrain.state().mode === 1', 5); ok('and back', await until('geartrain.state().mode === 2', 60))
            await g.click('#now'); await until('geartrain.state().mode === 2')
            await g.locator('#hold').scroll_into_view_if_needed(); q = await g.locator('#hold').bounding_box(); await g.dispatch_event('#hold', 'pointerdown'); await g.wait_for_timeout(9000); n = (await st())['blocks']; ok(f'held: noticed {n} times', n >= 1); await g.dispatch_event('#hold', 'pointerup'); ok('let go: runs on', await until('geartrain.state().mode === 2 && Math.abs(geartrain.state().time / 60000 - geartrain.state().minutes) < 1.6'))
            n = (await st())['minutes']; await g.click('#push'); await g.wait_for_timeout(1700); x = (await st())['minutes']; ok(f'pushed by {(x - n) % 720} minutes', (x - n) % 720 > 15); ok('and comes back', await until('geartrain.state().mode === 2 && Math.abs(geartrain.state().time / 60000 - geartrain.state().minutes) < 1.6'))
            t = (await st())['time']; await g.click('#plug'); ok('unplugged for an hour', abs(((await st())['time'] - t) % 43200000 - 3600000) < 3000); ok('found its time again', await until('geartrain.state().mode === 2'))
            await g.click('[data-s="600"]'); await g.wait_for_timeout(3000); u = (await st())['time']; await g.wait_for_timeout(2000); u = ((await st())['time'] - u) % 43200000 / 1000; ok(f'time lapse: {u / 60:.0f} minutes in 2 s', u > 600)
            await g.click('#forget'); ok('forgets everything and looks for twelve', (await st())['mode'] == 0); await g.click('[data-s="600"]'); ok('finds it', await until('geartrain.state().mode === 2 || geartrain.state().mode === 1', 60)); await g.click('#now'); ok('back to now', await until('geartrain.state().mode === 2', 200) and abs((await st())['minutes'] - await now()) % 720 in (0, 1, 719))
            await tiny.evaluate('e => e.remove()'); await g.evaluate("window.dispatchEvent(new Event('resize')); scrollTo(0, 0)"); await pic('time')
            for v in ('cage', 'front', 'side', 'back', 'apart', 'board'): await g.click(f'[data-v={v}]'); await g.wait_for_timeout(3600); await pic(v)
            ok('39 pieces lie in one board', await until('geartrain.state().stage === 2', 20) and await g.evaluate("Object.values(geartrain.O).filter(o => o.piece && o.g.visible).length") == 39); await g.click('[data-v=all]'); ok('and are a clock again', await until('geartrain.state().stage === 0', 20))
            await g.wait_for_timeout(2500); r = await g.locator('#gl').bounding_box(); X, Y = r['x'] + r['width'] * .5, r['y'] + r['height'] * .45; await (g.touchscreen.tap(X, Y) if phone else g.mouse.click(X, Y)); ok('a tapped part says its name: ' + (await g.inner_text('#card'))[:24].replace('\n', ' '), not await g.evaluate("document.querySelector('#card').hidden"))
            await g.click('#lang'); ok('Japanese', 'りゅうず' in await g.inner_text('main')); await pic('ja'); ok('nothing is wider than the page in Japanese', await g.evaluate('document.documentElement.scrollWidth') <= size[0]); await g.locator('#mo').scroll_into_view_if_needed(); await g.wait_for_timeout(600); await pic('motor'); await g.click('#lang')
            ok('no errors ' + ' '.join(err), not err); ok('asks no server', not ask); await c.close()
        await b.close(); print('NG', len(bad)); sys.exit(bool(bad))
asyncio.run(main())
