# MF-T25: false-negative review of the MF-R003 AI-basis pattern list

Date 2026-11-03. Target: `AI_MARK` in `recon/provenance_check.py` (from PR #12).

Method: 35 probe phrases (28 AI-derived, 7 legitimate) run through `ai_basis()` before and after.

Before: only TRELLIS, Hunyuan, TripoSR, SF3D, "AI", "generated/generator", "reference sheet", OpenArt and Replicate were caught.
Missed: Flux, Sora, Gemini, GPT/ChatGPT, Grok, Claude, LLM, Nano Banana, Meshy, Luma, Rodin, Kling, Imagen, Ideogram, Firefly,
Zero123, Wonder3D, InstantMesh, DreamGaussian, Tripo3D, "neural", "machine-learning", "diffusion", "text/image-to-3D", GAN,
"hallucinated" (27 of 28 AI probes missed; "Leonardo.ai" was caught only by `\bai\b`).

After: all 28 AI probes caught; legitimate bases ("spec sheet wheelbase", "photo mark on left tyre", "Ford published body width",
"tape measure, owner photo A") pass. One harmless over-match found while testing: a word containing "flux" (e.g. "fluxional").

Added: 3 seeded cases in `tests/provenance_test.py` (Flux render, ChatGPT estimate, neural depth map). Result 22/22.

Known limits (a text pattern cannot close these):
- New tool names appear constantly; the list needs a review each quarter, and the allow-list approach (a source must name a
  photo mark, a published spec or an owner measurement) is the durable fix. Proposed as follow-up MF-T26.
- A source that hides provenance ("from the reference", "scaled from model") has no AI word and passes. Mitigation is
  the existing rule that measured dimensions need a stated source, plus owner review.
