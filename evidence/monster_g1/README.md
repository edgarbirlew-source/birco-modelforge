# Monster truck v3: crisp lines (2026-11-26)

Edgar on v2: "Looks good but needs crisper lines. All of these vehicles are going to start looking the same with those smooth
rounded corners." He sent four style references (OBS Ford regular cab on 42s, lifted OBS F-250 crew cab, lifted square-body
Chevy C10 and 1986 K10): look only, not measurements, no badges copied. Library ccc_monster now loads ccc_monster_v3.glb;
v2 is archived as ccc_monster_v2 for rollback. **Nothing changed in the game.**

What changed (recon/monster/monster_g1.py, SPEC keys in recipes/vehicles/ccc_monster.json style.build):
- flat slab sides: section exponents 20 / 14 (were 9 / 7), sides sampled evenly in height so the shape is exact
- a sharp horizontal body crease at 1.765 m along the cab and the bed: the side above leans back 5.5 mm over 4 cm, the lower panel
  tucks in 10 degrees under the line; one ring point sits on the fold, so it is one line of about 17 degrees
- squared wheel arches and flares (flat top, straight leaning sides, 9 cm corners; bed wheel tubs follow the same shape)
- flat hood with a crisp front edge and square plan corners at the nose; crisp roof edge (2.2 cm, eased on the pillar feet)
- black cowl / wiper panel at the windshield base (new part front_black_cowl, seams added)
- bed lofted with 2 cm corners and the same crease (was a 3.5 cm rounded box)
- mirrors set back to the old truck's height (the boxier shoulder moved them 5 cm down and 4 cm out)

`monster_v3_before_after.jpg`: v2 left, v3 right. `monster_v3_game_scoop.jpg`: local car-game build (not pushed) with the v3 game
LOD and Low wearing the roof scoop and hood scoop.

| gate (recon/sedan/gates.py vs the v1 game file) | master (Workbench) | game LOD0 `--q=0.5 --qbody=1` | Low `--q=0.45 --qbody=0.7` |
|---|---|---|---|
| outline side / front / top (gate 0.90) | 0.901 / 0.902 / 0.946 PASS | 0.901 / 0.902 / 0.946 PASS | 0.901 / 0.902 / 0.946 PASS |
| smooth paint (no fold over 20 degrees) | PASS, 0 of 65,552 edges | PASS, 0 of 65,513 | 88 folds at the nose and pillars (far LOD, not gated, as v2) |
| overlap / orphan | PASS | PASS | PASS |
| triangles | 121,226 | 98,343 PASS (under 100k) | 74,559 |

- New gate VG18 crisp_lines (engine/vehicle/gates.py, lesson L-MT1): v2 FAILS (no crease longer than 1.2 m on a side),
  v3 PASSES (4.61 m each side at 1.76 m). tests/vehicle_gates_test.py 29/29.
- Self-review (`self_review_v3.json`): same two known items as v2 (height 18 cm under the old truck on purpose; no interior
  behind the glass, VG06); VG07 clean skin, VG18 crisp lines PASS.
- Perceptifx M01, M02, M04, M05 PASS (M04 worst view 4.0 % unpainted).
- car-game test/accessory_fit.js ALL PASSED with v3: roof scoop, light bar, hood scoop, shaker and cowl seat.
- Outline margins are small (0.001 to 0.002 over the line): the squared arches open more of the side than round ones.

The v2 notes below still describe the build and the ship steps.

# Monster truck v2 (2026-11-26)

Edgar: "Monster truck next?" after approving the '32 Hot Rod and the black and white Police Interceptor.
Build: recon/monster/monster_g1.py (see recon/monster/README.md). Library: ccc_monster now loads ccc_monster_v2.glb; v1 (the
AI scan the game uses) is archived as ccc_monster_v1 for rollback. **Nothing changed in the game.**

## Gates (master, recon/sedan/gates.py against the v1 game file)

| gate | result |
|---|---|
| wheel centres | PASS, within 7 mm |
| overall size | length +4.2 cm, width +1.1 cm; height 18.2 cm lower on purpose (old roof lamp pods removed; cab roof at the old cab roof height, 2.41 m). Gate reads FAIL on height only |
| outline vs v1 (not a photo test) | side 0.905, front 0.902, top 0.947: PASS (gate 0.90; game LOD0 0.905 / 0.902 / 0.947). First build was 0.815 / 0.843 / 0.943; on Edgar's choice (2026-11-26) v2 was reshaped to the old truck: regular cab with the roof ending where the old one does, cage hoop right behind the cab with two braces back to the bed rails, boxed belly side plates, link-mount crossmembers, front skid plate, axle truss, slimmer flares and lower mirrors. Still different: the old roof lamp pods (kept off so the roof scoop seats) and the scan's slightly oval tyres |
| smooth paint skin | PASS, 0 creases over 20 degrees (65,642 edges) |
| overlap / orphan | PASS with engine/fuse/integrity_seams_monster.json |
| no textures, flat paint | PASS |
| triangles | master 117,064 (Workbench); game LOD0 build 95,320 PASS; Low 74,296 |
| Perceptifx M01, M02, M04, M05 | PASS locally (M04 worst view 3.6 % unpainted) |

No photo gate: there are no real photos of this truck, only the game's AI model and the vector-pack reference renders.

## Game check (local build only, nothing pushed to car-game)

- `monster_game_before_after.jpg`: before = main (tools/ccc_captures.js), after = reshaped v2 LOD0 + Low wearing the roof scoop and
  hood scoop (tools/fit/accshot.js garage close-ups).
- test/accessory_fit.js ALL PASSED with the roof scoop re-enabled: roof scoop foot 9 cm into the new roof, roof light bar
  feet 9 cm in, hood scoop, shaker and cowl seat too (reshaped v2).
- test/rival_mix.js passes. test/glb.js has one failure caused by the shipping change, not the model: its heavy-import check loads
  a 200k file onto the monster truck slot and expects the 60k default budget; the monster entry needs maxTris 80000 (body is
  about 78k triangles), so that test must move to another slot or allow the slot's budget when this ships.
- `car-game_ship.patch`: the src changes for shipping (fitment.js re-enables roof_scoop; vehicles.js adds modelLo
  vehicles/monster_lo.glb and maxTris 80000). The status text still needs updating at ship time.

## Rights

Our own procedural Blender build: no scan, no textures, no photo pixels, no badges or text. Generic pickup shape. The car-game
licence row stays as it is (not cleared).

## v4: real lamps, grille and bumper, square nose, full door lines (2026-11-26)

Edgar on v3: "A few issues but front of truck and lighting detail is a 4. This needs to be better on all vehicles. I don't want the
cars to look like plastic mold toys from china." His screenshots circled the door lines stopping short at the crease and stripe,
and showed a soft band across the nose, flat white lamps, a plain black grille and a bumper that read black on the Models page.

What changed (recon/monster/monster_g1.py, new shared kit recon/kit/lampkit.py):

- Lamp kit: rectangular composite headlamps (chrome bezel, black bucket, two polished reflector bowls with bulbs and bulb shields,
  fluted clear lens), ribbed amber turn lamps, round driving lamps (black housing, chrome rim, reflector, bulb, ringed lens),
  tail lamps with a clear reverse lamp in the same bezel. Lenses are see-through by blended alpha (0.4-0.62) in every file.
  The kit can add transmission for a master, but tools/models_check.py blocks KHR_materials_transmission (the game does not load
  it), so the monster uses alpha only.
- Grille: chrome surround, black backing, egg-crate bars 5.2 cm deep, chrome centre bar.
- Front bumper: pressed C-channel with two swage lines and wrapped ends, satin chrome (roughness 0.26) with no baked AO; the mirror
  chrome under the nose overhang read black on the Models page's room light.
- Nose: flat hood to a crisp 3 cm front edge over a flat upright face, square corners in plan (v3 rolled over 22 cm). The end-round
  turns square to the ring edge (inplane), so the corners do not twist. Nose 2.7 cm further back to keep the side outline.
- Door shut lines follow the analytic body section from the sill over the crease, stripe and shoulder to the window surround
  (section_line), sampled every 6 mm (12 mm in game files) with a point on the crease. Hood line wraps the new front edge.
- Finish: clear coat on paint_body; every black lifted to >= 0.02 linear.
- Budget: hidden chassis mounts are plain boxes in the game files; LOD0 99,466 triangles.

| gate | v4 result |
|---|---|
| outline vs v1 | side 0.900, front 0.901, top 0.949 (master and LOD0): PASS with almost no side margin |
| smooth paint skin | master 0, LOD0 0 creases over 20 degrees (Low not gated, as before) |
| overlap / orphan | PASS |
| triangles | master 133,590; LOD0 99,466 PASS; Low 74,622 |
| self-review | VG19 lamps, VG20 grille depth, VG21 finish, VG22 line ends all PASS; known VG01 height and VG06 no interior remain |
| Perceptifx M01, M02, M04, M05 | PASS |
| car-game accessory_fit (local, uncommitted) | ALL PASSED |

Pictures: `monster_v4_before_after.jpg` (Cycles close-ups and the Models page, v3 left, v4 right).

## v5: taller cab, even windshield corner, crisper declared edges (2026-11-26)

Edgar on v4: "Truck is still not crisp. The seem lines are fixed but still doesn't look crisp enough. Also can is too short/low.
Also windshield has some line up issues." His screenshots circled a stepped windshield corner at the A-pillar and showed a low cab.

What changed (recon/monster/monster_g1.py):

- Cab 8.5 cm taller: greenhouse 0.47 m above the belt (was 0.385); the roll-cage hoop rises with it.
- Glass laid out by arc length along the body surface from the pillar corners (`side_glass_grid`, `cap_grid`): the A-pillar is
  an even strip from cowl to roof and the glass and surround corners line up.
- Crisper edges: roof edge 1.3 cm, shoulder 2.8 cm, cab back 3 cm; the nose end plate is flat with a square turn. The roof edge,
  A-pillar corner, cab-back outline, shoulder and sill corners are declared in `OUT.features.json`; recon/sedan/gates.py takes
  it as `MF_FEATURES` and allows folds up to 40 degrees within 3 cm of a declared line, nowhere else.
- Door gaps run 2.6 cm up the greenhouse wall and end under the window surround (seam shut_lines/window_trim added).
- Cowl panel eases from y 0.95 in the middle to 0.92 over the pillar feet: on the steeper windshield its back strip faced
  forward and failed PFX-M04 (front 6.2% unpainted).

| gate | v5 result |
|---|---|
| outline vs v1 | side 0.894, front 0.898, top 0.946: below 0.90, WAIVED by Edgar 2026-11-26 ("Keep taller cab, waive outline") |
| smooth paint skin | master, LOD0, Low: 0 creases over 20 degrees off the declared lines; 51 folds on declared lines (master) |
| overlap / orphan | PASS (master, LOD0, Low) |
| triangles | master 131,870; LOD0 97,769 PASS; Low 73,571 |
| self-review | only the known VG01 height and VG06 no interior remain (master and LOD0) |
| Perceptifx M01, M02, M04 (front 4.6%), M05 | PASS |
| car-game accessory_fit (local, uncommitted) | ALL PASSED; roof scoop seats on the taller roof (`monster_v5_game_scoop.jpg`) |

Pictures: `monster_v5_before_after.jpg` (Cycles side and windshield corner, v4 left, v5 right).

## v6: front end rebuilt to the lifted 90s Ford references (2026-11-26)

Edgar on v5 (screenshot of the straight-on front): "The grille is too small, and the wide, flat green band below it and around
the lights makes the front look like a toy." Matched to his reference photos (lifted OBS Ford F-250 / 90s Ford on 42s): a
grille that fills the face between the headlamps, composite headlamps with the amber lamp in the same housing, the bumper
right under them. No year, trim or badge copied.

What changed (recon/monster/monster_g1.py `build_front`, `build_bumpers`, `build_pods`; recon/kit/lampkit.py `recess`):

- Grille: 0.88 x 0.35 m opening (was 0.84 x 0.29), chrome surround 2.8 cm, 3 x 3 openings, argent bars 3 cm wide and 5.3 cm
  deep set 2.2 cm back behind the surround lip (`egg_crate_grille(recess=...)`).
- Lamps: headlamps 0.29 x 0.20 m (was 0.25 x 0.175) with the amber park/turn lamp under each in one chrome housing whose
  sides stand 5 cm off the face; lens faces 4-4.6 cm proud.
- Bumper: 22 cm tall (was 17), its top lip just under the grille surround and housings; 1.3 cm further out to clear the nose's
  lower lip; short wraps that stop ahead of the body; taller frame brackets.
- Round lights: on the bumper face, each on a base plate, stub, U-yoke and two pivot bolts.
- Mirrors: `mech_mirror_satin` (bolt-on hardware, like the flares). With the green band gone, the black mirror housings were
  8% of the painted front view and failed PFX-M04.

| gate | v6 result |
|---|---|
| outline vs v1 | side/front/top below 0.90 as v5: WAIVED by Edgar ("Keep taller cab, waive outline") |
| smooth paint skin | master, LOD0, Low: 0 creases off the declared lines |
| overlap / orphan | PASS (no part cuts into the body or floats) |
| triangles | master 133.6k; LOD0 under 100k PASS; Low 75k |
| self-review | only the known VG01 height and VG06 no interior remain; length within 2% |
| car-game accessory_fit (local, uncommitted) | ALL PASSED |

Pictures: `monster_v6_before_after.jpg` (the Models page, v5 left, v6 right: straight on and front three-quarter, wide and close).

## v7: rear end, tailgate, window trim and cab (2026-11-26)

Edgar on v6: "Front end looks great ... We needed to do the rear end and the tailgate the same way." Then: "Still windshield
trim missing and trim around back glass and side windows. Also cab isn't designed right." Matched to the same lifted 90s Ford
references; front end unchanged. No year, trim or badge copied.

What changed (recon/monster/monster_g1.py):

- Tailgate: raised stamped panel (chamfered frame) and top rail in body paint, the handle in a black pocket; the bed's flat
  end caps are shrinking rings now, so the old X of shading is gone.
- Tail lamps: chrome housings standing 4.3 cm proud round two-cell red lenses with reverse lamps.
- Rear bumper: the front's pressed channel bumper turned round, black step pads, the plate in a black pocket, a 2 in hitch
  receiver and pin on a crossmember between the frame brackets (all inside the 2% length limit: 5.077 m).
- Window trim: a bright reveal moulding (8.5 mm round) over the outer edge of the black surround on the windshield, both door
  windows and the back glass; chrome drip rails along the roof edges.
- Cab: windshield about 37 degrees from vertical (v6 52), tight windshield-to-roof corner, level roof (v6 sagged 4 cm to the
  back), tumblehome 0.18 -> 0.11 with a 4 cm shoulder handle, door glass ends 3 cm ahead of the door's rear edge so the
  regular cab's wide painted rear pillar shows.
- Game files: LOD0 at --q=0.42 (was 0.5), lighter shut lines and tailgate end rings below Q 0.8; long straight tubes split
  under 1 m (PFX-M01 stretched-triangle share).

| gate | v7 result |
|---|---|
| outline vs v1 | side 0.890 / front 0.898 / top 0.941: WAIVED by Edgar ("Keep taller cab, waive outline") |
| smooth paint skin | master, LOD0, Low: 0 creases off the declared lines |
| overlap / orphan | PASS (new seams: tailgate parts, window reveal, drip rails in engine/fuse/integrity_seams_monster.json) |
| triangles | master 145.9k; LOD0 99,613 PASS; Low 78,971 |
| Perceptifx | M01 PASS (0.008% stretched), M04 worst view 1.4% unpainted, M05 PASS |
| self-review | only the known VG01 height and VG06 no interior remain; length 5.077 m within 2% |
| car-game accessory_fit (local, uncommitted) | ALL PASSED |

Pictures: `monster_v7_before_after.jpg` (the Models page, v6 left, v7 right: front, front three-quarter, rear, rear
three-quarter, side, windshield from above).

## v8: tailgate as a drop-down gate (2026-11-26)

Edgar on v7 (circled the top of the tailgate): "The line across the top of the tailgate doesn't belong there. Looks like the
tailgate is opening from a frame and that's not how a tailgate works." The gap was a closed rectangle 3 cm under the bed top,
plus v7's raised rail across the top. Now there is no line or rail across the tailgate's face: its two side gaps run from the
bottom gap up beside the tail lamp housings, over the top edge and across the gate's top to the bed, and hinge pivot caps sit
at the bottom corners. Everything else is v7.

| gate | v8 result |
|---|---|
| smooth / overlap / orphan | PASS on master, LOD0 and Low (hinge caps listed as approved separate parts) |
| triangles | master 146,254; LOD0 99,429; Low 78,787 |
| Perceptifx | M01, M04 (worst 1.5%), M05 pass |
| self-review | only the known VG01 height and VG06 interior (VG13 is the master's size, the game file is under) |

Pictures: `monster_v8_before_after.jpg` (v7 left, v8 right: rear, rear three-quarter, tailgate close-up).

Game fixes found while checking v8 in car-game (Edgar 2026-11-26: "Why is it messed up in the game?"):

- The speckled windshield and grainy chrome were the game squeezing the 99k-triangle game file into an 80k budget by
  merging vertices on a grid (car-game src/glb.js `decimate`), which fused the glass, its black surround and the body
  under it. The ship patch now gives the monster truck `maxTris: 100000` (the game allows up to 100k, 220k with a light
  model); a local game build then shows clean glass.
- The bed's wheel tubs were named `bed_wheel_tubs`; the game spins every node with "wheel" in its name, so it saw five
  wheels. Renamed `bed_arch_tubs`.
- The black window surround material is now `trim_surround_black`: the game treats any material named glass/window as
  mirror-like glass.
- Saved part colours (Edgar's orange mirrors and wheel caps) now carry to a rebuilt model by node name
  (host/appearance.mjs `carryLook`); before, v8's extra tailgate part would have moved every later node down one.
