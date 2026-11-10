# Asset source and licence records

**Rule (Edgar, PROJECT HEAD 2026-11-10).** This replaces every earlier line saying licensing is "off the table" or
"permanently ruled out" (2026-11-05 "no buying a pro/stock base", 2026-11-09 "OEM licensing is OFF the table").

- Development continues **privately**. Licensing is not a blocker for building; the priority is making the models look
  like the real vehicles (Edgar, 2026-11-10 00:26Z: "I fight the licensing battle when we have a real product").
- Every asset keeps a record: where it came from (source, author, URL or file hash), the licence it was offered under,
  and which third-party marks or designs it contains.
- **Edgar reviews the rights needed for the intended uses before any public release.** Until he has, no asset is called
  "cleared", and no uncleared asset is published (store, public web, public game build). Private review links are fine.
- No purchases without Edgar's approval (unchanged).

Status words: `not reviewed` (default for everything), `reviewed by Edgar for <uses> on <date>`. There is no other way to
reach a cleared state.

## Current records

| Asset | Source | Licence offered | Third-party marks / designs | Rights status |
|---|---|---|---|---|
| GT40 G9..G14 (recon/, evidence/gt40_*) | BIRCO code fitted to the 20-photo GT40 test set (Drive 1Qurpfsz3WRU5mhRdKnlC1jsgJddDIkW9) | own geometry; photo copyright per Drive set | Ford GT40 body design; Gulf blue/orange livery and roundels (Gulf Oil marks) | not reviewed |
| F-350 candidates C..C15 (engine/fuse, project files modelforge/c*) | car-game parts + BIRCO hard-surface parts fitted to the owner's two photos | own geometry | Ford Super Duty design; C15 adds a Ford oval, "SUPER DUTY" and "F-350" lettering | not reviewed |
| birco_hd_crewcab_drw_01 (library/bases) | BIRCO parametric body (engine/kit/body_hd.py) fitted to the owner's photos | own | proportions of the owner's truck; no badges | not reviewed |
| hd_dually_eval_01 (library/bases) | Objaverse/Sketchfab 642f8d3c (David_Holiday), see SOURCE.md | labelled CC-BY, provenance doubtful (Ford textures, Texas plate) | Ford design, Ford press-photo textures (stripped) | not reviewed; evaluation only |
| AI generator outputs (TRELLIS.2, Hunyuan3D-2, TripoSR) | engine/gen3d runs on the owner's photos | model code MIT / Tencent licence (see docs/LICENSES.md) | whatever is in the photos | not reviewed |
| Wheels, tyres, parts library (recon/parts, accessories/) | BIRCO code | own | none known | not reviewed |

Tools and libraries are in docs/LICENSES.md. Owner photos and the GT40 photo set stay outside the repo (recon/INPUTS.md).
