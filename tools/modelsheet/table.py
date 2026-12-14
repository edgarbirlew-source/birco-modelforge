#!/usr/bin/env python3
"""Readable markdown table of a modelsheet spec. usage: table.py SPEC.json OUT.md"""
import json, sys
S = json.load(open(sys.argv[1])); out = []
sc = S["scale"]
out.append(f"# {S['id']} measured model sheet spec\n")
out.append(f"Total height {sc['total_height_cm']} cm ({sc['heads_tall']} head units). 1 head unit = {sc['head_unit_cm']} cm ({sc['head_unit_definition']}). Tolerance: {S['tolerance']['rule']}.\n")
out.append("src: measured = read from the silhouette or a colour mask, picked = landmark read by hand on the gridded sheet, estimated = not visible in the views, derived = computed from other entries. check: mesh = validator measures the GLB, rig = validator measures the skeleton, sheet = validator compares the render with the sheet, none = informational.\n")
def row(name, d):
    if "cm" in d: val = f"{d['cm']}"; hu = f"{d.get('hu','')}"
    elif "deg" in d: val = f"{d['deg']} deg"; hu = ""
    elif "p_cm" in d: val = "x %s, y %s, z %s" % tuple(d["p_cm"]); hu = ""
    else: return None
    return f"| {name} | {val} | {hu} | {d.get('tol_pct','')} | {d.get('src','')} | {d.get('check','')} | {d.get('note','')} |"
META = {"src", "tol_pct", "check", "note", "view", "offset_src", "probe", "hu"}
def flat(v, top=True):
    if isinstance(v, dict):
        return ", ".join(f"{k.replace('_cm','').replace('_deg',' deg')} {flat(x, False)}" for k, x in v.items() if k not in META and not (top and False))
    if isinstance(v, list):
        if v and isinstance(v[0], dict): return "; ".join(flat(p, False) for p in v)
        return "[" + ", ".join(str(x) for x in v) + "]"
    return str(v)
def compound(name, d):
    pts = d.get("points")
    if pts: parts = f"{len(pts)} points: " + "; ".join(flat(p, False) for p in pts)
    else:
        parts = flat({k: v for k, v in d.items() if k not in META}).replace("{", "").replace("}", "")
        parts = parts.replace("(", "").replace(")", "")
        for k, v in d.items():
            if isinstance(v, dict) and k not in META: parts = parts.replace(flat(v, False), "(" + flat(v, False) + ")")
    parts = parts.replace("|", "/")
    src = d.get("src", "")
    return f"| {name} | {parts} | | {d.get('tol_pct','')} | {src} | {d.get('check','')} | {d.get('note','')} |"
def block(title, d):
    out.append(f"\n## {title}\n"); out.append("| item | cm | head units | tol % | src | check | note |"); out.append("|---|---|---|---|---|---|---|")
    for k, v in d.items():
        if not isinstance(v, dict): continue
        if any(x in v for x in ("cm", "p_cm", "deg")): r = row(k, v)
        else:
            if all(isinstance(x, dict) for x in v.values()) and "src" not in v:
                for k2, v2 in v.items(): out.append(compound(f"{k}.{k2}", v2))
                continue
            r = compound(k, v)
        if r: out.append(r)
for t, k in (("Landmark heights (cm above the sole)", "landmark_heights"), ("Head and face", "head"), ("Hair", "hair"), ("Body", "body"), ("Clothing", "clothing")):
    block(t, S[k])
open(sys.argv[2], "w").write("\n".join(out) + "\n"); print("wrote", sys.argv[2], len(out), "lines")
