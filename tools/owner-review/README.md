# Batch 01 material revision sources

Use the Batch 01 GLB packet directory, with its manifest and original GLBs, as the first argument to each script. The scripts use Python 3, NumPy, SciPy, and Pillow. The second argument is an output directory.

- `python tools/owner-review/revise_masonry.py <packet> <output>`
- `python tools/owner-review/revise_manufactured.py <packet> <output>`
- `python tools/owner-review/revise_manufactured.py <packet> <output> --asset furniture-shelf-boltless-five-tier-36x18x72 --version 3`
- `python tools/owner-review/revise_clay_and_balls.py <packet> <output>`

The signed-in Models screen uses the exact staged copies and versioned exports beneath `host/public/owner-review/batch-01/`. File hashes and sources are in its manifest. Keep these files out of the published model list and the public QC allowlist until the owner separately authorizes release.

The Batch 01 export review covered all 21 original/revised LOD pairs. Perceptifx
geometry checks passed. Its color-blotch rule has no color image to sample on
the can or hex key, where color is uniform and the finish uses normal and
roughness maps. Both passed inspection in ModelForge under studio and side
lighting. Granite and sandstone LOD0 use renderer-generated tangents. Their
normal maps were inspected in ModelForge. Recheck tangent shading in any
different renderer during release review.

To reproduce the rounded Type 2 tennis seam, run `python tools/owner-review/revise_tennis_v3.py <tennis-v2-directory> <output>`. Both output LODs preserve the staged shell and felt outside the seam transition.
