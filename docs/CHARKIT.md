# charkit: parts-based character kit with a mandatory auto-gate

Spec in, parts and gate report out. A new character is a new spec file, not new code.

```
python3 tools/charkit/gen.py specs/<name>.charkit.json OUT/            # parts -> UV charts -> one atlas -> rigged GLB
python3 tools/charkit/gate.py OUT/<name>.glb specs/<name>.charkit.json OUT/gate [--sheet DIR] [--no-gl]
```

`gen.py` also takes `--layers body,hair,top` (build any subset of layers over the same base body) and `--palette name=r,g,b`
(outfit colour variant). Nothing is projected from an image: the approved sheet drives shape (ring dimensions in the spec) and the
colour palette only; the face is the one front-only decal.

## How a character is built

1. Spec (`tools/charkit/specs/milo.charkit.json`, schema `charkit/1`): palette, face decal, and a list of parts. Each part is a stack of
   elliptical rings (y, centre, two radii, rotation) with a layer tag (`body`, `hair`, `top`, `bottoms`, `shoes`), a skin bone, a texel density and a painter name.
2. `loft.py` lofts every part into its own mesh. Winding is uniform per ring band.
3. `loft.make_charts` cuts each part into the fewest charts whose flattening stays inside the stretch, density and overlap limits.
   Per band it tries rows (tubes), cone development (cones, flat rings), exact strip unfolding (single-ring strips) and LSCM, and cuts a strip into column segments as a last resort.
4. `paint.py` paints every chart in UV space from surface data (position, normal, ring index): flat or gradient colour plus procedural detail
   (ribs, stitching, laces, locks of hair, folds). There is no source image for the back or sides, so no side lacks art, and the same point gets the same colour on both sides of every cut.
5. `gen.py` packs the charts into one 2048 x 2048 atlas by their real outline plus a 4 texel gutter, exports one node per part with `mf_layer` extras, and skins it to `lifeucate-rig-v1` (`rigweights.py`, `lifeucate/bake_parts.mjs`).

Outfits are layers over the base body: the `body` and `hair` nodes are identical in every build of the same spec; an outfit is a different set of `top`, `bottoms`, `shoes` nodes.

## Gate (every limit is in `LIMITS` at the top of gate.py)

The gate reads only the finished GLB. Publishing requires exit code 0.

| Check | Limit |
|---|---|
| Triangles, parts, materials and textures | 16,500 tris, at least 8 parts, 1 material, 1 texture, every part tagged `mf_layer`, skin and clips present, `glb_quality_gate` pass |
| Clean edge | material OPAQUE, atlas has no alpha channel (no cutout fringes) |
| UV stretch per part | p95 at most 1.6, max at most 3.0 (singular value ratio of the UV Jacobian) |
| Texel density per part | within 35 percent of the spec density, at least 3.5 texels per cm, p05 at least 0.55 of the median |
| UV overlap | island triangle area over union at most 1.06; 2 texel clearance between islands |
| Tear | no unpainted texel inside an island, gutter filled, speck test at most 0.4 percent of texels (dE over 45 against the 5 x 5 median) |
| Seam colour | across every UV cut, dE p95 at most 7 and max at most 16, with 1 texel registration tolerance |
| Silhouettes | front, side, back, mirrored side IoU at least 0.90, both three-quarters at least 0.88 against the measured sheet; at 135 and 225 degrees at least 97 percent of the model inside the visual hull carved from the sheet |
| Measured sheet | every mesh and rig dimension within the spec tolerance (`tools/modelsheet/validate.py`) |
| Renders | `turnaround.jpg`: 8 angles, figure never touches the frame; `closeups.jpg`: face, face three-quarter, hands, back, feet, neck seam at phone viewer distance, speck test at most 0.6 percent |

Outputs: `gate_report.txt` and `.json`, `silhouette_overlay.png`, `turnaround.jpg`, `closeups.jpg`. A failing gate blocks publishing; the two sheets are attached to the library entry.

## Known limits

- The gate checks fit against the measured sheet; the stricter model-sheet validator limit (0.93 overlap) is not required here.
- The bare base body is a plain stand-in: the legs and hips carry a bulky shape sized for the shorts layer.
- Outfit variants today are palette swaps plus layer subsets; new garments are new `top`, `bottoms`, `shoes` parts in a spec.

## Likeness gate and image-to-3D route (work in progress, Milo v5)

- `tools/charkit/likeness.py CAND.glb BASE.glb SHEET_DIR OUT` renders front, 3/4, side and back of a candidate and of the baseline (v3), and compares both with the approved sheet: colour bands, layout, edges, shading contrast, head and body detail, face edges, similarity to the baseline. The stretch and coverage gate cannot see likeness; this one can. The published v4 passes the structural gate and fails 16 likeness checks.
- `tools/charkit/hf_trellis.py` runs the free hosted TRELLIS space on one approved view and logs every run in `docs/recon/trellis_hf_runs.jsonl` (cost 0.0). `trellis_finish.py` scales, smooths, skins to lifeucate-rig-v1 and bakes the result into a GLB.
- `tools/charkit/transfer.py` (gen.py `--source`) carries the painted look of an earlier build into the per-part UV charts.
- Nothing from this route is listed in Models yet; v3 stays the look, v4 stays as the fallback.

### Atlas patch (Milo v3.1)

`patch_atlas.py IN.glb OUT.glb --report DIR` repairs a published character's atlas without touching mesh, UVs, rig or weights. It (1) fills background-leak texels (near-white, neutral) left by cut-out halos, using row-wise fill on the torso island and inpainting elsewhere, then (2) runs a palette-class filter (green, cream, khaki, skin) per island that removes colour spikes at hood, sleeve and hem seams; changed texels are repainted from the nearest same-class texel. Front-facing texels (normal z at or above 0.45) and anything above the hem line on the torso are never changed, and foot islands are only touched on the back-facing heel band. The output GLB gets the new PNG and a compacted binary. Milo v3.1 is v3 passed through this tool: likeness gate 30 of 30 against v3 and the approved sheet, mesh identical. The result is a modest cleanup; a few waist and hood-sleeve notches remain where arm and torso geometry overlap in the atlas.

## Close-up gate and one-command path (Milo v5 work)

`tools/charkit/closeup_gate.py` measures holes, neck alignment, ears, hands, shoe symmetry, UV stretch and seam colour on any rigged GLB and rejects on any failure; `closeup_render.py` renders 19 fixed 1k close-ups and the sheets next to the baseline and the approved board; `publish_entry.py` lists a model only after the gate passed; `mf_character.py` chains build, gate and publish. Full description: docs/MODELFORGE-SPEC.md. On the published Milo v3 and v3.1 the gate rejects both (ears, hands, seams), which is the reason a new version is not listed until it passes.
