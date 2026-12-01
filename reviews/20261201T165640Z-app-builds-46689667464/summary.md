# Release review: Claude, Gemini and OpenAI

2026-12-01T16:57:17.849Z

| Model | Claude | Gemini | OpenAI | Result (2 of 3 ready = release) |
|---|---|---|---|---|
| Squat Power Rack | fix first, 5/10 | fix first, 4/10 | fix first, 6/10 | fix first (0 of 3 ready) |

### Squat Power Rack (`job-20261201T161941Z-ef4d59`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 5/10. The rack, barbell, plates and bench are all present and correctly arranged, so the silhouette works. However, the surfaces show clear generation artifacts: a streaky white barbell shaft, white speckle noise on the bench mechanism and frame, and lumpy melted plates. Clean up the textures and geometry noise and give steel, rubber and upholstery distinct materials before releasing this.
- major: Barbell shaft: The shaft between the collars has a streaky white/grey texture with jagged, aliased edges. It reads as a texture artifact, not polished or knurled steel, and is most obvious in the three-quarter and front views.
- major: Bench adjustment mechanism and frame lower uprights: White speckle and noise artifacts appear under the seat and around the backrest ladder and support. There are also scattered white flecks on the uprights and the left rear foot (side and rear views).
- major: Weight plates (barbell and storage horns): Plate faces are lumpy and blotchy, with smeared, melted-looking relief instead of crisp rims, hubs and lettering. Edges are soft and uneven.
- minor: Bolt heads and pin ends across the rack: Fastener heads and storage-pin and sleeve ends render as glaring flat white blobs. They do not read as metal hardware.
- minor: Overall materials: Powder-coated steel, rubber plates and bench upholstery all share almost the same flat black. There is little material separation, so the brief's photorealistic gym materials are not achieved.
- minor: Upright hole pattern: The punched hole rows on the uprights are irregular and smudged, with uneven spacing and blurry dots instead of clean, evenly spaced holes.

**Gemini** (gemini-3.8-flash): fix first, 4/10. The asset exhibits heavy scanning artifacts, including noisy textures on hardware perforations, distorted plate geometry, and a barbell fused directly into the uprights without proper mounting.
- major: frame and uprights: soft, lumpy scan geometry and noisy white texture artifacts along adjustment holes
- major: barbell and mounts: barbell clips directly through uprights without distinct J-hooks or mounting brackets
- minor: weight plates: uneven, melted surface geometry lacking crisp cylindrical form

**OpenAI** (gpt-4.1): fix first, 6/10. The model is structurally correct and reads clearly as a squat rack setup, but the materials and surface details fall short of photorealism. The weight plates in particular need sharper edges and more realistic surface detail. Improving the steel and rubber materials, as well as adding finer details to the bench and hardware, will help meet the intended quality.
- major: weight plates: Surfaces are lumpy and lack the crisp, clean edges typical of real gym weights; details are muddy and not photorealistic.
- minor: rack frame: Powder-coated steel material is too matte and lacks the subtle gloss and texture variation of real gym equipment; surface appears uneven in places.
- minor: bench padding: Bench surface is overly flat and lacks the subtle seams or texture of real gym upholstery.
- minor: bolts and fasteners: Bolts are oversized and visually inconsistent, detracting from realism.
- major: overall model: General lack of sharpness and detail in all components, especially in the weights and frame, which reduces photorealism.
