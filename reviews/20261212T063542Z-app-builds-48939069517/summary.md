# Release review: Claude, Gemini and OpenAI

2026-12-12T06:36:16.700Z

| Model | Claude | Gemini | OpenAI | Gate (any major finding or missing reviewer blocks) |
|---|---|---|---|---|
| Compact Crewed Spacecraft | ready, 7/10 | ready, 6/10 | ready, 9/10 | **review incomplete** (technical gate failed; visual review still ran) |

### Compact Crewed Spacecraft (`job-20261212T060006Z-e3a50c`)

File sha256: 24f16bd6e9bba71672ff7d039353eea5d51af8414e293fad0f1883afc5775a66

Gate: **review incomplete** (no source photos were sent, so nobody could compare the model with the real subject)

Source photos sent: none

Renders sent: RENDER 1: three quarter, as painted, RENDER 2: front, as painted, RENDER 3: side left, as painted, RENDER 4: rear, as painted

**Claude** (claude-opus-5-5): ready, 7/10. The ship reads well as a compact, original crewed racer with a clear cockpit, side thruster pods and panel lines, and nothing is broken, floating or missing. The thruster layout shows six rear openings plus nozzle-like fronts rather than a clean four. The painted texture is soft, with baked-in highlights and a stray diagonal groove; these are worth tidying but are not blocking.
- minor: [4. RENDER 4: rear] Rear thruster cluster: The rear has six round nozzle openings: two large pods, two medium upper and two small lower. The brief asks for four thruster bells, so the count and hierarchy are less clear than requested. (evidence: none)
- minor: [2. RENDER 2: front] Front ends of side pods and lower nozzles: The front ends of the pods and the two lower front pieces carry nozzle-like openings with centre spikes that mirror the rear. They read as forward-facing thrusters rather than intakes, which muddles the ship's direction. (evidence: none)
- minor: [1. RENDER 1: three quarter] Hull paint and panel lines: The red panel lines are soft and smeared, and the white specular streaks look baked into the colour texture. The paint looks blurry and wavy rather than crisp painted metal. (evidence: none)
- minor: [3. RENDER 3: side left] Side hull above pod: A single diagonal groove or scratch cuts across the side panel at an odd angle and does not line up with the other panel lines. (evidence: none)

**Gemini** (gemini-3.8-flash): ready, 6/10. Asset successfully captures the requested fictional racing spacecraft design with solid silhouette and complete geometry, showing only minor hand-painted texture softness.
- minor: [RENDER 1] hull panel lines: Painted panel lines appear soft and wobbly (evidence: Orange accent lines across the upper chassis lack crisp vector definition)
- minor: [RENDER 3] side pod junction: Indistinct hard-surface seam (evidence: Transition between the main chassis and lateral engines appears overly soft)

**OpenAI** (gpt-4.1): ready, 9/10. The model presents a cohesive and well-executed original spacecraft design. The hull, cockpit, and thruster arrangement are clear and visually consistent with the brief. No major visible defects or mismatches are present; the painted metal and panel lines are clean. This asset is ready for release.

