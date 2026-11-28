# Blender: procedural relaxed hands (palm, 4 fingers x 3 phalanges, thumb x 3, nails), voxel-unioned, placed at the wrists
import bpy, bmesh, numpy as np, json, sys, math
OUT='/tmp/claude-0/cohen/v5/'
J=json.load(open('/tmp/claude-0/cohen/v4/joints_arm.json'))
def capsule(a,b,ra,rb,seg=20,rings=8):
    a=np.array(a,float); b=np.array(b,float); d=b-a; L=np.linalg.norm(d); w=d/L
    u=np.cross(w,[1,0,0]); 
    if np.linalg.norm(u)<0.1: u=np.cross(w,[0,0,1])
    u/=np.linalg.norm(u); v=np.cross(w,u)
    V=[];F=[]
    prof=[]   # (axial pos, radius)
    for i in range(rings+1):
        t=math.pi/2*i/rings; prof.append((-ra*math.cos(t), ra*math.sin(t)))
    for i in range(1,9): s=i/9; prof.append((L*s, ra+(rb-ra)*s))
    for i in range(rings+1):
        t=math.pi/2*i/rings; prof.append((L+rb*math.sin(t), rb*math.cos(t)))
    for (ax,r) in prof:
        for j in range(seg):
            th=2*math.pi*j/seg; V.append(a+w*ax+r*(math.cos(th)*u+math.sin(th)*v))
    n=len(prof)
    for i in range(n-1):
        for j in range(seg):
            p=i*seg+j; q=i*seg+(j+1)%seg; F+=[[p,q+seg,q],[p,p+seg,q+seg]]
    return np.array(V),np.array(F)
def ellipsoid(c,ax,seg=24,rings=12):
    c=np.array(c); V=[];F=[]
    for i in range(rings+1):
        ph=math.pi*i/rings
        for j in range(seg):
            th=2*math.pi*j/seg; V.append(c+np.array([math.sin(ph)*math.cos(th),math.cos(ph),math.sin(ph)*math.sin(th)])@ax)
    for i in range(rings):
        for j in range(seg):
            p=i*seg+j; q=i*seg+(j+1)%seg; F+=[[p,q,q+seg],[p,q+seg,p+seg]]
    return np.array(V),np.array(F)
def rotz(t): c,s=math.cos(t),math.sin(t); return np.array([[c,-s,0],[s,c,0],[0,0,1.0]])
def rotx(t): c,s=math.cos(t),math.sin(t); return np.array([[1,0,0],[0,c,-s],[0,s,c]])
# local hand frame: +y distal (down the hand), +x palm side (toward the body), +z thumb side (forward)
def build_local():
    parts=[]; bones={}
    # wrist stub (goes up inside the cuff)
    parts.append(capsule([0,-0.045,0],[0,0.012,0],0.024,0.022,24))
    # palm: a few overlapping ellipsoids for a soft box
    parts.append(ellipsoid([0.001,0.040,0.002],np.diag([0.0118,0.042,0.031])))
    parts.append(ellipsoid([-0.002,0.050,0.000],np.diag([0.0100,0.030,0.030])))
    parts.append(ellipsoid([0.007,0.030,0.019],np.diag([0.010,0.024,0.014])))   # thenar pad
    fingers={'index':(0.024,[0.032,0.021,0.017],0.0082),'middle':(0.008,[0.035,0.023,0.018],0.0084),
             'ring':(-0.009,[0.033,0.022,0.017],0.0079),'pinky':(-0.025,[0.026,0.017,0.015],0.0068)}
    curl={'index':(22,34,16),'middle':(27,40,18),'ring':(32,45,20),'pinky':(36,48,22)}
    nails=[]
    for name,(z0,lens,r) in fingers.items():
        base=np.array([-0.001,0.074 if name in('index','middle','ring') else 0.069,z0])
        if name=='middle': base[1]+=0.003
        R=np.eye(3); p=base; spread={'index':3,'middle':0,'ring':-3,'pinky':-6}[name]
        R=R@rotx(math.radians(spread))
        for k,(Lk,ck) in enumerate(zip(lens,curl[name])):
            R=R@rotz(math.radians(-ck))      # bend toward the palm (+x)
            d=R@np.array([0,1.0,0]); q=p+d*Lk
            rk=r*(1-0.10*k); parts.append(capsule(p,q,rk*1.06,rk*(0.80 if k==2 else 0.93),18,6))
            bones['%s%d'%(name,k+1)]=(p.copy(),q.copy())
            if k==2: nails.append((name+'3',p+d*Lk*0.62,d,R,np.array([-1.0,0,0])))
            p=q
    # thumb: from the base of the palm, toward the front and down, curls across the palm
    p=np.array([0.006,0.016,0.022]); R=rotx(math.radians(-30))@rotz(math.radians(-14))
    for k,(Lk,rk) in enumerate([(0.030,0.0115),(0.026,0.0098),(0.021,0.0090)]):
        R=R@rotz(math.radians(-[0,14,12][k]))
        d=R@np.array([0,1.0,0]); q=p+d*Lk; parts.append(capsule(p,q,rk,rk*0.95,18,6)); bones['thumb%d'%(k+1)]=(p.copy(),q.copy())
        if k==2: nails.append(('thumb3',p+d*Lk*0.62,d,R,np.array([-0.4,0,1.0])/np.hypot(0.4,1.0)))
        p=q
    return parts,bones,nails
parts,bones,nails=build_local()
res={}
for side,key in (('L','R'),('R','L')):   # joints_arm uses R for +x (= Cohen's left)
    el=np.array(J['elbow.'+key]); wr=np.array(J['wrist.'+key])
    Y=(wr-el); Y/=np.linalg.norm(Y)
    sx=1 if side=='L' else -1
    X=np.array([-sx,0,0.0]); X-=Y*(X@Y); X/=np.linalg.norm(X)
    Z=np.cross(X,Y); 
    if Z[2]<0: Z=-Z
    M=np.stack([X,Y,Z],1)   # local -> world
    T=lambda P: (np.asarray(P)@M.T)+wr
    allV=[];allF=[];off=0
    for V,F in parts: allV.append(T(V)); allF.append(F+off); off+=len(V)
    V=np.concatenate(allV); F=np.concatenate(allF)
    me=bpy.data.meshes.new('h'+side); me.from_pydata(V.tolist(),[],F.tolist()); ob=bpy.data.objects.new('hand_'+side,me); bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.objects.active=ob; ob.select_set(True)
    m=ob.modifiers.new('rm','REMESH'); m.mode='VOXEL'; m.voxel_size=0.0009; m.adaptivity=0
    bpy.ops.object.modifier_apply(modifier='rm')
    s=ob.modifiers.new('sm','CORRECTIVE_SMOOTH'); s.iterations=6; s.use_only_smooth=True
    bpy.ops.object.modifier_apply(modifier='sm')
    d=ob.modifiers.new('dc','DECIMATE'); d.ratio=min(1.0,11000/len(ob.data.polygons)/2)
    bpy.ops.object.modifier_apply(modifier='dc')
    bpy.ops.object.modifier_add(type='TRIANGULATE'); bpy.ops.object.modifier_apply(modifier='Triangulate')
    ob.select_set(False)
    me=ob.data; n=len(me.vertices); co=np.zeros(n*3); me.vertices.foreach_get('co',co); co=co.reshape(-1,3)
    me.calc_loop_triangles(); t=np.zeros(len(me.loop_triangles)*3,int); me.loop_triangles.foreach_get('vertices',t)
    # colours: skin, nails lighter pink, darker creases at knuckles, palm a bit pinker
    P=(co-wr)@M        # back to local
    skin=np.array([0.74,0.56,0.48])
    col=np.tile(skin,(n,1))
    col[P[:,0]>0.006]*=np.array([1.03,0.97,0.97])    # palm side
    bn=list(bones.keys()); SD=[]
    for k in bn:
        a,b=bones[k]; ab=b-a; tt=np.clip((P-a)@ab/(ab@ab),0,1); SD.append(np.linalg.norm(P-(a+tt[:,None]*ab),axis=1))
    near=np.array(bn)[np.argmin(np.array(SD),0)]
    for bname,c,dn,R,dors in nails:
        xd=R@dors   # back of the finger
        rel=P-(c+xd*0.006); along=rel@dn; across=rel@np.cross(dn,xd); up=rel@xd
        nm=(np.abs(along)<0.0075)&(np.abs(across)<0.0058)&(up>-0.0035)&(near==bname)
        col[nm]=np.array([0.84,0.68,0.64])
    for name,(a,b) in bones.items():
        for jt in (a,):
            dd=np.linalg.norm(P-jt,axis=1); k=np.exp(-(dd/0.006)**2)*0.10
            col*= (1-k)[:,None]
    bj={k:[T(a[None])[0].tolist(),T(b[None])[0].tolist()] for k,(a,b) in bones.items()}
    np.savez(OUT+'hand_%s.npz'%side,v=co,f=t.reshape(-1,3),col=col)
    res[side]=bj
    print(side,'faces',len(t)//3)
json.dump(res,open(OUT+'finger_joints.json','w'),indent=1)
