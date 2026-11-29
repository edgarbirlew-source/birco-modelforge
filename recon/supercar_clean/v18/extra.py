# v20: modelled parts from an npz (glTF frame): *_V, *_F; material by name
_pz = np.load(os.environ['EXTRA_NPZ'])
_mt = {'pocket': mk('trim_satin_intake', (0.02, 0.02, 0.022), 0.1, 0.55), 'lip': mk('trim_gloss_black', (0.012, 0.012, 0.014), 0.2, 0.18, coat=0.8),
       'bezel': mk('trim_lamp_bezel', (0.25, 0.25, 0.27), 1.0, 0.22), 'lamphousing': mk('trim_lamp_housing', (0.12, 0.12, 0.13), 0.9, 0.3),
       'lens': mk('light_head_lens', (0.30, 0.31, 0.33), 0.85, 0.12, coat=1.0), 'taillens': mk('light_tail_lens', (0.75, 0.03, 0.03), 0.0, 0.12, coat=1.0, emit=(0.8, 0.02, 0.02), es=0.8), 'drl': mk('light_drl', (0.9, 0.92, 0.95), 0.0, 0.3, emit=(0.9, 0.93, 1.0), es=2.0)}
for _k in sorted({k[:-2] for k in _pz.files}):
    _V = _pz[_k + '_V']; _F = _pz[_k + '_F']
    _Vb = np.c_[_V[:, 0], -_V[:, 2], _V[:, 1]]
    _m = next(v for kk, v in sorted(_mt.items(), key=lambda t: -len(t[0])) if kk in _k)
    mesh_obj(_k, (_Vb, _F), _m, root)
    print('extra part', _k, len(_F))
    if float(os.environ.get('EXTRA_DEC', '1')) < 1:                     # game copy: lighter parts
        _o = bpy.data.objects[_k]; _md = _o.modifiers.new('dec', 'DECIMATE'); _md.ratio = float(os.environ['EXTRA_DEC'])
        _me = bpy.data.meshes.new_from_object(_o.evaluated_get(bpy.context.evaluated_depsgraph_get())); _o.modifiers.clear(); _o.data = _me
        print('  decimated to', len(_me.polygons))
