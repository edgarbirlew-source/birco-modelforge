#!/usr/bin/env python3
"""One command from an approved concept to a published ModelForge entry. Every stage writes into OUT; a failed gate stops the run before anything is published.

  mf_character.py all --name milo_v5 --out OUT --board BOARD.png --baseline BASE.glb --baseline-name milo_v3
        (--spec SPEC.charkit.json | --raw RAW.glb)
        [--sheet-dir SHEETDIR] --id milo_v5 --title T --short S --summary TEXT --source TEXT --thumb THUMB.jpg

  stages (run one at a time with build / gate / publish):
    build    --spec: parts route (gen.py). --raw: image-to-3D route (trellis_finish.py scales, rigs, writes the clips).
    gate     closeup_gate.py (measured checks), closeup_render.py (19 fixed 1k close-ups), detail comparison against the baseline,
             contact sheets next to the baseline and the approved board, likeness gate when --sheet-dir is given. Exit 1 on any failure.
    publish  publish_entry.py (refuses without a passing close-up gate), then the repo checks run in CI."""
import sys, os, json, argparse, subprocess, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); PY = sys.executable
sys.path.insert(0, HERE)


def sh(*a, **k):
    print('+', ' '.join(map(str, a))); r = subprocess.run([PY, *map(str, a)], cwd=k.get('cwd', HERE), env={**os.environ, 'PYTHONPATH': HERE}); return r.returncode


def build(a):
    os.makedirs(a.out, exist_ok=True)
    if a.spec:
        if sh('gen.py', a.spec, a.out, '--skip-gate'): sys.exit('build failed')
        glb = os.path.join(a.out, json.load(open(a.spec))['id'] + '.glb')
    else:
        if sh('trellis_finish.py', a.raw, a.out, a.name): sys.exit('finish failed')
        glb = os.path.join(a.out, a.name + '.glb')
    if not os.path.exists(glb): sys.exit('no GLB at ' + glb)
    if glb != os.path.join(a.out, a.name + '.glb'): shutil.copyfile(glb, os.path.join(a.out, a.name + '.glb'))
    return os.path.join(a.out, a.name + '.glb')


def gate(a, glb):
    gdir = os.path.join(a.out, 'gate'); cdir = os.path.join(a.out, 'closeups'); os.makedirs(gdir, exist_ok=True)
    rc = sh('closeup_gate.py', glb, '--name', a.name, '--out', gdir)
    sh('closeup_render.py', glb, a.name, cdir)
    if a.baseline:
        bdir = os.path.join(a.out, 'closeups_base'); sh('closeup_render.py', a.baseline, a.baseline_name, bdir)
        cmp_rc = sh('closeup_render.py', '--compare', a.baseline_name, bdir, a.name, cdir)
        sh('closeup_render.py', '--sheet', os.path.join(a.out, f'{a.name}_closeups.jpg'), '--board', a.board, f'{a.baseline_name}={bdir}', f'{a.name}={cdir}')
        rc = rc or cmp_rc
    if a.sheet_dir:
        rc = rc or sh('likeness.py', glb, a.baseline, a.sheet_dir, os.path.join(a.out, 'likeness'), '--name', a.name, '--base-name', a.baseline_name)
    print('GATE', 'PASS' if rc == 0 else 'REJECTED'); return rc


def publish(a, glb):
    ev = [os.path.join(a.out, f'{a.name}_closeups_{g}.jpg') for g in ('face', 'hands', 'torso', 'shoes')]
    cmd = ['publish_entry.py', glb, '--id', a.id, '--title', a.title, '--short', a.short, '--summary', a.summary, '--source', a.source, '--thumb', a.thumb,
           '--closeup-json', os.path.join(a.out, 'gate', f'{a.name}_closeup_gate.json'), '--evidence', *ev, '--repo', os.path.abspath(os.path.join(HERE, '..', '..'))]
    return sh(*cmd)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('stage', choices=['build', 'gate', 'publish', 'all']); ap.add_argument('--name', required=True); ap.add_argument('--out', required=True)
    ap.add_argument('--spec'); ap.add_argument('--raw'); ap.add_argument('--board'); ap.add_argument('--baseline'); ap.add_argument('--baseline-name', default='baseline'); ap.add_argument('--sheet-dir')
    for k in ('id', 'title', 'short', 'summary', 'source', 'thumb'): ap.add_argument('--' + k)
    a = ap.parse_args(); glb = os.path.join(a.out, a.name + '.glb')
    if a.stage in ('build', 'all'): glb = build(a)
    if a.stage in ('gate', 'all') and gate(a, glb): sys.exit(1)
    if a.stage in ('publish', 'all'): sys.exit(publish(a, glb))
