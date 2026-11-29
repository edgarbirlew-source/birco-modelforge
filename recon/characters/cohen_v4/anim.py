# Author Recon's game clips procedurally on the rig (armature-space poses + analytic leg IK), export GLB.
import bpy, sys, math, json, os
from mathutils import Vector as V, Quaternion as Q, Matrix
argv=sys.argv[sys.argv.index("--")+1:]
src,out=argv[0],argv[1]
only=argv[2].split(",") if len(argv)>2 and argv[2] else None
bpy.ops.wm.open_mainfile(filepath=src)
arm=bpy.data.objects[os.environ.get("RIG","recon_rig")]; ob=bpy.data.objects["geometry_0"]
B=arm.data.bones
REST={b.name:b.matrix_local.to_quaternion() for b in B}
HEAD={b.name:b.head_local.copy() for b in B}
TAIL_={b.name:b.tail_local.copy() for b in B}
PAR={b.name:(b.parent.name if b.parent else None) for b in B}
import os
SITB1,SITB2,SITB3=[float(x) for x in os.environ.get('SITB','18,8,32').split(',')]
FPS=30; bpy.context.scene.render.fps=FPS
def rx(d): return Q((1,0,0),math.radians(d))
def ry(d): return Q((0,1,0),math.radians(d))
def rz(d): return Q((0,0,1),math.radians(d))
def ss(x): x=max(0.0,min(1.0,x)); return x*x*(3-2*x)
def rotdiff(a,b): return a.normalized().rotation_difference(b.normalized())
L1={s:(HEAD['shin.'+s]-HEAD['thigh.'+s]).length for s in 'LR'}
L2={s:(HEAD['foot.'+s]-HEAD['shin.'+s]).length for s in 'LR'}
ANK={s:HEAD['foot.'+s].copy() for s in 'LR'}
TOE={s:TAIL_['foot.'+s].copy() for s in 'LR'}
HEEL={s:ANK[s]+V((0,0.05,-0.085)) for s in 'LR'}
def foot_ankle(s,base,pitch):
    """base: ankle position with foot flat; pitch>0 toe down (pivot toe), <0 toe up (pivot heel)"""
    P=(TOE[s]-ANK[s]) if pitch>=0 else (HEEL[s]-ANK[s])
    return base+P-rx(pitch)@P
def leg_ik(s,G,hipT,ankle,knee_fwd=V((0,-1,0))):
    gh=G['hips']; hh=HEAD['hips']
    H=hh+hipT+gh@(HEAD['thigh.'+s]-hh)
    d=ankle-H; dist=min(d.length,(L1[s]+L2[s])*0.999); u=d.normalized()
    pole=(knee_fwd-u*knee_fwd.dot(u)).normalized()
    a=(L1[s]**2-L2[s]**2+dist**2)/(2*dist); h=math.sqrt(max(L1[s]**2-a*a,0))
    K=H+u*a+pole*h; A=H+u*dist
    rt=HEAD['shin.'+s]-HEAD['thigh.'+s]; rs=HEAD['foot.'+s]-HEAD['shin.'+s]
    G['thigh.'+s]=rotdiff(gh@rt,K-H)@gh
    G['shin.'+s]=rotdiff(G['thigh.'+s]@rs,A-K)@G['thigh.'+s]
ORDER=['hips','spine','chest','neck','head','upperarm.L','forearm.L','hand.L','upperarm.R','forearm.R','hand.R','thigh.L','shin.L','foot.L','thigh.R','shin.R','foot.R']
PB=arm.pose.bones
for pb in PB: pb.rotation_mode='QUATERNION'
def apply_pose(G,hipT):
    full={}
    for n in ORDER:
        p=PAR[n]; full[n]=G.get(n, full[p] if p else Q())
    for n in ORDER:
        p=PAR[n]; gp=full[p] if p else Q()
        q=REST[n].inverted()@gp.inverted()@full[n]@REST[n]
        PB[n].rotation_quaternion=q
    PB['hips'].location=REST['hips'].inverted()@hipT
def chainG(names,parentG,rots):
    """accumulate local armature-space rotations down a chain: rots[i] applied on top of parent"""
    g=parentG; out={}
    for n,r in zip(names,rots): g=r@g; out[n]=g
    return out
def arm_pose(G,s,swing,elbow,side=0.0,twist=0.0):
    """swing: about X (neg = forward), side: abduction (pos = away from body), elbow: forearm bend (neg = forward bend)"""
    sx=1 if s=='L' else -1
    side=side-float(os.environ.get('ARMDOWN','0'))
    up=ry(-sx*side)@rx(swing)
    G['upperarm.'+s]=up@G['chest']
    G['forearm.'+s]=rx(elbow)@G['upperarm.'+s]
    G['hand.'+s]=G['forearm.'+s]
def tail_pose(G,a1,a2,a3,b1=0,b2=0,b3=0):
    if 'tail1' not in PB: return
    g=G['hips']; G['tail1']=rz(a1)@rx(b1)@g; G['tail2']=rz(a2)@rx(b2)@G['tail1']; G['tail3']=rz(a3)@rx(b3)@G['tail2']
# ---------------- clips ----------------
def locomotion(t,run=False):
    D=0.44 if run else 0.30; duty=0.38 if run else 0.60
    base=-0.055 if run else -0.022; bob=0.022 if run else 0.010
    lift=0.13 if run else 0.065; lean=11 if run else 3
    G={}; T=V((0,0,0))
    T.z=base+bob*math.cos(4*math.pi*(t-duty/2))
    T.x=(0.006 if run else 0.012)*math.cos(2*math.pi*(t-duty/2))
    yaw=(-9 if run else -6)*math.cos(2*math.pi*t)
    G['hips']=rz(yaw)@rx(lean*0.4)
    G['spine']=rz(-yaw*0.5)@rx(lean*0.8)
    G['chest']=rz(-yaw*0.9)@rx(lean)@ry(-2*math.cos(2*math.pi*(t-duty/2)))
    G['neck']=rx(lean*0.3)
    G['head']=rx(-lean*0.2+(-1.5 if not run else -3)*math.cos(4*math.pi*(t-duty/2)))
    for s,off in (('L',0.0),('R',0.5)):
        ph=(t-off)%1.0; sx=1 if s=='L' else -1
        y0=ANK[s].y+(0.02 if run else 0.0)
        if ph<duty:
            u=ph/duty; y=y0-D/2+D*u; z=0.0
            if ph<0.10: pitch=-14*(1-ss(ph/0.10))
            elif u>0.62: pitch=(32 if run else 28)*ss((u-0.62)/0.38)
            else: pitch=0
        else:
            u=(ph-duty)/(1-duty); e=0.5-0.5*math.cos(math.pi*u)
            y=y0+D/2-D*e; z=lift*math.sin(math.pi*min(1,u*1.1))**1.3
            pitch=(32 if run else 28)*(1-ss(u/0.45)) if u<0.5 else -14*ss((u-0.5)/0.5)
        base_ank=V((ANK[s].x,y,ANK[s].z+z))
        a=foot_ankle(s,base_ank,pitch) if ph<duty else base_ank+((foot_ankle(s,V((ANK[s].x,y,ANK[s].z)),pitch)-V((ANK[s].x,y,ANK[s].z))) if pitch>0 else V())
        G['foot.'+s]=rx(pitch)
        leg_ik(s,G,T,a)
        G['foot.'+s]=rx(pitch)
    c=math.cos(2*math.pi*t)
    if run:
        arm_pose(G,'L',swing=-10+38*c,elbow=-75+12*c,side=6); arm_pose(G,'R',swing=-10-38*c,elbow=-75-12*c,side=6)
    else:
        arm_pose(G,'L',swing=2+17*c,elbow=-12+6*c,side=2); arm_pose(G,'R',swing=2-17*c,elbow=-12-6*c,side=2)
    w=2*math.pi*t
    tail_pose(G,(10 if run else 7)*math.sin(w-0.6),(12 if run else 9)*math.sin(w-1.2),(14 if run else 10)*math.sin(w-1.8),
              (18 if run else 4)+3*math.sin(2*w),(6 if run else 2),0)
    return G,T
def standing(G,T):
    for s in 'LR': leg_ik(s,G,T,ANK[s].copy()); G['foot.'+s]=Q()
def idle(t):  # t in [0,1) over 3 s
    w=2*math.pi*t
    G={}; T=V((0.006*math.sin(w),0,-0.006+0.003*math.sin(2*w)))
    G['hips']=rz(1.5*math.sin(w))@ry(-1.0*math.sin(w))
    G['spine']=rx(1.0+0.8*math.sin(2*w))
    G['chest']=rx(1.5+1.5*math.sin(2*w))@ry(1.0*math.sin(w))
    G['neck']=Q()
    G['head']=rz(8*math.sin(w+0.4))@rx(-2+2*math.sin(2*w+1))
    standing(G,T)
    arm_pose(G,'L',swing=2+1.5*math.sin(2*w),elbow=-10-2*math.sin(2*w),side=2)
    arm_pose(G,'R',swing=2+1.5*math.sin(2*w+0.5),elbow=-10-2*math.sin(2*w+0.5),side=2)
    tail_pose(G,6*math.sin(w),8*math.sin(w-0.7),10*math.sin(w-1.4),2*math.sin(2*w),2,0)
    return G,T
def env(t,a,b,c,d): return ss((t-a)/(b-a))*(1-ss((t-c)/(d-c)))
def interact(t):  # seconds 0..1.3
    e=env(t,0.0,0.45,0.85,1.3)
    G={}; T=V((0,0,-0.045*e))
    G['hips']=rx(8*e); G['spine']=rx(14*e); G['chest']=rx(18*e)@rz(-6*e)
    G['neck']=rx(12*e); G['head']=rx(16*e)
    standing(G,T)
    arm_pose(G,'R',swing=2-62*e,elbow=-12+4*e,side=2-4*e)
    arm_pose(G,'L',swing=2+8*e,elbow=-12-10*e,side=2+6*e)
    tail_pose(G,0,4*e,6*e,-10*e,0,0)
    return G,T
def cheer(t):  # 0..1.2 : crouch, hop, arms up
    crouch=env(t,0.0,0.15,0.18,0.32); air=env(t,0.22,0.40,0.42,0.62); up=env(t,0.12,0.38,0.85,1.2)
    hop=0.07*air
    G={}; T=V((0,0,-0.05*crouch+hop))
    G['hips']=rx(6*crouch); G['spine']=rx(4*crouch-4*up); G['chest']=rx(-6*up)
    G['neck']=Q(); G['head']=rx(-12*up)
    for s in 'LR':
        leg_ik(s,G,T,ANK[s]+V((0,0,hop*0.8))); G['foot.'+s]=rx(10*air)
    wave=math.sin(t*2*math.pi*3.2)*up
    # v3 "Yes!" double fist pump: upper arms come forward and a little out (well under shoulder height), elbows bend so
    # the fists come up in front at head height and pump. Keeps the shoulders inside the range the jacket can follow:
    # raising the arms over the head (v1 forward, v2 goalpost) stretched and tore the jacket at the armpits.
    for s,sg in (('L',1),('R',-1)):
        sx=1 if s=='L' else -1
        sw=-46*up-7*sg*wave
        arm_pose(G,s,swing=sw,elbow=0,side=2+30*up)
        G['forearm.'+s]=rx(-(86*up+10*sg*wave))@G['upperarm.'+s]
        G['hand.'+s]=rx(-12*up)@G['forearm.'+s]
    tail_pose(G,0,10*wave,14*wave,6*up,4*up,0)
    return G,T
def point(t):  # 0..1.6
    e=env(t,0.0,0.4,1.15,1.6)
    G={}; T=V((0,0,-0.004*e))
    G['hips']=rz(-6*e); G['spine']=rz(-4*e); G['chest']=rz(-6*e)@rx(-2*e)
    G['neck']=Q(); G['head']=rz(8*e)@rx(-4*e)
    standing(G,T)
    arm_pose(G,'R',swing=2-84*e,elbow=-12+10*e,side=2+6*e)
    arm_pose(G,'L',swing=2+6*e,elbow=-12-6*e,side=2)
    tail_pose(G,4*e,6*e,8*e,0,0,0)
    return G,T
def sit(t):  # loop 3 s
    w=2*math.pi*t
    G={}; T=V((0,0.03,-0.20))
    G['hips']=rx(-6); G['spine']=rx(4+0.6*math.sin(w)); G['chest']=rx(6+1.2*math.sin(w))
    G['neck']=Q(); G['head']=rz(10*math.sin(w))@rx(-2)
    for s in 'LR':
        G['thigh.'+s]=rx(-88)@rz(3 if s=='L' else -3); G['shin.'+s]=rx(-4); G['foot.'+s]=Q()
    arm_pose(G,'L',swing=-30,elbow=-38,side=10); arm_pose(G,'R',swing=-30,elbow=-38,side=10)
    # tail leaves the base of the spine straight back, lies along the seat, tip curls up (v4)
    tail_pose(G,0,5*math.sin(w),8+6*math.sin(w),SITB1,SITB2,SITB3)
    return G,T
def talk(t):  # loop 2 s: nods, small hand gestures
    w=2*math.pi*t
    G={}; T=V((0,0,-0.004))
    G['hips']=rz(1.0*math.sin(w)); G['spine']=rx(1.0); G['chest']=rx(2+1.0*math.sin(2*w))@rz(-2*math.sin(w))
    G['neck']=Q(); G['head']=rx(-3+4*math.sin(3*w))@rz(6*math.sin(w+0.5))
    standing(G,T)
    arm_pose(G,'R',swing=-20-8*math.sin(2*w),elbow=-55-15*math.sin(2*w+0.6),side=6)
    arm_pose(G,'L',swing=2+3*math.sin(w),elbow=-14-6*math.sin(w),side=2)
    return G,T
def acknowledge(t):
    """Two restrained nods with a slight glance, returning to the source stance."""
    first = env(t, 0.10, 0.28, 0.32, 0.53)
    second = env(t, 0.54, 0.68, 0.72, 0.91)
    glance = env(t, 0.03, 0.18, 0.78, 1.14)
    pose = {
        'chest': rx(2 * first + second),
        'neck': rx(5 * first + 3 * second) @ rz(2 * glance),
        'head': rx(12 * first + 8 * second) @ rz(3 * glance),
    }
    return pose, V()


CLIPS={'talk':(2.0,True,talk),'walk':(0.9,True,lambda t:locomotion(t,False)),'run':(0.5,True,lambda t:locomotion(t,True)),
       'idle':(3.0,True,idle),'interact':(1.3,False,interact),'cheer':(1.2,False,cheer),
       'point':(1.6,False,point),'sit':(3.0,True,sit)}
if only and 'acknowledge' in only:
    CLIPS['acknowledge'] = (1.2, False, acknowledge)
arm.animation_data_create()
for a in list(bpy.data.actions): bpy.data.actions.remove(a)
for name,(dur,loop,fn) in CLIPS.items():
    if only and name not in only: continue
    act=bpy.data.actions.new(name); act.use_fake_user=True
    arm.animation_data.action=act
    nf=int(round(dur*FPS)); prev={}
    for f in range(nf+1):
        t=f/nf if loop else f/FPS
        if loop and f==nf: t=0.0
        G,T=fn(t); apply_pose(G,T)
        for n in ORDER:
            pb=PB[n]; q=pb.rotation_quaternion.copy()
            if n in prev and q.dot(prev[n])<0: q.negate(); pb.rotation_quaternion=q
            prev[n]=q.copy()
            pb.keyframe_insert("rotation_quaternion",frame=f)
        PB['hips'].keyframe_insert("location",frame=f)
    print("CLIP",name,nf,"frames")
arm.animation_data.action=None
for pb in PB: pb.rotation_quaternion=Q(); pb.location=V()
bpy.ops.wm.save_as_mainfile(filepath=out)
