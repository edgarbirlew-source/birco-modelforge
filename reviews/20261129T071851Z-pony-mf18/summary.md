# Release review: Claude, Gemini and OpenAI

2026-11-29T07:19:43.226Z

| Model | Claude | Gemini | OpenAI | Result |
|---|---|---|---|---|
| Track Pony GT | fix first, 6/10 | ready, 9/10 | ready, 9/10 | fix first |
| Widebody Pony | ready, 7/10 | ready, 8/10 | ready, 9/10 | all three ready |

### Track Pony GT (`ccc_trackgt`)

Pictures: ccc_trackgt_mf18.jpg, ccc_trackgt_mf18_views.jpg

**Claude** (claude-opus-5-5): fix first, 6/10. The Track Pony GT is close: the window trim, pillars, grille mesh, tail light bar and diffuser all read well and the wheels sit correctly in the arches. The wing still sits behind the tail rather than forward and lower as briefed, and the front fender corners over the headlamps look lumpy. Fix those two and tidy the rear quarter crease before release.
- major: Rear wing: The side and top views show the wing sitting at the very tail with its blade overhanging behind the bumper on tall stalks. This contradicts the brief's 'wing further forward and lower', and from the side it looks tacked on behind the car.
- major: Front fender peaks / headlamp corners: In the front view the fender tops rising over the headlamps are lumpy and faceted at the outer corners. The nose-to-fender transition still looks pinched rather than a soft, clean blend.
- minor: Rear quarter / C-pillar area: In the rear three-quarter view a dark vertical crease runs down the rear quarter behind the door, and the surface around the sail looks folded, not smoothly blended.
- minor: Headlamps: The lamps read as thin dark slits with small LED dots. From normal game distance the 'deeper head lamps with bigger projector' barely register.
- minor: Hood scoops: The two hood vents are flat raised rectangles with dark tops. They look simplistic next to the rest of the detailing.
- minor: Rims: The bronze five-spoke wheels are flat and matte-looking, with little depth between the spokes. They lack the glossy read the brief describes.
- minor: Rear licence plate: The plate is a plain white blank that looks unfinished.
- minor: Top-view nose outline: The hood and bumper outline from above has notched, stepped corners at the front instead of a smooth curve.

**Gemini** (gemini-3.8-flash): ready, 9/10. High-quality, clean track-car model with sharp character lines, smooth surface reflections, and properly fitted aero components. Window trim, pillars, and lighting clusters are all neatly integrated with no major defects.
- minor: rear bumper lower exhaust cutouts: Minor shading pinching and uneven edge beveling around the outer corners of the lower exhaust recesses
- minor: front bumper lower side intake: The interior cavity of the front lower corner intake appears slightly shallow and hollow when viewed from the side profile

**OpenAI** (gpt-4.1): ready, 9/10. This model is clean, crisp, and matches the intended design closely. All body panels, glass, and trim are well-aligned, with no floating or intersecting geometry. The wheels are properly placed and sized, and the paint and rim colours are vibrant and readable. No visible defects or unfinished areas—this is ready for release.


### Widebody Pony (`ccc_widebody`)

Pictures: ccc_widebody_mf18.jpg, ccc_widebody_mf18_views.jpg

**Claude** (claude-opus-5-5): ready, 7/10. The car is coherent and attractive. The wheels sit properly in the arches, the windows and pillars are clean, and there are no floating pieces, holes or broken geometry visible. What remains is polish: the mismatched tan lip on the hood scoop, slightly wavy fender reflections, blocky mirrors and very small exhaust tips. None of these blocks release.
- minor: Hood scoop: The scoop reads as a flat dark slab sitting on the hood. Its front lip shows a beige or tan coloured face that does not match the black or red, so it looks pasted on rather than blended in.
- minor: Front fenders and hood surface: Reflections on the front fender tops and the nose-to-fender corners still break up slightly into blotchy, wavy patches instead of running as smooth highlights.
- minor: Side mirrors: The mirrors are simple boxy red blocks. They are crude next to the more detailed lamps and grille.
- minor: Headlamps: From the front three-quarter view the lenses read as fairly flat dark strips with small LED dashes. The 'deeper' lamp bowls and projector are hard to see.
- minor: Rear wing: The swan-neck uprights look very thin relative to the large blade and appear to just touch the deck. In side view the wing looks small and perched high, with little visible mounting.
- minor: Exhaust tips: The quad tips are tiny and tucked into the diffuser ends, so they barely read from normal viewing distance.

**Gemini** (gemini-3.8-flash): ready, 8/10. Solid, aggressive widebody design that cleanly executes the arcade muscle car aesthetic. Window trim, pillars, and panel gaps are properly resolved, wheel alignment and stance look great, and the lighting elements are clean.
- minor: rear license plate: The license plate is currently a plain flat white box with no graphics, numbering, or frame detail.
- minor: exhaust tips: The quad exhaust tips recessed within the lower bumper corners are very dark and lack distinct metallic definition or depth.
- minor: front bumper cheeks: Slightly abrupt, faceted polygon transitions where the front fender flares blend into the outer bumper air ducts.

**OpenAI** (gpt-4.1): ready, 9/10. This model is polished and visually consistent with the game's style and the provided description. The bodywork is smooth, edges are crisp, and all major features (windows, lights, vents, wing, wheels) are properly placed and finished. No visible holes, floating parts, or geometry errors. Ready for release.

