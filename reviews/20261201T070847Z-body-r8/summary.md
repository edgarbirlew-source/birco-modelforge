# Release review: Claude, Gemini and OpenAI

2026-12-01T07:09:03.423Z

| Model | Claude | Gemini | OpenAI | Result (2 of 3 ready = release) |
|---|---|---|---|---|
| Cohen (fixed: hands, eyes, chin) · layers, all moves, voice | fix first, 5/10 | fix first, 4/10 | ready, 9/10 | fix first (1 of 3 ready) |

### Cohen (fixed: hands, eyes, chin) · layers, all moves, voice (`cohen_talk_v1`)

Pictures: cohen_talk_v1.jpg, extra 1_body_front_34_side_back.jpg, extra 2_neck_shoulders.jpg, extra 3_cheer_legs_shoes.jpg

**Claude** (claude-opus-5-5): fix first, 5/10. Cohen's head, neck, shoulders and hoodie now read well, and his overall proportions suit a slim 12-year-old with no stretched neck or torn shoulders. The lower half is not ready: the shorts have a boxy waistband that pops out in Cheer, a ragged, too-short hem, bulky boot-cuff socks, and chunky boot-like shoes instead of crew socks and sneakers. Fix the shorts, socks and shoes, and refresh the thumbnail, before release.
- major: Shorts waistband (Cheer front, side and from below): When he raises his arms, the waistband shows as a flat, solid black rectangular slab that sticks out past the shorts like a separate box. From below, the shorts top looks hollow and ragged, with a dark gap and a light sliver showing between the hoodie and the shorts.
- major: Shorts hem: The hem is jagged and torn-looking on all sides, especially the side and back in the knee shots, and is not a clean level edge. The shorts end mid-thigh, well above the knee, instead of knee-length as in his photos.
- major: Socks: The socks read as thick, lumpy, fur-like boot cuffs rather than slim black crew socks. The texture is blotchy and the top edge is uneven.
- major: Shoes: The shoes are chunky, rounded, boot or clog shapes with a thick stepped sole, not low black sneakers. The thumbnail render still shows pale grey shoes, which does not match the round-8 black shoes.
- minor: Knees: A visible dent or crease line remains across the front and side of the knee, giving a slightly faceted joint on otherwise smooth legs.
- minor: Hair (side and back): In profile the hair reads as a heavy, flat helmet shape with a hard back edge, rather than soft hair.
- minor: Lower legs and arms: The shins and forearms look a little thin and stick-like compared with the bulky hoodie and footwear. This is acceptable for a slim kid, but it stands out next to the chunky boots.

**Gemini** (gemini-3.8-flash): fix first, 4/10. The model still exhibits heavy uncleaned photogrammetry scan defects, including torn knee joints, lumpy blobby footwear, and severe mesh tearing/clipping at the waist during movement animations.
- major: Knee joints: Visible horizontal seams and gaps/tears cut across both knees in the standing bind pose, and the side profile shows severely faceted, angular geometry around the patella and shin.
- major: Shoes and socks: The footwear geometry is lumpy, bloated, and asymmetrical, resembling melted blobs rather than clean athletic sneakers and socks.
- major: Waist and shorts (Cheer pose): When the torso extends during the cheer animation, severe stretching, clipping, and dark open voids occur along the waistband and under the hem.
- minor: Hair mesh: The hair is a solid, lumpy photogrammetry helmet with baked lighting artifacts and jagged perimeter edges.
- minor: Hands: Fingers appear flat, fused, and blobby with muddy texture baking rather than clearly defined digits.
- minor: Neck and jawline: The neck forms a stiff, rigid cylinder with harsh polygonal contouring under the chin in side profile.

**OpenAI** (gpt-4.1): ready, 9/10. The model is well-proportioned for a slim 12-year-old and matches the clothing and pose described. The neck, shoulders, and limbs are smooth and natural, with no visible holes, tears, or blocky geometry. The clothing fits correctly, with no floating or intersecting parts, and the shoes and socks look clean and properly placed. This is ready for release as the base body for Cohen.

