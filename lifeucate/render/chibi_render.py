#!/usr/bin/env python3
"""Render GLBs with the preview page. usage: chibi_render.py out.png w h '<json cfg>' (cfg.glbs are paths under lifeucate/). Software GL, no GPU needed.
Retries when the screenshot comes back blank (software GL occasionally returns an empty first frame)."""
import sys, json, subprocess, time, urllib.parse, os, random
from playwright.sync_api import sync_playwright
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
out, w, h = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); cfg = json.loads(sys.argv[4]); cfg.update(w=w, h=h)
def shot():
    port = str(random.randint(20000, 40000))
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', port, '--bind', '127.0.0.1'], cwd=root, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1.0)
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(args=['--use-gl=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist', '--enable-unsafe-swiftshader'], **({'executable_path': os.environ['MF_CHROMIUM']} if os.environ.get('MF_CHROMIUM') else {}))   # MF_CHROMIUM: use a preinstalled browser when the pip Playwright's own is missing
            pg = b.new_page(viewport={'width': w, 'height': h}); pg.on('console', lambda m: print('console:', m.text) if m.type == 'error' and '404' not in m.text else None)
            pg.goto('http://127.0.0.1:' + port + '/render/chibi_view.html#' + urllib.parse.quote(json.dumps(cfg))); pg.wait_for_function("document.title.startsWith('done')", timeout=90000)
            t = pg.title(); pg.wait_for_timeout(800); pg.screenshot(path=out); b.close(); return t
    finally: srv.terminate(); srv.wait()
for k in range(4):
    t = shot()
    from PIL import Image; import numpy as np
    if len(np.unique(np.asarray(Image.open(out).convert('RGB')).reshape(-1, 3), axis=0)) > 200: print(t); break
    print('blank frame, retry', k)
