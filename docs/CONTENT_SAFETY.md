# Content safety and reviewer access (2026-12-10)

Owner decision (Edgar, 2026-12-10): "The reviewers need to see and help with everything. Nothing inappropriate will ever be
allowed on here. It should recognize inappropriate material and delete or block the project for everyone that uses the product."

## What the AI reviewers now see
- Capture photos (Capture page, quick and Fine builds) are read by Claude when the build starts (name, kind, size, content check).
  Fine builds send Claude four small copies spread round the subject, deleted straight after.
- Workbench **Ask the AI reviewers** sends five renders of any finished build, plus the build's own photos (for a capture: up to
  eight frames spread round the subject), to Claude, Gemini and OpenAI. The answer is kept on the build, on the ModelForge server.
- Capture builds are still never reviewed through the GitHub `release-review` workflow and are still stripped from the public
  `mf-gen-jobs` branch and Actions logs: this repository is public.

## Provider data settings (checked 2026-12-10)
| Provider | Training on API data | Retention | What the code does |
|---|---|---|---|
| Anthropic (Claude) | Not used for training under the commercial API terms | Standard API retention (no per-request switch) | unchanged |
| OpenAI (reviews, moderation) | Not used for training by default | Up to 30 days abuse monitoring | `store: false` on review calls |
| Google Gemini | **Free tier: may be used to improve Google products**; paid tier: not used | Paid tier per Gemini API terms | capture pictures are sent to Gemini only when `MF_GEMINI_PAID_TIER=1` is set on Railway after the owner confirms the key's project has billing (paid tier). Until then a capture review says Gemini was not sent and the gate stays incomplete. **Edgar confirmed the key is paid tier on 2026-12-10 01:42Z; `MF_GEMINI_PAID_TIER=1` set on modelforge-web.** |

## Automatic moderation (host/moderation.mjs)
- Checked: every uploaded/captured photo and its note (on upload), every build request's words, photos again before a build
  if their upload check did not pass, Make a 3D model pictures, Edit with instructions words, pictures drawn from words, and the
  reviewers' own `content_concern` answers (Claude at build start; all three in reviews).
- Checker: OpenAI `omni-moderation-latest` (free). Blocks on any flag in sexual, sexual/minors, hate, threats, self-harm, graphic
  violence, violent illicit; plain violence/harassment/illicit only at 0.9+ (racing crashes, dinosaurs, toy weapons);
  sexual/minors at a score of 0.2 or more even without a flag.
- If the check cannot run, the item is marked `unchecked` (never `passed`) and is checked again before a build.

## What happens when something is flagged
- Removed for everyone at once: the upload and its record; for a capture, every photo of that capture session; every build
  made from them (photos, model, copies). A reviewer concern removes the build. Library models in the repo cannot be deleted by
  the app: their gate fails (`blocked: content`) and an audit entry is written.
- Block list: file hashes, capture session and build ids, so the same file is refused if uploaded again.
- Audit entry (`/data/moderation/blocked.json`, Uploads page "Blocked for content"): time, kind of item, which check, category
  names and scores, counts, hashes. Never the picture, the model or the words. The owner can lift a block (false positive);
  the entry stays, marked lifted, and the material has to be uploaded again.
- Flagged images are not kept or displayed anywhere by ModelForge. Legal note: US law (18 U.S.C. 2258A) puts reporting and
  preservation duties on providers that serve the public and obtain actual knowledge of child sexual abuse material. ModelForge
  is a private single-owner tool; whether any duty applies, and whether a sealed preservation store is needed, is an owner/legal
  decision that this code does not make. Today: hashes and the audit entry are kept, the material is deleted.
