"""Fetch live Sketchfab license metadata + a few Objaverse GLBs for the base shortlist.
Runs on a GitHub-hosted runner (the build container cannot reach Sketchfab or Hugging Face)."""
import json, os, sys, time, urllib.request, urllib.parse, hashlib, shutil

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out"); os.makedirs(OUT, exist_ok=True)
req = json.load(open(os.path.join(HERE, "request.json")))

def get(url):
    for i in range(4):
        try:
            r = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "modelforge-basefetch"}), timeout=60)
            return json.loads(r.read())
        except Exception as e:
            err = str(e); time.sleep(3 * (i + 1))
    return {"error": err}

KEEP = ["uid", "name", "description", "license", "isDownloadable", "faceCount", "vertexCount", "publishedAt",
        "createdAt", "viewerUrl", "tags", "categories", "user", "animationCount", "isAgeRestricted", "archives"]
meta = {}
for u in req["metadata_uids"]:
    d = get(f"https://api.sketchfab.com/v3/models/{u}")
    meta[u] = {k: d.get(k) for k in KEEP} if "error" not in d else d
    if isinstance(meta[u].get("user"), dict):
        meta[u]["user"] = {k: meta[u]["user"].get(k) for k in ("username", "displayName", "profileUrl")}
    if isinstance(meta[u].get("tags"), list):
        meta[u]["tags"] = [t.get("name") for t in meta[u]["tags"]]
    if isinstance(meta[u].get("categories"), list):
        meta[u]["categories"] = [c.get("name") for c in meta[u]["categories"]]
    time.sleep(1)
json.dump(meta, open(os.path.join(OUT, "sketchfab_meta.json"), "w"), indent=1)

search = {}
for q in req["searches"]:
    lic = None
    if "|" in q: q, lic = q.split("|", 1)
    params = {"type": "models", "q": q, "downloadable": "true", "count": 24, "sort_by": "-likeCount"}
    if lic: params["license"] = lic
    url = "https://api.sketchfab.com/v3/search?" + urllib.parse.urlencode(params)
    q = q + ("|" + lic if lic else "")
    d = get(url)
    rows = []
    for m in d.get("results", []):
        rows.append({"uid": m.get("uid"), "name": m.get("name"), "license": (m.get("license") or {}).get("label"),
                     "faces": m.get("faceCount"), "user": (m.get("user") or {}).get("username"),
                     "url": m.get("viewerUrl"), "published": m.get("publishedAt"),
                     "thumb": max((m.get("thumbnails") or {}).get("images", [{}]), key=lambda i: i.get("width") or 0).get("url")})
    search[q] = rows if rows else d
    time.sleep(1)
json.dump(search, open(os.path.join(OUT, "sketchfab_search.json"), "w"), indent=1)

# thumbnails of the shortlist
seen = set()
for rows in search.values():
    for r in rows if isinstance(rows, list) else []:
        if r["uid"] in seen or r["uid"] in meta or not r.get("thumb"): continue
        seen.add(r["uid"])
        try: urllib.request.urlretrieve(r["thumb"], os.path.join(OUT, f"thumb_{r['uid']}.jpg"))
        except Exception as e: print("thumb", r["uid"], e)
for u, m in meta.items():
    try:
        d = get(f"https://api.sketchfab.com/v3/models/{u}")
        imgs = (d.get("thumbnails") or {}).get("images", [])
        best = max(imgs, key=lambda i: i.get("width") or 0)
        urllib.request.urlretrieve(best["url"], os.path.join(OUT, f"thumb_{u}.jpg"))
    except Exception as e:
        print("thumb", u, e)

if not req["download_uids"]:
    sys.exit(0)
import objaverse
paths = objaverse.load_objects(uids=req["download_uids"], download_processes=2)
ann = objaverse.load_annotations(req["download_uids"])
dl = {}
for u in req["download_uids"]:
    p = paths.get(u)
    if not p:
        dl[u] = {"error": "not downloaded"}; continue
    dst = os.path.join(OUT, f"{u}.glb"); shutil.copy(p, dst)
    a = ann.get(u, {})
    dl[u] = {"bytes": os.path.getsize(dst), "sha256": hashlib.sha256(open(dst, "rb").read()).hexdigest(),
             "objaverse_license": a.get("license"), "objaverse_name": a.get("name"),
             "objaverse_published": a.get("publishedAt")}
json.dump(dl, open(os.path.join(OUT, "downloads.json"), "w"), indent=1)
print(json.dumps(dl, indent=1))
