"""Render a painted GLB in the approved sheet's four views and stack it under the approved sheet.

usage: python3 check_sheet.py <model.glb> <sheet.png> <views.json> <out.png>
env:   MF_THREE   folder holding three.module.min.js and three-addons/GLTFLoader.js
       MF_SHOT    node script that screenshots a URL: node $MF_SHOT <url> <out> <w> <h>
The output is uncropped: the top half is the approved sheet, the bottom half is the model
at the same pixel scale, so a reviewer can compare them panel by panel.
"""
import os
import sys
import shutil
import socket
import subprocess
import tempfile
import threading
import http.server
import functools

from PIL import Image


def main(glb, sheet, views, out):
    root = tempfile.mkdtemp(prefix='mf-sheet-')
    here = os.path.dirname(os.path.abspath(__file__))
    shutil.copy(os.path.join(here, 'sheet.html'), root)
    shutil.copy(glb, os.path.join(root, 'model.glb'))
    shutil.copy(views, os.path.join(root, 'views.json'))
    os.symlink(os.environ['MF_THREE'], os.path.join(root, 'three'))
    with socket.socket() as s:
        s.bind(('127.0.0.1', 0))
        port = s.getsockname()[1]
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=root)
    handler.log_message = lambda *a: None
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', port), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    shot = os.path.join(root, 'shot.png')
    url = f'http://127.0.0.1:{port}/sheet.html?glb=model.glb&views=views.json'
    subprocess.run(['node', os.environ['MF_SHOT'], url, shot, '1280', '720'], check=True, timeout=180)
    hero = out[:-4] + '_street.png'
    for az, tag in ((35, ''), (-140, '_back')):
        subprocess.run(['node', os.environ['MF_SHOT'], url + f'&mode=hero&az={az}', hero.replace('.png', tag + '.png'), '1280', '720'], check=True, timeout=180)
    srv.shutdown()
    a = Image.open(sheet).convert('RGB')
    b = Image.open(shot).convert('RGB')
    c = Image.new('RGB', (1280, 1440), 'white')
    c.paste(a, (0, 0))
    c.paste(b, (0, 720))
    c.save(out)
    print(out)


if __name__ == '__main__':
    main(*sys.argv[1:5])
