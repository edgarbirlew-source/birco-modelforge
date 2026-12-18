# AGENTS.md: BIRCO ModelForge permanent rules

## Project
- BIRCO ModelForge is a proprietary 3D model/asset platform owned by BIRCO, Inc. Owner and final authority: Edgar Birlew (GitHub `edgarbirlew-source`).
- Live app: https://modelforge-web-production.up.railway.app (password-gated; the password is in env `MODELFORGE_SITE_PASSWORD`, never print or commit it).
- First consumer: the Cross Country Chaos game (`car-game` repo). The Gamer bot owns that game code. Never edit it from here.
- Agents: KATHY (ChatGPT, planner), GROK (coding/orchestration), TOM (Perplexity, research), CLAUDE (manager assistant). Use these names in work orders.

## Tech stack
- `host/`: Node >=20 ESM web server (`server.mjs`) deployed on Railway (Railpack builder, `/healthz` healthcheck). Persistent volume `modelforge-uploads` is mounted at `/data` (resized to 25 GB on 2026-12-01).
- `host/public/`: the static web UI (Models, Workbench, Uploads, Sounds, Status), using three.js.
- In-app AI: Claude (`@anthropic-ai/sdk`), Gemini and OpenAI, used as the editor brain and the 3-reviewer vote.
- 3D generation: GitHub Actions `app-builds.yml` sends jobs to RunPod Hunyuan3D-2 (textured, faces 300000). Job results go through the `mf-gen-jobs` store.
- `tools/`: Python/Node build scripts (e.g. `build_cohen_talk.py`, `cohen_body_v2.py`, `publish_check.py`, `release_review.mjs`, `perceptifx/`).
- `core/`, `schemas/`, `domains/`, `studio/`, `engine/`, `library/`: the shared core, record schemas, domain models, legacy Studio, and the approved library.

## Folder map
- `host/*.mjs` holds the server routes: builds, gen, issues (Report a problem), corrections/edit-engine (Make the change), rig, say/voice, sounds, storage, build-kits, categories, release-review.
- `host/test-*.mjs` holds the host test suites.
- `.github/workflows/`: `publish-check.yml` is the CI (publish-check, host-smoke, trust-tools, perceptifx-model-gate). Also `app-builds.yml`, `app-issues.yml`, `release-review.yml`, `material-repreview.yml`, `phone-screenshots.yml`, `sound-listen.yml`.
- `reviews/` holds the AI vote outputs; the full ones live on the `release-reviews` branch.
- `docs/` holds the architecture docs, `MATERIAL_REVIEW.md`, `INTEGRATION_CONTRACT.md`, and the long-form `docs/STATUS.md` history.

## Commands
- Run locally: `cd host && npm ci && node server.mjs`
- Host tests: `cd host && npm test` (and the individual `node test-<name>.mjs` suites)
- Studio test: `node tests/studio.test.mjs studio <three> /tmp/shots`
- Publish gate: `python tools/publish_check.py`
- Builds: dispatch `app-builds.yml` (the app does this itself). Never call RunPod directly.

## Workflow
- Branch, then PR, then wait for CI green on `publish-check`, then merge, then confirm the Railway deploy succeeded and `/healthz` returns 200. The owner granted standing permission to merge and deploy.
- Checkpoint every work item (one checkpoint file per workstream). Check the live state first and never duplicate a build, PR or kit.
- Report only what actually reached ModelForge and what is still blocked. Never invent progress.
- Directions to Edgar: one step per line, one thing at a time.

## Hard constraints

- **Functional parts on every new build or revised candidate (Edgar, Dec 16 2026):** use [the functional-parts build contract](docs/FUNCTIONAL_PARTS_BUILD_RULE.md) regardless of category or entry path. All meaningful parts must be independently editable; intentional movement, wardrobe and face controls must work on the exact export. Missing or unknown evidence means preview/needs work, never Ready. Use the same verified operation for manual and in-app AI repairs. Keep approved versions append-only; no silent or paid rebuilds.
- **Everything runs inside ModelForge** through its own built-in AI APIs and pipeline. No outside tools for model work. That includes no Blender, which supersedes older docs that mention a Blender worker.
- **Three-reviewer gate before the owner** (2026-12-04, replaced the 2-of-3 vote): Claude, Gemini and OpenAI must all give a valid structured review of the exact file (sha256) with the same labelled photos and renders; any major finding = Needs correction; any missing reviewer, photo, render, hash or reference = Review incomplete (`host/review-gate.mjs`). Edgar is the last say, not the first.
- **AI context:** `docs/AI_OPERATING_GUIDE.md` is the operating guide for the built-in AIs; its compact form `host/reviewer-guide.mjs` goes into every review prompt. Keep both in step with the code.
- **GPU budget:** $100/month cap, and workers stop at $95. Non-CCC work runs one GPU job at a time. CCC items may go full speed.
- **Pipeline:** use only `app-builds.yml` with RunPod Hunyuan3D-2 at faces 300000. Every build goes in a category folder.
- **Append-only:** never overwrite or reopen an approved version. Approvals bind to a hash and only the owner records them. Material edits never change the geometry hash (MF-R002).
- **Scene kits:** Approve/Deny on each asset.
- **Work orders:** no sound, and nothing that isn't on the list.
- **Privacy:** never commit people's photos. Cohen's photos stay off-repo. Never print secrets or keys.
- **Models gate:** every added or changed library model must pass `perceptifx-model-gate`. Its rules live in Perceptifx; sync them, never edit the copy here.
- **Material review** follows `docs/MATERIAL_REVIEW.md`: compare the actual exported GLBs in the signed-in app under matched lighting.
- **Accuracy:** never claim accuracy without a trusted reference. AI renders are never a source of dimensions (MF-R003).
- No purchases, new paid services, or public releases without Edgar's approval.
- BIRCO Drive work: read AGENTBRIDGE_CONFIG.txt (`1KlaHn8bhg2Vr75aZCMAv8PLXVFT3_m-h`) first, and follow the Rules of Engagement (`19ZZkIfJN1psU-Swxre4HHefWYvD1qyq_`).

## Resume
- Read `STATUS.md` (root) first, then `docs/STATUS.md` for the history.

## Deployment & Railway
- Host: Railway; web server `host/` (`host/railway.json`: Railpack, start `node server.mjs`, healthcheck `/healthz`, restart ON_FAILURE, sleepApplication true). Persistent volume `modelforge-uploads` at `/data`.
- Voice engine: `voice-engine/Dockerfile` + `voice-engine/railway.json` (DOCKERFILE builder, watch `voice-engine/**`, `/healthz`, 300 s timeout, sleepApplication true).
- Deploy path (AGENTS.md): branch, PR, CI `publish-check` green, merge, then confirm the Railway deploy succeeded and `/healthz` returns 200.
- Env var names: MODELFORGE_SITE_PASSWORD, MF_UPLOAD_DIR, MF_PUBLIC_URL, MF_SPEND_CAP_USD, ANTHROPIC_API_KEY, OPENAI_API_KEY, GEMINI_API_KEY, REPLICATE_API_TOKEN, MF_GITHUB_TOKEN, PORT.
- AI agents: after pushing, check Railway deploy status via CLI/API or GitHub commit checks; never invent deployment settings not listed here.

## HashMemory
Every agent with the HashMemory IQ connector (tools: recall, remember, stats) uses it on every task:
1. Before anything else, call recall with key phrases only: nouns, verbs, file names, function names, and the project name.
2. Work from the slice recall returns, the last 2 exchanges, and Edgar's new message. Open a file only if the slice names it. If recall finds nothing, read only that project's AGENTS.md and STATUS.md. Never scan whole repos or old history.
3. Do the work.
4. When the task or decision is finished, call remember once. One short fact with exact file names, function names and numbers, tagged with a kind (decision, fix, rule, issue, handoff or result) and the project name. Write "failed", "rejected" or "never" instead of "did not".
5. When relying on memory, cite the episode id (for example #12).
6. Never store secrets, keys, tokens, passwords, raw tool output or whole files.
7. If the connector is down, retry once. Then work from AGENTS.md and STATUS.md, say "GATEWAY DOWN", and continue.
8. Proof of setup: each project head's first task after reading this section is to call recall with its project name, call remember with "<project>: HashMemory IQ connected, rule active" (kind handoff), and report the returned episode id to Edgar. A head with no recall or remember tools reports "NO CONNECTOR" and stops. This is not a recurring task.
