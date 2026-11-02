# Image-to-3D reconstruction: technology evaluation

Researched 2026-11-02 for BIRCO ModelForge (vehicles, building components, rooms). Not legal advice.
License text was read from each project's GitHub README or LICENSE file through a web fetch, because
the sandbox cannot call the GitHub API. Anything that could not be confirmed is marked **UNVERIFIED**.

## 1. Environment facts that constrain the choice

- This sandbox has **no GPU**. It **cannot reach** `huggingface.co`, `api.replicate.com`, `replicate.com` or
  `api.tripo3d.ai`. `pypi.org` works. GitHub web pages were readable through the fetch tool. The GitHub API
  and repository contents were not readable from the shell.
- So **no model in this document can be run here today**. Almost all weights are hosted on Hugging Face, and
  every hosted API is blocked. Even the models that can run on CPU (SF3D, SPAR3D) need their weights from
  Hugging Face first.
- Owner's prior runs: TRELLIS.2, `firtoz/trellis` (multi-image) and Hunyuan3D-2mv on Replicate, under an approved
  $20 cap, about $0.03 to $0.06 per run. On the Ford F-350 he judged the raw outputs "paper mache" and "wrapped in
  melted plastic": dented, blobby surfaces with no crisp panels or seams. **This is the only car-specific quality
  evidence we have**. Treat it as the baseline to beat.

## 2. Object / vehicle generators (single or few images to a mesh)

"Commercial?" restates the license and does not interpret it further. Car quality is marked UNVERIFIED unless we
have a source or our own run.

| Model | License (exact) | Commercial? | GPU / VRAM | CPU-only? | Hard-surface (cars) | Textures | Replicate, approx. $/run |
|---|---|---|---|---|---|---|---|
| TRELLIS (Microsoft) | MIT for models and "the majority of the code". Submodules (diffoctreerast, modified FlexiCubes) have their own licenses [1] | Yes for the MIT parts. Check the submodules | NVIDIA, ≥16 GB, tested on A100/A6000, Linux [1] | No | Owner's F-350 run: blobby. A third-party test calls it fit for "rough shape exploration" [16] | Yes, textured GLB. Also 3D Gaussians (PLY) [1] | `firtoz/trellis`: ~$0.035, A100 80GB, ~26 s [12] |
| TRELLIS.2 (Microsoft) | "This model and code are released under the MIT License" [2]. nvdiffrast and nvdiffrec have their own terms [2] | Yes for model and code. Check the nvdiffrast/nvdiffrec terms before redistributing | NVIDIA, ≥24 GB, tested on A100/H100 [2] | No | Owner's F-350 run: "paper mache". Remesh is on by default [16] | Yes, PBR (base color, roughness, metallic, opacity) GLB [2] | `fishwowater/trellis2`: ~$0.88, ~11 min [13]. The owner's ~$0.03–0.06 runs were on some other deployment (UNVERIFIED which) |
| Hunyuan3D-2 / 2mini / 2mv (Tencent) | "TENCENT HUNYUAN 3D 2.0 COMMUNITY LICENSE AGREEMENT". Territory excludes the EU, UK and South Korea. Over 1M MAU needs a separate Tencent license [3][4] | Royalty-free within the Territory and under 1M MAU, plus the AUP and a disclosure duty (§3e). **Not licensed in the EU/UK/KR** | 6 GB shape, 16 GB shape+texture [3] | No (UNVERIFIED) | Owner's 2mv F-350 run: blobby | Yes (Hunyuan3D-Paint). 2mv on Replicate is shape-only per its page [14] | `ndreca/hunyuan3d-2`: ~$0.11, L40S [15]. `tencent/hunyuan3d-2mv`: ~$0.13, L40S, ~134 s [14] |
| Hunyuan3D-2.1 (Tencent) | "TENCENT HUNYUAN 3D 2.1 COMMUNITY LICENSE AGREEMENT", same territory and 1M MAU terms. §5(b) bars using outputs to improve other AI models [5] | Same as 2.0, plus the §5(b) restriction | 10 GB shape, 21 GB texture, 29 GB both [6] | No | UNVERIFIED | Yes, PBR materials [6] | UNVERIFIED |
| TripoSR (VAST / Stability) | MIT, "includes the source code, pretrained models" [7] | Yes | ~6 GB, <0.5 s on A100 [7] | Not documented. Only a CPU `torchmcubes` build is mentioned [7] | UNVERIFIED. Older, low-resolution (expect soft surfaces) | Vertex color by default. `--bake-texture` for a texture map [7] | `camenduru/tripo-sr` exists [17], cost UNVERIFIED (page fetch failed) |
| Stable Fast 3D (SF3D) | "STABILITY AI COMMUNITY LICENSE AGREEMENT" [8] | Yes while annual revenue is ≤ US$1M. Above that, an enterprise license is needed. User owns outputs [9] | ~6 GB [10] | **Yes**, automatic CPU fallback (`SF3D_USE_CPU=1`) [10] | UNVERIFIED | UV-unwrapped texture plus predicted material params, delighting [10] | UNVERIFIED |
| SPAR3D (Stability) | "STABILITY AI COMMUNITY LICENSE AGREEMENT" (updated 2024-07-05) [11] | Same $1M revenue cap [11] | 10.5 GB default, ~7 GB low-VRAM mode [18] | Yes, but "really slow" [18] | UNVERIFIED. The editable intermediate point cloud is useful for correction [18] | Yes, textures and materials. Optional quad remesh [18] | UNVERIFIED |
| InstantMesh (Tencent ARC) | Apache License 2.0 (code) [19]. Uses a fine-tuned Zero123++. Zero123++ weights are **CC-BY-NC 4.0** [20] | Code yes. **Model pipeline: no** (the Zero123++ license forbids commercial pipelines [20]). How the InstantMesh weights themselves are licensed is UNVERIFIED | Not stated. Multi-GPU split supported [21] | No | UNVERIFIED | Vertex color. `--export_texmap` for a UV texture [21] | `camenduru/instantmesh`: ~$0.41, A100 80GB [22] |
| CRM (Tsinghua) | MIT (README badge; full text not read) [23] | Yes (UNVERIFIED full text) | Not stated [23] | No | UNVERIFIED | UV texture, OBJ, ~10 s [23] | UNVERIFIED |
| LGM | MIT (README badge) [24] | Yes (UNVERIFIED full text). Uses MVDream/ImageDream, whose licenses are UNVERIFIED | ~10 GB [24] | No | Gaussian output. A mesh needs a separate conversion step [24]. Expect soft surfaces (UNVERIFIED) | Not stated [24] | UNVERIFIED |
| SAM 3D Objects (Meta) | "SAM License" [25] | Royalty-free worldwide grant. Does not say "commercial" either way. Bars military/ITAR uses. The license text must ship with any redistribution [26] | Not stated [25] | No (UNVERIFIED) | UNVERIFIED. Strong at **masked objects in cluttered real photos, with pose and layout** [25][27] | Texture. The example exports a Gaussian splat PLY. Mesh export UNVERIFIED [25] | UNVERIFIED. Released 2025-11-19 [25] |

### Commercial APIs (comparison only)

| Service | Pricing (verified) | Notes |
|---|---|---|
| Tripo | API is $0.01 per credit, bought in units of 100. 2,000 free credits per new account [28]. Credits per image-to-model task are UNVERIFIED (platform docs blocked). One third-party estimate puts an HD-textured model at ~40 credits [29] | Quad-mesh option. Ranked first on topology in one test [16]. `api.tripo3d.ai` is blocked here |
| Meshy | Image-to-3D and Multi-Image-to-3D: 20 credits mesh-only, 30 with 2K/4K texture, 35 with 8K. "Ultra" geometry +5 [30]. Dollars per API credit not published (sales) [30] | Quad topology, optional remesh [16] |
| Rodin / Hyper3D | Business plan $120/mo (~416 models), includes API. Direct credits $1.50 each [31] | Third party: "Strong on hard-surface and architectural assets", quad by default [16]. **Best hard-surface candidate to benchmark**. Car quality UNVERIFIED |

Unverified tool names: the Rodin API host, and whether Rodin, Tripo or Meshy are mirrored on Replicate.

## 3. Scene and room tools

| Tool | License (exact) | Commercial? | GPU | CPU-only? | Output / fit | Replicate |
|---|---|---|---|---|---|---|
| COLMAP | "new BSD license". Dependencies licensed separately [32] | Yes | CUDA or HIP optional. Accelerates dense `patch_match_stereo` [33] | Sparse SfM: yes (implied by the docs, UNVERIFIED). Dense on CPU: UNVERIFIED | Camera poses, sparse and dense points. Needs ~20+ overlapping photos (general practice, UNVERIFIED) | n/a (pip `pycolmap`) |
| OpenMVS | AGPL-3.0 [34] | Yes, but AGPL: running it as a network service obliges offering source. Keep it isolated or avoid it | UNVERIFIED | UNVERIFIED | Textured mesh from SfM poses [34] | n/a |
| Meshroom / AliceVision | MPL-2.0 [35] | Yes (file-level copyleft) | Depth maps need CUDA (UNVERIFIED; manual page fetch failed) | UNVERIFIED | Full photogrammetry GUI and pipeline | n/a |
| 3D Gaussian Splatting (Inria) | "Gaussian-Splatting License": research and evaluation only, "CANNOT USE... FOR COMMERCIAL PURPOSES" without consent [36] | **No** | CUDA | No | Splats, not meshes | — |
| 2DGS | Same "Gaussian-Splatting License" [37] | **No** | CUDA [38] | No | Mesh via TSDF fusion (Open3D) [38] | — |
| gsplat (nerfstudio) | Apache-2.0 [39] | Yes | CUDA [39] | No | Commercial-safe splat trainer. 2DGS/mesh support UNVERIFIED [39] | — |
| DUSt3R | CC BY-NC-SA 4.0, "non-commercial use only" [40] | **No** | CUDA default. CPU Docker exists [40] | Slow (UNVERIFIED) | Point maps and poses from 2+ unposed photos. Scale-invariant [40] | UNVERIFIED |
| MASt3R | CC BY-NC-SA 4.0. Training-dataset terms also apply [41] | **No** | CUDA. CPU Docker exists [41] | Slow (UNVERIFIED) | Metric-named checkpoint, matching [41] | UNVERIFIED |
| VGGT (Meta) | "VGGT License" v1, 2025-07-29 [42]. **Only the `VGGT-1B-Commercial` checkpoint** is licensed for commercial use (application form). The original checkpoint is non-commercial. No military use [43] | Yes, with the commercial checkpoint only | CUDA. ~2–3× more frames after the 2026-05-15 memory fix [43] | No | Cameras, depth, point maps, tracks from a few to hundreds of photos. COLMAP export. Metric scale not stated [43] | Community `vufinder/vggt-1b` (cost UNVERIFIED) [44] |
| Depth Anything V2 | Small: Apache-2.0. Base/Large/Giant: CC-BY-NC-4.0 [45] | Small only | Small runs on CPU (UNVERIFIED speed) | Small: likely | Relative depth. Metric variants exist, license UNVERIFIED [45] | UNVERIFIED |
| Metric3D v2 | Code: BSD-2-Clause [46]. Weights license not stated. "Commercial inquiries" go to the authors [46] | Code yes. **Weights UNVERIFIED** | Not stated | UNVERIFIED | Metric depth **and surface normals** (v2) [46]. Normals help find planar walls | UNVERIFIED |
| Depth Pro (Apple) | Custom Apple license (©2024): "personal, non-exclusive license… to use, reproduce, modify and redistribute". Silent on commercial use [47] | **UNVERIFIED**. Needs counsel | GPU: 2.25 MP in 0.3 s [48] | Not stated | Metric depth plus focal length from one image, no intrinsics needed [48] | UNVERIFIED |
| HorizonNet | MIT [49] | Yes | Optional | Likely (UNVERIFIED) | Room layout from a **360° panorama**. Manhattan alignment, general or cuboid layouts [49] | — |
| LGT-Net | MIT [50] | Yes | Optional | UNVERIFIED | Panorama layout to JSON, plus an optional 3D OBJ [50] | — |
| RoomFormer | MIT [51] | Yes | CUDA | UNVERIFIED | Floor-plan polygons (rooms, doors, windows) from a **point-cloud density map, not photos** [51] | — |

## 4. What this means

1. **No open generator gives crisp car panels out of the box.** The owner's F-350 runs on the three strongest
   open models (TRELLIS.2, TRELLIS, Hunyuan3D-2mv) all came back blobby. Third-party sources do not claim better for
   cars. Raw generator output is useful as a **proportion and silhouette guide**, not as a finished mesh.
2. **License-clean open options:** TRELLIS / TRELLIS.2 (MIT), TripoSR (MIT), CRM (MIT), SF3D/SPAR3D
   (Stability Community License, ≤$1M revenue). The Hunyuan3D licenses do not apply in the EU, UK or South Korea, and 2.1
   adds an output-training ban. InstantMesh is blocked by the Zero123++ CC-BY-NC weights.
3. **For scenes, most of the best few-photo research models are non-commercial** (DUSt3R, MASt3R, Inria 3DGS/2DGS,
   Depth Anything V2 Base and Large). Commercial-safe choices: COLMAP, VGGT-1B-Commercial, gsplat, Depth Anything V2 Small,
   HorizonNet/LGT-Net. Metric3D weights and Depth Pro need a license check.
4. **Nothing runs in this sandbox** until a GPU host (or Replicate) and the Hugging Face and GitHub downloads are reachable.

## 5. Recommendation

**(a) Objects and vehicles: generation backend**
- Primary: **TRELLIS.2** (MIT, PBR output) on Replicate, with **multi-view** input. Use `firtoz/trellis` for multi-image
  (~$0.035/run [12]). Run 2–4 seeds per asset and keep the best by render-and-compare score. Its output is used **as a
  guide mesh only**.
- Second opinion / multi-view shape: **Hunyuan3D-2mv** (~$0.13/run [14]) for US-only internal use. Get counsel before
  any EU/UK/KR distribution.
- Fallback when Replicate is unavailable: **SF3D** on CPU (needs only the Hugging Face weights, ≤$1M revenue terms) for a
  coarse proxy. **Rodin** API as the paid hard-surface benchmark. Run one F-350 test under the existing cap before
  any adoption.
- Do not adopt: InstantMesh (NC weights), Inria 3DGS/2DGS, DUSt3R/MASt3R in the product path.

**(b) Rooms and architecture**
- Few photos: **VGGT-1B-Commercial** for cameras and point maps. Then **RANSAC plane fitting** (walls, floor, ceiling,
  openings) into ProPorMit's authoritative plan model as **proposed edits, never overwrites**.
- Many photos: **COLMAP** (BSD) for poses and dense points, plus optional **gsplat** (Apache-2.0) for visual previews.
- Single photo or panorama: **HorizonNet / LGT-Net** (MIT) for layout. **Depth Anything V2 Small** (Apache-2.0) for depth.
  Metric3D v2 normals only if its weights are licensed for commercial use.
- Scale: a known door height, ceiling height or plan dimension. Label the confidence on every inferred measurement.

**(c) Must be built in-house (this is where the quality comes from)**
1. **Scaling from published specs:** fit the guide mesh's bounding box and wheel centres to the verified spec sheet
   (wheelbase, overall length/width/height, track, tire size). Store every dimension with a source and a confidence
   (verified / derived / inferred). Never output more precision than the source has.
2. **Part segmentation:** project 2D part masks (a segmenter on the reference photos) onto the guide mesh through the
   recovered cameras. Then split by curvature and seam lines into hood, fenders, doors, bumpers, cab, bed, wheels and glass.
   Wheels and tires are replaced by parametric parts sized from the tire spec.
3. **Panel and surface refitting (the fix for "melted plastic"):** do not ship the generator surface. Per component,
   fit clean low-poly / subdivision patches (or B-spline patches) to the guide points, with **feature-line
   constraints** (character lines, wheel arches, panel gaps). Enforce symmetry. Inset the panel seams as real geometry.
   Done in Blender via the existing GPL-isolated `bpy` worker.
4. **Render-and-compare correction:** render from the recovered camera of each reference photo. Score silhouette IoU,
   edge/feature-line distance and, where a depth model is available, depth error. Nudge control points and repeat. Log
   every score so improvement claims rest on numbers.
5. **Materials:** a procedural PBR library (clearcoat paint with flake, chrome, anodised and cast metal, tire rubber, tinted
   glass, plastics; architectural: concrete, drywall, wood, tile). Assign it per segmented part. Colour is sampled from
   the de-lit references. Generator textures are used only as a hint.
6. **Correction log and evaluation:** store every manual or automatic correction with before and after scores. Only call it
   "learning" after a held-out asset improves.

**(d) Network hosts and secrets the environment must allow**
- Hosts (verified names): `api.replicate.com`, `replicate.com`, `huggingface.co`, `github.com`, `pypi.org`.
- Hosts (UNVERIFIED names, confirm on first run): `replicate.delivery` (Replicate output files),
  `cdn-lfs.huggingface.co` and `cas-bridge.xethub.hf.co` (HF weight blobs), `objects.githubusercontent.com` and
  `raw.githubusercontent.com`, `files.pythonhosted.org`. Optional comparison APIs: `api.tripo3d.ai`, `api.meshy.ai`, and the
  Rodin API host (UNVERIFIED).
- Secrets: `REPLICATE_API_TOKEN` (keep the $20 cap enforced in code). `HF_TOKEN` (gated weights such as SAM 3D,
  VGGT-1B-Commercial). Optional: `TRIPO_API_KEY`, `MESHY_API_KEY`, `RODIN_API_KEY`.
- Compute: Replicate covers the generators. Local refitting, rendering and Blender run on CPU. A ≥24 GB NVIDIA GPU
  host is needed only for self-hosting TRELLIS.2 or for running VGGT at volume.

## Sources

[1] https://github.com/microsoft/TRELLIS · [2] https://github.com/microsoft/TRELLIS.2 ·
[3] https://github.com/Tencent-Hunyuan/Hunyuan3D-2 · [4] https://github.com/Tencent-Hunyuan/Hunyuan3D-2/blob/main/LICENSE ·
[5] https://github.com/Tencent-Hunyuan/Hunyuan3D-2.1/blob/main/LICENSE · [6] https://github.com/Tencent-Hunyuan/Hunyuan3D-2.1 ·
[7] https://github.com/VAST-AI-Research/TripoSR · [8] https://github.com/Stability-AI/stable-fast-3d/blob/main/LICENSE.md ·
[9] https://stability.ai/community-license-agreement · [10] https://github.com/Stability-AI/stable-fast-3d ·
[11] https://github.com/Stability-AI/stable-point-aware-3d/blob/main/LICENSE.md · [12] https://replicate.com/firtoz/trellis ·
[13] https://replicate.com/fishwowater/trellis2 · [14] https://replicate.com/tencent/hunyuan3d-2mv ·
[15] https://replicate.com/ndreca/hunyuan3d-2 · [16] https://sorceress.games/blog/rank-the-best-image-to-3d-model-ai-six-model-test (2026-05-31) ·
[17] https://internal.replicate.com/camenduru/tripo-sr/examples · [18] https://github.com/Stability-AI/stable-point-aware-3d ·
[19] https://github.com/TencentARC/InstantMesh/blob/main/LICENSE · [20] https://github.com/SUDO-AI-3D/zero123plus ·
[21] https://github.com/TencentARC/InstantMesh · [22] https://replicate.com/camenduru/instantmesh ·
[23] https://github.com/thu-ml/CRM · [24] https://github.com/3DTopia/LGM · [25] https://github.com/facebookresearch/sam-3d-objects ·
[26] https://github.com/facebookresearch/sam-3d-objects/blob/main/LICENSE · [27] https://arxiv.org/abs/2511.16624 ·
[28] https://www.tripo3d.ai/blog/announcement-tripo-openapi-platform-payment-system · [29] https://sloyd.ai/blog/3d-ai-price-comparison ·
[30] https://docs.meshy.ai/api/pricing.md · [31] https://hyper3d.ai/pricing · [32] https://github.com/colmap/colmap ·
[33] https://colmap.github.io/install.html · [34] https://github.com/cdcseacave/openMVS · [35] https://github.com/alicevision/Meshroom ·
[36] https://github.com/graphdeco-inria/gaussian-splatting/blob/main/LICENSE.md · [37] https://github.com/hbb1/2d-gaussian-splatting/blob/main/LICENSE.md ·
[38] https://github.com/hbb1/2d-gaussian-splatting · [39] https://github.com/nerfstudio-project/gsplat ·
[40] https://github.com/naver/dust3r · [41] https://github.com/naver/mast3r · [42] https://github.com/facebookresearch/vggt/blob/main/LICENSE.txt ·
[43] https://github.com/facebookresearch/vggt · [44] https://dev.to/aimodels-fyi/a-beginners-guide-to-the-vggt-1b-model-by-vufinder-on-replicate-4oo8 ·
[45] https://github.com/DepthAnything/Depth-Anything-V2 · [46] https://github.com/YvanYin/Metric3D ·
[47] https://github.com/apple/ml-depth-pro/blob/main/LICENSE · [48] https://github.com/apple/ml-depth-pro ·
[49] https://github.com/sunset1995/HorizonNet · [50] https://github.com/zhigangjiang/LGT-Net · [51] https://github.com/ywyue/RoomFormer

## Real-photo check (2026-11-02 evening)

Owner photo 20241127 (real, passenger side, three-quarter front; derived cut-out from car-game branch
vehicle-assets-f350). `recon/photo_fit.py` solves a camera per model to maximise outline overlap, then scores it.

| Model | Outline overlap | Evidence |
|---|---|---|
| Lofted body + modelled parts (`recon/loft_recon.py`) | 92.0% | evidence/real_photo/loft_fit.json, loft_overlay.jpg, photo_view_loft.jpg |
| Earlier AI mesh (Replicate TRELLIS multi-view, scaled and corrected by vehicle_recon.py) | 90.7% | evidence/real_photo/trellis_fit.json, trellis_overlay.jpg |
| Silhouette hull (`recon/hull_recon.py`) | 89.3% | evidence/real_photo/hull_fit.json, hull_overlay.jpg |

Outline overlap is necessary, not sufficient. The side-by-side render shows what the number hides: the lofted hood sits
too high and flat at the nose, grille and headlamps are undersized, and the side panels are wavy. Not approved.
