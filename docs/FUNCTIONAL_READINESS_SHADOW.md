# Staged functional-readiness shadow check

Work order #758. The signed-in candidate API can diagnose one exact, fixed staged export at a time:

`GET /api/model-candidates/functional-readiness?id=...&revision=...&lod=...`

Use the ID, revision and level from the current Models candidate response. The query only selects that candidate and level. It accepts no asset bytes, plan or path from the caller.

The check is disabled unless `MF_FUNCTIONAL_PLAN_DIR` points to a trusted, access-controlled absolute directory. Only the future reviewed compiler/operator should populate this store; **never mount it in the upload, builder-inbox, provider, or public-file tree**. No application route writes plans. For a pilot artifact, a JSON file named with the expected export SHA-256 plus `.json` contains the exact candidate `id`, `revision`, `lod`, and `plan` (the typed input in `host/functional-parts.mjs`, which also binds its own SHA-256). Use an independently established inventory and exported binding map; copying producer declarations is not proof. A changed revision, stale LOD or mismatch is not verified.

The response separates `structural` from `runtime` and always reports `functionalReady: false` in shadow mode. A structurally verified export still needs matched runtime tests for independent edit, actual motion with plausible alignment, isolated paint and applicable outfits, plus the existing release review. Incomplete evidence does not block preview or alter approvals. Missing, malformed, unsupported or oversized evidence is not a pass. Each read is bounded (128 KiB plan, 64 MiB export); this pilot never scans the catalog's GLBs.

This slice checks fixed staged exports (pending library, numbered work orders and Batch 01). It does not check Instant builds, queued GPU results, dynamic build-kit members, or repair/export revisions. It does not add a Workbench control, turn on a production setting, rewrite an asset, refresh a review, or change any existing approval path.
