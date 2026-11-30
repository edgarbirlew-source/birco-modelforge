# Device-based level of detail

Edgar, 30 Nov 2026: base the detail level on the player's device. High, Medium and Low
LOD copies; a Graphics setting (Auto, High, Medium, Low) that can override the guess;
and an automatic drop if the frame rate stays under about 30 fps. This covers ModelForge
exports and Cross Country Chaos (`edgarbirlew-source/car-game`).

## Split of duties

- **ModelForge Workbench and review** always show the **master** model (full detail for
  editing and AI review). That file is what the technical gate measures.
- **ModelForge exports** write three game copies from that master: High (LOD0), Medium
  (LOD1), Low (LOD2).
- **Cross Country Chaos** detects the device at load, maps it to High / Medium / Low
  (and Lowest on old iPads), and lets the player override with the Graphics button.
  Auto drops a level if frames stay under about 30 fps.

The Hunyuan build input stays `faces: 300000` until Edgar says otherwise. The
technical-gate caps for the master (cars and people 500k once those changes are live;
scenery/props 300k in PR #571) are separate from the game-copy budgets below.

## Export tools

Vehicles already go through `engine/qc/game_export.py`, which writes `NAME_LOD0.glb`,
`NAME_LOD1.glb` and `NAME_LOD2.glb` at 100% / 45% / 18% of a triangle budget, with
wheel nodes packed so the game can spin them. Keep using that for cars.

Characters and scenery/props use `engine/qc/export_lods.py`:

```
python engine/qc/export_lods.py IN.glb OUT_DIR NAME --kind character
python engine/qc/export_lods.py IN.glb OUT_DIR NAME --kind prop
```

It writes `NAME_lod0.glb`, `NAME_lod1.glb`, `NAME_lod2.glb` and `NAME_lods.json`.
Optional `BUDGET=N` caps the High copy; default High budgets (game-facing, not the
master cap) are:

| Kind | High (LOD0) | Medium (LOD1, 45%) | Low (LOD2, 18%) |
| --- | ---: | ---: | ---: |
| vehicle (prefer `game_export.py`) | 200,000 | 90,000 | 36,000 |
| character | 200,000 | 90,000 | 36,000 |
| prop / scenery | 80,000 | 36,000 | 14,400 |

A phone on High is therefore not asked to draw a 500k character or car. A scenery
piece stays well under the 300k master so a track full of them will not melt a
phone. Distance culling and the game's existing near/far plant LODs still apply
on top.

Kit manifests should list all three levels when the files exist (`lod0`, `lod1`,
`lod2`). The game maps them as:

- High → LOD0 (`sp.model`)
- Medium → LOD1 (`sp.modelMed`, when shipped)
- Low / Lowest / far rivals → LOD2 (`sp.modelLo`)

Until `modelMed` files are shipped, the game keeps today's behaviour (full model
for the player's car on High and Low; light model for rivals and on Lowest).

## Device detection (implemented in the game)

`src/device_tier.js` in Cross Country Chaos, at load:

1. GPU renderer string (software, weak, mid, strong).
2. `navigator.deviceMemory` (2 GB or less starts on Low).
3. `navigator.hardwareConcurrency`, except on Safari iPhone / iPad where the count
   is not reliable.
4. A short frame-time probe after the first hitchy frames; a median slower than
   about 30 fps drops Auto one level.

The Graphics button (Auto, High, Medium, Low, plus Lowest for old iPads) can
override the guess. A fixed pick never changes mid-race. Auto still steps down
during play if the rate stays low, and may climb back after a long smooth spell.

## Follow-up (not in this pass)

- Re-export existing vehicles with a real LOD1 and set `modelMed` in the game.
- List lod0/lod1/lod2 on the Models page and serve them from the kit API.
- Raise or change `faces: 300000` on Hunyuan builds only if Edgar asks.
