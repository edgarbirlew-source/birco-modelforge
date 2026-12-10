# Scan quality plan (Fine builds and every future scanned model)

Started 2026-12-10 after Edgar's coffee-table centrepiece (72 photos, "best one yet"): "How do we get rid of the cloudy
white edges and can we get more detailed?" and "I want the software to do it and a plan in place for future models."

The software does all of this by itself on every Fine build. The Uploads button **Finish again (free)** runs the CPU
part again on any finished Fine build (older ones included), and **Undo** puts the earlier version back.

## What made the cloudy edges (centrepiece build 20261210T004315Z-8bf8e1, from its pod record)

| Cause | Where | Effect |
|---|---|---|
| The surface was kept up to **7.6 mm** from any measured point (trim = 4 point spacings or 0.5% of the size) | `capture_mesh.trim_far` | Between pine needles Poisson spans a membrane; a branch becomes a fuzzy slab |
| Only **0.5 M of 3.6 M** measured points were used (voxel = size / 1500) | `capture_mesh.finish` | Fine detail thrown away before the surface is made |
| Poisson depth 10 on a 0.9 m scene = **~1.4 mm cells** | `fineJob` | Needles (about 1 mm) cannot be resolved |
| Colours come from fused points (each an average over many photos) then are blended by Poisson, then blurred by the smoothing step | `capture_mesh`, `mesh_smooth_fill` | Needle edges and the membrane take the white wall / mantle colour behind them |
| Taubin smoothing, 40 passes, no limit per point | `mesh_smooth_fill` | Thin parts round off ("melt") |

## The quality ladder (what runs, in order)

| Stage | Runs on | Cost | What it does now (2026-12-10) |
|---|---|---|---|
| 1. Photos and guidance | phone (Capture page) | free | Two rings, pace, coverage paint, size sheet (PRs #691, #698, #699) |
| 2. Cameras and depth | GPU pod (`pod_colmap.py`) | about $0.50 | SuperPoint + LightGlue, COLMAP solve, PatchMatch depth maps at 2000 px |
| 3. Surface | GPU pod (`capture_mesh.py`) | included | 1 of every point within size/3000 (was /1500); Poisson depth 11 (was 10); trim at 2.5 spacings or 0.2% of the size (was 4 or 0.5%) |
| 4. Depth support (new) | GPU pod | included | Each point of the finished surface is checked against every depth map: removed only if **no** map agrees with it and 3 or more maps see straight through it (webbing, halos). A thin part that a few maps caught stays (the slide strap lesson: free-space carving stays off) |
| 5. Cameras kept (new) | GPU pod | included | Where each photo was taken, in the model's own frame, goes into `meta.json` (`cameras_model_frame`) |
| 6. Smoothing that keeps detail | build runner CPU (`mesh_smooth_fill.py`) | free | Crumbs off, small gaps patched, Taubin smoothing; **no point moves more than 3 x the measured surface noise** |
| 7. Photo check (new) | build runner CPU (`scan_finish.py`) | free | Every point is looked up in every photo that really sees it (ray cast, facing, in frame). Photos are evened out for exposure. Faces the photos disagree on (fog) are removed, unless that would remove more than 30% (shiny or moving subject: then nothing is cut). Colours are taken from the agreeing photos, best views first, with no blur. Builds made before cameras were kept: the photos are solved again on the CPU and fitted onto the model |
| 8. Quality numbers and gate (new) | build runner CPU | free | See below. Approve is refused until the gate passes |
| 9. Before/after pictures (new) | build runner CPU | free | 4 views, before on top, after below, shown on Uploads |

## How quality is measured (automatically, every build)

| Number | Meaning | Gate (provisional) |
|---|---|---|
| Photo agreement | Median share of the photos that see a point and agree on its colour | 0.60 or more |
| Fog | Share of the surface (seen by 5+ photos) whose photos disagree far below this model's typical agreement | 8% or less |
| Thin parts kept | Of the thin parts (under 4 mm thick) that the photos agree are real, the share still in the finished model | 85% or more |
| Unseen | Share of the finished surface no photo saw (colours there are guessed from around it) | 25% or less |
| Colour detail | Median colour difference between a point and its neighbours, before and after (higher = crisper) | reported, no gate yet |
| Fog before | The fog share before the photo check (shows what the check removed) | reported |

The gate numbers are a first setting. They will be tuned from real builds (the centrepiece and the slide first) and
written here with the evidence each time they change.

## If a build falls short (what to try next, cheapest first)

1. **Finish again (free)**: picks up any improvement to the CPU steps. Undo if it is worse.
2. **Build again on the GPU (about $0.50)**: a new surface with stages 3 to 5 (the centrepiece and slide were made
   before them). Needs Edgar's OK for the cost each time.
3. **Rescan**: fog usually means busy or same-coloured background behind thin parts; scan with a plain background a
   different colour from the subject, both rings, steady pace. Moving subjects (people, pets) fail photo agreement.
4. **Higher depth resolution** (job `mvs_max_image_size` 3000 instead of 2000): about 2x the PatchMatch time, about
   +$0.50. Only when the gate passes but detail is still too soft.

## Next rungs (not built yet)

* **Colour texture (UV bake)**: colours per vertex limit sharpness to the mesh's point spacing (about 1 to 2 mm). A
  baked texture from the best photo per texel would show needle-level detail without more triangles. CPU, free.
* **Depth-checked colours on the pod**: take colours only from pixels whose depth map agrees with the point (no
  background bleed at all), before the depth maps are deleted.
* **Keep low-resolution depth maps with the build** (privately in the app), so the depth support check can also run
  again for free later.
* **Thresholds from evidence**: after 5 to 10 real builds, set the gate from the numbers of the builds Edgar approved.

## Files

* `engine/gen3d/scan_finish.py` (photo check, quality, previews), `engine/gen3d/mesh_smooth_fill.py` (smoothing)
* `engine/gen3d/gpu/capture_mesh.py` (surface, depth support, cameras kept), `engine/gen3d/gpu/pod_colmap.py`
* `tools/app_builds.mjs` (`finishGlb`), `host/builds.mjs` (report, gate, Undo), `host/public/uploads/index.html`
* Tests: `tests/capture/test_scan_finish.py`, `tests/capture/test_capture_mesh.py`, `host/test-builds.mjs`

## Results log

| Date | Build | Change | Numbers | Edgar's verdict |
|---|---|---|---|---|
| 2026-12-10 | centrepiece (8bf8e1) | made before this plan | 389k triangles, trim gap 7.6 mm, 0.5 M of 3.6 M points used | "best one yet", cloudy white edges |
| 2026-12-10 | centrepiece (8bf8e1) | free photo-checked finishing (PR #707), cameras solved again on CPU (72/72, 504 s) | fog 28.9% -> 9.5%, colour detail 11.6 -> 32.9, thin parts kept 97.7%, unseen 14.2%; Not complete (fog > 8%). Berries stay blobby: the shape itself needs a GPU rebuild (~$0.55) | pending |
| 2026-12-10 | pink slide (224211) | free photo-checked finishing | CPU re-solve did not fit this older model (median 5.2 mm), so only smoothing ran; no photo check. New builds keep their cameras, so this only affects builds made before PR #705 | pending |
