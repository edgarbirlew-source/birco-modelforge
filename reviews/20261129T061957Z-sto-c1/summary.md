# Release review: Claude, Gemini and OpenAI

2026-11-29T06:20:14.581Z

| Model | Claude | Gemini | OpenAI | Result |
|---|---|---|---|---|
| Lamborghini Huracan STO (from Edgar's photos) c1 | fix first, 3/10 | fix first, 2/10 | fix first, 4/10 | fix first |

### Lamborghini Huracan STO (from Edgar's photos) c1 (`exo_sto`)

Pictures: exo_sto_c1_thumb.jpg, exo_sto_c1_views.jpg, exo_sto_c1_photo_compare.jpg

**Claude** (claude-opus-5-5): fix first, 3/10. Proportions, wheel placement and colour are roughly right, but the model still looks like a raw image-to-3D scan: lumpy panels, blotchy carbon edges, a shapeless rear with no exhausts, and decal-like lamps. It would look broken next to polished cars in an arcade racer. Retopologise or clean the body, rebuild the front, rear, wing and lamps as hard-surface parts, and redo the material splits before it goes into the game.
- major: Whole body surface: Wavy, lumpy panels throughout, most visible on the engine cover/roof (top and rear-3/4 views), doors and front bonnet; no crisp Huracan creases or edges.
- major: Paint/carbon material boundaries: Ragged, pixelated edges where purple meets black on the front splitter, rear bumper and side sills; purple patches bleed into the black rear diffuser area.
- major: Rear end: Rear fascia is a shapeless black blob with no exhaust tips, mesh grille, diffuser fins or number plate recess; the tail lamps are just two small flat red patches.
- major: Front end: Front bumper and intakes are coarse and melted; headlights are flat white decal strips rather than the STO's angled lamp units. The bonnet vents are flat black squares sitting on the surface.
- major: Rear wing: The wing is lumpy and uneven, with soft, wobbly endplates and an irregular shark-fin area. It lacks the clean twin-pylon carbon wing seen in the photos.
- major: Engine cover: The roof scoop and louvred engine cover are missing and replaced by a bumpy purple surface; in the rear view it shows washed-out white highlights.
- minor: Wheels/tyres: Tyres show tan/beige sidewalls in front and three-quarter views, and the wheels sit outboard of the body in the front view. The yellow brake callipers seen in the photos are missing.
- minor: Mirrors and glass: Mirrors are soft blobs, and the window edges are irregular with no clean glass/body seam.

**Gemini** (gemini-3.8-flash): fix first, 2/10. This asset suffers from severe multi-view scan artifacts, resulting in a melted, blobby body shell, deformed wing, painted-on flat lighting textures, and an amorphous rear fascia completely missing its exhaust and diffuser hardware. It is nowhere near production-ready.
- major: Entire body shell: Extremely lumpy, wavy, melted topology across all panels, hood, roof, and doors instead of crisp automotive surfaces
- major: Headlights: Headlights are crude, flat white texture strokes painted onto the bumper rather than modeled assemblies or recessed lenses
- major: Front hood vents: Hood air scoops are replaced with floating, flat black polygonal patches on uneven lumps
- major: Rear fascia and bumper: Completely melted black mass with zero mechanical definition; missing exhaust tips, diffuser fins, and vent grilles
- major: Taillights: Taillights are rough red painted smears with no internal geometry or lens detail
- major: Rear wing: Wing blade and endplates are warped, asymmetrical, and lumpy
- major: Paint / Materials: Severe jagged, pixelated color bleed where the purple body paint transitions into the black trim around the skirts and diffusers
- minor: Glass / Greenery: Windows and windshield are solid opaque blocks with distorted, uneven borders lacking window seals or pillars

**OpenAI** (gpt-4.1): fix first, 4/10. The model captures the general proportions and silhouette of the Huracan STO, but the surfaces are much too lumpy and melted for a polished arcade racer. Key details like lamps, vents, and the rear are missing or extremely rough. It needs significant refinement on the bodywork and details before it can go into the game.
- major: front bumper and splitter: Extremely lumpy, melted-looking geometry with jagged edges and faceting; lacks the crisp, sharp lines of the real car.
- major: rear bumper and diffuser: Rear area is very blobby and melted, missing exhaust tips and crisp vent details; overall shape is not well defined.
- major: side body panels: Surface is wavy and lumpy, especially around the doors and lower skirts, losing the sharp creases and smoothness of the real car.
- major: headlights and taillights: Flat, textureless patches instead of proper lamp geometry or detail; does not match the real car's look.
- minor: paint and carbon texture: Colours are muddy and lack the gloss and clarity of the reference photos; carbon areas are not well defined.
- minor: windows: Glass appears dull and lacks transparency or reflection, making the car look less realistic.
