"""MF-T43 tests for tools/publish_check.py binding checks (stdlib only)."""
import hashlib, json, os, sys, tempfile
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
# MF-T46 provenance
def prov(params):
    d = tempfile.mkdtemp(); os.makedirs(os.path.join(d, 'ev'))
    json.dump({'parameters': params}, open(os.path.join(d, 'ev', 'provenance.json'), 'w')); return d
good = [{'name': 'length_in', 'value': 164.5, 'status': 'spec', 'source': 'owner spec sheet'}]
b, w = pc.provenance_problems('m', {'provenance': 'ev/provenance.json'}, prov(good))
check('valid provenance passes', not b and not w)
b, w = pc.provenance_problems('m', {})
check('no provenance file only warns', not b and len(w) == 1)
b, _ = pc.provenance_problems('m', {'provenance': 'ev/provenance.json'}, tempfile.mkdtemp())
check('missing provenance file blocks', any('does not exist' in x for x in b))
b, _ = pc.provenance_problems('m', {'provenance': 'ev/provenance.json'}, prov([dict(good[0], status='guess')]))
check('unknown status blocks', any('status' in x for x in b))
b, _ = pc.provenance_problems('m', {'provenance': 'ev/provenance.json'}, prov([dict(good[0], source='')]))
check('missing source blocks', any('no source' in x for x in b))
b, _ = pc.provenance_problems('m', {'provenance': 'ev/provenance.json'}, prov([dict(good[0], source='render.png', source_kind='ai_render')]))
check('AI render as dimension source blocks', any('AI render' in x for x in b))
b, _ = pc.provenance_problems('m', {'provenance': 'ev/provenance.json'}, prov([]))
check('empty parameter list blocks', any('no parameters' in x for x in b))
# MF-T44 legacy (non-GT40) registry
cfg = {'candidates': {'k': {'models': ['candidate_x']}}, 'legacy_unvetted': {'candidate_c': {'status': 'draft', 'note': 'n'}, 'candidate_bad': {'status': 'draft'}}}
b, w = pc.legacy_problems({'candidate_c'}, cfg)
check('registered legacy entry only warns', not b and len(w) == 1)
b, _ = pc.legacy_problems({'candidate_new'}, cfg)
check('unregistered non-GT40 entry blocks', any('neither a candidate' in x for x in b))
b, _ = pc.legacy_problems({'candidate_bad'}, cfg)
check('legacy entry without note blocks', any('needs a status' in x for x in b))
b, w = pc.legacy_problems({'candidate_x'}, cfg)
check('full candidate is not legacy', not b and not w)
print(f'{ok}/{n}')
sys.exit(0 if ok == n else 1)
