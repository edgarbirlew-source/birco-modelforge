# ModelForge AI image-to-3D generator: research, design and prototype

Started 2026-11-03 on Edgar's directive "REBUILD THE CORE AS AN AI IMAGE-TO-3D GENERATOR".
This replaces hand-placed landmarks and panels as the **core** of ModelForge. G1-G3 stay as supporting tools:
camera solving, scale from published specs, seam validation and the measured/inferred/unknown layers.

Tracks are reported separately (section 9): research, prototype, geometry quality, production.

## 1. What an AI image-to-3D generator is (and is not)

| Approach | How it works | Needs | Examples |
|---|---|---|---|
| Photogrammetry (NOT this) | Matches pixels across many overlapping photos, triangulates them, fuses a surface. It cannot invent hidden sides | 20+ overlapping photos | COLMAP, Meshroom, OpenMVS |
| Feed-forward reconstruction | A transformer, trained on hundreds of thousands of 3D objects, maps one image straight to a 3D field (a triplane NeRF or an SDF) in one pass. Marching cubes then extracts a mesh. Hidden sides are predicted from what it has learned | 1 image | TripoSR, SF3D, SPAR3D, LRM, OpenLRM |
| Multi-view diffusion + reconstruction | A 2D diffusion model invents consistent extra views (for example 6 around the object). A reconstruction network fuses them into a mesh | 1 image in, several synthetic views | Zero123++/InstantMesh, CRM, LGM, Era3D |
| 3D latent diffusion (current state of the art) | A 3D VAE compresses shapes into latents. A diffusion transformer generates a shape latent conditioned on image features, and the VAE decodes it to an SDF and a mesh. A second model paints the texture from generated views and bakes it | 1 to 4 images | Hunyuan3D-2 / 2mv / 2.1, TRELLIS / TRELLIS.2 (structured latents), Tripo's commercial models, Rodin |
| Texture reconstruction | Render the mesh from several views. Use image diffusion conditioned on the photo and on normal/position maps to paint each view, then bake the views into one UV texture | GPU | Hunyuan3D-Paint, TRELLIS appearance decoder, SF3D's built-in UV texture |
| Part segmentation | Learned 3D features or prompts split a finished mesh into parts. Some generators produce parts directly | GPU (mostly) | P3-SAM / X-Part (Tencent Hunyuan3D-Part), PartField (NVIDIA), SAMPart3D, HoloPart |
| Retopology | Turns the dense marching-cubes mesh into clean quads or a lower-poly game mesh | CPU | Instant Meshes (BSD), QuadriFlow (MIT), Blender remesh/decimate |

Tripo itself is a commercial service. Its published open model is **TripoSR** (MIT, with Stability AI). That is a
feed-forward model and is older and lower-resolution than Tripo's current product.

## 2. Models, licences and where they can run

Full table with sources: `docs/RECONSTRUCTION_EVAL.md` (researched 2026-11-02). Summary for the engine:

| Model | Licence | Commercial use | CPU? | Chosen role |
|---|---|---|---|---|
| TripoSR | MIT (code and weights) | Yes | Yes (slow but works) | **Prototype engine v0**: fast single-image baseline |
| Hunyuan3D-2 (shape) | Tencent Hunyuan 3D 2.0 Community License | Yes in the US under 1M MAU; **not licensed in the EU, UK or South Korea** | Yes in float32, minutes per object | **Prototype engine v1**: higher-quality shape, single image |
| Hunyuan3D-2mv (shape) | Same | Same | Yes, minutes | **Multi-view**: up to 4 photos (front, left, back, right) |
| Hunyuan3D-Paint (texture) | Same | Same | No (needs a GPU and a CUDA rasteriser) | GPU phase |
| TRELLIS / TRELLIS.2 | MIT (submodules separate) | Yes | No (CUDA only, 16-24 GB) | GPU phase, second opinion |
| SF3D / SPAR3D | Stability AI Community License (free under US$1M revenue) | Yes under the cap | Yes | Gated weights need a Hugging Face token; later |
| InstantMesh | Code Apache-2.0, but Zero123++ weights CC-BY-NC | **No** | No | Excluded |
| P3-SAM / X-Part (Hunyuan3D-Part) | Tencent community licence (UNVERIFIED for these releases) | UNVERIFIED | No (UNVERIFIED) | Candidate for learned part segmentation |
| PartField (NVIDIA) | UNVERIFIED (NVIDIA research licences are often non-commercial) | UNVERIFIED | No | Research only until checked |

Licence note: Hunyuan3D is the strongest freely usable shape model, but its licence excludes the EU, UK and South
Korea. If the game ships there, the production path must swap in an MIT/Apache model (TRELLIS.2 or TripoSR) for those
builds, or obtain a licence. This is an owner and counsel decision, not a technical one.

## 3. Infrastructure findings (measured 2026-11-03)

- This Claude cloud container: 4 CPUs, 15 GB RAM, **no GPU**, and it **cannot reach** huggingface.co, hf-mirror,
  modelscope, replicate, tripo3d or download.pytorch.org. PyPI, npm and GitHub release downloads work.
- **GitHub Actions on the private birco-modelforge repository works as a free CPU inference worker.** Its runners
  reach Hugging Face and PyTorch, so they can download the open weights and run them. GitHub Free includes US$12 of
  compute a month, about 2,000 Linux minutes. With no payment method on file, usage is **blocked, not billed**, once the
  allowance is used ([GitHub docs](https://docs.github.com/en/billing/concepts/product-billing/github-actions)). This
  is the $0 inference route used by the prototype. It is slow (minutes per object) and limited in volume.
- GPU options for production (serverless, scale to zero, billed per second). Prices are from vendor and aggregator
  pages read 2026-11-03 and must be re-checked before any spend:
  - RunPod serverless: 24 GB L4/A5000 $0.75/h, 48 GB L40S $1.75/h, 80 GB A100 $2.72/h
    ([RunPod](https://www.runpod.io/pricing-page)). Billing is per second, from worker start to stop. The default
    spend limit is $80/h ([RunPod docs](https://docs.runpod.io/serverless/pricing)).
  - Modal: L4 about $0.80/h, per-second billing with scale to zero
    ([computeprices](https://computeprices.com/providers/modal/gpus/l4)).
  - Rough cost per object on a 24-48 GB GPU, assuming 1-3 minutes per generation with shape and texture (estimate,
    not measured): **$0.02-0.10**. 100 assets with 5 retries each is about $10-50 one-off, with no recurring cost if
    workers scale to zero. Storage and egress are extra but small.
- **No paid resource has been enabled.** The owner gate for GPU is in section 8.

## 4. Engine design

```
 upload photo(s) ──► job record (asset id, version, inputs, model, params)
                         │ queue
                         ▼
            ┌────── worker (CPU now: GitHub Actions; GPU later: serverless) ──────┐
            │ 1 isolate subject (rembg / model's own remover)                     │
            │ 2 predict full shape (TripoSR | Hunyuan3D-2 | Hunyuan3D-2mv | TRELLIS)│
            │ 3 extract mesh (marching cubes / VAE decode)                        │
            │ 4 texture (vertex colour now; Hunyuan3D-Paint / TRELLIS on GPU)     │
            │ 5 game prep: decimate, UV, LODs, normal bake                        │
            │ 6 validate: watertight, components, scale, silhouette vs photo      │
            └──────────────────────────────────────────────────────────────────────┘
                         │ outputs + meta.json (model, licence, timings, hashes)
                         ▼
   asset version history ──► viewer (360°) ──► segment into parts ──► edit ──► export GLB/FBX/OBJ
                                                   │
                                  shared boundaries + G3 seam checks
```

- **Generic, not vehicle-specific.** Nothing in steps 1-6 knows about trucks. Category only changes the scale
  source (published spec, known height or a user value) and the part vocabulary used to name segments.
- **Model registry.** Each model has an id, licence, territory limits, device needs and a version pin. Jobs record
  the exact model and code commit, so any output can be regenerated.
- **Multiple photos.** Hunyuan3D-2mv takes up to 4 views by name. Photos of the same object in different
  configurations (the F-350 with and without the shell) must not be mixed in one job: the model would average them.
- **Scale.** Generators output a normalised size. ModelForge scales the result from one published dimension, using the
  G1 method (width or wheelbase), and records the source.
- **Segmentation (v0, CPU).** The generated mesh is cut by labelled regions in the asset's own frame (axis boxes and
  planes per category template), with cut loops shared by both neighbours so they stay watertight together. v1 moves to
  learned segmentation (P3-SAM class) once a GPU and a licence check are in place.
- **Editing.** Each part is a separate mesh. A cut loop is stored once and referenced by both parts; an edit to one part
  that moves the shared loop is refused, or applied to both sides. This is the G2/G3 rule reused.
- **Storage.** Inputs, outputs and meta are versioned per asset (git branch now; object storage plus a database later).
  Nothing is overwritten: a regeneration is a new version.

## 5. Prototype as built

- `engine/gen3d/run_job.py`: the worker. Model types `triposr`, `hunyuan3d_2`, `hunyuan3d_2mv`.
- `.github/workflows/gen3d.yml` (TripoSR) and `gen3d-hunyuan.yml` (Hunyuan3D): run on every job pushed to the
  `mf-gen-jobs` branch and commit the outputs back. Models download from Hugging Face on the runner. No secrets and no
  paid service are involved.
- Jobs: `jobs/<id>/job.json` plus input images. Outputs: `jobs/<id>/out/` (mesh.glb, input_seen*.png,
  turntable views for TripoSR, meta.json).

Results and the F-350 comparison: `docs/AI_GENERATOR_F350_TEST.md`.

## 6. Research delegation

AGENTBRIDGE_CONFIG.txt (re-read 2026-11-03) still has **no ModelForge route and no Perplexity or Grok route for
ModelForge**. The Perplexity connector available to Claude only imports dashboards. So no research was delegated; it was
done here, with sources cited. The proposed route lines for the maintainer are in `docs/STATUS.md`.

## 7. Production architecture (proposed, not built)

| Concern | Prototype today | Production design |
|---|---|---|
| Model selection | `model` field per job; versions pinned in the workflow files | Model registry table: id, weights hash, code commit, licence, territories, min GPU. A job names a registry entry, never "latest" |
| Compute | GitHub Actions CPU runner, free tier, 6-60 min per object | Serverless GPU (RunPod or Modal), scale to zero, one container image per model. Only after owner approval of a monthly cap |
| Queue and progress | Job folder pushed to `mf-gen-jobs`; the run's status is the progress | Jobs table (queued, running, step, percent, done, failed) with the worker posting step updates; retries with backoff; one cancel button |
| Assets | Outputs committed to the job branch | Object storage (inputs, meshes, textures, renders) keyed by content hash; database rows for asset, version and job. Nothing overwritten |
| Multi-view | Hunyuan3D-2mv with named front/left/back/right views | Same, plus a camera-solve step (G1) that labels each photo's view automatically and rejects photos of a different configuration |
| Texture | Vertex colour from TripoSR; Hunyuan shape only | Hunyuan3D-Paint or TRELLIS appearance on GPU, baked to a UV texture |
| Components | Nearest-part labels from a reference assembly (G3) plus smoothing; shared boundary loops stored once | Learned part segmentation (P3-SAM class) when no reference exists, with the same shared-loop rule. Category templates name the parts |
| Quality validation | Scale-free proportions, fitted surface distance and per-part distance against G3 | Per asset: watertightness, component count, silhouette agreement with each input photo through its solved camera, scale against a published dimension. Each reported separately, never merged into one score |
| Game-ready optimisation | None | Retopology/decimation (Instant Meshes or QuadriFlow), LODs, normal bake, collision hull, pivot and scale conventions of the game |
| Export | GLB | GLB, FBX and OBJ, plus a parts GLB with one node per component |
| Version history | Git history of the job branch | Asset versions table with parent links; any version can be restored or regenerated from its recorded inputs and model |

## 8. Owner gates

1. **GPU spend.** Production speed and texture need a GPU. Estimated $0.02 to $0.10 per object on serverless, scale to
   zero, nothing recurring when idle. Needs Edgar's approval of a provider and a hard monthly cap before any account is
   funded. Until then the free CPU runner is the only route.
2. **Hunyuan3D licence territory.** The licence excludes the EU, UK and South Korea and needs a separate licence above
   1M monthly active users. If the game ships there, use an MIT model (TripoSR now, TRELLIS.2 on GPU) for shipped
   assets, or license Hunyuan3D. Owner and counsel decision.
3. **Release to the game.** No generated model goes into car-game without Edgar's approval. Nothing has been released.
4. **AgentBridge routes.** There is still no ModelForge or Perplexity route in AGENTBRIDGE_CONFIG. The maintainer adds
   them, or research stays here.
5. **Optional: container network allowance.** Allowing huggingface.co in this cloud environment's network policy would
   let Claude test models directly instead of through the runner. Not required.
