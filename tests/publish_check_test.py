"""MF-T43 tests for tools/publish_check.py binding checks (stdlib only)."""
import hashlib, os, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tools'))
import publish_check as pc

ok = n = 0
def check(name, cond):
    global ok, n
    n += 1; ok += bool(cond); print(('PASS ' if cond else 'FAIL ') + name)

d = os.path.join(pc.ROOT, 'host/public/workbench/data')
real = os.path.join(d, 'gt40_g6_lod0.glb')
sha = pc.sha256(real)
base = {'evidence': 'evidence/gt40_g6', 'required_gates': ['gates_G6.json'], 'glb_sha256': {'gt40_g6_lod0': sha}}
b, w = pc.binding_problems('gt40_g6_lod0', base, {'gates_G6.json'})
check('bound candidate passes', not b and not w)
b, _ = pc.binding_problems('gt40_g6_lod0', base, set())
check('deleted required gate blocks', any('required gate file' in x for x in b))
bad = dict(base, glb_sha256={'gt40_g6_lod0': '0' * 64})
b, _ = pc.binding_problems('gt40_g6_lod0', bad, {'gates_G6.json'})
check('rebuilt GLB (sha mismatch) blocks', any('pinned' in x for x in b))
b, _ = pc.binding_problems('gt40_g6_lod0', dict(base, glb_sha256={}), {'gates_G6.json'})
check('GLB with no pinned sha blocks', any('no pinned' in x for x in b))
b, w = pc.binding_problems('gt40_g6_lod0', {'evidence': 'x'}, set())
check('unbound candidate only warns', not b and len(w) == 2)
b, _ = pc.binding_problems('gt40_g6_lod0', dict(base, owner_review={'sha256': '1' * 64}), {'gates_G6.json'})
check('owner review for another hash blocks', any('owner_review' in x for x in b))
b, _ = pc.binding_problems('gt40_g6_lod0', dict(base, owner_review={'sha256': sha}), {'gates_G6.json'})
check('owner review bound to served hash passes', not b)
print(f'{ok}/{n}')
sys.exit(0 if ok == n else 1)
