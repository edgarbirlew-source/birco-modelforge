"""Landscape Library registry stays valid and the tracker matches it (lane 1, 2026-11-29)."""
import json, os, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools", "landscape"))
import registry as R  # noqa: E402

reg = R.load()
errs = R.check(reg)
assert not errs, errs[:10]
# schema (jsonschema is optional in CI)
try:
    import jsonschema
    s = json.load(open(os.path.join(ROOT, "schemas", "birco-landscape-asset-1.schema.json")))
    v = jsonschema.Draft202012Validator(s)
    bad = [f"{e['id']}: {x.message}" for e in reg["entries"] for x in v.iter_errors(e)]
    assert not bad, bad[:10]
except ImportError:
    print("jsonschema not installed: schema pass skipped")
# the checker must refuse overstated progress
fake = json.loads(json.dumps(reg))
e = fake["entries"][0]
e["status"] = "approved"; e["status_evidence"] = [{"type": "x", "ref": "x", "date": "2026-11-29"}]
assert any("needs a version" in m for m in R.check(fake)), "approved without a version must fail"
e["versions"] = [{"version": "v1", "date": "2026-11-29", "glb": "a.glb", "sha256": "0" * 64, "review": {"agree": 2}}]
assert any("approved_by Edgar" in m for m in R.check(fake)), "approved without Edgar must fail"
fake["entries"][1]["dimensions"]["mature_height_m"] = {"min": 10, "max": 20}
assert any("need sources" in m for m in R.check(fake)), "unsourced dimensions must fail"
# tracker committed == tracker regenerated
saved = json.load(open(R.TRK_JSON))
R.tracker(reg)
assert json.load(open(R.TRK_JSON)) == saved, "docs/landscape/TRACKER.md is stale: run python tools/landscape/registry.py all"
print("landscape registry OK:", len(reg["entries"]), "entries")
