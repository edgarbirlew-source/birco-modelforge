# Release review: Claude, Gemini and OpenAI

2026-12-02T22:27:57.803Z

| Model | Claude | Gemini | OpenAI | Result (2 of 3 ready = release) |
|---|---|---|---|---|
| Supercar (Huracán STO look) candidate c6 | fix first, 5/10 | fix first, 5/10 | ready, 9/10 | fix first (1 of 3 ready) |

### Supercar (Huracán STO look) candidate c6 (`exo_sto_c6`)

Pictures: extra 1_f34.jpg, extra 2_r34.jpg, extra 3_side.jpg, extra 4_front.jpg, extra 5_rlow.jpg, extra 6_top34.jpg

**Claude** (claude-opus-5-5): fix first, 5/10. The lamp rework and rear diffuser/exhaust area are decent, but the overall silhouette reads as an 80s wedge car rather than a Huracán STO, and the signature roof fin is missing. Floating body-colour blades on the front, a possible body panel poking up under the wing, and jagged black side-intake and rear-corner panels need fixing before release. Rework the body proportions, attach the front blades and run the roof scoop into a proper fin.
- major: Overall body shape and proportions: Long flat cab-forward wedge with a tall slab rear and a very boxy tail section reads like a Countach/Diablo, not the Huracán STO. The STO's one-piece cofango front, low arched greenhouse and tapered rear are missing, and the rear body looks blocky and tall.
- major: Front lower intake / splitter: The front view shows two thin body-colour strips floating diagonally over the black lower front. They are not attached to any surface and do not form proper blades through the intake. The intake is a flat black mesh slab, not a deep open duct.
- major: Roof scoop / fin: The roof snorkel is a stubby rounded bump that stops short. There is no tall thin fin running back over the engine cover, which is the STO's signature element. In the side view the roof also shows a stepped ledge where the scoop part meets the rear deck.
- major: Side intake ahead of rear wheel: The triangular intake is a flat black cut-out pasted on the door/quarter with a hard jagged edge. It has no depth or flowing surfaces, and in the rear 3/4 view its edges look torn and faceted.
- major: Rear haunch / rear bumper corners: The black side panels behind the rear wheels have jagged, wavy edges where they meet the purple skin (visible in pictures 2 and 5), and they look like separate slabs stuck on.
- major: Wing: The wing is a flat plank with crude end plates. In picture 5 a large purple slab shows under the wing between the posts, which reads like a body-colour panel poking up or an intersection. In picture 2 the swan-neck posts look thin and possibly not seated on the deck.
- minor: Head lamps: The c6 recessed lamp housings read well in the front views, with the Y guide visible, but the lamps are chunky hexagons rather than the slim slanted STO units and sit too far inboard and high on the nose.
- minor: Hood vents: The two black hood vents are large raised boxes with open slots, and they look stuck on rather than recessed. They have no NACA-style blending into the bonnet.
- minor: Front fender louvres: Small louvre boxes sit on the fender tops, but they are crude rectangular blocks without blending.
- minor: Mirrors: The mirrors are thin-stalk ovals mounted far forward on the fenders/A-pillar base. The STO mounts its mirrors on the door, so these look wrong and slightly floating.
- minor: Wheels / calipers: The wheels fill the arches reasonably and touch the ground. The yellow calipers are barely visible from most angles, and the spokes read as a dense mesh rather than ten bold Y-spokes.
- minor: Rear deck / engine cover louvres: The engine cover louvres are cut into a flat panel with a visible seam outline. There is no fin dividing them, and the louvred intake behind the side glass is a small black block that looks stuck on.
- minor: Tail lamps / rear grille: The arrow red lamps and hex grille with two round exhausts read fine. The diffuser strakes look good, but the hex mesh is a flat texture on a large flat face.

**Gemini** (gemini-3.8-flash): fix first, 5/10. While the overall silhouette captures the aggressive track-focused stance of a Huracán STO, it suffers from several major modeling omissions and topological defects. The most notable inaccuracy is the missing integrated shark fin. In addition, the pinched/jagged geometry around the rear bumper corners, primitive side intakes, and faceted headlight surrounds must be reworked before this asset is game-ready.
- major: Roof scoop & shark fin: The Huracán STO's signature full-length dorsal shark fin connecting the roof scoop to the rear wing is absent; the roof snorkel abruptly ends and leaves a disjointed small wedge on the rear deck.
- major: Rear bumper corner aero elements: Severe shading pinching, jagged non-manifold edge outlines, and uneven facet topology on the black aero panels behind the rear wheels.
- major: Side air intakes: The triangular side intakes ahead of the rear wheels are modelled as crude, flat matte-black cavities rather than cleanly surfaced, functional aero ducts.
- minor: Rear wing assembly: The rear wing profile is overly thick and slab-like with primitive rectangular endplates, lacking proper aerodynamic curvature and refined mounting integration.
- minor: Headlight housings: The black bezels surrounding the headlights have visible polygonal faceting along their curved borders rather than smooth subdivision.
- minor: A-pillar and side glazing: Wavy topology along the roofline/A-pillar seam, and the side glass displays uneven shading and noisy surface grain.
- minor: Front hood ducts: The twin hood extraction vents are hollow rectangular cutouts lacking proper duct channeling and internal detail.

**OpenAI** (gpt-4.1): ready, 9/10. This is a very strong game model of the Huracán STO, with all the key proportions, surface transitions, and unique details (vents, louvres, wing, lamps, wheels) matching the real car closely. The new headlamp units are a big improvement, with proper depth and internal structure. Surfaces are smooth and clean, and all major elements are present and well-placed. No floating, intersecting, or missing parts are visible. This is ready for release.

