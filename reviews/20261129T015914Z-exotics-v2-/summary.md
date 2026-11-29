# Release review: Claude, Gemini and OpenAI

2026-11-29T02:01:33.530Z

| Model | Claude | Gemini | OpenAI | Result |
|---|---|---|---|---|
| American Mid-Engine GT (C8-style) v2 | fix first, 5/10 | fix first, 4/10 | no answer (HTTP 429: You have no credits remaining. Add credits to continue using the API at https://platform.openai.com/settings/organization/billing/.) | incomplete |
| Split-Window Sting Coupe ('63 Corvette-style) v2 | fix first, 6/10 | fix first, 5/10 | no answer (HTTP 429: You have no credits remaining. Add credits to continue using the API at https://platform.openai.com/settings/organization/billing/.) | incomplete |
| Twin-Turbo Berlinetta (F40-style) v2 | fix first, 6/10 | ready, 8/10 | no answer (HTTP 429: You have no credits remaining. Add credits to continue using the API at https://platform.openai.com/settings/organization/billing/.) | incomplete |
| Italian V8 Berlinetta (458-style) v2 | fix first, 5/10 | fix first, 5/10 | no answer (HTTP 429: You have no credits remaining. Add credits to continue using the API at https://platform.openai.com/settings/organization/billing/.) | incomplete |
| Jaguar C-X75 concept (2010) v2 | fix first, 4/10 | fix first, 3/10 | no answer (HTTP 429: You have no credits remaining. Add credits to continue using the API at https://platform.openai.com/settings/organization/billing/.) | incomplete |
| Ford GT90 concept (1995) v2 | fix first, 5/10 | fix first, 3/10 | no answer (HTTP 429: You have no credits remaining. Add credits to continue using the API at https://platform.openai.com/settings/organization/billing/.) | incomplete |
| Lancia Stratos Zero concept (1970) v2 | fix first, 5/10 | fix first, 3/10 | no answer (HTTP 429: You have no credits remaining. Add credits to continue using the API at https://platform.openai.com/settings/organization/billing/.) | incomplete |

### American Mid-Engine GT (C8-style) v2 (`exo_c8`)

Pictures: exo_c8_v2_thumb.jpg, exo_c8_v2_views.jpg

**Claude** (claude-opus-5-5): fix first, 5/10. The model is tidy: the wheels sit well in their arches, the glass and frames are clean and the surfaces are smooth. However, it does not read as a C8 Corvette, it has no spoiler, and the rear diffuser protrudes as a loose-looking slab. Rework the nose, rear haunches and tail lamps toward the C8 shape, add the ducktail, tuck in the diffuser and deepen the paint red before release.
- major: Rear diffuser / undertray: The black diffuser strakes stick out below and behind the rear bumper as a separate slab, clearly visible poking past the body in the rear three-quarter and side views. It reads as a loose piece rather than part of the bumper, despite the v2 note asking for a smaller diffuser.
- major: Overall silhouette / C8 identity: The car lacks the C8's defining features: no sharp angular headlamps, no pinched nose, no tall rear haunches, no buttress cab-forward rear glass, no ducktail spoiler and no stacked angular tail lamps. The rear is a flat box deck with a Testarossa-like rectangular louvre panel.
- major: Rear wing / spoiler: No spoiler or ducktail is visible, although a wing or spoiler is listed as a required named part.
- minor: Hood vents near headlights: The two small dark vents beside the headlamps look stuck on and awkwardly placed on the hood corners, and they cut into the lamp area.
- minor: Mirrors: The mirrors sit far forward on thin stalks at the fender and A-pillar corner, sticking out wide like add-ons. A C8 has door-mounted mirrors.
- minor: Front lower intakes: The lower fascia openings are flat, muddy grey-brown panels with no visible grille mesh or depth, so they look unfinished.
- minor: Side intake: The door-to-quarter intake is a flat dark polygon with little visible depth or inner surface. It reads as a decal rather than an opening.
- minor: Paint colour: In the thumbnail and several views the body reads as washed-out salmon or pink rather than a saturated Torch red.
- minor: Tail lamps: The tail lamps are small thin strips set on a plain rear face. They do not match the C8's large angular light clusters, and the rear looks sparse.

**Gemini** (gemini-3.8-flash): fix first, 4/10. While v2 makes progress on wheel fitment and stance, the model suffers from severe topological issues—particularly the deformed pinched roofline in top view, flat unconvincing side scoops, and crude detailing on the lights, mirrors, and front grilles.
- major: Roof and greenhouse: The top view reveals extreme, unnatural inward pinching of the canopy and rear glasshouse, creating an awkward hourglass distortion rather than a clean automotive roofline.
- major: Side air intakes: The door-to-quarter intake is modelled as a flat, harsh recess without proper scoop volume, duct curvature, or mesh grille depth.
- major: Headlights: The headlamp assemblies are strange chrome-rimmed pods that sit awkwardly on top of the front fenders rather than integrating cleanly into the bodywork.
- minor: Wing mirrors: The mirrors are tiny, primitive rectangular blocks mounted on spindly perpendicular pegs with no aerodynamic shaping or mirror glass definition.
- minor: Front bumper intakes: The lower air dam and corner intakes are flat, faceted inserts that lack depth, bevels, and proper grille texturing.
- minor: Body paint shader: The default paint reads as a desaturated salmon-pink rather than the intended vibrant Torch Red.
- minor: Rear fascia and exhaust: The rear bumper is dominated by a flat, slatted black trapezoid with four tiny exhaust tips placed awkwardly inside, looking primitive compared to the rest of the car.

**OpenAI**: no answer (HTTP 429: You have no credits remaining. Add credits to continue using the API at https://platform.openai.com/settings/organization/billing/.)

### Split-Window Sting Coupe ('63 Corvette-style) v2 (`exo_c2`)

Pictures: exo_c2_v2_thumb.jpg, exo_c2_v2_views.jpg

**Claude** (claude-opus-5-5): fix first, 6/10. The model is tidy and game-ready technically: the wheels sit well in their arches, the glass and split rear window are clean, and the tail lamps and vents are good. However, the nose and fender shapes do not read as a '63 Sting Ray, and the brief's peaked fenders and character crease are not really there. Reshape the nose into a pointed edge with flat headlamp pods, add the beltline crease, smooth the lumps around the nose, and fix the hanging part under the rear before release.
- major: Nose / front fenders: The front is rounded and bulbous, with soft headlamp humps and a recessed low grille. It is missing the sharp, pointed, knife-edged Sting Ray nose with flat rotating headlamp pods, so the car's identity is lost from the front and front 3/4 views.
- major: Body sides: There is no wraparound beltline crease running around the body. The fenders are smooth bulges rather than the long peaked fender lines the v2 brief asks for.
- minor: Nose surface around headlamp pods: Uneven, lumpy shading and pinched creases appear where the fender tops blend into the nose and bumper, visible in the thumbnail and the front 3/4 view.
- minor: Front hood panel: In the front view, a rectangular panel outline near the windscreen base and across the nose looks like a stray shut line that does not follow the body form.
- minor: Rear valance: A small round part hangs below the centre of the rear bumper in the rear and rear 3/4 views. It looks loose or detached rather than like an integrated exhaust.
- minor: Front bumper / grille: The front bumper is a thin chrome strip over a shallow grille slot, with tiny round lamps at the corners. These read as generic and do not match the Sting Ray's twin bumperettes and wide grille.

**Gemini** (gemini-3.8-flash): fix first, 5/10. While the iconic '63 split-window silhouette is recognizable, the model suffers from lumpy topology and pinching across the nose, an unrefined flat rear split-window integration, crude rectangular side vents, and an overly sunken front wheel stance.
- major: nose and front fascia: Lumpy, pinched, and uneven surface topology across the nose peak, pop-up headlight covers, and lower intake surround.
- major: rear split window: The split rear glass panels and center spine are modeled with sharp, flat planar facets and recessed borders rather than flowing smoothly into the compound curves of the boat-tail roofline.
- minor: side vents: The fender vents are crude rectangular box cutouts straddling the door shut line instead of the proper vertical gill slats of the C2 design.
- minor: front wheel stance and track width: The front wheels sit excessively tucked within the wheel wells with overly narrow track width and skinny tires, appearing misaligned in the direct front view.
- minor: A-pillar and door glass: The side glass framing is thick and blocky where it meets the cowl, giving the greenhouse an unfinished appearance.

**OpenAI**: no answer (HTTP 429: You have no credits remaining. Add credits to continue using the API at https://platform.openai.com/settings/organization/billing/.)

### Twin-Turbo Berlinetta (F40-style) v2 (`exo_f40`)

Pictures: exo_f40_v2_thumb.jpg, exo_f40_v2_views.jpg

**Claude** (claude-opus-5-5): fix first, 6/10. The shape, wheels and main details work well, and the wheels now sit properly in their arches. Before release, the paint must become a true Rosso corsa red instead of pink, and the diffuser slats hanging out under the tail need to be tucked in or shortened. The muddy intake fills, the headlamp wrap and the pale wing material are small polish items.
- major: body paint: In every view, including the neutral front and top shots, the body reads as salmon or coral pink rather than the specified plain Rosso corsa red. The material colour or its saturation and value need correcting.
- major: rear diffuser: In the rear three-quarter view, the diffuser strakes stick out below and behind the black rear panel as thin grey slats that look loose and unattached. This contradicts the v2 'smaller diffuser' goal.
- minor: front bumper intakes: The three lower intakes and the splitter area are filled with a flat, muddy brown-grey instead of a dark mesh or black, so they look unfinished.
- minor: headlamps: In the side view, the headlamp unit is visible wrapping onto the nose corner and fender tip, which is the area v2 was meant to keep clear.
- minor: rear wing: In the straight-on rear view, the wing, endplates and upper deck render nearly white and washed out compared with the body, so the wing looks like a different material.
- minor: engine cover louvres / rear deck: In the side view, a bright silver strip runs along the rear deck line and looks like trim poking through the body edge rather than an intended feature.

**Gemini** (gemini-3.8-flash): ready, 8/10. Substantial improvement over v1. Wheels are properly recessed into their arches, window frames are clean, interior geometry is properly proportioned, and all signature F40 elements (wing, louvers, triple exhaust, and ducts) are cleanly resolved. Ready for integration into the game.
- minor: body paint: The default paint shader appears pale or salmon pink under studio lighting rather than rich, saturated Rosso Corsa.
- minor: door intake: The mid-door NACA duct cutout has abrupt inner edges with minimal beveling, looking somewhat stamped into the door panel.
- minor: front fascia: Nose curvature is slightly rounded and bulbous around the bumper compared to the aggressive wedge profile typical of the archetype.

**OpenAI**: no answer (HTTP 429: You have no credits remaining. Add credits to continue using the API at https://platform.openai.com/settings/organization/billing/.)

### Italian V8 Berlinetta (458-style) v2 (`exo_f458`)

Pictures: exo_f458_v2_thumb.jpg, exo_f458_v2_views.jpg

**Claude** (claude-opus-5-5): fix first, 5/10. The overall shape, wheel fitment, glass and interior are solid, and the v2 fixes for wheel coverage and window frames look good. The paint reads pink instead of Rosso Corsa, the front intakes are grey, lumpy placeholder surfaces, and the rear diffuser fins look detached, so it needs another pass before release. Tightening the front fascia and adding a rear lip would also make it read more clearly as a 458.
- major: Body paint: In every view the body renders as washed-out salmon/coral pink, not Rosso Corsa red. It reads as the wrong colour for the default livery.
- major: Front centre grille / intake panel: The large central lower intake is filled with a flat grey surface that looks wrinkled and lumpy, clearly visible in the front and front 3/4 views. It looks like unpainted placeholder geometry rather than a mesh or open intake.
- minor: Front corner intakes: The side lower intakes are also grey and blotchy inside, with no mesh or depth, so the nose looks unfinished.
- major: Rear diffuser strakes: In the rear 3/4 view the dark diffuser fins hang down and stick out behind the bumper like a separate loose tray. The diffuser was meant to be smaller, but it still reads as detached.
- minor: Front fascia / headlamps: The small boomerang headlamps, the separate blue vertical lamp strips and the squared-off lower bumper do not match the swept, slim 458 face, which weakens the look-alike.
- minor: Rear deck / spoiler: There is no visible rear lip spoiler. A raised pale block on the rear deck reads oddly in the straight rear view, and the tall round lamps give a retro GT look rather than a 458.
- minor: Side intake behind door: The small black rectangle on the door/rear quarter looks like a flat decal rather than a recessed intake.

**Gemini** (gemini-3.8-flash): fix first, 5/10. While v2 improves coverage over v1, the model suffers from washed-out salmon paint, awkward prototype-like front fender bulges, pinching artifacts in the front intake, and an unfinished, boxy rear panel that misses the sleek lines of a modern Italian V8 berlinetta.
- major: paint material: Color is a dull, desaturated coral pink rather than vibrant Rosso Corsa red, with flat shading lacking automotive clearcoat gloss.
- major: front lower intake: The center intake cutout features pinched, crumpled geometry and uneven shading artifacts across the interior surface.
- major: front fenders and hood: Front fenders bulge excessively high above the hood into vintage prototype-style pontoons, departing heavily from the sleek 458 berlinetta profile.
- major: rear fascia: The rear end is excessively flat and slab-sided; the giant corrugated black grille insert looks crude and unfinished.
- minor: side air intakes: The intake behind each door is just a plain rectangular hole stamped into the flank with no contoured ducting or mesh insert.
- minor: wheels and stance: Wheels are slightly undersized with excessive gap in the large arches, giving the car an awkward stance.

**OpenAI**: no answer (HTTP 429: You have no credits remaining. Add credits to continue using the API at https://platform.openai.com/settings/organization/billing/.)

### Jaguar C-X75 concept (2010) v2 (`exo_cx75`)

Pictures: exo_cx75_v2_thumb.jpg, exo_cx75_v2_views.jpg

**Claude** (claude-opus-5-5): fix first, 4/10. The overall stance and side profile are a reasonable start, and the wheels sit nicely in the arches from the side. However, the tyres still poke out past the body from the front, the rear diffuser slats hang loose under the car, and the slab bonnet and muddy rectangular grille don't read as a C-X75. Fix the wheel coverage, diffuser, and nose/grille shape and materials before release.
- major: Front wheels / body width: In the straight-on front view the dark tyre sidewalls stick out beyond the body on both sides, so the body still does not fully cover the wheels, which the v2 brief says was fixed.
- major: Rear diffuser / underbody: The black diffuser fins hang below and behind the rear bumper and read as loose slats under the car in the rear three-quarter view. A thin bar also sits detached under the rear in the rear view. It is not the smaller, tidy diffuser the brief asks for.
- major: Front grille and intakes: The front has a flat rectangular grille with comb-like teeth and two boxy side intakes in muddy brown-grey. The real C-X75 has a large rounded Jaguar mouth. The colour looks dirty and untextured against the white body.
- major: Bonnet: The bonnet is a flat, slab-like rectangular panel with hard edges that sits like a separate plate on the nose. The nose surface around it looks lumpy and pinched rather than smoothly flowing.
- minor: Rear engine-cover glass: In the rear view the engine-cover window renders as an opaque bright white rectangle, not glass, so it looks like a missing material.
- minor: Mirrors: The mirrors are small stubs perched on top of the front fenders well ahead of the cabin. They look misplaced and undersized.
- minor: Side glass: The side windows are a flat dark box with a hard rectangular outline, lacking the curved teardrop canopy shape of the real car.
- minor: Shut lines: The bonnet and door seams are sharp and uneven. The front bonnet seam meets the headlight trim awkwardly.

**Gemini** (gemini-3.8-flash): fix first, 3/10. This revision still suffers from severe proportional and silhouette issues. The towering front fenders, sunken rectangular hood, incorrect front grille snout, and boxy greenhouse prevent it from looking like a Jaguar C-X75. A major structural remodel of the front end and canopy is required before this is game-ready.
- major: front fenders and hood: Front fenders protrude upwards into massive, bulbous pontoons that tower over the sunken hood and cowl, completely distorting the sleek, low proportions of the Jaguar C-X75.
- major: front grille and lower fascia: Replaces Jaguar's signature rounded central grille with a recessed, vertically slotted snout and blocky chin vents, looking crude and inaccurate.
- major: headlights: Headlights are reduced to tiny horizontal slits tucked at the base of the fenders rather than the swept-back, detailed clusters of the real concept.
- major: greenhouse and canopy: The roof profile is flat and blocky with an awkward divided side window setup instead of the seamless, teardrop-shaped glass canopy typical of the C-X75.
- major: rear fascia and deck: The rear deck features crude square louvered vents and generic thin red light bars on a lumpy rear bumper, missing the iconic active aero, turbine exhausts, and sculpted diffuser styling.
- minor: front hood shut lines: The front hood panel is cut as a simple rectangular flat box with visible sharp seams that don't match automotive stamping or the real car's panel layout.
- minor: wheels: Fitted with generic spoked rims rather than the concept's recognizable aerodynamic turbine wheels, and they look undersized beneath the oversized fender arches.

**OpenAI**: no answer (HTTP 429: You have no credits remaining. Add credits to continue using the API at https://platform.openai.com/settings/organization/billing/.)

### Ford GT90 concept (1995) v2 (`exo_gt90`)

Pictures: exo_gt90_v2_thumb.jpg, exo_gt90_v2_views.jpg

**Claude** (claude-opus-5-5): fix first, 5/10. The wheels sit well in the new hexagon arches, and the rear end with its louvres, slim tail lamps and quad exhaust is close to the GT90. The front end is too soft and bulbous for New Edge styling, the mirrors sit in the wrong place on the fenders, and the diffuser still hangs down too far. Sharpen the nose and fenders, move the mirrors to the doors and tidy the diffuser and lower trim colour before release.
- major: front fenders / nose: The front fenders swell into rounded, blobby bulges, most obvious in the top and front views, and the nose wraps around soft headlamp pods. The real GT90 has flat planes and crisp triangular creases, so the front reads more like a generic 90s kit car than a GT90.
- major: mirrors: The mirrors stand on thin stalks far forward on top of the front fenders, well ahead of the A-pillar. They look misplaced and nearly detached. They belong on the doors or at the base of the A-pillar.
- major: rear diffuser: In the rear three-quarter view, the diffuser strakes hang well below the bumper like loose fins and look close to the ground. The brief asked for a smaller diffuser, and this one still looks oversized and detached.
- minor: hood vents: The two angled black vents on the hood read as a frowning face. Their edges look pasted on rather than cut into the bonnet surface.
- minor: front bumper intakes / splitter: The lower intakes and splitter are a muddy brown-grey that clashes with the clean white body and black trim, so they look untextured.
- minor: rear quarter roofline: In the side view, a thin wavy strip or gap runs along the top edge of the rear deck behind the cabin, suggesting misaligned panels or a shut line that doesn't follow the surface.
- minor: A-pillars / windscreen sides: In the front view, the glass side panels and pillars stick up and out past the fender line as pale translucent fins, which looks unfinished.
- minor: side intakes: The black side intake boxes behind the doors look like dark boxes set into the body rather than shaped ducts that blend into the panels.

**Gemini** (gemini-3.8-flash): fix first, 3/10. The model completely misses the defining New Edge triangular design language and silhouette of the 1995 Ford GT90, suffering from oversized pontoon fenders, incorrect side intakes, and an inaccurate rear exhaust layout.
- major: front fenders: Front fenders bulge excessively into exaggerated high pontoons, ruining the iconic flat, continuous wedge profile of the GT90.
- major: rear fascia & exhaust: Features a generic rectangular black mesh panel with 2x2 exhaust tips instead of the GT90's signature triangular ceramic exhaust housing.
- major: side intakes: Side intakes are rectangular with vertical strakes instead of the GT90's characteristic triangular ducting.
- minor: wheel arches: Wheel arches have sharp, awkward hexagonal cuts that look uneven and clip awkwardly into the fender geometry.
- minor: engine cover: Engine deck uses generic horizontal slats instead of the distinctive glass canopy exposing the quad-turbo V12.
- minor: mirrors: Side mirrors are crude rectangular boxes placed inconsistently on the front cowl/fender boundary.

**OpenAI**: no answer (HTTP 429: You have no credits remaining. Add credits to continue using the API at https://platform.openai.com/settings/organization/billing/.)

### Lancia Stratos Zero concept (1970) v2 (`exo_stratos0`)

Pictures: exo_stratos0_v2_thumb.jpg, exo_stratos0_v2_views.jpg

**Claude** (claude-opus-5-5): fix first, 5/10. The model is tidy, the wheels sit well in the arches, and the v2 fixes to the wheel covering and window frames show. However, the beige untextured-looking areas on the front fenders and nose, and the chrome lamp pieces jutting past the body at both ends, need fixing. The profile should also be pushed flatter, with the glass starting nearer the nose, so it reads as the Stratos Zero rather than a generic wedge supercar.
- major: Front fender sides / wheel arch surrounds: Large beige/tan patches show behind and around the front wheels and on the nose flanks in the thumb, the 3/4 view and the front view. They look like an unpainted inner surface or the wrong material showing through, not red bodywork.
- major: Front splitter / lower nose: The lower nose band under the chrome lamp strips is the same muddy beige and reads as an unfinished, untextured surface rather than a black or body-coloured splitter.
- major: Nose and tail tips (side view): Chrome lamp and trim pieces stick out past the body outline at the very front and rear tips in profile. They look loose or bolted on rather than flush with the panels.
- major: Overall silhouette / windshield: The Stratos Zero's defining feature is one continuous wedge, with the windshield running almost from the nose. Here there is a distinct flat bonnet panel ahead of the glass, and the roof rises to a noticeable hump. It reads as a generic wedge car rather than the Zero.
- minor: Rear deck louvres: The engine cover uses plain rectangular slats. The real car's distinctive stepped/triangular louvre pattern is missing, so the rear lacks its signature look.
- minor: Paint: The body renders as a soft salmon/pink in the main thumbnail rather than a saturated Rosso red. The material looks flat and slightly washed out.
- minor: Rear centre light bar: A bright white bar above the rear fascia blows out to near-white in the rear view and looks like a stretched or emissive glitch rather than a lamp.

**Gemini** (gemini-3.8-flash): fix first, 3/10. This v2 model fundamentally fails to capture the iconic geometry of the Bertone Lancia Stratos Zero. Rather than an unbroken, ultra-low razor wedge without doors, it features bulbous front fenders, sunken bonnet, standard side doors, and hollow unlined wheel wells. A substantial remodel of the body form is required.
- major: body / front fenders: The iconic design of the Stratos Zero is defined by an unbroken, ultra-flat straight wedge plane from the nose to the roof peak. This model instead features bulbous raised front pontoon fenders with a sunken center hood, completely breaking the vehicle's signature silhouette.
- major: doors / shut lines: The model has conventional vertical side door cutlines. The real Stratos Zero has no side doors at all—entry is entirely through the front-hinged windscreen hatch.
- major: wheel arches / inner liners: Front and rear wheel wells have huge hollow openings revealing raw, untextured light grey internal shell geometry with no proper darkened wheel well tubs.
- major: rear fascia: The rear is modeled as an empty, sunken black box with two tiny generic exhaust tips, completely omitting the Stratos Zero's distinctive triangular light-cluster surround and mesh venting.
- minor: paint / materials: The paint material looks like a chalky, washed-out salmon pink rather than rich Rosso red or the concept's original metallic bronze/orange.
- minor: greenhouse / side windows: The greenhouse roof arches upwards with heavy framing and divided side glass, conflicting with the flat, geometric faceted glass surfaces of the real concept.

**OpenAI**: no answer (HTTP 429: You have no credits remaining. Add credits to continue using the API at https://platform.openai.com/settings/organization/billing/.)
