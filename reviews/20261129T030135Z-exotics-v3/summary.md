# Release review: Claude, Gemini and OpenAI

2026-11-29T03:03:53.581Z

| Model | Claude | Gemini | OpenAI | Result |
|---|---|---|---|---|
| American Mid-Engine GT (C8-style) v3 | fix first, 5/10 | fix first, 3/10 | no answer (HTTP 429: You have no credits remaining. Add credits to continue using the API at https://platform.openai.com/settings/organization/billing/.) | incomplete |
| Split-Window Sting Coupe ('63 Corvette-style) v3 | app error 502 | | | |
| Twin-Turbo Berlinetta (F40-style) v3 | app error 502 | | | |
| Italian V8 Berlinetta (458-style) v3 | fix first, 5/10 | fix first, 5/10 | no answer (HTTP 429 credit_balance_exhausted: You have no credits remaining. Add credits to continue using the API at https://platform.openai.com/settings/organization/billing/.) | incomplete |
| Jaguar C-X75 concept (2010) v3 | fix first, 5/10 | fix first, 3/10 | no answer (HTTP 429 credit_balance_exhausted: You have no credits remaining. Add credits to continue using the API at https://platform.openai.com/settings/organization/billing/.) | incomplete |
| Ford GT90 concept (1995) v3 | ready, 7/10 | fix first, 4/10 | no answer (HTTP 429 credit_balance_exhausted: You have no credits remaining. Add credits to continue using the API at https://platform.openai.com/settings/organization/billing/.) | incomplete |
| Lancia Stratos Zero concept (1970) v3 | fix first, 5/10 | fix first, 4/10 | no answer (HTTP 429 credit_balance_exhausted: You have no credits remaining. Add credits to continue using the API at https://platform.openai.com/settings/organization/billing/.) | incomplete |

### American Mid-Engine GT (C8-style) v3 (`exo_c8`)

Pictures: exo_c8_v3_thumb.jpg, exo_c8_v3_views.jpg

**Claude** (claude-opus-5-5): fix first, 5/10. The paint, wheels, wheel-arch fit and big side intake are good, and the car is close. Before release, fix the diffuser plates hanging below the tail and the odd lump on the roof. Ideally also mount the mirrors properly and sharpen the body to read more like a C8.
- major: Diffuser / rear underbody: The 'tucked' diffuser still shows as dark slatted plates hanging below and behind the rear bumper. They are clearly visible as loose-looking fins in the rear 3/4 view and as a low dark slab poking out behind the rear wheel in the side view, nearly at ground level.
- major: Roof / cabin top (top view): A rounded, blobby dark-red mound sits over the left half of the cabin in the top view. It breaks the roof symmetry and looks like a stray or malformed mesh.
- minor: Mirrors: The mirrors are small orange-red boxes on thin stalks planted on the front fender tops, well ahead of the A-pillars. In the front and thumbnail views they look tacked on or floating rather than attached to the door or pillar.
- minor: Roof edge trim: A thin silver strip runs along the roof edge and overhangs past the rear deck in the side view, looking like a separate loose sliver.
- minor: Rear deck / rear glass: In the straight rear view the roof and engine cover read as two separate shapes with background showing between them. Either the rear glass or buttress is see-through, or there is a gap that should be closed.
- minor: Overall body styling: The surfaces are soft and rounded, with a long flat roof, a rounded nose and chevron tail lamps. The sharp creases, angular lamps and stacked quad-exhaust character of a C8 are largely missing, so the car does not strongly read as the intended Corvette look-alike.
- minor: Front lower intakes / grille: The egg-crate mesh reads as a flat dark band with small teeth rather than real depth, which looks slightly unfinished up close.

**Gemini** (gemini-3.8-flash): fix first, 3/10. Cannot be released. A major hierarchy/export error has left a detached roof piece floating above the car in the rear view. Furthermore, the headlights, side intake recesses, and hood surfacing are crude and miss the sharp, aggressive character of a modern C8-style GT.
- major: Roof / rear canopy: In the rear orthographic render, an entire duplicate roof/canopy panel is floating completely detached in mid-air above the rear deck.
- major: Side air intakes: The mid-engine side air intakes are crude, sharply recessed geometric cutouts with flat dark backing rather than properly sculpted, aerodynamic ducts.
- major: Headlights: The headlight assemblies are bulging, blobby chrome-rimmed pods awkwardly draped over the fender creases, looking melted rather than integrated modern light clusters.
- minor: Front hood and nose: The front hood features an odd square panel shutline with two flat rectangular black patches that lack depth, bevels, or modeled ducting.
- minor: Body surfacing: Reflections across the door panels, front fenders, and nose show wavy, uneven topology and pinched surface normals.
- minor: Rear fascia and taillights: The rear end is excessively flat and slab-sided, with taillights reduced to basic stacked illuminated strips and an unrefined lower black valence with generic exhaust tips.

**OpenAI**: no answer (HTTP 429: You have no credits remaining. Add credits to continue using the API at https://platform.openai.com/settings/organization/billing/.)

### Italian V8 Berlinetta (458-style) v3 (`exo_f458`)

Pictures: exo_f458_v3_thumb.jpg, exo_f458_v3_views.jpg

**Claude** (claude-opus-5-5): fix first, 5/10. The body is clean and the wheels sit well in their arches with dark tubs, so the base model is solid. The front grille pattern looks like jagged teeth, the diffuser pieces still hang visibly below the tail, and the slit headlights and blocky rear stop it reading as a 458. Fix the grille mesh, tuck the diffuser fully under the tail and rework the headlights and rear fascia before release.
- major: Front grille mesh: The lower grille shows a sawtooth/zig-zag pattern that reads as jagged teeth or a crumpled panel, not the egg-crate mesh the v3 brief asks for. It is very visible in the front and 3/4 views.
- major: Rear diffuser / underbody: Dark diffuser fins and underbody pieces hang below and behind the rear bumper. They show clearly in the rear 3/4 and side views (black slats under the tail), so the diffuser is not tucked under the tail as v3 intended and looks loose.
- major: Headlights: The headlights are small slashes set inboard on the hood surface with separate vertical lamps below. A 458 has long swept headlights sitting at the fender tops, so the front face loses the intended identity.
- minor: Rear fascia: A large flat black rectangular panel takes up most of the rear, with single round lamps and three exhaust tips in a triangle. It looks blocky and dated rather than like a 458 diffuser and lamp layout.
- minor: Mirrors: The mirror heads are orange-red blocks that read like marker lamps from the front. From the rear they show white/clear faces, so they look unfinished.
- minor: Nose / hood surface: The nose is rounded and bulbous, with faint uneven shading and creases across the hood. It lacks the crisp, low, pointed 458 front.
- minor: Engine cover: The two louvred vents and the raised rectangular panel on the rear deck look boxy and stuck on rather than blended into the body.
- minor: Rear spoiler: No visible rear lip or spoiler, although the brief lists a wing or spoiler as a separate part.

**Gemini** (gemini-3.8-flash): fix first, 5/10. While the basic mid-engine sports car silhouette and wheel placement are acceptable, the model suffers from distorted front grille geometry, tiny placeholder-quality side mirrors, and noticeable surface pinching along the body sides that prevent it from being release-ready.
- major: Front lower grille: The vertical slats inside the central intake are lumpy, warped, and unevenly modeled rather than clean and uniform.
- major: Side mirrors: Mirrors are undersized, primitive blocky rectangles mounted on thin flat stalks, appearing placeholder and unfinished.
- major: Door / Side flanks: Pronounced surface waviness and pinching along the doors and rear fenders, accompanied by a crude, unrefined rectangular side scoop.
- minor: Headlights: Light clusters are sharply faceted, flat angular cutouts lacking realistic lenses or depth.
- minor: Engine cover and rear deck: The raised black intake scoops on the rear deck and flat rear glass treatment look heavy, unblended, and low-detail.

**OpenAI**: no answer (HTTP 429 credit_balance_exhausted: You have no credits remaining. Add credits to continue using the API at https://platform.openai.com/settings/organization/billing/.)

### Jaguar C-X75 concept (2010) v3 (`exo_cx75`)

Pictures: exo_cx75_v3_thumb.jpg, exo_cx75_v3_views.jpg

**Claude** (claude-opus-5-5): fix first, 5/10. The overall silhouette, cabin, rear lamps and engine-cover vents are on track, and the wheels sit properly in their arches from the side. However, the tyres poke out past the body in the front view, and the diffuser and undertray still hang visibly below the tail, which are the exact problems v3 was meant to fix. Tighten the track width or widen the arches, tuck the diffuser up under the tail, and refine the bulbous nose and bonnet shut line before release.
- major: Wheels / tyres vs body width: In the front view, tall dark tyre slabs stick out beyond the body sides on both left and right, well outside the fender outline. The body does not cover the wheels, which was a stated v2/v3 goal.
- major: Rear diffuser / undertray: In the rear three-quarter and side views, dark diffuser strakes and an undertray slab hang down below the tail and reach the ground. They read as loose plates rather than being tucked under the tail as v3 intended.
- minor: Rear wheel area (rear view): Small yellow/orange pieces (likely brake calipers) are visible poking out at the extreme sides of the rear view, outside the bodywork.
- major: Front bonnet / nose: The bonnet is a single swollen dome with a long dark shut line that converges to a point. It reads like a crack, and the nose looks bulbous rather than the C-X75's low, sharp front. The surface also shows slight waviness around the front arches.
- minor: Front lower intakes / grille: The egg-crate grille and side intakes render as flat dark boxes with chunky slots. The front lower edge looks blocky and unfinished compared with the smooth bodywork.
- minor: Mirrors: The small white stubs sitting on top of the front fenders near the cowl look like stray posts rather than the C-X75's slim door-mounted mirrors.
- minor: Side intake behind door: The louvred side intake is a hard-edged dark rectangle pasted onto the flank. It does not blend into the sculpted side scallop of the real car.

**Gemini** (gemini-3.8-flash): fix first, 3/10. This revision does not capture the flowing, aerodynamic proportions or signature styling cues of the 2010 Jaguar C-X75. The pontoon front fenders, missing signature grille, blocky greenhouse, and crude side intakes require a substantial rebuild.
- major: front fascia and grille: Completely misses the iconic oval Jaguar grille and sculpted nose of the C-X75, featuring instead an awkward lower mouth with vertical teeth and a flattened front hood.
- major: front fenders: Exaggerated, bulbous pontoon-style fenders rise far too high above the hood and windshield base, completely throwing off the front silhouette.
- major: greenhouse / roofline: The canopy is blocky, flat-sided, and tall with angular A-pillars and mismatched window cutouts rather than the sleek, continuous teardrop canopy of the C-X75.
- major: side air intakes: The organic, flowing turbine intakes of the C-X75 behind the doors are replaced by generic, crude rectangular recessed slots.
- minor: wheel arches and tubs: Dark wheel well liners/tubs stick out awkwardly around the arches, creating stepped and disjointed cutouts around the wheels.
- major: rear deck and louvers: The rear decklid has two harsh rectangular slatted vents and a flat truncated tail rather than the tapered, elegant aero profile of the real concept.

**OpenAI**: no answer (HTTP 429 credit_balance_exhausted: You have no credits remaining. Add credits to continue using the API at https://platform.openai.com/settings/organization/billing/.)

### Ford GT90 concept (1995) v3 (`exo_gt90`)

Pictures: exo_gt90_v3_thumb.jpg, exo_gt90_v3_views.jpg

**Claude** (claude-opus-5-5): ready, 7/10. This v3 is a convincing GT90. The v2 issues look fixed: the body covers the wheels, the arches clear the tyres, the wheel wells are dark and the grille has a mesh. The wheels sit properly in their arches and on the ground. The few remaining issues are small polish items: the side intake frames, diffuser fins hanging a little low, thin tail lamps and slight waviness on the rear haunches. None of them block release.
- minor: Side intakes behind the doors: The dark intake panels sit inside a white frame whose rear edge appears to stand slightly proud of the body side, like a bolted-on plate rather than a recess. It is most visible in the rear three-quarter view.
- minor: Rear diffuser fins: The fins hang visibly below the rear bumper line, close to the ground, in the rear three-quarter view. They read as loose strips rather than a diffuser tucked under the tail.
- minor: Tail lamps: The red lamp strips are very thin and small for the width of the tail, so the rear looks plain and hard to read at racing distance.
- minor: Rear haunch surfaces (top view): There is some slightly uneven, wavy shading over the rear fenders where the surface should be crisp flat New Edge planes.
- minor: Brake calipers: Calipers are barely visible behind the spokes in any view. Consider a coloured or brighter finish so the named part actually shows.

**Gemini** (gemini-3.8-flash): fix first, 4/10. Not ready for release. The model suffers from severe mesh issues around the wheel openings, mismatched mirror placement, and misses key defining visual traits of the Ford GT90 such as the triangular exhaust cluster and continuous glass dome canopy.
- major: side mirrors: Severe placement asymmetry: the left mirror is mounted near the A-pillar base, while the right mirror is awkwardly perched on top of the front fender cowl on a vertical stalk.
- major: exhaust tips and rear fascia: The exhaust pipes are arranged in a generic 2x2 square cluster inside a rectangular recess, missing the GT90's signature central quad exhaust configured inside a triangular ceramic heat shield.
- major: front and rear wheel arches: Fender cutouts are jagged and faceted with sharp, unnatural polygon folds and overhangs that do not follow clean wheel radii.
- minor: greenhouse / canopy: The GT90 is iconic for its continuous one-piece glass bubble canopy, but here it is broken into conventional flat facets, thick pillars, and separate flat window frames.
- minor: rear taillights: The taillights are simplified into straight horizontal red bars rather than capturing the concept's distinct angular New Edge rear styling.

**OpenAI**: no answer (HTTP 429 credit_balance_exhausted: You have no credits remaining. Add credits to continue using the API at https://platform.openai.com/settings/organization/billing/.)

### Lancia Stratos Zero concept (1970) v3 (`exo_stratos0`)

Pictures: exo_stratos0_v3_thumb.jpg, exo_stratos0_v3_views.jpg

**Claude** (claude-opus-5-5): fix first, 5/10. Proportions and the main features (louvred deck, strip lamps, windshield entry, tucked diffuser) are in place, and the wheels sit well in their arches. The blocking problem is the dark wheel-tub geometry bleeding through the outer fender skin as olive patches, which must be fixed before release. Sharpening the body planes and nose and adding the real round-lamp tail bar would make it read much more like the actual Stratos Zero.
- major: Wheel-well tubs / fender sides: Flat olive-brown patches show on the outer body skin behind and around the front wheels and at the front corners, clearly visible in the thumbnail, the front 3/4 view and as dark wedges in the front view. The new dark wheel-well tub geometry is poking through or z-fighting with the red body shell in
- minor: Overall body form: The real Stratos Zero has crisp flat planes and a sharp, knife-like nose. Here the shoulders and fender tops are puffy and rounded, and the nose is blunt and bulbous, especially in the front view, so it loses the defining origami wedge character.
- minor: Rear view / cabin: In the straight rear view, bright background shows through a wide band between the roof and the tail deck, so the roof reads as a separate floating wing. Check that this is only see-through glass and not an open gap in the shell.
- minor: Rear lamps: The rear uses two plain chrome strips. The real car's distinctive full-width band of small round tail lamps is missing, which makes the tail look generic.
- minor: Front lamp strips: In the top view, the chrome lamp strips wrap around the front corners onto the fender sides, against the v2 brief to keep lamps and trim off the fender sides.
- minor: Mirrors: No mirrors are visible, although they are listed as a separate named part.

**Gemini** (gemini-3.8-flash): fix first, 4/10. The model captures the extreme wedge profile of the Stratos Zero, but rogue floating construction curves/splines were left visible in the scene, the rear engine louvers poke awkwardly out of the deck in profile, and the cabin lacks a rear bulkhead, creating a glaring hollow see-through gap in the rear view.
- major: bodywork / fenders: Stray guide curves or wireframe edges are floating in mid-air above the front fenders, above the rear deck, and hovering outside the rear fender silhouettes in both side and rear orthographic views.
- major: cabin / rear bulkhead: In the rear orthographic view, there is a massive see-through void beneath the canopy roof revealing the background, showing that the rear cabin wall / engine bulkhead is completely missing or unclosed.
- major: rear engine louvers: In side profile, the engine deck louvers poke jaggedly above the bodyline like a row of saw-teeth instead of sitting recessed or flush with the rear deck surface.
- minor: front wheel arches and wheels: Front wheels look undersized for the cavernous wheel openings, leaving unnatural empty voids in front of and behind the tires.
- minor: front light strips: The chrome/lens strip along the nose is lumpy and faceted rather than a crisp, flush continuous light bar.

**OpenAI**: no answer (HTTP 429 credit_balance_exhausted: You have no credits remaining. Add credits to continue using the API at https://platform.openai.com/settings/organization/billing/.)
