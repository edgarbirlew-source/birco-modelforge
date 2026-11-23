import bpy,sys,bmesh
argv=sys.argv[sys.argv.index("--")+1:]
bpy.ops.wm.open_mainfile(filepath=argv[0])
sc=bpy.context.scene
ob=[o for o in sc.objects if o.type=='MESH'][0]; arm=[o for o in sc.objects if o.type=='ARMATURE'][0]
me=ob.data
bm=bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
pid=[-1]*len(bm.verts); n=0
for v in bm.verts:
    if pid[v.index]>=0: continue
    st=[v]; pid[v.index]=n
    while st:
        x=st.pop()
        for e in x.link_edges:
            y=e.other_vert(x)
            if pid[y.index]<0: pid[y.index]=n; st.append(y)
    n+=1
edges=[(e.vertices[0],e.vertices[1]) for e in me.edges]
rest=[ (me.vertices[a].co-me.vertices[b].co).length for a,b in edges]
worst={}
for act in [a.name for a in bpy.data.actions]:
    a=bpy.data.actions[act]; arm.animation_data_create(); arm.animation_data.action=a
    try: arm.animation_data.action_slot=a.slots[0]
    except Exception: pass
    f0,f1=a.frame_range
    for k in range(5):
        f=f0+(f1-f0)*k/4; sc.frame_set(int(f))
        dg=bpy.context.evaluated_depsgraph_get(); em=ob.evaluated_get(dg).to_mesh()
        per={}
        for i,(a_,b_) in enumerate(edges):
            if rest[i]<1e-5: continue
            r=(em.vertices[a_].co-em.vertices[b_].co).length/rest[i]
            per.setdefault(pid[a_],[]).append(r)
        for p,rs in per.items():
            rs.sort(); q=rs[int(len(rs)*0.95)] if len(rs)>20 else rs[-1]
            if q>worst.get(p,(0,))[0]: worst[p]=(q,act,round(k/4,2))
        ob.evaluated_get(dg).to_mesh_clear()
for p,(q,act,t) in sorted(worst.items(),key=lambda t:-t[1][0])[:15]:
    print("STRETCH pc%d q95=%.2f %s t=%s"%(p,q,act,t))
