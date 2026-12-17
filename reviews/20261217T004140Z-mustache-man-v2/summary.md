# Release review: Claude, Gemini and OpenAI

2026-12-17T00:42:32.645Z

| Model | Claude | Gemini | OpenAI | Gate (any major finding or missing reviewer blocks) |
|---|---|---|---|---|
| Lifeucate / Mustache Man (chef) v2, parts build | fix first, 4/10 | fix first, 4/10 | ready, 9/10 | **needs correction** |

### Lifeucate / Mustache Man (chef) v2, parts build (`mustache_man_v2`)

File sha256: 6a2d383deee48810af3b2b6e35324f83328abff8763e85defa527f00ef43825f

Gate: **needs correction**

Source photos sent: SOURCE PHOTO 1: reference: chef master profile sheet: 8 views, 175 cm, SOURCE PHOTO 2: reference: chef master profile sheet: head and face, front

Renders sent: RENDER 1: three quarter, as painted, RENDER 2: three quarter, neutral white, shape check, RENDER 3: front, as painted, RENDER 4: front, neutral white, shape check, RENDER 5: side left, as painted, RENDER 6: side left, neutral white, shape check, RENDER 7: rear, as painted, RENDER 8: rear, neutral white, shape check, RENDER 9: detail: face, front, close, RENDER 10: detail: face, three-quarter, close, RENDER 11: detail: back of the head and neck, RENDER 12: detail: hands and tank top

**Claude** (claude-opus-5-5): fix first, 4/10. The model has the right outfit, colours, eyes and brows, but the hair reads as a flat cap instead of the sheet's tall curly mop, and the nose is an oversized cone. A ragged, speckled seam band is still visible on the shorts hem. Fix the hair volume, nose and shorts artefact first, then clean up the wrist, ankle and neck seams.
- major: [RENDER 1 (three quarter, painted), RENDER 5/6 (side left), RENDER 3/4 (front)] hair: The hair reads as a flat cap or beret: a low, flat-topped slab that overhangs the forehead like a visor and sweeps back to a point at the rear. The sheet shows a tall, rounded mop of tight curls with volume on top and at the sides, framing the face. (evidence: SOURCE PHOTO 1 (Front 0, Right 90, Left 270, Overhead), SOURCE PHOTO 2)
- major: [RENDER 9 (face front close), RENDER 10 (face three-quarter), RENDER 6 (side neut] nose: The nose is an oversized truncated cone with flat facets that sticks far out of the face in profile. The sheet's nose is a smaller, soft round bulb sitting close to the face. (evidence: SOURCE PHOTO 2 (head and face, front), SOURCE PHOTO 1 (Right 90))
- major: [RENDER 1, RENDER 2, RENDER 5, RENDER 6 (three quarter and side left)] shorts hem: The lower band of the shorts has a ragged, wavy boundary with scattered light specks. It looks like overlapping layers flickering or a bad texture seam, and the round 1 speck fix has not cleared it. (evidence: SOURCE PHOTO 1 (Front-right 45, Right 90): plain clean hem)
- minor: [RENDER 6 (side neutral), RENDER 10 (face three-quarter)] mustache: The mustache is a flat, ribbed banana-shaped band that juts out from the face like a horn in profile. It lacks the full, curly volume and soft upturned ends of the sheet. (evidence: SOURCE PHOTO 2, SOURCE PHOTO 1 (Right 90))
- minor: [RENDER 3, RENDER 4, RENDER 12 (hands and tank top)] wrists and hands: There is a hard horizontal seam and colour step at each wrist. The hands are flat mitten paddles, where the sheet shows chunky separated fingers. (evidence: SOURCE PHOTO 1 (Front 0))
- minor: [RENDER 2, RENDER 4, RENDER 6 (neutral)] ankles and feet: A visible cut line at the ankles makes the feet read as separate slipper-like shapes with no modelled toes. The sheet shows bare feet with distinct toes. (evidence: SOURCE PHOTO 1 (Front 0, Underneath))
- minor: [RENDER 3, RENDER 4, RENDER 8 (front/rear)] tank top straps: The straps are stiff rectangular planks with dark edge lines where they meet the skin and neckline. The torso of the top is boxy rather than following the chest. (evidence: SOURCE PHOTO 1 (Front 0, Back 180))
- minor: [RENDER 11 (back of head and neck), RENDER 4] neck: The neck is a cylindrical post with a jagged seam where it meets the trapezius and a step line at the collar. (evidence: SOURCE PHOTO 1 (Back 180))
- minor: [RENDER 9, RENDER 10, RENDER 12] ears, face outline, arms: Faceted silhouettes are visible on the ears, cheek line and arms in the close renders. The arms are smooth tubes, missing the sheet's muscular shape. (evidence: SOURCE PHOTO 1 (Front 0), SOURCE PHOTO 2)
- minor: [RENDER 3 (front), RENDER 5 (side)] head proportion: The head is a large ball with a weak jaw, bigger relative to the body than on the sheet, where the head is more oval with a defined chin. (evidence: SOURCE PHOTO 1 (main 175 cm view), SOURCE PHOTO 2)

**Gemini** (gemini-3.8-flash): fix first, 4/10. The model captures the general proportions, face placement, and outfit colours of the chef master profile, but diverges significantly from the reference in geometry. The hands and feet are simplified into mitten and paddle shapes lacking sculpted digits, the hair lacks the sculptural volumetric curl silhouette of the reference, and the nose is overly conical.
- major: [Render 1, Render 3, Render 12] hands: Hands are modelled as mitten/paddle shapes with painted finger grooves rather than individual 3D sculpted fingers as shown in the source design. (evidence: Source Photo 1 (Front 0, Front-right 45, and Underneath views showing distinct sculpted individual fingers))
- major: [Render 1, Render 2, Render 3, Render 4, Render 5, Render 6] feet: Feet are solid rounded blocks lacking individually sculpted toes. (evidence: Source Photo 1 (Front 0, Right 90, and Underneath views showing clear individual sculpted toes))
- major: [Render 1, Render 2, Render 7, Render 8, Render 10, Render 11] hair: The hair is modelled as a continuous rounded helmet/dome with surface displacement and painted texture rather than distinct voluminous curly clusters along the silhouette and neckline. (evidence: Source Photo 1 (turnaround views) and Source Photo 2 (showing distinct 3D curly lobes and tufts))
- major: [Render 1, Render 2, Render 9, Render 10] nose: Nose reads as a pointed conical shape projecting forward rather than a soft, spherical bulbous nose. (evidence: Source Photo 1 (Right 90, Left 270) and Source Photo 2 (close-up))
- minor: [Render 1, Render 2, Render 7, Render 8, Render 12] tank top straps: Shoulder straps appear as separate flat rectangular strips with visible step seams where they connect to the front and rear shirt body. (evidence: Source Photo 1 (Front 0, Back 180, showing seamless continuous A-shirt garment topology))
- minor: [Render 1, Render 5, Render 7, Render 9, Render 10] ears: Ears are simplified hollow cups lacking the sculpted interior ridges (antihelix and concha definition) shown in the reference. (evidence: Source Photo 2 (front face reference showing stylized concha and inner ear sculpting))

**OpenAI** (gpt-4.1): ready, 9/10. This version closely matches the chef master profile sheet, with all major proportions, face, and clothing details correct. Only minor differences remain in the hand/thumb separation and the shorts' leg openings, but these do not impact the overall read. The model is ready for release.
- minor: [RENDER 3: front, as painted] left hand (character's right): The thumb appears to blend into the palm a bit more than in the reference, making the mitten hand less distinct than the source's painted separation. (evidence: SOURCE PHOTO 1: reference: chef master profile sheet: Front 0)
- minor: [RENDER 7: rear, as painted] shorts leg openings: The shorts' leg openings are slightly more squared and less rounded than the reference, making the fit look a bit tighter than the source's looser shorts. (evidence: SOURCE PHOTO 1: reference: chef master profile sheet: Back 180)
