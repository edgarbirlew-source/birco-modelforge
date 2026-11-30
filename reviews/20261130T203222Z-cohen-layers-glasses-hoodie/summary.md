# Release review: Claude, Gemini and OpenAI

2026-11-30T20:32:48.937Z

| Model | Claude | Gemini | OpenAI | Result (2 of 3 ready = release) |
|---|---|---|---|---|
| Cohen (fixed: hands, eyes, chin) · layers, all moves, voice | fix first, 5/10 | fix first, 3/10 | ready, 9/10 | fix first (1 of 3 ready) |

### Cohen (fixed: hands, eyes, chin) · layers, all moves, voice (`cohen_talk_v1`)

Pictures: cohen_talk_v1.jpg, extra 1_hair_picker.jpg, extra 2_glasses.jpg, extra 3_hoodie_painted.jpg, extra 4_cheer_painted.jpg, extra 5_legs_shorts.jpg

**Claude** (claude-opus-5-5): fix first, 5/10. The face, own hair, cap and glasses look convincing, and the leg skin is much improved. However, the buzz cut looks like a painted helmet, there is a spike of hair at the back of the crown, and the red hoodie still shows unpainted areas at the back of the neck and the hem. The sneakers are crude and faceted; fix these before release.
- major: Buzz cut (hair picker): Reads as a flat dark-brown painted skull cap. It has a hard, ruler-straight hairline across the forehead and temples, no stubble texture, and a colour that does not match his blond hair.
- major: Own hair layer, crown: A pointed horn-like tuft sticks up and out at the back of the crown in every side view (glasses side, sunglasses side, hoodie side and back).
- major: Hoodie, back of neck: In the red back view there is a pale, unpainted patch where the hood meets the neck. Skin or the inner surface shows through above the collar instead of red.
- major: Hoodie hem / waistband: A dark grey band stays unpainted between the red hoodie and the shorts in the Cheer views and in the default grey view. Either the hem rib ignores the paint or an under-layer is showing.
- minor: Hoodie folds in Cheer: Darker blotchy red patches appear at the side folds and hip. The fold areas look muddy rather than evenly coloured.
- minor: Raised hand in Cheer (front): The hand raised beside his head renders as a pale white smear rather than skin-toned fingers.
- minor: Knit beanie: It sits high and tight like a swim cap, and the fold-up cuff hardly reads. A dark inner rim shows at the back edge, and the salmon colour looks flat.
- minor: Six-panel cap: The top button is not visible from this angle. Otherwise the cap fits well.
- major: Sneakers: They are smooth, blobby clog shapes with no laces or detail and visible stepped faceting along the sides. Small dark blemishes show on the front toe of one shoe.
- minor: Socks: The cuff tops are ragged and jagged, like torn scan edges, rather than a clean ribbed edge.
- minor: Legs at the knee: A slight tone break or band shows around the knees in the front view. The skin is mostly even, but it is not fully seamless.
- minor: Shorts (default black): Noisy white speckles show over the black fabric in the main render.
- minor: Glasses and sunglasses: The fit is good, but the arms disappear into the hair above the ear rather than visibly reaching it.

**Gemini** (gemini-3.8-flash): fix first, 3/10. The model suffers from critical rigging and fit issues: raising the arms completely collapses the torso mesh, the eyewear temples float off the ears without touching them, and the legs/knees suffer from heavy faceting. Significant weight painting, mesh cleanup, and accessory refitting are required before release.
- major: torso / underarms: Severe mesh pinching and sunken, collapsed geometry in the armpits and ribcage during the Cheer animation.
- major: glasses and sunglasses: The frame temple arms do not connect to or rest over the ears; they float disconnected in mid-air in side profile.
- major: legs and knees: Knee joints exhibit sharp faceting and unnatural creases; skin shading is flat and muddy, with poor anatomical definition.
- minor: shorts: Crotch seam is severely pinched and creates awkward angular puckering between the thighs.
- minor: hoodie collar: Unpainted grey mesh/lining visibly clips through around the inner neck opening when recoloured red.
- minor: knit beanie and headwear: Beanie sits too high and floats awkwardly off the skull rather than conforming naturally to the head shape.
- minor: shoes: Noticeable polygon faceting on the toe caps and soles with visible stepped edges.
- minor: ears and head scan: Ears and scalp retain melted, low-resolution photogrammetry artifacts and blurry texture seams.

**OpenAI** (gpt-4.1): ready, 9/10. This layered Cohen model looks well-finished and realistic for its intended use. The hair, hats, and glasses all fit the head and face naturally, with no visible floating or clipping. The hoodie and shorts show no holes or see-through gaps, and the skin tone on the legs is even. All recent fixes (hands, eyes, neck, leg skin, and shoulder weights) appear to be correctly applied. This is ready for release.

