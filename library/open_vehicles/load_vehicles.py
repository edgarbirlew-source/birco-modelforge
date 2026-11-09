"""Download the open-licensed vehicle library listed in vehicle_library_manifest.csv.

Source: Objaverse 1.0 (Allen AI), which mirrors Sketchfab models. Only CC-BY-4.0
models are listed: they allow modification and commercial use with attribution.
NonCommercial and ShareAlike models were excluded.

Usage:
  python load_vehicles.py --out /path/to/store [--status candidate] [--category pickup_truck]
                          [--max-faces 100000] [--processes 8]
Writes GLBs to <out>/<category>/<uid>.glb and ATTRIBUTION.csv beside them.
"""
import argparse, csv, os, shutil
import objaverse

HERE = os.path.dirname(os.path.abspath(__file__))

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--out", required=True)
    p.add_argument("--status", default="candidate", help="candidate | needs-review | all")
    p.add_argument("--category")
    p.add_argument("--max-faces", type=int)
    p.add_argument("--processes", type=int, default=8)
    a = p.parse_args()
    rows = list(csv.DictReader(open(os.path.join(HERE, "vehicle_library_manifest.csv"))))
    if a.status != "all":
        rows = [r for r in rows if r["status"] == a.status]
    if a.category:
        rows = [r for r in rows if r["category"] == a.category]
    if a.max_faces:
        rows = [r for r in rows if r["faces"] and int(r["faces"]) <= a.max_faces]
    print(f"{len(rows)} models, {sum(float(r['glb_mb']) for r in rows)/1000:.2f} GB")
    paths = objaverse.load_objects(uids=[r["uid"] for r in rows], download_processes=a.processes)
    os.makedirs(a.out, exist_ok=True)
    for r in rows:
        src = paths.get(r["uid"])
        if not src:
            continue
        d = os.path.join(a.out, r["category"]); os.makedirs(d, exist_ok=True)
        shutil.move(src, os.path.join(d, r["uid"] + ".glb"))
    with open(os.path.join(a.out, "ATTRIBUTION.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["uid", "name", "author", "author_url", "license", "source_url"])
        w.writeheader()
        for r in rows:
            w.writerow({k: r[k] for k in w.fieldnames})

if __name__ == "__main__":
    main()
