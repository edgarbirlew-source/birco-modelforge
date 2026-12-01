# Release review: Claude, Gemini and OpenAI

2026-12-01T17:36:10.766Z

| Model | Claude | Gemini | OpenAI | Result (2 of 3 ready = release) |
|---|---|---|---|---|
| Hotel King Bed | fix first, 4/10 | fix first, 3/10 | fix first, 4/10 | fix first (0 of 3 ready) |

### Hotel King Bed (`job-20261201T172051Z-58eade`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 4/10. The overall layout and proportions of the bed, headboard and nightstands are good. However, a loose lamp-shade fragment floats away from the model, one lamp shade is broken, and the other lamp has no shade. Remove or reattach the stray piece, rebuild both lamps, clean up the texture speckling, and add the brass and linen materials before release.
- major: Floating fragment left of the bed: A separate white tapered piece, apparently part of a lamp shade, floats in empty space well away from the model, far to the left of the left nightstand and beyond the foot of the bed. It is visible in the three-quarter and both side views.
- major: Left nightstand lamp shade: The shade is torn and incomplete, with a missing section, holes showing the dark interior, and brown speckle artifacts on the rim.
- major: Right nightstand lamp: There is a base or column but no shade, so the second lamp reads as a bottle-like object. This does not match the requested pair of lamps.
- minor: Bed frame side rails: A thin white L-shaped strip runs down the side of the wooden base near the head end on both sides. It looks like a sheet edge or mesh piece clipping through the frame.
- minor: Headboard panel, pillows and nightstand edges: Scattered brown and dark speckles on the white upholstery and pillow edges, and white flecks on the walnut edges. These read as texture bleed or noise.
- minor: Materials overall: No brass is visible anywhere. The fabric is flat untextured grey rather than linen, so the result is not photorealistic as requested.
- minor: Lamp shade and body: The left lamp shade interpenetrates the headboard edge area. The pillows also pass into the headboard in the side views.

**Gemini** (gemini-3.8-flash): fix first, 3/10. Asset has floating stray geometry, broken lamp assets, and noisy texture artifacts that require fixing.
- major: floating geometry: detached floating mesh element in front of the bed
- major: bedside lamps: asymmetrical, corrupted shading, and missing lampshade on one side
- minor: materials: flat textures with noisy edge artifacts

**OpenAI** (gpt-4.1): fix first, 4/10. The model has major issues with both lamp shades floating off the lamps and not attached to the nightstands, which must be fixed for a usable asset. There are also brown speckling artifacts on the lamps, headboard, pillows, and nightstands that detract from the photorealistic intent. Please reattach the lamp shades and clean up the surface artifacts before resubmitting.
- major: left lamp shade (floating): Detached and floating in midair, not attached to lamp or nightstand.
- major: right lamp shade (floating): Detached and floating in midair, not attached to lamp or nightstand.
- major: left lamp: Lamp shade is missing from lamp base; visible brown artifacts on lamp base and shade.
- major: right lamp: Lamp shade is missing from lamp base; visible brown artifacts on lamp base and shade.
- minor: headboard and pillows: Brown speckling/artifacts visible on headboard and pillows, breaking photorealism.
- minor: nightstands: Brown speckling/artifacts visible on nightstands, breaking photorealism.
