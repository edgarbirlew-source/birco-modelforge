# Batch 01 material revision sources

Use the Batch 01 GLB packet directory, with its manifest and original GLBs, as the first argument to each script. The scripts use Python 3, NumPy, SciPy, and Pillow. The second argument is an output directory.

- `python tools/owner-review/revise_masonry.py <packet> <output>`
- `python tools/owner-review/revise_manufactured.py <packet> <output>`
- `python tools/owner-review/revise_clay_and_balls.py <packet> <output>`

The signed-in page uses the exact staged copies and versioned exports beneath `host/public/owner-review/batch-01/`. File hashes and sources are in its manifest. Keep these files out of the published model list and the public QC allowlist until the owner separately authorizes release.
