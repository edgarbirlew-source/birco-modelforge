# Release review: Claude, Gemini and OpenAI

2026-12-12T14:06:04.789Z

| Model | Claude | Gemini | OpenAI | Gate (any major finding or missing reviewer blocks) |
|---|---|---|---|---|
| Server Rack Cabinet | fix first, 5/10 | fix first, 3/10 | fix first, 4/10 | **needs correction** |

### Server Rack Cabinet (`job-20261212T131927Z-90e5f1`)

File sha256: ea90bbd3748faf15619daf62ce64aa22c86441508a22efb3366a7e5abf832306

Gate: **needs correction** (no source photos were sent, so nobody could compare the model with the real subject; OpenAI: missing reference: No source photos of the real subject were provided.)

Source photos sent: none

Renders sent: RENDER 1: three quarter, as painted, RENDER 2: front, as painted, RENDER 3: side left, as painted, RENDER 4: rear, as painted

**Claude** (claude-opus-5-5): fix first, 5/10. The cabinet body, side panel and front server stack read well as a server rack. However, the top looks like an open black hole, the cables are melted and fragmented, and the rear panel is a blurry, lumpy mess. Close the top, rebuild the cables and rear, and add visible glass to the door before release.
- major: [1. RENDER 1: three quarter] Top of cabinet: The top inside the rounded rim is a flat pure-black square with no panel detail, vents or shading. It reads as an open hole into the cabinet rather than a closed roof panel. (evidence: none)
- major: [1. RENDER 1: three quarter / 2. RENDER 2: front] Cable bundles at right side and bottom of the front window: The cables are lumpy, melted-looking blobs with ragged, speckled, fragmented edges, especially along the right edge and the bottom curve. They look like a broken scan rather than modelled cables. (evidence: none)
- major: [4. RENDER 4: rear] Rear panel: The rear is a dark, muddy surface with blurry server faces painted on and wavy, lumpy geometry. It is neither a clean rear door nor readable equipment. (evidence: none)
- minor: [2. RENDER 2: front] Glass door: The door shows no glass: there is no reflection, tint or pane. The opening reads as empty, not as the glass door the brief asks for. (evidence: none)
- minor: [2. RENDER 2: front] Server module labels and displays: The text and status displays are blurry and smeared, and the modules are slightly uneven in alignment. (evidence: none)
- minor: [2. RENDER 2: front / 3. RENDER 3: side left] Feet/casters and panel edges: The feet have an odd pink tint, and stray dark speckle dots appear along the panel edges. (evidence: none)

**Gemini** (gemini-3.8-flash): fix first, 3/10. Asset displays severe photogrammetry distortion with warped, melted surfaces on the front server components and rear panel.
- major: [RENDER 1] interior front rack: melted and warped geometry (evidence: severely deformed server units and uneven edges visible through the front opening)
- major: [RENDER 4] rear panel: warped surface and distorted textures (evidence: melted, wavy geometry with heavily distorted baked textures across the panel)

**OpenAI** (gpt-4.1): fix first, 4/10. The model has the general shape of a server rack cabinet, but the details are too blurry and stylized for a convincing machine asset. The server modules, lights, and rear panel lack the sharpness and realism needed for technical use. Please provide a version with clearer, more accurate details and reference photos if possible.
- major: [RENDER 2: front, as painted] server modules and status lights: The server modules and status lights are very blurry and lack definition, making them look unrealistic and unconvincing for a machine asset. The arrangement and clarity do not match the expected sharp, regular appearance of real server racks. (evidence: none)
- major: [RENDER 1: three quarter, as painted] glass door and interior: The glass door and interior details are distorted and wavy, with unclear edges and inconsistent lighting, which breaks the realism expected for a technical asset. (evidence: none)
- major: [RENDER 4: rear, as painted] rear panel: The rear panel is extremely blurry and the components are indistinct, lacking the expected ports, cabling, or ventilation details typical of a real server rack. (evidence: none)
- missing reference: No source photos of the real subject were provided.
