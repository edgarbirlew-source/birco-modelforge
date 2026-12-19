"""Landscape Library registry: check, link species profiles, write the progress tracker.

  python tools/landscape/registry.py check     # validate library/landscape/registry.json (exit 1 on any error)
  python tools/landscape/registry.py link      # fill species_profile from host/public/flora/species/*.json registry_id
  python tools/landscape/registry.py tracker   # rewrite docs/landscape/TRACKER.md + library/landscape/tracker.json
  python tools/landscape/registry.py all       # link + check + tracker

Rules enforced (so the tracker cannot overstate progress):
- ids are unique, match ls-<category>-<slug>, never change (seq is unique too); retired entries stay in the file.
- any status past "planned" needs at least one status_evidence item.
- candidate and later need a local GLB matching its recorded SHA-256; passed_review and approval
  evidence must belong to the same verified version.
- the target is at least 500 non-retired base entries.
Percentages in the tracker are counts of registry entries divided by the total, nothing else.
"""
import glob, json, os, re, sys
from collections import Counter, defaultdict
from hashlib import file_digest
from pathlib import Path
from struct import unpack

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
REG = os.path.join(ROOT, "library", "landscape", "registry.json")
TRK_JSON = os.path.join(ROOT, "library", "landscape", "tracker.json")
TRK_MD = os.path.join(ROOT, "docs", "landscape", "TRACKER.md")
PROFILES = os.path.join(ROOT, "host", "public", "flora", "species")

STATUSES = ["planned", "prototype", "researching", "reference_ready", "in_build", "candidate",
            "passed_review", "approved", "in_game", "blocked", "retired"]
PLAIN = {
    "planned": "On the list, no work yet",
    "prototype": "Only an older stylised game-kit version exists (not species-accurate)",
    "researching": "Gathering specs, dimensions and reference photos",
    "reference_ready": "References and dimensions sourced, ready to build",
    "in_build": "Being built",
    "candidate": "Built, waiting for checks and the 3-reviewer review",
    "passed_review": "Passed checks and 2 of 3 reviewers; waiting for Edgar",
    "approved": "Approved by Edgar",
    "in_game": "Approved and in the game",
    "blocked": "Blocked (see notes)",
    "retired": "Retired (kept for history)",
}
REQ = ["id", "seq", "name", "category", "kind", "lane", "source", "priority", "status", "status_evidence",
       "prior_work", "versions", "references", "licence", "dimensions", "region", "native"]
TARGET = 500


def load():
    with open(REG) as f:
        return json.load(f)


def save(reg):
    with open(REG, "w") as f:
        json.dump(reg, f, indent=1)
        f.write("\n")


def verify_glb(root, glb, digest):
    relative = Path(glb)
    if relative.is_absolute() or ".." in relative.parts or relative.suffix.lower() != ".glb":
        return "GLB path must be a repository-relative .glb path"
    if not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest):
        return "invalid SHA-256"
    path = (root / relative).resolve()
    if not path.is_relative_to(root):
        return "GLB path escapes the repository"
    if not path.is_file():
        return "GLB file missing"
    try:
        with path.open("rb") as f:
            header = f.read(12)
            size = path.stat().st_size
            if size < 20 or len(header) != 12 or unpack("<4sII", header) != (b"glTF", 2, size):
                return "invalid GLB 2.0 header"
            f.seek(0)
            if file_digest(f, "sha256").hexdigest() != digest:
                return "GLB SHA-256 mismatch"
    except OSError as e:
        return f"cannot read GLB: {e.strerror}"
    return None


def check(reg, root=ROOT):
    errs = []
    root = Path(root).resolve()
    cats = reg["categories"]
    ids, seqs = set(), set()
    live = 0
    for e in reg["entries"]:
        eid = e.get("id", "?")
        for k in REQ:
            if k not in e:
                errs.append(f"{eid}: missing field {k}")
        if eid in ids:
            errs.append(f"{eid}: duplicate id")
        ids.add(eid)
        if e.get("seq") in seqs:
            errs.append(f"{eid}: duplicate seq {e.get('seq')}")
        seqs.add(e.get("seq"))
        m = re.fullmatch(r"ls-([a-z]{4})-[a-z0-9]+(-[a-z0-9]+)*", eid)
        if not m or m.group(1) not in cats or m.group(1) != e.get("category"):
            errs.append(f"{eid}: id must be ls-<category>-<slug> with a known category")
        st = e.get("status")
        if st not in STATUSES:
            errs.append(f"{eid}: unknown status {st}")
            continue
        if st != "retired":
            live += 1
        if st not in ("planned", "blocked", "retired") and not e.get("status_evidence"):
            errs.append(f"{eid}: status {st} needs status_evidence")
        if st == "prototype" and not e.get("prior_work"):
            errs.append(f"{eid}: prototype needs prior_work")
        verified = []
        for v in e.get("versions", []):
            if "version" not in v or "date" not in v:
                errs.append(f"{eid}: each version needs version and date")
            if v.get("glb") or v.get("sha256"):
                if not isinstance(v.get("glb"), str) or not v["glb"]:
                    errs.append(f"{eid}: {v.get('version', '?')}: missing GLB path")
                    continue
                error = verify_glb(root, v["glb"], v.get("sha256"))
                if error:
                    errs.append(f"{eid}: {v.get('version', '?')}: {error}")
                else:
                    verified.append(v)
        if st in ("candidate", "passed_review", "approved", "in_game") and not verified:
            errs.append(f"{eid}: {st} needs a version with a verified GLB and SHA-256")
        if st in ("passed_review", "approved", "in_game"):
            reviewed = [v for v in verified if (v.get("review") or {}).get("agree") in (2, 3)]
            if not reviewed:
                errs.append(f"{eid}: {st} needs at least 2 of 3 reviewers agreeing on a verified version")
        if st in ("approved", "in_game"):
            if not any(v.get("approved_by") == "Edgar" for v in reviewed):
                errs.append(f"{eid}: {st} needs a reviewed version approved_by Edgar")
        d = e.get("dimensions", {})
        if any(d.get(k) for k in ("mature_height_m", "mature_spread_m", "trunk_dbh_m")) and not d.get("sources"):
            errs.append(f"{eid}: dimension values need sources (no unsourced sizes)")
    if live < TARGET:
        errs.append(f"only {live} non-retired base entries; target is {TARGET}")
    return errs


def link(reg):
    by = {e["id"]: e for e in reg["entries"]}
    linked, unknown = 0, []
    for p in sorted(glob.glob(os.path.join(PROFILES, "*.json"))):
        try:
            rid = json.load(open(p)).get("registry_id")
        except Exception:
            continue
        rel = os.path.relpath(p, ROOT)
        if rid in by:
            if by[rid].get("species_profile") != rel:
                by[rid]["species_profile"] = rel
            linked += 1
        elif rid:
            unknown.append((rel, rid))
    return linked, unknown


def tracker(reg):
    E = [e for e in reg["entries"] if e["status"] != "retired"]
    n = len(E)
    by_status = Counter(e["status"] for e in E)
    by_cat = defaultdict(Counter)
    for e in E:
        by_cat[e["category"]][e["status"]] += 1
    prof = sum(1 for e in E if e.get("species_profile"))
    dims = sum(1 for e in E if e["dimensions"].get("sources"))
    ga = [e for e in E if e["priority"] == 1]
    built = lambda c: sum(c[s] for s in ("candidate", "passed_review", "approved", "in_game"))
    pct = lambda a, b: f"{(100.0 * a / b):.1f}%" if b else "n/a"
    out = {
        "generated_from": "library/landscape/registry.json",
        "base_assets": n, "target": TARGET,
        "by_status": {s: by_status.get(s, 0) for s in STATUSES if s != "retired"},
        "built_candidate_or_better": built(by_status),
        "approved_or_in_game": by_status["approved"] + by_status["in_game"],
        "with_references": sum(bool(e["references"]) for e in E),
        "with_textured_version": sum(any((v.get("checks") or {}).get("textures") == "pass"
                                         for v in e["versions"]) for e in E),
        "technical_checks_passed": sum(any((v.get("checks") or {}).get("technical") == "pass"
                                           for v in e["versions"]) for e in E),
        "three_api_reviews_passed": by_status["passed_review"] + by_status["approved"] + by_status["in_game"],
        "with_species_profile": prof, "with_sourced_dimensions": dims,
        "georgia_priority": len(ga), "georgia_priority_built": built(Counter(e["status"] for e in ga)),
        "by_category": {c: dict(v) for c, v in sorted(by_cat.items())},
    }
    with open(TRK_JSON, "w") as f:
        json.dump(out, f, indent=1)
        f.write("\n")
    L = ["# Landscape Library progress tracker", "",
         "Generated by `python tools/landscape/registry.py tracker` from `library/landscape/registry.json`. Do not edit by hand.",
         "Every number is a count of registry entries; a percentage is that count divided by the number of base assets. Nothing is estimated.", "",
         "## Headline", "",
         "| Measure | Count | Share of base assets |", "|---|---|---|",
         f"| Base assets on the master list | {n} | target {TARGET} |",
         f"| Built (candidate or better) | {out['built_candidate_or_better']} | {pct(out['built_candidate_or_better'], n)} |",
         f"| Passed review, waiting for Edgar | {by_status['passed_review']} | {pct(by_status['passed_review'], n)} |",
         f"| Approved by Edgar or in game | {out['approved_or_in_game']} | {pct(out['approved_or_in_game'], n)} |",
         f"| Only an older stylised kit version exists | {by_status['prototype']} | {pct(by_status['prototype'], n)} |",
         f"| Sourced real-world dimensions | {dims} | {pct(dims, n)} |",
         f"| Linked species profile (Plant Lab) | {prof} | {pct(prof, n)} |",
         f"| Georgia / Southeast priority entries | {len(ga)} | built: {out['georgia_priority_built']} |",
         "", "## By status", "", "| Status | Meaning | Count |", "|---|---|---|"]
    for s in STATUSES:
        if s != "retired":
            L.append(f"| {s} | {PLAIN[s]} | {by_status.get(s, 0)} |")
    phases = [
        ("References acquired", out["with_references"], "Has recorded reference material"),
        ("Dimensions sourced", dims, "Has sourced real-world dimensions"),
        ("Models generated", out["built_candidate_or_better"], "Has a candidate or later registry status"),
        ("Textures checked", out["with_textured_version"], "Has a version with passing texture evidence"),
        ("Technical checks passed", out["technical_checks_passed"], "Has a version with recorded technical passes"),
        ("Three-API reviews passed", out["three_api_reviews_passed"], "Has a passing review or later status"),
        ("Owner approved", out["approved_or_in_game"], "Has an owner approval record"),
        ("Integrated", by_status["in_game"], "Has an in-game registry entry"),
    ]
    L += ["", "## Production phases", "", "| Phase | Evidence progress | Status |", "|---|---|---|"]
    for title, count, description in phases:
        filled = count * 10 // n if n else 0
        bar = "█" * filled + "░" * (10 - filled)
        L.append(f"| {title} | `{bar}` {count}/{n} ({pct(count, n)}) | {description} |")
    L += ["", "## By category", "", "| Category | Lane | Base assets | Planned | Stylised kit only | In progress | Built | Approved |", "|---|---|---|---|---|---|---|---|"]
    for c, meta in reg["categories"].items():
        k = by_cat.get(c, Counter())
        tot = sum(k.values())
        prog = sum(k[s] for s in ("researching", "reference_ready", "in_build"))
        L.append(f"| {meta['title']} | {meta['lane']} | {tot} | {k['planned']} | {k['prototype']} | {prog} | {built(k)} | {k['approved'] + k['in_game']} |")
    act = [e for e in E if e["status"] not in ("planned", "prototype")]
    L += ["", "## Entries with work under way or done", ""]
    if act:
        L += ["| id | Name | Status | Evidence |", "|---|---|---|---|"]
        for e in act:
            ev = "; ".join(x.get("ref", "") for x in e["status_evidence"][:2])
            L.append(f"| {e['id']} | {e['name']} | {e['status']} | {ev} |")
    else:
        L.append("None yet.")
    os.makedirs(os.path.dirname(TRK_MD), exist_ok=True)
    with open(TRK_MD, "w") as f:
        f.write("\n".join(L) + "\n")
    return out


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "check"
    reg = load()
    if cmd in ("link", "all"):
        n, unknown = link(reg)
        save(reg)
        print(f"linked {n} species profiles")
        for rel, rid in unknown:
            print(f"WARNING {rel}: registry_id {rid} is not in the registry")
    if cmd in ("check", "all"):
        errs = check(reg)
        for e in errs:
            print("ERROR", e)
        if errs:
            sys.exit(1)
        print(f"registry OK: {len(reg['entries'])} entries")
    if cmd in ("tracker", "all"):
        o = tracker(reg)
        print(f"tracker: {o['base_assets']} base assets, {o['built_candidate_or_better']} built, {o['by_status']['prototype']} stylised-kit only")


if __name__ == "__main__":
    main()
