# Character source records (source art to every version)

Edgar asked (2026-12-17) for one linked record per character that ties the 2D source art, prompt and settings to its
3D mesh, textures, body rig, face rig and version history, so any version traces back to the art it came from.

## Where
- Records: `host/public/models/characters.json` (schema `schemas/birco-character-1.schema.json`).
- Sheet thumbnails: `host/public/models/img/sheets/` (400 px copies; the full sheets stay on Drive, linked by file id and sha256).
- Workbench: Model row > **📜 Source & history**. Greyed out (never hidden) when a model has no record. Shows
  1. the source art (picture, Drive link, sha256), 2. how it was built (route, build job, settings, prompt, cost;
  signed in, the build's own input pictures from `/api/gen/jobs`), 3. every version oldest first with what it changed,
  its facts and an Open button. Builds made in the app with no record still show their own inputs and settings.

## Record shape
A character has `source_art` and `lines` (one line per way it was built, e.g. Milo v3, v4, v5). A line names its
source art, its `build`, and `versions` in order. A version is a library model (`lib`) or a step outside the library
(`step`, `title`, `where`, e.g. the raw Rodin output or a Drive copy).

## Computed fields
`node tools/characters/lineage.mjs --write` reads every GLB (read only) and fills `sha256`, `status`
(library / preview / archived), `facts` (triangles, textures, bones, moves, face shapes, eye nodes) and `changed`:
which of mesh, textures, skeleton, skin weights, moves and face rig differ from the version before. Each part has its
own fingerprint (`tools/characters/glb_facts.mjs`), so a paint-only version says "Changed: textures" and a re-rig says
"skeleton, skin weights". CI runs `--check`: it fails when a record names a model that does not exist, a library
sha256 no longer matches its file, a thumbnail is missing, or the file is out of date.

## Adding a character or version
1. Add the source art (Drive id and sha256 of the sheet; a thumbnail under `img/sheets/`).
2. Add the line and its versions (`lib` ids from library.json or archive.json, oldest first).
3. Run `node tools/characters/lineage.mjs --write` and commit.

## Known gaps (2026-12-17)
- Season 1 cast (Recon, Chip, Soy, Dumpy, Elijah, D.O.D.A., Cohen the hedgehog): the Season 1 sheets are not stored
  in ModelForge, so their source art shows "Not linked yet".
- Milo v3/v4: the original art file `lifeucate-characters-1.png` is not stored; the measured sheet spec is linked.
- The raw Rodin output and the Rig it copy of Milo v5 are steps outside the library (sha256 prefix only for the Drive copy).
- Records are hand-added; a new build is not added automatically yet.
