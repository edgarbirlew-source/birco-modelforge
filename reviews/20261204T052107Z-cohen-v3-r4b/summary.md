# Release review: Claude, Gemini and OpenAI

2026-12-04T05:21:32.423Z

| Model | Claude | Gemini | OpenAI | Gate (any major finding or missing reviewer blocks) |
|---|---|---|---|---|
| Cohen v3 · his face on a clean kid body (candidate) | fix first, 6/10 | fix first, 6/10 | ready, 9/10 | **needs correction** |

### Cohen v3 · his face on a clean kid body (candidate) (`cohen_talk_v3`)

File sha256: none

Gate: **needs correction** (no file hash: the review is not tied to a candidate file; no source photos were sent, so nobody could compare the model with the real subject; Anthropic: missing reference: Photos of the real Cohen (face, hair at the back and sides, ears) to confirm the hairline, hair volume and skin tone; Close-ups of the Walk, Jump, Flip, Point and Interact moves and the smile/blink clips)

Source photos sent: none

Renders sent: RENDER 1: extra 1_body_front_34_side_back.jpg, RENDER 2: extra 2_neck_shoulders.jpg, RENDER 3: extra 3_moves_hands_legs_shoes.jpg

**Claude** (claude-opus-5-5): fix first, 6/10. The body, the tank top and shorts fit, the wrists and hands, the neck-to-body skin match and the moves all look clean and believable. The head still needs work before release: the back of the hair is a flat, angular helmet shape. The hairline behind the right ear is jagged with stray bits, and blotchy photo-paint patches remain by the ears. Smooth the hair silhouette and edge, tidy the ear areas, and remove the stray slivers at the shoe heels.
- major: [2 – profile right / profile left] hair silhouette at the back of the head: The back of the hair is a hard, flat-cut shape: a straight diagonal edge runs from the crown to a sharp point at the nape, with a sharp corner. It reads as a polygonal helmet, not rounded hair over a skull. (evidence: none)
- major: [2 – behind the right ear] hairline behind the right ear: The hair edge behind the ear has a jagged stair-step notch. Little ragged bits of the scan hair and edge stick out beside the ear, so it is not the one even, smooth trimmed line asked for. (evidence: none)
- minor: [2 – behind the right ear, behind the left ear, profile left] skin beside and behind the ears / lower cheeks: Reddish, blotchy photo-paint patches stay on the cheek just in front of and below the ears and around the ear base. They don't match the even body skin tone on the neck below. (evidence: none)
- minor: [2 – nape close / neck back] nape hair edge: The trimmed line is mostly even but still has a slight wave and a small notch toward the right side. The hair ends in a razor-sharp cut with no softening, so it looks pasted on. (evidence: none)
- minor: [2 – under the chin, neck front] jaw/ear edge of the scanned head: Small stray light fragments and slivers show at the edge of the head shell near the left ear and jaw. There is a faint notch at the jaw-neck crease on the left side. (evidence: none)
- minor: [3 – shoes, back] sneaker heels: Thin grey see-through vertical slivers sit at the back of both heels near the sole. They look like stray geometry or a clipping artifact. (evidence: none)
- minor: [1 – front / 2 – neck front] face texture: The scanned face is soft and slightly blurry next to the crisper body and clothes, and the eyes read small and dull. (evidence: none)
- missing reference: Photos of the real Cohen (face, hair at the back and sides, ears) to confirm the hairline, hair volume and skin tone; Close-ups of the Walk, Jump, Flip, Point and Interact moves and the smile/blink clips

**Gemini** (gemini-3.8-flash): fix first, 6/10. Fix first. While the general proportions and clothing fit are acceptable, there is a visible open hole behind the left ear with a dangling stray geometry spike, along with a jagged seam where the head mesh meets the neck on the left side.
- major: [render 2 (under the chin, neck front) and render 3 (Talk, jaw open)] left ear / jaw connection: Unstitched gap and floating stray mesh sliver behind the ear (evidence: A clear hole shows the grey background directly through the space behind the left earlobe, accompanied by a detached, dangling spike of mesh poking downward under the ear.)
- major: [render 2 (neck front)] lower jaw / upper neck seam: Stepped geometry seam and jagged skin overlap (evidence: Along the subject's left jaw-to-neck transition, a sharp jagged edge and stepped shelf are clearly visible where the head scan layer meets the base neck.)
- minor: [render 2 (nape close)] hair / nape line: Floating hair artifact (evidence: A thin stray hair sliver hangs detached on the skin below the trimmed hair hem on the left side of the nape.)
- minor: [render 3 (shoes, back)] heel seam of left shoe: Mesh clipping / seam gap artifact (evidence: A thin vertical white line/tear is visible running up the rear seam of the left shoe heel.)
- minor: [render 3 (Cheer, shoulder in Cheer)] shoulders and deltoids: Collapsing rigging deformation (evidence: Raising the arms into the Cheer pose causes severe pinch and volume loss across the deltoids and armpits, making the upper arms appear unnaturally spindly.)

**OpenAI** (gpt-4.1): ready, 9/10. This is a strong, believable kid avatar with clean proportions, smooth skin tone transitions, and no major defects. The neck and head join is much improved and only shows a faint seam up close, which is not noticeable in typical use. Clothing fits well and all moves look natural. Ready for release.
- minor: [RENDER 2: extra 2_neck_shoulders.jpg] neck join (close-ups: neck back, behind ears, nape close): There is a faint, slightly visible seam line around the jaw-neck crease and behind the ears, but it is subtle and not distracting at normal viewing distance. (evidence: none)
