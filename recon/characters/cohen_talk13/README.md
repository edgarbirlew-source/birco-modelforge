# Cohen talking full body (full13)

`talk13.py` builds one GLB from three inputs: the ears13 head (the approved v7 face plus the ears13 ears), the body and clothes from `cohen_assembled/assemble.py` (run with `NO_HEAD=1`), and the v8 face rig's moves.

- **Face shapes** are `pose7.posed(w) - posed({})` added onto the v7 head:
  - baseline vertices take the change directly;
  - refined ear-zone vertices take it by barycentric weights on the baseline triangles;
  - ear-zone vertices are locked, so the ears never move.
- **Picker shapes** are jawOpen, smile, blink, pucker, funnel, browsUp, frown and lipsApart.
- **Clips** are his spoken line, smile and blink, frame by frame. They are stored as PCA basis morphs plus weight animation, with no head turn.
- **Mouth inside** is its own lit mesh with the same morphs. The pouch, teeth and tongue come from the v8 rig.
- **Paint**: photo-painted parts are marked `mf_as_painted` with `KHR_materials_unlit`.
- **Clean-up**: the old scan skin that the body's neck piece left inside the head is removed.

    NO_BALD=1 OLD_EAR=1 HAIR_STYLE=none python talk13.py ears13.npz body.glb body.glb.head.npz out.glb

The inputs and outputs are private (owner photos), so no media is committed.
