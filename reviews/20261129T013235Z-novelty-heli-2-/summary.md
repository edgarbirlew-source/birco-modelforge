# Release review: Claude, Gemini and OpenAI

2026-11-29T01:36:47.644Z

| Model | Claude | Gemini | OpenAI | Result |
|---|---|---|---|---|
| Groovy Van v3 | fix first, 6/10 | fix first, 5/10 | no answer (HTTP 429: You have no credits remaining. Add credits to continue using the API at https://platform.openai.com/settings/organization/billing/.) | incomplete |
| Shaggy Dog Van v3 | fix first, 5/10 | fix first, 6/10 | no answer (HTTP 429: You have no credits remaining. Add credits to continue using the API at https://platform.openai.com/settings/organization/billing/.) | incomplete |
| Hot Dog Car v3 | ready, 8/10 | ready, 9/10 | no answer (HTTP 429: You have no credits remaining. Add credits to continue using the API at https://platform.openai.com/settings/organization/billing/.) | incomplete |
| Stone Age Roller v3 | ready, 8/10 | fix first, 4/10 | no answer (HTTP 429: You have no credits remaining. Add credits to continue using the API at https://platform.openai.com/settings/organization/billing/.) | incomplete |
| Gunship Helicopter v3 | fix first, 6/10 | fix first, 4/10 | no answer (HTTP 429: You have no credits remaining. Add credits to continue using the API at https://platform.openai.com/settings/organization/billing/.) | incomplete |

### Groovy Van v3 (`ccc_groovy_van`)

Pictures: ccc_groovy_van_v3.jpg, extra ingame_front34.jpg, extra ingame_rear34.jpg, extra ingame_side.jpg

**Claude** (claude-opus-5-5): fix first, 6/10. The van's shape, chrome details, flowers, wheels and accessories are charming and on-brief, and the studio render looks close to finished. In game, though, the rear doors come out navy blue instead of teal and green, and the glass turns opaque so the modelled cab interior is lost. Fix those material problems, plus the ragged green/teal edge at the cab and the low front wheel, before release.
- major: Rear twin doors / rear panel: In game the whole rear face renders dark navy blue, unlike the teal-and-green rear in the studio render. The two-tone body and the orange stripe stop dead at the rear corners, so the rear doors look like they are on the wrong material or paint slot.
- major: Cab and side glass: In game the windscreen and cab windows render as opaque reflective blue, so the see-through cab with seats and dash shown in the studio render cannot be seen at all. The glass material or transparency does not survive the in-game shader.
- minor: Belt crease at A-pillar / cab door: Behind the mirror, where the green upper body meets the teal, the edge is ragged and streaky, with green brush-like bleeding into the teal. It is not the hard, clean crease the brief asks for (clearly visible in ingame_front34 and ingame_side).
- minor: Front wheel arch: The front tyre sits noticeably lower in its arch than the rear tyre, leaving a large black void above it. The front wheel looks under-filled and uneven compared with the rear.
- minor: Curb-side cargo door: A stray horizontal outline line runs across the middle of the cargo door, through the flower to the lower handle. It makes the door read as two panels or a seam artefact rather than one closed door outline.
- minor: Nose paint: The front fascia and hood read as a much brighter, almost neon cyan than the teal body sides. The colour step at the front corners looks like a material mismatch rather than lighting.

**Gemini** (gemini-3.8-flash): fix first, 5/10. The groovy van nails the intended cartoon vibe and proportions, but it needs topology fixes on the crumpled cowl, correction of the front wheel arch skirt, cleanup of the cargo door handles, and fixed UV/paint alignment before release.
- major: Front cowl / A-pillar base: Severe mesh pinching and non-planar topology crumpling where the hood, front fender, and A-pillar meet, resulting in deep shading dents and distorted reflections.
- major: Front wheel arch: The front wheel arch has an oversized black spat/skirt hanging down that obscures the upper half of the wheel, creating a mismatched silhouette compared to the open rear arch.
- major: Beltline paint / UV mapping: The orange beltline stripe ends abruptly on the front fender with jagged green texture bleeding across the cowl; the stripe is also entirely missing in the neutral 3/4 studio renders.
- minor: Side cargo door: The single curb-side cargo door features two separate door handles placed on opposite sides of the same panel without a dividing split seam.
- minor: Flower decorations: Several 3D flower meshes are placed directly across functional door shutlines and over the lower rub strip rather than sitting cleanly on individual body panels.

**OpenAI**: no answer (HTTP 429: You have no credits remaining. Add credits to continue using the API at https://platform.openai.com/settings/organization/billing/.)

### Shaggy Dog Van v3 (`ccc_shaggy_dog`)

Pictures: ccc_shaggy_dog_v3.jpg, extra ingame_front34.jpg, extra ingame_rear34.jpg, extra ingame_side.jpg

**Claude** (claude-opus-5-5): fix first, 5/10. The novelty idea works: the nose, tongue, headlamp eyes, chrome wheels and new door handles all look good, and the wheels sit correctly. The fur coat is the hero feature, though, and in game it is too sparse and too spiky, leaving lots of bare orange paint so the van looks mangy rather than shaggy. Make the coat denser with softer lock shapes, rework the ears so they hang, and check the windscreen tint before release.
- major: Fur coat (whole body, especially lower doors, sills, front corners and rear door: The locks are spread too thinly. Large areas of bare base paint show between the clumps in every in-game view, so the van looks patchy and half-covered. The lower body band and sills are almost bare.
- major: Fur locks (shape and shading): Each lock is a flat, pointed diamond card with a dark outline. In game they read as hard scales or pinecone shards rather than soft shag. The three tan tones are too close together, so they turn to noise against the orange paint.
- minor: Ears (both sides, at the A-pillars): The ears lie flat and upright against the A-pillar and front door like a stuck-on brown panel. They partly cover the cab side window and do not read as floppy ears hanging from the head.
- minor: Windscreen / cab glass: The spec calls for a see-through cab, and the studio render shows the seats. In game the windscreen reads as opaque reflective blue, so the privacy tint seems to have been applied to the windscreen as well.
- minor: Nose / nostrils: In game the nose is a glossy black blob with no visible nostril detail, despite the v3 fix that lifted the nostrils off pure black.
- minor: Tail: The tail hangs over the top corner of the rear window rather than coming from a clear root, so it looks a little stuck on.

**Gemini** (gemini-3.8-flash): fix first, 6/10. A fun and instantly recognizable novelty design with good proportions, well-fitted wheels, and charming facial details. However, it needs a fix before release because the tail clips directly into the rear window glass right in the player's primary chase-camera view.
- major: tail / rear window: The base of the tail intersects and clips directly through the upper frame and glass of the rear window instead of mounting to the roof or rear body panel above it, which is prominently visible from the racing chase camera.
- minor: left side door handles: There are redundant/misplaced door handles along the driver's side wall with fur clumps clipping through them, and no corresponding door shut lines.
- minor: fur mesh / styling: Fur clumps are modeled as rigid faceted shingles/flakes rather than soft locks, giving the van a pinecone or thatched-roof appearance exacerbated by harsh silhouette lines in-game.

**OpenAI**: no answer (HTTP 429: You have no credits remaining. Add credits to continue using the API at https://platform.openai.com/settings/organization/billing/.)

### Hot Dog Car v3 (`ccc_hot_dog`)

Pictures: ccc_hot_dog_v3.jpg, extra ingame_front34.jpg, extra ingame_rear34.jpg, extra ingame_side.jpg

**Claude** (claude-opus-5-5): ready, 8/10. The hot dog car looks polished and on-brand: smooth surfaces, centred wheels sitting on the ground, a well-seated sausage, and all the listed parts present, including the new mirrors, handles and turn lamps. The main thing worth tidying is the small dark piece poking out under the sausage nose. It is also worth checking why the glass reads as opaque blue in game. Neither blocks release.
- minor: Sausage nose / bun hood junction: A small dark blue-grey flat piece sticks out from under the sausage nose onto the bun hood. It is visible in the studio front 3/4 view and the in-game front 3/4 view, and looks like cabin or windshield geometry poking through below the sausage.
- minor: Windshield and side windows (in game): The studio render shows see-through glass with the cabin inside, but in game the windows read as solid glossy blue panels and the interior is not visible from normal angles. This is likely a game-shader or glass-opacity mismatch.
- minor: Sausage tied ends: The tied ends show only as small red nubs at the nose and tail. They are easy to miss and don't clearly read as tied casing ends.

**Gemini** (gemini-3.8-flash): ready, 9/10. High-quality model that cleanly captures the classic promotional hot dog vehicle aesthetic. Mesh topology is smooth, proportions fit the cartoon racing style, wheels sit well in the arches, and all new v3 features (detailed mirrors, door hardware, and lighting assemblies) are well integrated.
- minor: windows: In-game glass shader appears heavily opaque/reflective, obscuring the interior modeled cabin visible in the preview render.

**OpenAI**: no answer (HTTP 429: You have no credits remaining. Add credits to continue using the API at https://platform.openai.com/settings/organization/billing/.)

### Stone Age Roller v3 (`ccc_stone_roller`)

Pictures: ccc_stone_roller_v3.jpg, extra ingame_front34.jpg, extra ingame_rear34.jpg, extra ingame_side.jpg

**Claude** (claude-opus-5-5): ready, 8/10. The model is solid: the canopy now hangs smoothly with even scallops, the poles meet the roof and frame, and the rollers sit on the ground and are centred under the log chassis. There are no floating parts, holes or flickering overlaps. The only notes are cosmetic: the stone reads very dark in-game, and a few faceted round parts could be smoother. It is fine to ship as is.
- minor: Stone bench, seat back and rollers (in-game): Under the game lighting the stone parts read as near-black and murky rather than stone grey. The seat back in particular becomes a dark featureless box, so the stone-age material is lost compared with the studio render.
- minor: Rollers (side silhouette): The roller rims show visible polygon flats on their outline in the side view, which slightly undercuts the otherwise smooth look.
- minor: Seat back: The seat back is a plain rectangular block with a hard silhouette, plainer than the rest of the hand-crafted detailing.
- minor: Steering ring and log end caps: Both are clearly octagonal. This reads as stylised but is a little low-poly next to the smoothed canopy.

**Gemini** (gemini-3.8-flash): fix first, 4/10. The model has two major visual bugs that must be corrected before release: a prominent untextured white mesh block clipping through the front roller, and corrupted geometry/UV stretching on the side of the seat cushion.
- major: front roller: A large, bright white untextured faceted plate or stray mesh element protrudes from the bottom-front of the roller drum, clearly visible against the dark tread and road surface.
- major: seat cushion: Stray vertices or severe UV texture stretching create jagged white horizontal spikes and streaks extending out from the side of the seat bench into open air over the rear wheel.
- minor: chassis side log: There is a conspicuous black triangular artifact (inverted polygon or texture mapping glitch) on the side log just forward of the rear upright post.
- minor: rear roller and seat intersection: The stone seat bench penetrates deeply into the rotating cylinder of the rear roller with no clearance or wheel well casing.
- minor: rear axle stub: The lower log end cap and rope wrapping below the main chassis rail appear disconnected and float in mid-air alongside the rear wheel.

**OpenAI**: no answer (HTTP 429: You have no credits remaining. Add credits to continue using the API at https://platform.openai.com/settings/organization/billing/.)

### Gunship Helicopter v3 (`ccc_air_heli`)

Pictures: ccc_air_heli_v3.jpg, extra game_copy_4views.jpg

**Claude** (claude-opus-5-5): fix first, 6/10. The airframe, proportions, skids, rocket pods, gun and see-through tandem canopy with seats all look solid, and nothing is floating or broken. However, the white blade tips are missing, and the door seams, panels and rivets that justify v3 are not readable, so it looks little different from the plain version. Add the blade tips and make the panel lines read before release.
- major: Main rotor blades: The blades are a uniform grey from root to tip. The specified white blade tips are not visible in any view.
- major: Fuselage flanks, engine deck and tail boom: The door shut lines, hinges, access panels and rivet rings that are the point of v3 are barely or not at all readable at this distance. The flanks look almost as plain as the game copy, apart from a light trim stripe.
- minor: Tail rotor: The tail rotor is very small and thin and hard to make out against the fin. Its hub, pitch links and gearbox fairing cannot be confirmed.
- minor: Wire-strike cutters and antennas: The cutters above the canopy and under the chin, and most antennas, are not clearly visible. They may be missing or too small to read.
- minor: Paint: The olive paint looks slightly muddy and flat, with little clear-coat sheen. The green formation lights are visible, but no red beacons are clearly visible.
- minor: Game copy (game_copy_4views): The canopy renders mostly dark and opaque in the side and top views, and the cockpit interior is only visible from the rear three-quarter view. The panel details are not visible on the lighter copy.

**Gemini** (gemini-3.8-flash): fix first, 4/10. While the cockpit interior, canopy transparency, and chin turret show good detail improvements, the model cannot be released with the entire port wing and rocket pod missing, an incorrectly oriented tail rotor, and mismatched rotor blade tip textures.
- major: port stub wing and weapon pod: The entire left (port) stub wing, pylon, and rocket pod are missing from the model, leaving the helicopter completely asymmetrical and missing half its primary ordnance.
- major: tail rotor assembly: The tail rotor is incorrectly modeled or oriented; instead of a vertical anti-torque rotor with hub, pitch links, and blades parallel to the vertical fin, there is an awkward horizontal bar/blade protruding sideways.
- minor: main rotor blades: Three of the four main rotor blades have white painted tips, but the forward-facing blade is missing its white tip marking, resulting in inconsistent texture mapping across the rotor disc.
- minor: rocket pod: The rocket pod lacks modeled tube mouths or launch openings as described in the specification, appearing as a plain capped cylinder.
- minor: wire-strike cutters: Wire-strike protection cutters requested above the canopy and under the chin are absent.

**OpenAI**: no answer (HTTP 429: You have no credits remaining. Add credits to continue using the API at https://platform.openai.com/settings/organization/billing/.)
