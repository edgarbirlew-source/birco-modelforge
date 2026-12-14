#!/usr/bin/env python3
"""usage: chibi_bench.py <root with public/ and lifeucate/ symlinks> '<cfg json>' -> prints RESULT json"""
import sys, json, subprocess, time, urllib.parse, random
from playwright.sync_api import sync_playwright
root, cfg = sys.argv[1], json.loads(sys.argv[2]); port = str(random.randint(20000, 40000))
srv = subprocess.Popen([sys.executable, '-m', 'http.server', port, '--bind', '127.0.0.1'], cwd=root, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1.0)
try:
    with sync_playwright() as p:
        b = p.chromium.launch(args=['--use-gl=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist', '--enable-unsafe-swiftshader']); pg = b.new_page(viewport={'width': cfg.get('w', 390), 'height': cfg.get('h', 844)})
        pg.on('pageerror', lambda e: print('pageerror', e)); pg.on('console', lambda m: print('console:', m.text) if m.type == 'error' and '404' not in m.text else None)
        pg.goto('http://127.0.0.1:' + port + '/lifeucate/render/chibi_bench.html#' + urllib.parse.quote(json.dumps(cfg))); pg.wait_for_function("document.title === 'done'", timeout=150000)
        print(json.dumps(pg.evaluate('window.RESULT'))); b.close()
finally: srv.terminate(); srv.wait()
