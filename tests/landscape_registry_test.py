"""Landscape Library registry stays valid and the tracker matches it (lane 1, 2026-11-29)."""
import json, os, sys
from hashlib import sha256
from pathlib import Path
from struct import pack
from tempfile import TemporaryDirectory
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
for entry in fake["entries"]:
    entry["status"] = "planned"
    entry["versions"] = []
e = fake["entries"][0]
e["status"] = "approved"; e["status_evidence"] = [{"type": "x", "ref": "x", "date": "2026-11-29"}]
assert any("needs a version" in m for m in R.check(fake)), "approved without a version must fail"
with TemporaryDirectory() as temp:
    root = Path(temp)
    doc = b'{"asset":{"version":"2.0"}} '
    glb = pack("<4sIII4s", b"glTF", 2, 20 + len(doc), len(doc), b"JSON") + doc
    version = {"version": "v1", "date": "2026-11-29", "glb": "a.glb", "sha256": sha256(glb).hexdigest()}
    e["versions"] = [version]
    assert any("GLB file missing" in m for m in R.check(fake, root)), "missing attachment must fail"
    (root / "a.glb").write_bytes(glb[:-1])
    assert any("invalid GLB" in m for m in R.check(fake, root)), "truncated GLB must fail"
    (root / "a.glb").write_bytes(glb[:-1] + b"\n")
    assert any("SHA-256 mismatch" in m for m in R.check(fake, root)), "changed bytes must fail"
    (root / "a.glb").write_bytes(glb)
    e["status"] = "candidate"
    assert not R.check(fake, root), "an unreviewed candidate with a verified file is valid"
    e["status"] = "approved"
    version["review"] = {"agree": 2}
    e["versions"].append({"version": "v2", "date": "2026-11-29", "approved_by": "Edgar"})
    assert any("approved_by Edgar" in m for m in R.check(fake, root)), "approval must match the reviewed file"
    version["approved_by"] = "Edgar"
    assert not R.check(fake, root), "matching file, review, and approval are valid"
fake["entries"][1]["dimensions"]["mature_height_m"] = {"min": 10, "max": 20}
assert any("need sources" in m for m in R.check(fake)), "unsourced dimensions must fail"
# tracker committed == tracker regenerated
saved = json.load(open(R.TRK_JSON))
R.tracker(reg)
assert json.load(open(R.TRK_JSON)) == saved, "docs/landscape/TRACKER.md is stale: run python tools/landscape/registry.py all"
print("landscape registry OK:", len(reg["entries"]), "entries")
