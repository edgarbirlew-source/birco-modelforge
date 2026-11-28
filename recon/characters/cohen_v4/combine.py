import trimesh, numpy as np
D='/tmp/claude-0/cohen/v4/'
names=['body_t','part_sleeve.R','part_sleeve.L','p_hand.R','p_hand.L']
ms=[trimesh.load(D+n+'.ply',process=False) for n in names]
lab=np.concatenate([np.full(len(m.faces),i) for i,m in enumerate(ms)])
c=trimesh.util.concatenate(ms); np.save(D+'skin_partid.npy',lab)
print('skin faces',len(c.faces))
trimesh.Scene(c).export(D+'skin.glb')
