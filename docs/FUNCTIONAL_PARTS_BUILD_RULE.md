# Functional parts are a build requirement

**Owner directive, December 16, 2026.** No prompt wording, triangle count, node count or visual review substitutes for a verified functional parts export. This applies to every new build or revised candidate, regardless of entry point. An old approved export stays byte-for-byte intact. This document is the release contract, not a statement that all requirements are implemented.

## Plan the structure before producing the mesh

Retain the original reference images and independent views. Use them to identify intended parts, appearance and movement. Choose the category profile; record each semantic part, whether its geometry is established or occluded/unknown, which appearance controls it needs, any attachment and any intended movement. Pin the source/recipe, asset revision and expected part plan. Require source evidence or a verified reusable template for pivots, clearance and limits. A provider may propose selections from known actions; it cannot declare proof, erase requirements or run arbitrary code. Do not invent geometry or an operating mechanism in an unseen area.

| Profile | Minimum behavior when applicable |
| --- | --- |
| Humanoid / creature | A continuous deformable body at organic joints. Independently controlled sides/limbs and localized skin weights; separately addressable hair, eyes, mouth components, garments and accessories that are represented. Garments can be swapped or painted without changing the face or other garments. Verify head/torso stability, mouth opening/closing, brow lift, and additional supported controls using real shape or bone binding; no empty dial. |
| Vehicle | Independently selectable and paintable body panels, doors, hood and applicable trunk/closures, with a hinge/pivot and intended travel where the subject has them. Controls must visibly move the intended closure, not drag the frame or neighboring panels. Verify wheels and steering where present. |
| Building | Independently addressable modeled components and finishes, including operable identified doors/windows/gates with verified pivots and travel. Structure stays static; a viewer animation is not an engineering or clearance certification. |
| Prop / equipment / static assembly / terrain | Independently edit each identifiable component or region. Require articulated elements when the subject has them; true nonmoving objects do not get invented joints. One indivisible object is acceptable only when its single-part/static status and lack of functional subparts are justified, not selected to bypass the gate. |

Do not cut living bodies into disconnected shoulder or knee chunks. Organize the deformable body, rig and separate layers around one coherent skeleton. Independently editable materials may share an atlas, but edit targets may not alias other parts. For rigid assets use separate nodes with isolated local transforms and correct attachments.

## One gate, after the final export

1. Ingest references → plan semantic parts → create/repair mesh and place pivots/skeleton → assign region-local weights and isolated materials → export → reopen exact bytes → verify operations → existing visual review and owner approval.
2. A worker finishing its computation is not “Ready.” Allow safe preview; show missing capabilities and automatic repair attempts. Unknown applicability, missing bindings, invalid/unchanged pose, duplicated/missing physical parts, paint bleed, clipping/tearing, stale source hash, or missing review evidence prevents functional readiness. Keep advancing supported independent repairs. Bound attempts/time/cost without hidden rebuilds or identical loops.
3. On the actual export, select a part and change only its color, then compare untouched geometry/appearance elsewhere. Move each intentional joint/closure/control from neutral to representative poses and measure displacement, unintended motion, seam/strain, collisions and binding validity. Render matched real views with the same framing. Test clothing swap with the skinning and paint ownership intact. Reimport and rerun controls. Bind evidence to export SHA-256, version, evaluator version and reference plan. Editing, re-rigging, finishing, splitting, repacking or changing materials invalidates evidence for the changed file. Do not gate by display names or assume that a syntactically valid animation moves geometry.
4. “Verified structural parts” is a narrower machine result, not “Ready.” Keep it separate from measured runtime/visual motion, appearance isolation, applicable mechanics and exact-file three-reviewer plus owner approval. The viewer and server must agree; a UI label must not become an approval loophole.

## Required integration seams (current gaps)

| Existing path | Work to connect |
| --- | --- |
| Instant / Rodin in `host/gen.mjs` | Carries source/prompt and an output GLB; route final export through the same contract. Do not show a returned one-piece GLB as functional readiness. |
| Queued ingestion / GPU results and part metadata in `host/builds.mjs`, `tools/app_builds.mjs` | Bind an owner-independent functional status to the full result, not to worker “succeeded,” and rerun when split/rig/finish bytes change. Do not merely remove the blanket skip for character splits: old splitter output is not a working rig. |
| Imported, staged and packaged candidates in `host/model-candidates.mjs` and release review | Require matching functional evidence immediately before Approve, export or downstream release selection. Existing approved library entries remain immutable; no new approval inherits old evidence. |
| Workbench part tools and `host/corrections.mjs` | Manual selection/tools and Fix it prompts invoke the same bounded operations on copies. Use audited operations, not scripts. An incomplete repair stays an honest preview, never promotes itself. |
| Code/tests | Add versioned semantic plan and exported GLB evaluator with category fixtures; then signed end-to-end tests for each above producer, repair, reimport and approval path. Test category false positives (same material, zero-motion channel, whole mesh called doors, unbound control), untargeted change, explicit unknowns, static justification, and exact-version invalidation. |

Staging order: use synthetic fixtures and the known offline modular/reference paths first. Pilot one real subject per profile only when allowed under the existing review and spend rules. For Milo, keep the v5 look and accepted original; #732 is a modular implementation reference, not an asset substitution. The v5 head-stability preview is one operation, not validation of the whole standard.
