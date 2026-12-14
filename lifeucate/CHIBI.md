# Lifeucate chibi hero kit (job MF-UCATE-20261214-CHIBI)

Procedural, authored (no image-to-3D, no paid service, no network) low-poly characters for Lifeucate, built to the board's look: 3D cartoon, big rounded head, readable painted face, chunky hands and sneakers, outfits that swap for any profession.

    npm install && node bake_chibi.mjs && node check_chibi.mjs     # writes and checks dist/chibi/
    python3 render/chibi_face_check.py                              # face readable at 120 px (needs Playwright and numpy)

## What ships (dist/chibi)

| Folder | Content |
| --- | --- |
| `atlas.png` | one 1024 px atlas (99 colour swatches, 4 eye tiles, plaid, floral, denim, stripe). 63 KB. Shared by every character and part. |
| `chars/<id>.glb` | skinned character on `lifeucate-rig-v1` (18 bones, 9 sockets), atlas embedded, one mesh, one material `lifeucate_atlas`, one draw call |
| `chars/<id>.static.glb` | same mesh in rest pose with no skin, for `InstancedMesh` crowds and far LOD (one draw call for all copies) |
| `parts/hair`, `parts/head`, `parts/facial`, `parts/hands`, `parts/shoes` | swappable parts, no embedded texture, they reference the shared `lifeucate_atlas` material. Frames are written into each part's `extras.frame` |
| `manifest.json`, `*.provenance.json` | sha256, tris, bytes, job id, `paid_services: false`, `image_to_3d: false` |

Cast: Milo (hero, green hoodie, jeans, green sneakers), Imani (purple track set, long braids), Teo (varsity jacket, big curls, shorts), Amira (rose hijab, floral tunic), Mei (nurse scrubs, bun), Rosa (hard hat, hi-vis vest, cargo trousers, boots), Marcus (straw hat, plaid, overalls, beard). All under 5,500 triangles.

## Design

- One skinned mesh per character. Head, hair, hands and shoes are built as parts (`kit/chibi/head.mjs`, `hair.mjs`, `extremities.mjs`) and composed into the body by `kit/chibi/cast.mjs`; `partsOf()` and `parts/` expose the same parts for runtime swapping.
- Weights are rigid with short blends at the elbow, knee and hip, so a walk cycle reads without a second mesh.
- The face is geometry painted from the atlas (eye discs with highlights, brows, nose, blush, smile or grin mouth), not alpha decals, so there is no transparency pass.
- Outfits are colour and shape bands on the body tubes plus small add-ons (hood, pocket, drawstrings, vest, belt, stethoscope, bib, tool pouches, cargo pockets, tunic). Changing a profession is a recipe change in `cast.mjs`.
- Bones carry translation only and meshes are authored in rest-pose world space, 20 degree A-pose, +Z forward, Y up, metres, exactly as `docs/MODELFORGE-SPEC.md` section 3.

## Spec addendum (deviations, to be mirrored in birco-lifeucate)

1. Body budget. MODELFORGE-SPEC.md gives 9,000 to 12,000 triangles for a body. Edgar asked for under 6,000 per full character on phones, so the chibi characters carry head, hair, hands and shoes inside that budget (4,285 to 5,468). The old `budgets.json` `body` kind (300 to 3,000) is for the kit body alone and is unchanged.
2. Texture. One 1024 atlas, `lifeucate_atlas`, shared by all characters and parts. Per-character skin tone, hair colour and outfit colour come from the atlas cell each triangle samples. A new colour is a new swatch, not a new material.
3. Merged mesh. Garments are part of the body mesh, not separate `garment/*` nodes. Hair, headwear, facial hair, hands and shoes remain separable as parts.
4. Face morph targets are not implemented. Expressions and blinks are a follow-up (swap the eye or mouth UV cell at runtime, or add morph targets).
5. Wheelchair, prosthetic and hearing-aid accessories, eyewear and the remaining board characters (chef, banker, elder, and so on) are not in this first cut.

## Quality gate

`check_chibi.mjs` (also run by CI through `tools/publish_check.py`'s sibling step) fails a character if any of these is true: 6,000 triangles or more, more than one mesh, material or texture, texture over 1024, a missing bone or socket, UVs outside the atlas, degenerate triangles, non-manifold edges, flipped faces, detached speckle shells, a noisy surface (more than 9 percent sharp creases), see-through holes (a ray test finds a back face first on more than 2 percent of views), a hash that differs from the manifest, or provenance that does not say no paid service and no image-to-3D. `tools/glb_quality_gate.py` is the same idea for any GLB and is wired into `tools/models_check.py` so a 300,000 triangle noisy model cannot be listed.

## Previews

`render/chibi_view.html` and `render/chibi_render.py` render lineups with software GL (no GPU): any view, idle and walk poses. `render/chibi_bench.py` measures frame cost for N characters (chibi against the game's own `createCharacter`).
