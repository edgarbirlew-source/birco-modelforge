# Release review: Claude, Gemini and OpenAI

2026-11-29T01:39:35.819Z

| Model | Claude | Gemini | OpenAI | Result |
|---|---|---|---|---|
| Supercar v20 | fix first, 6/10 | fix first, 4/10 | no answer (HTTP 429: You have no credits remaining. Add credits to continue using the API at https://platform.openai.com/settings/organization/billing/.) | incomplete |

### Supercar v20 (`ccc_supercar`)

Pictures: ccc_supercar_v20.jpg, ccc_supercar_v20_views.jpg

**Claude** (claude-opus-5-5): fix first, 6/10. The hood is now smooth and the car looks good overall, but the flanks and rear haunches still show wavy, lumpy reflections. The tail lamp separation and chrome bezel fixes are not clearly visible in these renders. Please smooth the side panels and provide a close-up rear render showing the painted band and bezels before release.
- major: Body sides – front fender behind front wheel and door below mirror: In the hero shot the reflections on the left flank wobble and bulge between the front arch and the side intake, giving the same soft 'modelling clay' look that was fixed on the hood.
- major: Rear quarter above rear wheel and behind side intake: Highlights on the rear haunch look uneven and dented, especially in the hero shot and the top-left view, instead of one smooth curved surface.
- major: Tail lamps / dark rear panel junction: In the rear and rear three-quarter views the lamps' lower inner edges still sit right on, or touch, the top corners of the dark panel. A clean painted band between them is not clearly readable, so the v19 fix cannot be confirmed from these renders.
- minor: Tail lamp bezels: The lamps read as plain red shapes. A single clean chrome bezel is not visible at this distance, so this fix cannot be confirmed either.
- minor: Wheels: Black rims on black tyres with only the blue calipers for contrast look muddy and lose detail at game distance.
- minor: Rear diffuser fins: The fins hang noticeably below the bumper line in the rear views and look close to the ground; check ride-height clearance.

**Gemini** (gemini-3.8-flash): fix first, 4/10. While the overall silhouette and stance are solid, the model cannot be released due to prominent surface waviness/pinching along the doors and front fenders, as well as flat, unfinished placeholder geometry on the taillights.
- major: Doors and side flanks: Severe surface pinching and wavy, dented reflections between the side mirrors and the rear intake scoops, giving the bodywork an uneven 'melted clay' look.
- major: Front wheel arches: The arch lips have uneven thickness, ragged topology, and strange pinching along the outer flare above the front tires.
- major: Tail lamps: The lights are flat, featureless salmon-pink placeholder geometry lacking lens depth, texture, or the specified chrome bezels.
- minor: Rear fascia and diffuser: Exhaust surrounds and diffuser strakes are blocky and plain with harsh, unrefined cutouts in the rear panel.
- minor: Windows: Glass panels are completely opaque flat grey slabs without proper weather stripping, trim depth, or interior visibility.

**OpenAI**: no answer (HTTP 429: You have no credits remaining. Add credits to continue using the API at https://platform.openai.com/settings/organization/billing/.)
