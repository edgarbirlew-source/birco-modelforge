"""Batch queue: build several vehicles from their recipes (or take files already built), self-review each, and write one
summary of which passed every gate and which need a human look.

  python -m engine.vehicle.batch QUEUE.json --out evidence/batch/<run>

QUEUE.json:
  {"jobs": [
     {"recipe": "recipes/vehicles/ccc_police.json", "glb": "host/public/models/data/ccc_police_v4.glb"},   # review a built file
     {"recipe": "recipes/vehicles/ccc_cruiser.json", "build": true}                                       # run the recipe builder
  ]}

Rules the queue enforces:
  - builds write only into the run folder (OUT/<id>/model.glb), never into host/public/models/data, so an approved
    master or the live library can never be overwritten by a batch (VG17 checks the approved masters every job)
  - no paid GPU: a builder command that mentions runpod / gpu / replicate / tripo / meshy is refused unless the job
    carries "gpu_approved_by": "<Edgar's message id>"
  - a job that fails to build is reported as NEEDS A LOOK with the build log, the rest of the queue carries on
"""
import argparse, json, os, shlex, subprocess, sys, time

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
sys.path.insert(0, ROOT)
from engine.vehicle import self_review as SR, gates as G  # noqa: E402

PAID = ('runpod', 'gpu', 'replicate', 'tripo', 'meshy', 'fal.ai', 'modal')


def build(job, r, out):
    cmd = r.get('builder', {}).get('cmd')
    if not cmd: return None, 'recipe has no builder command'
    if any(w in cmd.lower() for w in PAID) and not job.get('gpu_approved_by'):
        return None, f'refused: builder looks like a paid GPU run and the job has no gpu_approved_by ({cmd})'
    glb = os.path.join(out, 'model.glb')
    full = cmd.format(out=glb, out_lod=os.path.join(out, 'model_lod.glb'))
    if r.get('spec_file'): full += f" --spec {r['spec_file']}"
    log = os.path.join(out, 'build.log')
    t = time.time()
    with open(log, 'w') as f:
        p = subprocess.run(full, shell=True, cwd=ROOT, stdout=f, stderr=subprocess.STDOUT, timeout=job.get('timeout', 3600))
    if p.returncode != 0 or not os.path.exists(glb):
        tail = open(log).read()[-600:]
        return None, f'build failed (exit {p.returncode}) after {time.time() - t:.0f} s: ...{tail}'
    lod = None
    lc = r.get('builder', {}).get('game_lod')
    if lc and job.get('build_lod', True):
        lodp = os.path.join(out, 'model_lod.glb')
        q = subprocess.run(lc.format(out=glb, out_lod=lodp), shell=True, cwd=ROOT, capture_output=True, text=True, timeout=job.get('timeout', 3600))
        lod = lodp if q.returncode == 0 and os.path.exists(lodp) else None
    return (glb, lod), None


def run(queue, out, render=True):
    q = json.load(open(queue)); os.makedirs(out, exist_ok=True)
    rows = []
    for job in q['jobs']:
        r = G.load_recipe(os.path.join(ROOT, job['recipe']))
        vid = job.get('id') or r['id']; jo = os.path.join(out, vid); os.makedirs(jo, exist_ok=True)
        row = dict(vehicle=vid, title=r.get('title'), type=r['type'], recipe=job['recipe'])
        glb, lod = (os.path.join(ROOT, job['glb']) if job.get('glb') else None), (os.path.join(ROOT, job['lod']) if job.get('lod') else None)
        if job.get('build'):
            got, err = build(job, r, jo)
            if err:
                row.update(verdict='NEEDS A LOOK', why=[err]); rows.append(row); continue
            glb, lod = got
        if not glb or not os.path.exists(glb):
            row.update(verdict='NEEDS A LOOK', why=['no model file']); rows.append(row); continue
        rep = SR.review(glb, os.path.join(ROOT, job['recipe']), jo, lod=lod, render=render)
        row.update(model=rep['model'], verdict='PASSED ALL GATES' if rep['verdict'] == 'READY' else 'NEEDS A LOOK',
                   gates_passed=sum(g['status'] == 'PASS' for g in rep['gates']), gates_run=sum(g['status'] != 'SKIP' for g in rep['gates']),
                   why=rep['fixes'], warnings=rep['warnings'], review=os.path.relpath(os.path.join(jo, 'REVIEW.md'), ROOT),
                   phone_views=rep['phone_views'])
        rows.append(row)
    ok = [x for x in rows if x['verdict'] == 'PASSED ALL GATES']
    summ = dict(queue=os.path.relpath(os.path.abspath(queue), ROOT), ran=time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime()), jobs=len(rows),
                passed=len(ok), need_a_look=len(rows) - len(ok), rows=rows)
    json.dump(summ, open(os.path.join(out, 'summary.json'), 'w'), indent=1, default=float)
    md = [f"# Batch summary ({summ['ran']})", '', f"{len(ok)} of {len(rows)} passed every gate; {len(rows) - len(ok)} need a human look.", '',
          '| Vehicle | Result | Gates | What needs a look |', '|---|---|---|---|']
    for x in rows:
        md.append(f"| {x.get('title') or x['vehicle']} | {x['verdict']} | {x.get('gates_passed', '-')}/{x.get('gates_run', '-')} | {'; '.join(x.get('why') or [])[:400]} |")
    md += ['', 'Passing every gate means none of the known mistakes are present. It does not replace the look review by Tom and Edgar.']
    open(os.path.join(out, 'SUMMARY.md'), 'w').write('\n'.join(md) + '\n')
    return summ


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('queue'); ap.add_argument('--out', required=True); ap.add_argument('--no-render', action='store_true')
    a = ap.parse_args()
    s = run(a.queue, a.out, not a.no_render)
    print(f"{s['passed']}/{s['jobs']} passed all gates")
    for x in s['rows']: print(f" {x['vehicle']:14s} {x['verdict']:17s} {'; '.join(x.get('why') or [])[:200]}")
