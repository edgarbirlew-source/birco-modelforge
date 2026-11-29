# Cohen in layers (`cohen_layers_v1`)

Built from `cohen_avatar_v6` (PR #344). See `docs/PEOPLE_LAYERS.md` for the rule, the format and the steps.
`cls_v6.npy` is the per-face layer label of v6 (0 head skin, 1 hair, 2 top, 3 bottoms, 4 leg skin, 5 sock,
6 hands, 7 shoes), mapped from the v5 labels by nearest face. Set `MF_WORK` to a private folder; `joints.py`
writes `joints.json` there, which the other scripts read.

    python joints.py -- cohen_avatar_v6.glb
    python build_base.py -- cohen_avatar_v6.glb cls_v6.npy out/base.glb
    python build_closet.py -- out/base.blend out/base_ub.npz closet cohen_layers_v1
    python gate.py -- closet/cohen_layers_v1_closet.blend body__base,hands__base,hair__beanie,top__longsleeve,bottoms__photo,shoes__hightops walk
