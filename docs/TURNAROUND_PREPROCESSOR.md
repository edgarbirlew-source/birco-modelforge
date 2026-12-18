# ModelForge: crop character turnaround sheets before generation

Based on ModelForge main `bf066bcf2ee455f450e8ea1597290ff7764c0684`.

## Apply and verify

1. In a clean ModelForge checkout, create a new branch. Run `git apply --check /absolute/path/model-forge-turnaround.patch`, then `git apply /absolute/path/model-forge-turnaround.patch`. The patch contains the full changes, including the dependency lockfile, helper files and tests. If you use the complete source files instead, compare them with current main first; do not overwrite newer changes.
2. Use Node 24 for parity with the test run. From repository root:

   ```sh
   npm ci --prefix host
   npm ls --prefix host sharp openai
   node --test host/test-turnaround.mjs
   ```

   The locked direct versions are sharp 0.34.5 and openai 6.15.0. Node uses sharp first. For optional Pillow fallback, install Python 3 with Pillow in the **host runtime** and set `MF_TURNAROUND_PYTHON` to that interpreter if it is not `python3`. Railway's service only builds the `host/` directory, so the Python helper lives there too. A normal Node deploy does not need Python to use sharp. To exercise Pillow locally:

   ```sh
   python3 -m pip install Pillow
   python3 host/test_turnaround_preprocessor.py
   node --test host/test-turnaround.mjs
   ```

   For a Python-only caller, install the OpenAI Python package as well, construct its server-side `OpenAI()` client, then call `preprocess_turnaround_image(job_id, input_path, client)`. Do not add Python to the GitHub runner just to reprocess photos already prepared by the host.

3. Have the branch pass the repository's normal CI before deployment. This code is **off by default**. To enable after approval, set `MF_TURNAROUND_VISION=1` on the ModelForge Railway web service, with its existing server-side `OPENAI_API_KEY` available. Turning the flag off restores the existing paths. Never put a key in Git, a browser, or a build manifest.

## Exact handoffs

- **Models → Rodin:** `host/gen.mjs`, inside `start()`. Existing moderation and spend confirmation happen first. Before Replicate's upload loop, classify the reference images and, if a crop is made, send only that crop as JPEG. Rodin's client code already forwards optional prompt text to the provider; this fix does not rely on the provider understanding it and does not change existing provider settings.
- **Uploads → RunPod:** `host/builds.mjs`, inside shared `intake()`, after the existing moderation/reviewer check and before the job input files are indexed. A confirmed crop is published as `input_0.png`, with only that input in the queue. This covers regular Uploads, Models-page jobs routed to the GPU fallback, and photo-based rebuilds. No changes are needed in `tools/app_builds.mjs`: its existing `gpuJob()` receives one photo, picks single-view Hunyuan3D-2 and keeps the existing `gpu_max_faces` setting. Legitimate separate front/side photos retain the existing multiview behavior when no turnaround is detected.
- **Crop contract:** normalized 0–1000 coordinates, image and bounding-box validation, EXIF orientation matched to the preview, 5% padding per edge clipped to the image, atomic PNG output. Node can fall back to the colocated Pillow helper without issuing a second vision request. This does not process Fine capture, private GPU builds, material jobs, or internally drawn reference sets. No model, image, secret, or provider payload is included in this handoff.

## First live test (only when enabled)

1. Use one non-sensitive turnaround sheet with an unobstructed straight-on full-body view. Do not use a private capture or upload multiple sheets.
2. Run one character job at the desired face target. Verify the job's saved input is the isolated crop, with no neighboring silhouette. On RunPod, verify the single-view manifest retains that face target. If the crop is wrong, stop before repeating the test; use a separated front-view image.
3. Check the resulting GLB for exactly one character, recognizable silhouette, actual triangle count and rig behavior. The vision box is an estimate. One input removes the specific multi-silhouette trigger, but does not guarantee a good mesh or an exact triangle count. Leave the existing review and approval gates in place.

When the classifier is unavailable, returns no usable box, or the crop cannot be written, the existing upload path continues as requested. A full sheet that falls back could still produce duplicates. Vision API calls have their own metered cost outside the current 3D budgets. The automated tests use synthetic images and mocked providers; no real vision, Replicate, or RunPod jobs were started.

## Character sheet intake (Uploads screen character builds)

A character build no longer sends a whole turnaround or model sheet to the reviewers. `host/sheet_figures.mjs` finds each standing figure on the sheet from its pixels (edges, filled outlines, joined parts) and trims caption pills that touch a head. ModelForge then draws numbered boxes on a preview and asks `gpt-4o-mini` only which way each numbered figure faces and whether it is complete. The largest complete front, left, right and back figures become the multi-view input the three reviewers check, exactly as for a set of separate photos. A sheet with only a usable front builds from that front crop.

- On whenever the web service has `OPENAI_API_KEY` (one small vision call per character build, up to two more on a retry). Set `MF_TURNAROUND_VISION=0` to switch it off.
- The older box-proposal crop paths above (multi-photo uploads and the Rodin generator) still need `MF_TURNAROUND_VISION=1`.
- Tests: `node --test host/test-sheet-intake.mjs` (synthetic sheets only, no real photos).
