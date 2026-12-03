# Release review: Claude, Gemini and OpenAI

2026-12-03T01:23:32.008Z

| Model | Claude | Gemini | OpenAI | Result (2 of 3 ready = release) |
|---|---|---|---|---|
| Supercar (Huracán STO look) candidate c7 | fix first, 5/10 | fix first, 5/10 | ready, 9/10 | fix first (1 of 3 ready) |

### Supercar (Huracán STO look) candidate c7 (`exo_sto_c7`)

Pictures: extra 1_f34.jpg, extra 2_r34.jpg, extra 3_side.jpg, extra 4_front.jpg, extra 5_rlow.jpg, extra 6_top34.jpg

**Claude** (claude-opus-5-5): fix first, 5/10. The model is clean, well built and nicely coloured, the wheels sit correctly, and the tail band, diffuser and wing are good. However, the head lamps, twin-ridge hood, roof and glass shape, and the fin running into the wing stop it from reading as a Huracán STO. Rework the nose lamps and hood, add a proper solid roof with the snorkel, and separate the fin from the wing before release.
- major: Head lamps: The lamps are chunky hexagonal boxes, almost vertical on the left in the front 3/4 view, rather than the STO's slim, slanted, swept-back lamps. In the front view they look like inset pods placed on the nose.
- major: Front hood: Two tall raised ridges run in a V from the nose up to the vents. The STO has a flat bonnet with a single central spine running into its cofango vents. The highlights along these ridges also wobble slightly in the front view.
- major: Roof snorkel / fin: From the front the snorkel reads as a small purple dome or disc sitting on the roof, not a moulded scoop with an oval mouth. Seen from the rear, the engine-cover fin rises into the underside of the wing, so the two appear to merge or intersect instead of the fin standing clear below the wing.
- major: Roof / glass: In the top view the windscreen glass carries far back over the cabin, so there is almost no body-colour roof. The side glass is a large angular black slab with a sharp spike at the A-pillar. The STO has a short solid roof and a small side window.
- minor: Rear quarters / rear wheel arches: The black aero blades behind the rear wheels and at the bumper corners look like separate flat plates bolted onto a boxy purple haunch. They read as cheap and do not follow the STO's integrated rear arch and bumper shape.
- minor: Exhausts: The two exhausts sit low in the outer corners of the hex grille. On the real STO they are high, near the centre of the rear.
- minor: Engine cover: There are two plain rectangular louvre panels instead of the STO's characteristic cover layout around the central fin.
- minor: Lamp close-ups: The description refers to pictures 7 and 8 as lamp close-ups, but only six pictures were supplied, so the new lamp housings could not be checked up close.

**Gemini** (gemini-3.8-flash): fix first, 5/10. While the overall silhouette and Viola Pasifae theme capture the Huracán STO's aggressive posture, the model suffers from low-poly faceting along the wheel arches, an erroneous noisy texture across the A-pillars, an incomplete roof-scoop-to-fin transition, and lumpy surface topology on the rear deck.
- major: wheel arches: Both front and rear wheel arch cutouts suffer from visible polygonal faceting instead of a smooth circular curvature.
- major: A-pillars and windshield frame: A heavy, rough noise/bump texture is applied across the A-pillars and windshield surround, clashing with the smooth body paint and gloss trim.
- minor: roof scoop and shark fin: The roof intake ends abruptly on the roof panel rather than flowing as a single continuous dorsal fin down the engine cover as intended on the STO.
- minor: rear haunches and engine deck: Shading reflections show lumpy, uneven topology and pinching across the rear quarter panels and around the engine lid vents.
- minor: side intake: The lower triangular side duct is modeled as a crude, flat recess that awkwardly intersects the straight door shutline rather than seamlessly integrating into the sculpted flank.
- minor: front hood extractors: The front hood vents appear as blocky, sunken boxes with rudimentary louvres rather than clean aerodynamic ducts integrated into the hood curvature.
- minor: headlamp surrounds: The perimeter cutouts for the headlamp housings show angular, low-poly edge segments along the bodywork.

**OpenAI** (gpt-4.1): ready, 9/10. This is a very strong candidate for release. The bodywork is clean and smooth, with no visible holes, floating, or intersecting geometry. All key Huracán STO details are present: the wedge nose, slim headlamps with accurate Y-signature and deep housings, correct vent and intake placement, and the distinctive roof scoop/fin. The wheels are well-proportioned and sit correctly in the arches, with no floating or clipping. The surface finish is glossy and even, and all panel lines and edge mouldings are crisp. No major defects or unfinished areas are visible. Excellent work—this is ready for the game.

