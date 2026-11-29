# Release review: Claude, Gemini and OpenAI

2026-11-29T03:30:30.827Z

| Model | Claude | Gemini | OpenAI | Result |
|---|---|---|---|---|
| Groovy Van v3.1 | app error 502 | | | |
| Hot Dog Car v3 | app error 502 | | | |
| Stone Age Roller v3 | ready, 7/10 | fix first, 5/10 | ready, 9/10 | fix first |
| Gunship Helicopter v3 | fix first, 6/10 | fix first, 6/10 | fix first, 6/10 | fix first |
| Shaggy Dog Van v3.1 | fix first, 6/10 | ready, 8/10 | ready, 9/10 | fix first |

### Stone Age Roller v3 (`ccc_stone_roller`)

Pictures: ccc_stone_roller_v3.jpg, extra ingame_front34.jpg, extra ingame_rear34.jpg, extra ingame_side.jpg

**Claude** (claude-opus-5-5): ready, 7/10. The v3 canopy now hangs smoothly with even scallops, and the chassis, poles, plank floor, steering branch and rollers are all in place and sit properly on the ground. The remaining issues are cosmetic: streaky texturing on the stone bench and rollers, a glitchy-looking bench top, and slightly loose-looking rope lashings. It can go in as is, but a texture pass on the stone parts would polish it.
- minor: Stone bench and rear roller surfaces: In-game, the dark stone of the bench and the rear roller tread shows long streaky, stretched-looking texture stripes rather than a stone surface, most visible in the rear three-quarter shot.
- minor: Bench top slab: The pale top slab of the stone bench has odd dark slash marks and a hard white wedge where it meets the steering area, so it reads as a texture glitch rather than carved stone.
- minor: Rope lashings at log ends: The rope rings at the front and rear chassis corners stand proud of the log ends like loose cages, and in the rear three-quarter view they look slightly detached from the log.
- minor: Log end caps: The end-grain caps are visibly octagonal and faceted up close, unlike the now-smooth canopy.

**Gemini** (gemini-3.8-flash): fix first, 5/10. The overall Flintstones-inspired design and updated canopy look great, but the model cannot be released yet due to stray mesh geometry clipping through the front roller, a floating polygon over the right side log, and UV stretching on the side of the stone bench.
- major: front roller / underside: Stray untextured white geometry is clipping through the underside of the front roller assembly (also visible in the preview render as a stray pale cylinder under the front chassis).
- minor: right chassis log: A stray black triangular polygon/artifact is floating just above the log near the rear axle lashing.
- minor: stone seat: Severe horizontal texture stretching and an untextured white band/streak appear along the outer flank of the seat bench where it meets the rear wheel arch.

**OpenAI** (gpt-4.1): ready, 9/10. This model is a strong, polished take on the classic stone age cartoon car, with all key features present and well-executed. The new canopy drape is smooth and visually appealing, and the logs, ropes, and stone elements are cohesive and clean. No visible mesh or texture issues; it is ready for release.


### Gunship Helicopter v3 (`ccc_air_heli`)

Pictures: ccc_air_heli_v3.jpg, extra game_copy_4views.jpg

**Claude** (claude-opus-5-5): fix first, 6/10. The v3 airframe is clean, well proportioned and sits properly on its skids, with no floating parts. However, the game copy appears to have lost the see-through cockpit, and the tail rotor is barely visible in every view. Fix those two issues and make the white blade tips show, and it should be ready.
- major: Game copy canopy: In game_copy_4views the canopy reads as an opaque dark brown shell with no visible seats, consoles, lit screens or spine frames. The brief says the game copy only removes rivet heads, so the see-through canopy and cockpit appear to have been lost or broken in that copy.
- major: Tail rotor: In both the v3 render and the game-copy side and top views, the tail rotor barely registers as blades: only a thin rod and hub stick out at the fin. It reads as missing or far too small for the airframe.
- minor: Main rotor blade tips: The white blade tips called for in the brief are not visible in any view; the blades read as plain uniform grey.
- minor: Paint: The camouflage patches on the boom and flanks are low-contrast brownish smudges that look muddy rather than a crisp colourful arcade scheme.
- minor: Fine detail (rivets, handles, louvres, wire cutters): Most of the added trim, such as shut lines, hinges, louvres and wire-strike cutters, is not readable at these render distances. The 'looks real' upgrade is hard to see apart from the canopy interior on v3.

**Gemini** (gemini-3.8-flash): fix first, 6/10. Version 3 brings huge visual improvements over the original game model, featuring an excellent transparent tandem cockpit with interior seating and consoles, chin gun turret, detailed rocket pods, and crisp panel line/rivet details. However, it cannot be released into the game until the tail rotor is fixed: it is rotated 90 degrees onto the wrong axis and severely clips through the vertical tail fin.
- major: Tail rotor / vertical stabilizer: The tail rotor is mounted horizontally and clips directly through the middle of the vertical stabilizer fin, with blades protruding out both the leading and trailing edges. A helicopter tail rotor must be mounted on a gearbox on the side of the fin and spin in a vertical plane.
- minor: Tail rotor hub: Lacks the requested tail rotor gearbox fairing, hub details, and pitch links; it currently resembles a primitive bar slicing through the fin.

**OpenAI** (gpt-4.1): fix first, 6/10. The model is clean and the proportions are good, but it is missing nearly all the realism and detail requested for v3. There are no visible panel lines, rivets, or access features, and the canopies are not transparent. The rotor and engine areas are too simple for this version. Please add the required detail passes before release.
- major: doors and bays: No visible shut lines, hinges, handles, or rivet rows on the doors, bays, or access panels; surfaces are smooth and lack realism.
- major: canopies: Canopies are not see-through and interior details (seats, panels, controls) are missing or not visible.
- major: rotor head and tail rotor: Rotor head and tail rotor lack visible mechanical detail (pitch links, swashplate, dampers, etc.); appear as simple shapes.
- major: engine and exhausts: No visible intake rings, screens, louvres, or exhaust/turbine detail.
- major: surface detail: No rivet rings, panel lines, or surface detail such as antennas, pitot, grab handles, static ports, or step pads.
- minor: lighting and paint: No visible clear coat effect, beacon lights, or formation lights.
- minor: weapons and sensors: Rocket pods and gun lack detailed features (tube mouths, bands, sway braces, cooling shroud); nose sensor turret is very simple.

### Shaggy Dog Van v3.1 (`ccc_shaggy_dog`)

Pictures: ccc_shaggy_dog_v3_1.jpg, extra ingame_front34.jpg, extra ingame_rear34.jpg, extra ingame_side.jpg

**Claude** (claude-opus-5-5): fix first, 6/10. The dog-van concept reads well, and the v3.1 fixes to the tail and ear roots look correct: the tail grows from the rear roof edge and the ears sit on the body. However, in the game itself large bare patches remain on the cab, front fender, sills and rear doors, so the van still doesn't look like it's covered in shag carpet. Extend dense fur coverage to the cab, rear panel and lower body, and consider softer, less faceted locks before release.
- major: Fur coat – cab and front quarter: In the in-game front 3/4 and side shots, the cab door, front fender, area below the windscreen and lower sills are mostly bare paint, with only scattered locks. The cargo sides are dense, so the coat looks patchy and unfinished, despite v3.1's aim of showing less bare paint.
- major: Fur coat – rear panel: In-game, the rear doors are largely bare brown paint, with fur only around the edges and under the window. The back of the van barely reads as furry.
- minor: Fur locks – overall look: Individual locks render as flat, sharp-edged faceted shards with dark outlines, like shingles or pine-cone scales, rather than soft, flowing shag. This is most noticeable on the hood and roof edge in-game.
- minor: Fur coverage – lower body: The locks stop well above the sills and around the wheel arches, leaving a clean bare band along the bottom of both sides that looks like a coverage cutoff.
- minor: Ears: The ears now sit on the body, but each hangs flat over the cab door window. From the side it reads as a brown panel or door cover rather than a floppy ear, and it hides the cab window.
- minor: Roof edge locks: Locks along the roof perimeter fan straight outward like a thatch fringe, giving a spiky silhouette rather than a draped coat.

**Gemini** (gemini-3.8-flash): ready, 8/10. Ready for release. Version 3.1 successfully resolves previous issues: the tail is now properly rooted onto the rear roof edge, the ear bases are cleanly anchored, and the overall fur density is significantly improved. Alignment, wheels, and novelty cartoon elements look cohesive in-game.
- minor: side cargo door fur trimming: The fur trim around the central side door handle leaves an excessively large, jagged triangular gap exposing bare body paint above the handle.
- minor: ears: The fur locks on the outer/rear surfaces of the floppy ears are sparsely placed onto flat brown geometry rather than forming a continuous coat.

**OpenAI** (gpt-4.1): ready, 9/10. This model is a strong match for the intended shaggy dog van, with dense, well-placed fur, all novelty features (ears, nose, tongue, tail) correctly positioned and integrated. The fur is now dense enough to cover the body well, and the new door handles and glass look polished. No visible geometry, placement, or texture issues. Ready for release.

