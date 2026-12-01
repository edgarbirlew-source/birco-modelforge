# Release review: Claude, Gemini and OpenAI

2026-12-01T14:32:01.068Z

| Model | Claude | Gemini | OpenAI | Result (2 of 3 ready = release) |
|---|---|---|---|---|
| Cohen v2 · new body (his head, clean kid body, tank top and shorts) | fix first, 4/10 | fix first, 4/10 | fix first, 5/10 | fix first (0 of 3 ready) |

### Cohen v2 · new body (his head, clean kid body, tank top and shorts) (`cohen_talk_v2`)

Pictures: cohen_talk_v2.jpg, extra 1_body_front_34_side_back.jpg, extra 2_neck_shoulders.jpg, extra 3_cheer_legs_shoes.jpg

**Claude** (claude-opus-5-5): fix first, 4/10. The new body has good, believable kid proportions, an even skin tone, and the Cheer move deforms acceptably. However, the neck join into the scanned head is clearly broken, with torn flaps, a visible seam and mismatched patches around the ears and nape. The tank top straps and armholes also have jagged edges, so fix the neck blend and clean up the garment edges before release.
- major: Neck join (sides, under the ears): The profile right and left close-ups show jagged, torn-looking edges where the head scan meets the new neck. Irregular skin flaps stick out against the background below the ears and jaw, and darker scan patches don't blend into the body skin.
- major: Nape / back of neck: The neck back and nape views show a visible horizontal seam and a tone change where the scanned neck skin meets the body neck. There are blotchy darker patches and a stepped edge below the hairline.
- major: Neck front / collar: In the 3/4 and side views a raised collar-like ridge or ledge rings the neck where the head mesh overlaps the body, so the neck looks like a separate tube.
- major: Tank top straps / armhole edges: The strap and armhole edges are ragged and saw-toothed instead of clean hems (visible at both shoulders in the torso and neck front views). The armhole cut-outs also show odd squared notches at the sides of the chest.
- minor: Ears: In the profile views the ear inner detail looks smeared and the outline is broken where the hair meets the ear.
- minor: Mouth: In the eyes close-up the lips read as a thin pale smear with a muddy texture.
- minor: Shoes: The sneakers are very plain blocky shapes with a slightly bulky sole compared with the slim legs, and the ankle top edge is jagged.
- minor: Shorts: The shorts are flat black with no seams or waistband detail, which looks slightly unfinished next to the realistic head.

**Gemini** (gemini-3.8-flash): fix first, 4/10. Fix first. While the scanned face and overall proportions are decent, the neck seam is unmerged with severe jagged poly edges encircling the entire neck, and the flat body shader clashes heavily with the photoreal head scan.
- major: Neck: The seam connecting the scanned head mesh to the new body mesh is completely unstitched and raw, leaving harsh, jagged saw-tooth polygon edges wrapping all the way around the throat, sides, and nape.
- major: Body Skin: The body skin is a flat, untextured, muddy monochrome brown that abruptly clashes with the photographic lighting and complex tones of the scanned head.
- minor: Tank Top: The collar and armhole borders are faceted and jagged with stepped polygon edges and no defined hem or geometry thickness.
- minor: Shoes: The sneakers appear melted, lumpy, and underdeveloped, lacking defined paneling, sole borders, or crisp geometry.

**OpenAI** (gpt-4.1): fix first, 5/10. The new body is clean and the clothing fits well overall, but the neck join is a major issue: the seam is harsh, with mismatched tones and visible geometry problems from all angles. The tank top edges could be softened for realism. Please blend the neck join and fix the geometry for a believable, seamless avatar before release.
- major: neck join (front and back): Visible seam and mismatched skin tone between the scanned head and the new body; the join is harsh and not blended, especially obvious at the nape and under the chin.
- major: neck join (side views): Jagged, faceted edge and visible geometry mismatch where the head meets the neck, with some polygon stretching and shading artifacts.
- minor: tank top edges (shoulders and arms): Tank top edges are too sharp and geometric, lacking the soft, natural look of real clothing; some edges float slightly above the skin or cut into the shoulder.
- minor: body proportions: The transition from the realistic scanned head to the generic body is a bit abrupt, making the head look slightly oversized or mismatched in style compared to the body.
