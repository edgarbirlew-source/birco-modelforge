# Release review: Claude, Gemini and OpenAI

2026-12-04T04:22:06.894Z

| Model | Claude | Gemini | OpenAI | Result (2 of 3 ready = release) |
|---|---|---|---|---|
| Cohen v3 · his face on a clean kid body (candidate) | fix first, 6/10 | fix first, 4/10 | ready, 8/10 | fix first (1 of 3 ready) |

### Cohen v3 · his face on a clean kid body (candidate) (`cohen_talk_v3`)

Pictures: extra 1_body_front_34_side_back.jpg, extra 2_neck_shoulders.jpg, extra 3_moves_hands_legs_shoes.jpg

**Claude** (claude-opus-5-5): fix first, 6/10. The body, clothes, moves, talking jaw and new sneakers all look good, and the skin tone is much more even than before. However, the head join is still not clean: the nape shows a flat skin cut-out climbing into the hair, and ragged scan edges remain behind both ears. Blend the nape and ear joins under real hair or a softer hairline, then tidy the small shoe-heel and hip artifacts before release.
- major: Nape (neck back / nape close): The base neck skin rises into the scanned hair as a flat, untextured patch with a hard wavy outline. It reads as a cut-out sitting over the hair rather than hair tucking naturally into the hairline. The hairline looks chopped straight across.
- major: Behind the right and left ears: Jagged, torn-looking fringes of scan hair and skin show where the scan edge meets the base skin below the ear lobes. There is also a visible step and colour change from the detailed scan skin to the flat base skin.
- minor: Jaw and neck crease (profile right/left, neck front): A visible line runs along the underside of the jaw where the scan face meets the base neck, with a small notch at the left jaw corner in the front neck view. The face is slightly pinker and more detailed than the smoother, browner neck.
- minor: Hair: The hair is baked into the head scan and reads as a shiny helmet with a blunt bottom edge. There are no strands at the edges, which makes the nape and ear joins more obvious.
- minor: Shoulder in Cheer: The hand comes very close to the jaw and neck and appears to clip into the skin near the chin, with pale fingernails sitting on the neck surface.
- minor: Shoes, back: Small grey translucent tab or spike artifacts stick up at the heels of both sneakers.
- minor: Wrist: There is a slight bulge or ridge at the wrist join in the hand close-up. It is improved, but still faintly visible.
- minor: Tank top hem, left hip: A small grey mark or tag is visible on the tank near the left hip in the front view.

**Gemini** (gemini-3.8-flash): fix first, 4/10. Cohen v3 fails due to a botched mesh join between the scanned head and the base body, leaving visible geometric ledges under the jaw and ears, along with a stray polygon at the nape, severe wrist collapse, and poor shoulder rigging.
- major: Neck and jawline seam: Harsh visible seams, sharp geometry steps, and overlapping mesh edges run under the chin, across the jawline, and behind both ears where the head scan meets the base neck.
- major: Nape and hairline: The hair cutoff at the nape is flat and abrupt, with an orphaned, floating strand of polygon geometry hanging down the left side of the neck.
- major: Wrists: Severe pinching and an unnatural angular spur deform the wrist above the hand in the resting pose.
- minor: Mouth interior: When the jaw opens during the talk animation, the mouth interior is a dark, hollow cavity with flat, poorly integrated teeth geometry.
- minor: Shoulders: In raised arm poses such as Cheer, the shoulder topology collapses and pinches unnaturally under the armpit and clavicle.
- minor: Shoes: The slip-on shoes lack defining geometry, eyelets, or seams, appearing as lumpy, primitive black blobs on white soles.

**OpenAI** (gpt-4.1): ready, 8/10. This avatar is a strong candidate for release: the head-to-neck join is smooth and natural from all angles, with no visible seam, holes, or mismatched patches. The skin tone is consistent from face to body, and the tank top, shorts, and shoes all fit well and deform cleanly in the shown moves. Proportions look correct for a slim preteen boy, and the model holds up well in close-ups and poses. No major defects are visible; this is ready for use.

