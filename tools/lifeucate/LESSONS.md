# Lifeucate characters: lessons from Milo (Dec 16-17, 2026)

Every one of these cost the owner a round on Milo. A new character starts from this list. Items marked **[gate]** are
checked automatically by `tools/lifeucate/milo/pose_check.py`, which fails the character before any review render.
Each item names the tool in `tools/lifeucate/milo/` that fixes it (run in order by `run.sh`; the shared runner wraps them).

## Size and stance
1. **[gate] Height = the sheet's labelled height.** Milo came out of rigging at 1.70 m for a 1.28 m sheet. `scale.py` scales the
   rig root, never the mesh.
2. **[gate] Feet on y = 0.** A model centred on its hips puts the floor shadow through the waist, and reviewers read it as a
   sliver of geometry.

## Head and face
3. **Head and neck follow the head bone only** (`head_weights.mjs`). Rig-it put chest and arm weight on 41% of the cranium,
   so the face warped when he ran.
4. **[gate] No hair hanging on the forehead.** The image-to-3D build fused a hair lock to the forehead, and its ridge was also
   baked into the normal map. `forelock.py` shortens the lock along its own centre line (cutting it leaves a torn edge) and
   flattens the normal map there.
5. **[gate] Eye anchors (`eye.L` / `eye.R`) on the head bone at the painted eyes** (`facerig.py`). Without them the Workbench
   sits glasses where the head's bulk is, which on a big-haired character is the forehead.
6. **Glasses arms run back to the top of the ears and hook down** (Workbench `mf-dress.js`). Short rods ending beside the
   cheek read as floating.
7. **[gate] Face controls:** eyes look around (the iris slides inside the painted eye), the mouth opens, smiles and frowns, and
   the brows go up and down (`facerig.py`). Painted faces have no eyeballs or mouth inside, so:
   - the jaw-open shape slides out a separate dark mouth piece; stretching the painted lip line alone reads as a smear.
   - brows move as one piece (the brow and the paint round it) with a wide soft band of skin, and the hair at the hairline and
     temples is held still; partial weights on the brow paint leave streaks.
   - **no blink** (owner's choice on Dec 17): eyelids slid over painted eyes read as flat discs. `FACE_LIDS=1` brings them back.
   - **Real eyes fix both** (`eyeballs.py`, Dec 17, owner: "add eyeballs and it will fix the eye looking issues where they
     pull and stretch"): cut the face along the painted eye opening (an exact mesh cut, never vertex snapping, which leaves a
     ragged stretched rim), remove the skin inside, line the hole with a dark socket, and put in a round textured eyeball that
     turns as a node (no stretching). Lids are thin shells round the same centre that rotate shut. Keep the painted gaze as
     the eyeball's rest turn. Fade every face morph to zero at the cut, or the rim tears when the face moves. Budget: about
     2,900 triangles for both eyes; run it last so nothing re-splits the cut.
     The rim must HUG the eyeball (pull the skin near the cut in along the eyeball's radius) and the eye paint left just outside
     the cut must be repainted to skin; otherwise reviewers see dark gaps into the head and a pale ring (review Dec 17, 5/6/9).

## Arms and shoulders
8. **[gate] Shoulder (collarbone) bones** (`arm_rig.py`). A 17-bone rig with no collarbones pinches the deltoid and pulls the
   back skin when an arm goes up. The shoulder bone takes up to 30 degrees of a big lift.
9. **[gate] Palms face forward or in when the arms are up**, never down or out. "Who cheers with their palms down?" The palm
   faces along the elbow's hinge axis, so set the palm direction and the elbow bend together, by aiming the bones.
10. **[gate] Elbows bend in Wave and Cheer** (at least 20 degrees; Milo's Cheer now bends 20-42, Wave 65-125), and the wrists
    follow a beat late. Straight arms read as sticks.
11. **[gate] Arm lift at most 140 degrees from the shoulder bone; upper-arm twist at most 80, forearm twist at most 30.** Do not fix
    twist by clamping it: Milo's 20-degree clamp is what turned his palms down. Bend the forearm about a hinge square to the
    forearm, or the bend also spins it.
12. **Baked armpit shadow.** Image-to-3D bakes the arms-down shadow into the texture; once the arms go up it shows as brown
    smears. `armpit_paint.py` lifts it to the surrounding skin and shirt colour. It also turns pale shirt-white texels on the body skin at the
    armhole to skin colour (they read as a white tuft once that skin stretches).
    **Armpit blend band.** With linear skinning, a narrow chest-to-arm blend under the armpit stretches one strip of skin into a web
    (review r11). `arm_rig.py` blends the torso side over a wide band (TORSO_IN 0.24 S, Y0 0.32 S). Do not force a sleeveless top's
    armhole to the chest alone: the skin under it keeps following the arm and the shirt tears off (tried twice). Keep arm lift
    near 120 degrees and let the shoulder bone add the rest.
    **Skin under clothes follows the clothes.** Give body vertices under a garment the nearest garment vertex's weights, or the skin
    pushes out through it when the arm is up (`arm_rig.py`, SKIN_FOLLOWS_TOP). Repaint a garment's rim fully to the garment colour,
    never partially: a partial repaint at the edge reads as a ragged fringe even at rest (r12). Don't turn pale texels on the skin to
    skin colour (ARMPIT_PALE stays off): it made the hem ragged.
13. **Arm weights from bone heat need the bone tails fixed first.** glTF import points hand and foot tails the wrong way, and that
    put thigh weight in the chest (`heat_weights.py`).

18. **A colour-split garment is never clean: remake it.** Smoothing a jagged edge is not enough on its own: relax the rings inside
    it too (else slivers fold over), smooth the edge skin weights (else neighbouring points on different bones pull into a
    saw-tooth when the arm goes up), use a round tube for the binding (a flat band flips and spikes), give it a plain material, and
    line its inside with skin colour (the body under a split garment has a ragged hole that shows the garment's inside as white
    spikes once the skin slides in a pose). `milo/garment.py`. Round 15 added: walk edge loops straight through pinch points (else
    a loop breaks into open pieces); colour the liner like the shirt except under the arms (point-splat review renders show any
    surface under the shirt as specks); and treat the body's own hole edge the same way (smooth, relax, smooth weights, sink it).
19. **Watch the triangle budget (LOD0 under 100k).** A plain-colour garment can be simplified hard (pyfqmr, edges kept) to pay for
    its binding and liner. Tell the eyes/face thread the number; eyeballs need about 2,900.

22. **[gate] Shoulders keep their shape with the arms up** (`shoulders.py`, run.sh step 11c2; owner Dec 17: "his shoulders squeeze in
    or shrink up, and his arms go up, so it looks weird"). A sleeveless top that stays at the chest while the arm goes overhead
    leaves the arm's skin to bridge the gap alone, and on a build with no torso under the shirt that band tears into strips hanging
    from the armpits. Fix all three together: (a) the top's armhole edge takes part of the arm's motion (0.7: upper arm at the bottom
    of the armhole, shoulder bone on the strap) and the rest of the shirt is solved smooth (harmonic weights), so the cloth rides up
    the side of the chest like a real shirt; (b) the skin round the shoulder takes the shirt's weights near the shirt, fading into a
    harmonic field (never a hard glued/free line: that made saw-tooth spikes); (c) skin hidden under the shirt at rest (proved by
    rays) is dropped, never skin you can see (cutting visible shoulder skin opened holes, tried). Sink the liner and armpit web a
    little deeper so they cannot cross the stretched shell. pose_check counts shoulder skin triangles stretched past 3x per
    arms-up move (Milo: 397 -> 101 in Cheer; limit 150).
23. **Closed lids must read as lids, not discs** (`eyeballs.py`). The socket lip took the painted outline colour, which drew a dark
    ring round a closed lid; make the lip skin, dark only along the top where the sheet has its lash line. Shade the lid darker
    towards the eye corners so it reads round. A squint is the upper lid a third down plus the lower lid a little up; a bigger
    lower-lid rise covers the iris like a flat patch.

## Layers and parts
14. **Separate layers on one skeleton:** body, hair, top, bottoms (`split_parts.py`), and a closet of extra choices
    (`closet.py`). Closet items must get the same shoulder weights (`arm_rig.py` on each).

20. **Don't keep a scanned garment's own edge; cut the garment fresh.** The build's armhole followed texel colour (a deep wavy notch),
    and no smoothing fixed it (r14-r16). A new tank top wrapped over the torso and cut by simple shapes (hem, U armholes, scoop neck)
    fixed it in one go. Below the straps give it no arm weight, or raising an arm drags the armhole into a notch again.
21. **Look under the clothes before fixing the armpit.** The build had almost no torso under the shirt (only the shirt was modelled),
    so with an arm up you saw through the armhole. Fill it with a skin surface weighted chest -> upper arm; cutting the torn skin
    fringe off the arm instead opened holes (the arm's own surface is thin there).

## Reviews and showing work
15. **Check close-ups yourself first:** front, side and back at the raised pose of every move, face close-ups, and glasses.
    Reviewer scores alone are not proof.
16. **Show the owner before/after frames** at the angles he flagged.
17. **The three-AI gate binds to the file's sha256.** A passed file is never overwritten: a fix is a new library id.

24. Shards on the shirt with the arms up can be the shirt's own inside lining or armpit patch, not body skin: check by tinting materials (chibi_view cfg.tint) before changing body weights. The liner (shell turned inside out, single-sided) should sit exactly on the shell, not sunk inward; armpit-web triangles hidden under the shirt at rest are dropped (shoulders.py SH_LINER_ON_SHELL, SH_WEB_DROP).
25. Closed eyelids: a lid shell concentric with a flush, flat-fronted eyeball reads as a flat disc; dome it slightly (eyeballs.py EYE_LID_DOME 0.03, kept inside +-40 deg so it never pokes through the brow or cheek), tone it to the face (EYE_LID_TONE 0.93) and keep the painted rim lash line light (EYE_RIM_LASH 0.5).
26. Eye sockets: a bare cut rim (even hugged to the eyeball) reads ragged and never lines up with separate lid shells. eyeballs.py now adds a thin skin lip (EYE_FLAP, EYE_LIP_DEG 2.5) that starts on the exact rim vertices and rolls onto the eyeball, vertex-coloured from face texels just outside the opening (never the rim's own texels: they carry eye paint and streak), shaded where it folds in; lids use the same colour and open just under it.
27. Armhole ride (shoulders.py SH_EDGE_ARM): 0.7 kept skin stretch low but rolled the armhole into a sleeve and folded the shirt over the shoulder in Cheer (owner Dec 17); 0.5 keeps the tank-top shape. The stretch gate (pose_check SHOULDER_TEAR) is 250: the armpit skin itself stretches when the arm goes overhead.
