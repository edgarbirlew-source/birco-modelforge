# Map scenery 3D assets: audit, plan and pilot (2026-11-26)

Edgar 2026-11-26: "We still have to do all of the 3d elements for the scenery on the maps." (Cross Country Chaos)

## 1. What the maps draw today (audit)

Measured, not estimated: every one of the game's 76 maps (26 trip legs, 20 circuits, 20 battle arenas, 6 World Tour, 4 off-road)
was built in Node with every exported scenery builder wrapped by a counter (recon/scenery/count.mjs, data in
evidence/scenery_g1/audit_counts.json). Pieces = how many times a builder ran; triangles = what it added.

**Finding:** almost all scenery is built from code at load time (boxes, tubes, jittered spheres per biome module). Only the
jungle and volcano worlds use real models: 26 Model Studio GLB props (6,038 placed on 9 maps). Nothing else has a model file,
version, LOD or owner approval.

| Family | Pieces (all maps) | Maps | Triangles | Per piece | Today |
|---|---|---|---|---|---|
| Cacti and desert plants | 14,141 | 17 | 19.98M | 1,413 | code (cactus.js), heaviest item in the game |
| Mountains, mesas, cliffs (distant) | 4,448 | 69 | 8.98M | 2,019 | code |
| Jungle plants (palm, root tree, ferns, undergrowth) | 53,720 | 4 | 8.84M | 164 | code + GLB props |
| Broadleaf trees | 17,107 | 33 | 5.48M | 320 | code (flora.js) |
| Farm and ranch (fields, silos, barns, bales, cows, windpumps, turbines) | 9,415 | 26 | 3.13M | 333 | code (heartland.js) |
| Rocks and boulders | 27,638 | 60 | 2.71M | 98 | code |
| Shrubs, grass, flowers | 27,005 | 46 | 1.97M | 73 | code |
| Themed world kits (sky isles, cosmic, cavern, ruins, rift, neon ...) | 6,115 | 20 | 1.86M | 305 | code |
| Fences, poles, wires | 13,560 | 26 | 1.48M | 109 | code |
| Houses and small buildings | 2,919 | 34 | 1.47M | 503 | code (roadtrip.js, waterworld.js ...) |
| Conifers | 29,009 | 26 | 1.04M+ | 36 + leaf cards | code |
| Barriers and rails | 39,483 | 35 | 1.00M | 25 | code |
| Service stations | 74 | 25 | 0.80M | 10,783 | code (station.js) |
| Swamp plants | 1,544 | 2 | 0.49M | 318 | code |
| Bridges, overpasses, rail | 161 | 34 | 0.28M | 1,769 | code |
| Race venue (grandstands, pits, derby) | 9 | 6 | 0.27M | 30,289 | code |
| City towers and street props (Neon) | 621 | 1 | 0.09M | 150 | code |
| Junk and industrial (scrapyard) | 352 | 2 | 0.08M | 237 | code |

Not in the counts (built inline in track.js): the guard rail on every trip leg (about 4,600 segments per leg), city blocks,
street lights, billboards, tyre stacks and the trip landmarks (motel, diner, drive-in, lodge, lighthouse ...).
Leaf cards of trees are counted under triangles only where the builder writes them to the same mesh.

Per-map table (pieces per family): see section 5.

## 2. Plan (plain language)

Same method that worked for the vehicles: **one base model per family, interchangeable parts, colour options, a near and a far
version**, all as ModelForge library models the game loads by name. Mobile first:

- **Budgets:** tree near 1,200 / far 300 triangles; conifer 400 / 150; rock 320 / 80; small roadside piece 250 / 60;
  house 1,500 / 300. A map's scenery must not grow by more than 10% over today (checked per map, kit on vs off).
- **Instancing friendly:** one fixed mesh per variant, copied into the game's existing merged tile meshes (no extra draw calls).
  A later step can switch the most repeated pieces to true GPU instancing.
- **Same layout:** the kit never changes where things stand; the old builder still decides positions, sizes and solids,
  so collisions, online play and saved challenges are unaffected.
- **Appearance options:** leaf season (summer / autumn), rock finish (granite, sandstone, basalt, snow cap, mossy), billboard
  art, fence paint. Tap-to-select works on each part in the Workbench (bark, crown, leaf, post, face ...).
- **Records:** every kit is a library model with checks, source and licence line; nothing goes into the game until Edgar approves.

### Priority (what the player sees most first)

1. **Trees and conifers** (33 + 26 maps, beside every road). *Pilot done.*
2. **Rocks** (60 maps). *Pilot done.*
3. **Guard rail and roadside set** (every trip leg: rail, utility poles + wires, fences, signs, billboards). *Pilot: rail in game, rest built.*
4. **Cacti and desert plants** (17 maps): biggest performance win, 1,413 triangles each today; target 300 near / 80 far.
5. **Shrubs and grass clumps** (46 maps).
6. **Houses, barns, silos, stations** (34 maps): one building base with roof, wall, porch and sign parts.
7. **Farm set** (bales, windpumps, turbines, cows, fields) and **bridges / overpasses**.
8. **Race venue pieces** (grandstand, pits, gantry) for circuits.
9. **Themed world kits** (sky isles, cosmic, cavern, ruins, rift, neon, bayou, tour landmarks), one world at a time.
10. **Distant mountains and mesas** stay generated (they are terrain, not props) but get better materials.

Each step: build in ModelForge, load into the Workbench, preview in the game behind the switch, before/after shots on two maps,
Edgar's look review, then the game PR.

## 3. Pilot batch 1 (built 2026-11-26)

Built by recon/scenery/scn_g1.py, all rule-made (no photos, no AI images, no third-party meshes):

| Kit | Variants | Triangles near / far |
|---|---|---|
| scn_trees | oak, maple, cottonwood, birch (2 shapes each); fir, spruce, pine, snowy fir (2 each) | broadleaf 940-1,142 / 223-275; conifer 238-358 / 113-145 |
| scn_rocks | round, slab, standing, outcrop, split, cluster; 5 finishes | 320 / 80 (split 640, cluster 1,280) |
| scn_roadside | utility pole, ranch fence, paddock fence, guard rail, curve sign, chevron, mile marker, 3 billboards | 36-248 / 20-88 |

Game preview (car-game, switch `?mfscenery=1`, off by default): trees, conifers, rocks and the road-leg guard rail.
Layout identical with the switch on and off on all four maps tested; scenery triangles +6 to +7%
(Home Circuit 0.56M -> 0.60M, Colorado Rockies 2.29M -> 2.44M, Vancouver to Hope 3.60M -> 3.80M, Mojave 3.67M -> 3.94M).
Before/after shots: evidence/scenery_g1/game (left today, right with the kit; same camera points, traffic differs).

Known issues to fix after Edgar's look review: a few oaks show a long bare limb between trunk and crown; the far conifer's dark
core cone shows if seen up close (only used past 50 m); the leaf texture in ModelForge is 25% softer than the game's atlas
(the Perceptifx blotchy-texture rule measured the raw clump at 0.102 against a 0.08 limit), the game preview still uses its
own atlas.

### Rocks v2 and trees v2 (2026-11-27)

Edgar on the v1 rocks (Edit with instructions, problem report 20261127T231110Z-9c470b): "This need more polygons so they don't
look so computer generated". recon/scenery/scn_rocks_g2.py rebuilds the rock kit as smooth, dense, irregular stone:

- Shape: a warped noise boulder with 5 to 12 fracture planes cut in, edges worn round (real rock breaks along planes).
- Surface: fine grain bump, small weathering pits, a few crack lines, sandstone bedding grooves.
- Colour per vertex, smooth shaded: mineral bands and grain, darker crevices and cracks, sun-bleached tops, contact shadow at the
  foot, lichen flecks; snow and moss follow the up-facing surfaces with a ragged edge.
- New pebble scatter for small sizes; cluster now has five stones of different sizes.
- LODs with the same outline: 20,480 triangles (detail) / 1,280 (game near) / 320 (game far). The finish row uses 5,120 per rock so
  the kit stays under the 200k Perceptifx limit (197,600).

Trees v2 (scn_g1.py, near version only): limbs are smooth curved branches that grow out of the trunk instead of straight
sticks, trunks have a root flare, bark furrows and 14 sides. Near version 2,658 triangles per broadleaf tree (was 940-1,142);
far versions unchanged. Roadside pieces are man-made (poles, rails, signs) so their flat faces are correct and were left as is.

v1 files stay in the archive (scn_rocks_v1, scn_trees_v1). Shots: evidence/scenery_g2 (close1 vs close1_v1_before, lods,
trees_close2 vs trees_close_v1_before). The car-game preview still uses v1 until Edgar approves the look.

### Game copies and frame budget (2026-11-27)

Edgar approved rocks v2 and trees v2 for the game ("Rocks and trees look good"). The game copies are lighter than the ModelForge
versions so a forest map stays inside the frame budget (the iPad choppiness fix of the same day): rocks 320 near / 80 far (smooth
shaded, same outline; the detail 20,480 version stays in ModelForge), trees with the same curved limbs on fewer sides
(`scn_g1.py --game DIR` and `scn_rocks_g2.py --game DIR`).

### Cacti kit v1 (2026-11-27, for Edgar's look review)

recon/scenery/scn_cacti_g1.py, library scn_cacti: tall saguaro with arms, young saguaro, saguaro spear, barrel, prickly pear,
ocotillo, agave. Rounded ribs with darker grooves and pale spine lines, smooth shaded. Game versions: near 240-770 triangles,
far 54-140 (today's cacti average 1,413, the heaviest scenery in the game). Not in the game until Edgar approves the look.

## 4. Owner decisions

- Look review of the three kits in the Workbench, then whether the preview goes into the game for everyone.
- Season: should some maps (Ozarks, Allegheny, Quebec) default to autumn leaves?

## 5. Per-map audit (pieces per family)

| Map | Type | Land | Trees | Conifers | Shrubs | Rocks | Cacti | Jungle plants | Swamp plants | Farm | Fences/poles | Rails/barriers | Houses | Stations | Mountains | Themed kit | Real GLB props | Scenery triangles |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Home Circuit | Circuit | forest | 291 | 496 | 113 | 126 |  |  |  |  |  | 698 |  |  | 34 |  |  | 0.56M |
| Monterrey to Laredo | Trip leg | city, desert |  |  | 726 | 1,312 | 1,622 |  |  | 184 | 559 |  | 121 | 3 | 42 |  |  | 3.24M |
| Texas Plains | Trip leg | plains, desert | 368 |  | 1,109 | 687 | 717 |  |  | 603 | 780 |  | 117 | 3 | 50 |  |  | 3.84M |
| New Mexico Mesas | Trip leg | desert, forest | 319 | 525 | 606 | 1,003 | 1,207 |  |  | 215 | 563 |  | 138 | 3 | 50 |  |  | 3.78M |
| Colorado Rockies | Trip leg | forest, snow, plains | 357 | 2,099 | 267 | 731 |  |  |  | 166 | 499 |  | 103 | 4 | 50 |  |  | 2.29M |
| Big Sky Country | Trip leg | plains | 737 |  | 1,450 | 60 |  |  |  | 663 | 882 |  | 91 | 3 | 50 |  |  | 3.99M |
| Alberta to Banff | Trip leg | plains, city, forest, snow | 635 | 1,237 | 716 | 416 |  |  |  | 488 | 559 |  | 99 | 4 | 44 |  |  | 3.12M |
| Icefields Parkway | Trip leg | forest, snow | 437 | 2,286 | 174 | 763 |  |  |  | 102 | 435 |  | 128 | 3 | 50 |  |  | 2.36M |
| Los Angeles to Barstow | Trip leg | city, forest, desert | 293 | 494 | 609 | 1,093 | 1,171 |  |  | 195 | 514 |  | 141 | 3 | 40 |  |  | 3.45M |
| Mojave to Flagstaff | Trip leg | desert, forest | 216 | 343 | 637 | 1,118 | 1,346 |  |  | 187 | 557 |  | 166 | 3 | 50 |  |  | 3.67M |
| Painted Desert | Trip leg | forest, desert, city | 155 | 229 | 679 | 1,172 | 1,425 |  |  | 158 | 559 |  | 140 | 3 | 46 |  |  | 3.39M |
| Panhandle Plains | Trip leg | desert, plains, city | 429 |  | 1,205 | 488 | 554 |  |  | 587 | 735 |  | 139 | 3 | 46 |  |  | 3.81M |
| Ozark Hills | Trip leg | plains, forest, city | 996 | 1,237 | 741 | 258 |  |  |  | 525 | 512 |  | 127 | 3 | 46 |  |  | 3.87M |
| Corn Belt | Trip leg | plains, city | 740 |  | 1,466 | 60 |  |  |  | 637 | 729 |  | 113 | 3 | 46 |  |  | 3.75M |
| Allegheny Mountains | Trip leg | plains, forest, city, snow | 753 | 1,718 | 524 | 452 |  |  |  | 299 | 451 |  | 124 | 3 | 46 |  |  | 3.33M |
| Into New York | Trip leg | forest, plains, city | 861 | 714 | 1,013 | 188 |  |  |  | 615 | 498 |  | 91 | 3 | 36 |  |  | 3.21M |
| Vancouver to Hope | Trip leg | city, plains, forest | 912 | 915 | 928 | 219 |  |  |  | 617 | 557 |  | 119 | 3 | 42 |  |  | 3.60M |
| Coquihalla Pass | Trip leg | forest, snow, desert | 430 | 1,621 | 344 | 814 | 451 |  |  | 111 | 469 |  | 119 | 3 | 50 |  |  | 2.91M |
| Rogers Pass | Trip leg | plains, forest, snow | 563 | 1,748 | 493 | 546 |  |  |  | 359 | 505 |  | 131 | 3 | 50 |  |  | 3.09M |
| Down to the Prairie | Trip leg | snow, forest, city, plains | 673 | 1,033 | 819 | 358 |  |  |  | 511 | 558 |  | 121 | 4 | 46 |  |  | 3.21M |
| Prairie Skies | Trip leg | plains, city | 717 |  | 1,441 | 60 |  |  |  | 661 | 768 |  | 113 | 3 | 47 |  |  | 3.81M |
| Canadian Shield | Trip leg | city, plains, forest | 1,045 | 1,528 | 582 | 311 |  |  |  | 323 | 457 |  | 127 | 3 | 44 |  |  | 3.93M |
| Superior to the Capital | Trip leg | forest, snow, plains, city | 845 | 1,606 | 550 | 457 |  |  |  | 343 | 448 |  | 125 | 3 | 46 |  |  | 3.45M |
| Ottawa to Montreal | Trip leg | city, plains, forest | 879 | 737 | 1,002 | 181 |  |  |  | 535 | 485 |  | 115 | 3 | 36 |  |  | 3.32M |
| Lakeside Test Area | Circuit | plains | 243 |  | 487 | 60 |  |  |  |  |  | 908 |  |  | 34 |  |  | 0.43M |
| Harbor Channel | Circuit | plains | 258 |  | 567 | 60 |  |  |  |  |  |  |  |  | 34 |  |  | 0.25M |
| Sky Circuit | Circuit | plains | 312 |  | 642 | 60 |  |  |  |  |  |  |  |  | 34 |  |  | 0.27M |
| Dinosaur Jungle | Circuit | jungle |  |  |  | 415 |  | 11,394 |  |  |  | 1,019 |  |  | 67 | 77 | 525 | 4.70M |
| Volcano Forge | Circuit | volcano |  |  |  | 403 |  |  |  |  |  | 1,016 | 2 |  | 327 | 293 | 485 | 0.58M |
| Summit Run | Trip leg | volcano |  |  |  | 792 |  |  |  |  |  | 2,514 |  |  | 498 | 523 | 188 | 0.93M |
| Hollow Earth | Circuit | cavern |  |  |  | 493 |  |  |  |  |  | 1,209 | 5 |  | 64 | 1,812 |  | 0.67M |
| Storm Sky Islands | Circuit | sky |  |  |  |  |  |  |  |  |  |  |  |  | 93 | 581 |  | 1.48M |
| Sunken Ruins | Circuit | ruins |  |  |  |  |  |  |  |  |  |  |  |  | 34 | 344 |  | 0.61M |
| Frozen Rift | Circuit | rift |  | 1,076 |  | 1,732 |  |  |  |  |  | 1,204 | 5 |  | 34 | 304 |  | 0.63M |
| Badlands Scrapyard | Circuit | badlands |  |  | 519 | 679 | 631 |  |  |  | 144 | 4 |  |  | 34 | 13 |  | 1.27M |
| Cosmic Crossroads | Circuit | cosmic |  |  | 93 | 40 |  |  |  |  |  |  |  |  | 44 | 508 |  | 0.53M |
| Neon City | Circuit | neon |  |  |  |  |  |  |  |  |  | 2,270 |  |  |  |  |  | 0.33M |
| Heartland Highway | Circuit | heartland | 304 |  | 618 | 60 |  |  |  | 239 | 222 | 1,396 | 23 |  | 34 |  |  | 0.49M |
| Alpine Peaks | Circuit | alpine |  | 1,362 | 177 | 237 |  |  |  | 49 |  | 1,278 | 23 |  | 40 | 13 |  | 0.55M |
| Bayou Swamp | Circuit | bayou |  |  |  |  |  |  | 873 |  |  | 1,210 | 12 |  |  | 90 |  | 0.39M |
| Moab Red Rock | World Tour | moab |  |  |  |  |  |  |  |  |  |  |  |  | 34 |  |  | 0.68M |
| Paris Boulevards | World Tour | paris |  |  |  |  |  |  |  |  |  |  |  |  | 34 |  |  | 1.44M |
| Roman Holiday Run | World Tour | rome |  |  |  |  |  |  |  |  |  |  |  |  | 34 |  |  | 0.85M |
| Great Wall Pass | World Tour | greatwall |  |  |  |  |  |  |  |  |  |  |  |  | 34 |  |  | 0.74M |
| Agra Marble Run | World Tour | agra |  |  |  |  |  |  |  |  |  |  |  |  | 34 |  |  | 0.47M |
| Outback Red Centre | World Tour | outback |  |  |  |  |  |  |  |  |  |  |  |  | 34 |  |  | 0.86M |
| Bayou Mud Bog | 4x4 circuit | bayou |  |  |  |  |  |  | 671 |  |  | 870 | 12 |  |  | 91 |  | 0.34M |
| Moab Rock Crawl | 4x4 circuit | moab |  |  |  |  |  |  |  |  |  |  |  |  | 34 |  |  | 0.71M |
| Scrapyard Mud Pit | 4x4 circuit | badlands |  |  | 468 | 541 | 500 |  |  |  | 115 | 4 |  |  | 34 | 17 |  | 1.03M |
| Alpine Rock Trail | 4x4 circuit | alpine |  | 1,064 | 183 | 211 |  |  |  | 43 |  | 977 | 23 |  | 40 | 13 |  | 0.51M |
| Dune Oval | Circuit | desert |  |  | 275 | 521 | 581 |  |  |  |  | 1,016 |  |  | 34 |  |  | 1.17M |
| Frost Loop | Circuit | snow |  | 808 |  | 334 |  |  |  |  |  | 802 |  |  | 34 |  |  | 0.36M |
| City Blocks | Circuit | city |  |  |  |  |  |  |  |  |  | 932 |  |  |  |  |  | 0.12M |
| Dust Bowl Arena | Circuit | desert |  |  | 108 | 236 | 282 |  |  |  |  | 360 |  |  | 34 |  |  | 0.69M |
| Temple Ruins (big team map) | Battle | jungle |  |  |  | 515 |  | 20,114 |  |  |  | 2,357 |  |  | 79 | 254 | 1,467 | 6.52M |
| Forge Badlands (big team map) | Battle | volcano |  |  |  | 448 |  |  |  |  |  | 2,357 | 2 |  | 314 | 358 | 1,334 | 0.81M |
| Downtown Blocks (big team map) | Battle | city |  |  |  |  |  |  |  |  |  | 2,357 |  |  |  |  |  | 0.33M |
| Jungle Clearing | Battle | jungle |  |  |  | 553 |  | 11,148 |  |  |  | 864 |  |  | 65 | 90 | 541 | 4.40M |
| Lava Basin | Battle | volcano |  |  |  | 428 |  |  |  |  |  | 864 | 2 |  | 323 | 322 | 479 | 0.60M |
| Mesa Pit | Battle | desert |  |  | 308 | 639 | 713 |  |  |  |  | 864 |  |  | 34 |  |  | 1.46M |
| Glacier Bowl | Battle | snow |  | 1,164 |  | 496 |  |  |  |  |  | 864 |  |  | 34 |  |  | 0.74M |
| Pine Hollow | Battle | forest | 478 | 785 | 201 | 196 |  |  |  |  |  | 864 |  |  | 34 |  |  | 1.96M |
| Prairie Field | Battle | plains | 310 |  | 640 | 60 |  |  |  |  |  | 864 |  |  | 34 |  |  | 1.79M |
| Downtown Plaza | Battle | city |  |  |  |  |  |  |  |  |  | 864 |  |  |  |  |  | 0.11M |
| Coral Archipelago (big water map) | Battle | plains | 329 |  | 643 | 60 |  |  |  |  |  |  |  |  | 34 |  |  | 0.77M |
| River Delta (big, all classes) | Battle | desert |  |  | 323 | 631 | 706 |  |  |  |  | 2,357 |  |  | 34 |  |  | 2.95M |
| Sunken Ruins Bay | Battle | desert |  |  | 314 | 624 | 722 |  |  |  |  |  |  |  | 34 |  |  | 0.72M |
| Storm Sky Islands | Battle | plains | 329 |  | 663 | 60 |  |  |  |  |  |  |  |  | 34 |  |  | 0.18M |
| Chaos Coast (all open) | Battle | plains | 310 |  | 640 | 60 |  |  |  |  |  | 864 |  |  | 34 |  |  | 0.70M |
| Red Rock Canyon | Battle | desert |  |  | 308 | 639 | 713 |  |  |  |  | 864 |  |  | 34 |  |  | 1.64M |
| Ember Ridge | Battle | volcano |  |  |  | 428 |  |  |  |  |  | 864 | 2 |  | 323 | 322 | 479 | 0.60M |
| Frozen Harbor (all open) | Battle | snow |  | 1,164 |  | 496 |  |  |  |  |  | 864 |  |  | 34 |  |  | 0.46M |
| Jungle Temple Lagoon | Battle | jungle |  |  |  | 572 |  | 11,064 |  |  |  | 864 |  |  | 62 | 90 | 540 | 3.04M |
| Sky Citadel | Battle | city |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 0.16M |
| Dinosaur Jungle Crossing | Trip leg | forest | 583 | 1,020 | 220 | 222 |  |  |  |  |  |  |  | 1 | 18 |  |  | 1.55M |
| Hollow Earth | Trip leg | desert |  |  | 414 | 764 | 800 |  |  |  |  |  |  | 1 | 18 |  |  | 1.50M |

## Cacti v2 (2026-11-28)

Edgar: "The cacti need more detail." `recon/scenery/scn_cacti_g2.py` replaces v1 in the library (`scn_cacti` -> `data/scn_cacti_v2.glb`; v1 kept in archive.json).
- Ribs wander and pinch at growth rings; felt areoles on each rib crest with real 3D spine clusters (detail version only); corky grey base on old saguaros.
- Saguaro arms start inside the trunk, swell out through a smooth collar where the ribs fade in, sag, then bend up; white flowers and red fruit on the crown.
- Barrel (red spines, yellow flowers), prickly pear (thick pads, glochids, fruit), ocotillo (thorny canes, leaves, red tips), agave (teeth, tip spines).
- Detail lod0 5,000-56,000 tris per plant (file 191,947, under the PFX-M01 200k limit); game near ~340-2,000, far ~96-410. `--game DIR` writes near/far as lod0/lod1.
- Not in the game until Edgar approves.

## Cacti v3 (2026-11-28): closed solids, no intersections

Edgar on v2: "Cacti need to be closed up and fix intersections" (Workbench screenshots: open stem bottoms and arm ends,
arms poking through trunks, kinked elbows on the game versions). `recon/scenery/scn_cacti_g3.py` -> `scn_cacti_v3.glb`
(v2 archived).
- Saguaro, barrel, prickly pear: built as signed distance fields (`cactsdf.py`: ribbed spline stems with rounded ends,
  lumpy pad ellipsoids) joined by a smooth union, meshed with marching cubes and simplified per LOD (each LOD simplifies
  the previous one; pinched edges removed, holes closed). One closed solid per plant, arms blend into the trunk.
- Ocotillo canes and agave leaves: closed tubes/blades (both ends capped) rising out of a closed crown/core; the cane
  layout re-rolls until canes keep 2 cm apart above the crown; agave leaves on a golden-angle spiral.
- v2 tubes were wound inside-out (negative volume): fixed (`outward()`), and checked.
- `check_closed.py`: per variant and LOD, open edges, pinched edges, inside-out pieces, floating pieces (gap over 1 cm),
  crossing structural pieces (winding-number test). v3: all 21 plant models pass.
- Triangles: lod0 5,650-56,442, game near 360-2,720, far 100-488; file 188,845 (PFX-M01 limit 200k).

## Farm and ranch kit v1 (2026-11-28)

Split with the scenery thread: this kit (and shrubs, grass and flowers next) is built by the creatures thread; trees, rocks,
cacti and roadside stay with the scenery thread. `recon/scenery/scn_farm_g1.py` -> `scn_farm_v1.glb` (library `scn_farm`).
- 11 variants: red gambrel barn, old grey barn with lean-to, concrete stave silo, blue steel silo, grain bin, round bale,
  three-bale stack, square bale stack, windpump with stock tank, water tower, wind turbine (78 m hub).
- Each variant and LOD is ONE closed solid: closed boxes, prisms, lathes and convex hulls joined by a manifold3d boolean
  union (flat zero-volume slivers from touching coplanar faces are dropped). Each face takes the colour of the piece it
  lies on (closest point; needs `pip install rtree`), with fbm weathering and darkening near the ground. Flat shaded.
- All 33 models (11 x 3 LODs) report watertight, outward, one piece. File 47,160 triangles (PFX-M01 limit 200k).
- Renders: `python recon/scenery/kit_look.py <kit.glb> <dir> --lod=0` (Blender bpy, one tile per variant + sheet).
  Evidence: evidence/scenery_farm/. Not in the game until Edgar approves.
- Update (same day, before Edgar's review): stricter check `recon/scenery/check_welded.py` (weld by position like
  check_closed.py; 0 open, 0 pinched edges, one piece). The union used to leave pinched edges where pieces met exactly
  edge-on or face-on, so: blades are now one swept closed tube (`sweep()`), every piece is nudged by a fraction of a
  millimetre (fixed seed) before the union, and painted bands and twine now sink into the surface instead of sitting
  flush. All 33 farm models pass; 44,292 triangles.

## Shrubs, grass and flowers kit v1 (2026-11-28)

`recon/scenery/scn_shrubs_g1.py` -> `scn_shrubs_v1.glb` (library `scn_shrubs`), same method as the farm kit (imports its
`Build`, `sweep`, `lathe`). Replaces what car-game src/flora.js `shrub()`/`tuft()`, src/fielddress.js and the alpine
wildflower patches draw in code (46 maps, about 27,000 plants).
- 10 variants: round bush, flowering bush, sagebrush, clipped hedge, grass tuft, tall grass with plumes, spinifex, fern,
  wildflower patch (daisy, poppy, lupine, buttercup), reeds with cattails.
- Leaf clumps: jittered icosphere -> convex hull (crisp facets). Blades, fronds, leaflets: tapering swept closed tubes.
- All 30 models (10 x 3 LODs) pass check_welded.py. Triangles: detail 700-11,000, near 190-1,000, far 20-400; file 32,812.
- Not in the game until Edgar approves.
