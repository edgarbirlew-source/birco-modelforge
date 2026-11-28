# Boss 429 v3: wire frame from the photos, then a panel skin over it (2026-11-28)

Edgar asked for the Boss 429 to be made by first building a wire frame from his photos and then a skin piece by piece over it.

1. **Frame from the photos** (`frame_profile.py`): the top silhouette of the two near-side-on photos (photo 2 stock car, photo 4)
   measured against the wheel centres, with camera perspective scaled out so the end-to-end length is the published 4.76 m
   (saved as `q1.npy`, `q3.npy`: y from the front axle, z up, metres). Those lines set the Boss spec in
   `recon/pony_v2/pony_g1.py` (`SPECS['boss429']`): hood, windshield base and header, roof, fastback, deck, overhangs.
   Wheelbase 2.743 m, track 1.49 m, width 1.81 m are the published figures. `--frame=OUT.json` writes the frame
   (section rings, long lines, design curves); `frame_glb.py OUT.json frame.glb q1.npy q3.npy` draws it as a model.
2. **Panel skin**: the body is built on the frame's sections, then `split_panels()` cuts it on the door, hood and deck
   planes into 14 named panels (`body_shell_hood`, `_door_l`, ...). Neighbours share the exact same edge and keep the whole
   skin's shading normals, so there is no gap or step and reflections run across the seams.
3. **Fitting rounds** (`fit_all.py`, uses `recon/photo_fit.py`): a camera is solved for each of the 5 photos and the outline
   scored (FACES=60000 for the decimated copy; 15000 is too coarse for a 430k model). Round results: hood and deck 3 cm high,
   nose and tail corners too wide in plan (taper 14-17 %), windshield header 5 cm back. Final 0.937-0.958 per photo.

Build: `python3 recon/pony_v2/pony_g1.py out.glb --car=boss429 --q=1.5 --qbody=2.0 --frame=frame.json` (430k triangles).
Gates: `MF_FEATURES=out.features.json MF_SEAMS=engine/fuse/integrity_seams_boss429.json python3 recon/sedan/gates.py out.glb out.glb g.json`
(the size/outline/profile parts compare with itself here; smooth, overlap, orphan are the real checks; the tris gate is the
100k game limit and does not apply). `views.py in.glb out.jpg paint|panels|zebra|clay` renders six views on the CPU.
The helper scripts were written in a scratch folder (`/home/claude/b4`); adjust the paths at the top to rerun them.
Gotchas: the pony stations assume a windshield near y 0.9, so the Boss adds dense rings over its header (y -0.3..0.47);
the chin spoiler must stay inside the nose width or it reaches the wheels; wheel-well liner faces must stay with one panel.
