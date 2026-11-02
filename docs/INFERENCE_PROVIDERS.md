# Automated image-to-3D inference: providers, cost, quality (2026-11-02)

ModelForge submits photos, polls, downloads the mesh and continues processing by itself (`recon/inference.py`).
The owner never visits a provider's website. What the owner does once: open network access to one provider and add its
token as an environment secret, or pick the free Hugging Face Space route. After that every run is automatic.

## How the client works

- One interface for four protocols: Replicate predictions, fal queue, Hugging Face Space (Gradio API), own GPU worker.
- `run_job(provider, model, images, ...)`: checks the spend cap, uploads, polls every 5 s (30 min timeout), downloads
  the GLB, records the run in a local ledger, then `continue_pipeline` scales, corrects and splits it into components.
- Spend guard: `MODELFORGE_SPEND_CAP_USD` (default **0**). A paid run is refused before any request when the cap is 0,
  when the price is unknown (`null`), or when the ledger total would pass the cap. Free routes ($0) always run.
- Errors are explicit: a blocked host says which host to allow; a missing token says which secret to add.
- Tested end to end against a local mock of all four protocols that serves a real TRELLIS mesh:
  `python tests/inference_mock_test.py recon/configs/f350_2013_crewcab_drw.json out` -> 13/13 (evidence/inference/).
- Not yet tested against the real services: every inference host times out from this environment.

## Comparison

Prices: only values recorded from real runs or the provider's model page on 2026-11-02 (recon/inference_providers.json).

| Route | Model | Cost per run | Quality evidence we have | Status here |
|---|---|---|---|---|
| Replicate | TRELLIS (multi-view, firtoz/trellis) | about $0.07 (2 earlier F-350 runs) | Earlier F-350 mesh: outline match to the AI sheet 89.9% mean; lumpy surfaces; see real-photo row below | Blocked: api.replicate.com times out, no token |
| Replicate | TRELLIS.2 (single image, fishwowater/trellis2) | $0.88 list (one earlier run, 298 s) | One earlier single-image run on file; not scored on the real photo | Blocked, same reason |
| fal | TRELLIS | not priced (unverified) | none | Blocked; price null, so never submitted |
| Hugging Face Space | TRELLIS (public Space, ZeroGPU) | $0 (free quota; queue and daily limits) | same model family as Replicate TRELLIS | Blocked: huggingface.co and *.hf.space time out; endpoint name unverified |
| Own GPU worker | TRELLIS.2 | $0 per run (hardware only) | same as TRELLIS.2 | No GPU host exists; would need approved infrastructure |
| Built-in, CPU (no AI) | lofted body + modelled parts (`recon/loft_recon.py`) | $0 | Real owner photo outline overlap 92.0% (previous hull 89.3%); symmetric; 64 parts | Runs here |

Real-photo scores come from `recon/photo_fit.py` (camera solved per model, outline overlap on owner photo 20241127).
They measure the outline only, not surface quality.

## Recommendation

1. Cheapest route with real quality evidence: **Replicate TRELLIS multi-view, about $0.07 per run.** A cap of $2 covers
   about 25 runs. Needs: network access to `api.replicate.com` and `replicate.delivery`, the `REPLICATE_API_TOKEN`
   secret, and `MODELFORGE_SPEND_CAP_USD` set by the owner.
2. No-cost route: the public Hugging Face TRELLIS Space. Needs network access to `huggingface.co` and `*.hf.space`.
   Free but rate-limited and the Space can change without notice.
3. The AI mesh is a guide, not the asset: it feeds the same correction and component pipeline. TRELLIS output alone
   is lumpy and is not Tripo-equivalent; no claim of Tripo-level quality is made.
