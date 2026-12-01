# Release review: Claude, Gemini and OpenAI

2026-12-01T15:29:56.801Z

| Model | Claude | Gemini | OpenAI | Result (2 of 3 ready = release) |
|---|---|---|---|---|
| Cohen v2 · new body (his head, clean kid body, tank top and shorts) | fix first, 4/10 | fix first, 4/10 | fix first, 5/10 | fix first (0 of 3 ready) |

### Cohen v2 · new body (his head, clean kid body, tank top and shorts) (`cohen_talk_v2`)

Pictures: cohen_talk_v2.jpg, extra 1_body_front_34_side_back.jpg, extra 2_neck_shoulders.jpg, extra 3_cheer_legs_shoes.jpg

**Claude** (claude-opus-5-5): fix first, 4/10. The new body, tank top and shorts look clean and proportioned like a slim 12-year-old, and the Cheer move deforms acceptably. However, the join between the scanned head and the new neck is badly broken: there are torn, stair-stepped skin flaps, a hard nape hairline, and a clearly lighter head tone than the body. Fix the neck blend and match the skin tones before release.
- major: Neck join (sides and nape): The neck does not blend into the scanned head. In both profile views and the nape shot there is a jagged, torn-looking edge where the scanned head's lower skin overlaps the new neck. There are visible stair-stepped flaps and patches of a different skin tone and texture, with lighter scan skin over t
- major: Neck front / tank top neckline: In the neck-front view, ragged scan-skin fragments sit on the collarbone area just above the V-neck. The tank strap edges near the neck also look torn and jagged rather than clean hems.
- major: Nape hairline: The scanned hair ends in a hard, blotchy cut-off over the neck. There is a blurry, smeared texture band and no natural hairline.
- major: Skin tone match head vs body: The face and head scan are noticeably lighter and pinker than the uniform brown body skin. This is visible in the full-body and neck shots, so the head reads as a different person's.
- minor: Ears: The ears show smeared, low-resolution scan texture and odd dark fragments inside the ear in the profile views.
- minor: Mouth / eyes close-up: The lips and teeth area is blurry, with a pinkish sliver of mouth geometry. The eyes are half-closed and soft in the close-up, but acceptable for the scan.
- minor: Shoes: The sneakers are very plain, with a blocky, oversized sole that reads as a slipper or clog. The shoe collar sits stiffly away from the ankle in the side close-up.
- minor: Tank top: The tank top is very long and has a slightly flat, slab-like hem over the shorts. The shoulder straps are thin and almost pinched at the top of the shoulder.
- minor: Cheer pose shoulders: With the arms raised in Cheer, the shoulder and armhole region of the tank stretches slightly. The deltoid shape flattens but stays acceptable.

**Gemini** (gemini-3.8-flash): fix first, 4/10. Fix first. While the body proportions fit the target age well, the neck and nape junction has a raw, jagged boundary that is not properly welded or blended with the head scan, and the shoulder weight painting collapses severely when the arms are raised.
- major: Neck and nape seam: Severe unblended and jagged mesh seam where the scanned head cut-off meets the new base body. The nape and sides of the neck display raw polygon boundary edges, color discrepancies, and broken normal shading.
- major: Shoulders and armpits (Cheer pose): Poor skin weighting causes significant volume collapse and unnatural creasing around the deltoids and armpits during arm elevation.
- minor: Tank top: The collar and armhole borders show jagged, stepped geometry and uneven cutout edges rather than clean, hemmed cloth topology.
- minor: Skin texture / shading transition: Noticeable clash between the photographic diffuse texture on the head/face and the flat, untextured shader used on the torso and limbs.
- minor: Shoes: Lumpy and poorly defined sneaker geometry with faceted, blobby contours around the ankles and soles.

**OpenAI** (gpt-4.1): fix first, 5/10. The new body and outfit are proportioned well for a slim 12-year-old, and the clothing fits cleanly overall. However, the neck join is visibly broken from all angles, with holes, jagged edges, and mismatched textures, especially at the nape and under the ears. This must be fixed before release, as it breaks the realism and believability of the avatar. The rest of the model is clean and ready once the neck join is properly repaired and blended.
- major: neck join (front and back): Severe mismatches and torn, jagged geometry between the scanned head and the new body; visible holes, floating polygons, and texture mismatches at the neck join, especially at the nape and under the ears.
- major: nape hairline: Hair texture and mesh are not blended into the new neck, leaving a floating, cut-off appearance and visible gaps.
- major: neck profile (both sides): Polygon tearing and visible gaps between the head and neck, with jagged, unfinished edges.
- minor: tank top edges (shoulders and arms): Edges are slightly wavy and not fully smooth, but this is minor compared to the neck issues.
