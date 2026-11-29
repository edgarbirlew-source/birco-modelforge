# Release review: Claude, Gemini and OpenAI

2026-11-29T03:35:12.918Z

| Model | Claude | Gemini | OpenAI | Result |
|---|---|---|---|---|
| Groovy Van v3.1 | ready, 8/10 | fix first, 6/10 | ready, 9/10 | fix first |
| Hot Dog Car v3 | fix first, 7/10 | ready, 9/10 | ready, 9/10 | fix first |

### Groovy Van v3.1 (`ccc_groovy_van`)

Pictures: ccc_groovy_van_v3_1.jpg, extra ingame_front34.jpg, extra ingame_rear34.jpg, extra ingame_side.jpg

**Claude** (claude-opus-5-5): ready, 8/10. The van is clean, smooth and well proportioned. Doors, handles, lamps, bumpers, ladder, rack, whitewalls and the see-through cab all read correctly, and the belt-line colour split is now tidy around the front. Only small polish issues remain: the stripe tip at the front corner, a stray line across the cargo door flower and slightly deep front arch gaps. None of these blocks release.
- minor: Orange belt stripe, front corner by the mirror (both sides): Where the stripe wraps the front corner it ends in a small kinked flick, and a thin sliver of teal still seems to show at the tip (ingame_front34 near the mirror base, ingame_side at the nose). This is much better than a notch, but the stripe end is not perfectly clean.
- minor: Curb-side cargo door: A horizontal chrome or panel line runs across the middle of the door from the handle and passes straight through the large flower decal. It reads as a stray seam rather than a deliberate door detail.
- minor: Front wheel arches: There is a deep black void above the front tyres, noticeably larger than at the rear, so the front wheels look slightly sunk or undersized in their arches from side on.
- minor: Front fascia, hood stripe: The thin stripe above the grille shows as yellow in the studio render but orange in game. The material colour looks inconsistent under different lighting; worth checking that it uses the same material as the side stripe.

**Gemini** (gemini-3.8-flash): fix first, 6/10. The retro cartoon van has great character and appealing overall proportions, but it cannot be approved until the missing right rear taillight is added to match the left. Additionally, the messy triangular orange geometry artifact below the front mirror corner should be cleaned up.
- major: Right rear taillight: The entire right taillight assembly is missing from the rear panel; the left side has a complete chrome-bezel taillight unit, but the right side has only bare sheet metal.
- minor: Orange side stripe (front cowl / A-pillar base): Where the orange beltline stripe reaches the front corner beneath the mirror, an awkward triangular orange polygon/patch pokes diagonally upward instead of terminating cleanly along the crease.
- minor: Front wheel arch: The front wheel arch cutout is disproportionately tall relative to the wheel diameter, leaving a cavernous empty black void above the front tyre compared to the well-fitted rear wheel.
- minor: Cargo door flower trim: The forward 3D flower decoration on the passenger side is placed directly across the functional cargo door shutline without a cut or split.

**OpenAI** (gpt-4.1): ready, 9/10. This model is clean, polished, and matches the intended cartoon van design with all key features present and well-executed. The new beltline paint edge and stripe are crisp and accurate, and all doors, handles, and details are in place. Surfaces are smooth, wheels are well-positioned, and there are no visible geometry or texture issues. It's ready for release.


### Hot Dog Car v3 (`ccc_hot_dog`)

Pictures: ccc_hot_dog_v3.jpg, extra ingame_front34.jpg, extra ingame_rear34.jpg, extra ingame_side.jpg

**Claude** (claude-opus-5-5): fix first, 7/10. The Hot Dog Car looks fun, colourful and well built overall: the bun body, chrome trim, mirrors, lamps, bumpers and wheels are all clean and correctly placed. Before release, remove or hide the dark slab that pokes out of the hood under the sausage nose, since it is visible in the main front view. Also tidy the loose-looking rear mustard blob and check why the glass renders opaque in game.
- major: Hood under sausage nose / windshield base: A flat dark blue-grey slab pokes out of the hood just below the front of the sausage, between the sausage nose and the bun lip. It is visible in the studio front 3/4 view and clearly in ingame_front34. It reads as glass or cabin geometry poking through the body rather than a designed part.
- minor: Mustard at rear end of sausage: The last mustard segment at the rear tip sits as a separate raised yellow blob that stands up off the sausage surface (ingame_rear34, top left) instead of following the curve like the other segments.
- minor: Windshield and side windows (in-game): In the studio render the glass is see-through with the cabin visible, but in all in-game shots the windows read as opaque glossy blue panels. The see-through glass and interior described for v3 do not come across in game.
- minor: Sausage-to-bun join at the front: Where the bun top slopes down toward the hood, a dark shadowed gap opens under the sausage nose. This makes the front of the sausage look like it hovers rather than nesting in the bun.

**Gemini** (gemini-3.8-flash): ready, 9/10. Excellent novelty vehicle model. The iconic hot dog and bun proportions are smoothly modeled with crisp seams, clean glazing, well-integrated vintage wheels, and bright, fitting arcade colors. Ready for game implementation.
- minor: side step: The small chrome step bar mounted beneath the central door appears very thin and floats close under the rocker panel with minimal visible bracket support in side profile.
- minor: rear license plate: The rear license plate insert is left plain white/grey without text or registration graphic.

**OpenAI** (gpt-4.1): ready, 9/10. This hot dog car model is clean, polished, and matches the intended reference very well. All major features are present and well-proportioned, with no visible mesh errors, floating parts, or texture issues. The new chrome mirrors and door handles are well-integrated, and the lighting and shading are smooth and even. It's ready for release.

