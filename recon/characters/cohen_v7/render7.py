# Side-by-side test video: his clip (face crop) | new head front | new head three-quarter, driven by the tracked weights.
import sys,json,os,subprocess,numpy as np,cv2; sys.path.insert(0,'/tmp/claude-0/cohen/src')
from hr import *
from pose7 import *
WD=O+'clip/'; Wt=np.load(WD+'weights.npy'); seg=json.load(open(WD+'segments.json'))['segments_s']
C=np.load(O+'paint_cams.npy',allow_pickle=True).item(); X=np.load(O+'face_final.npz')['X']
views=[]
for k in (11,7):
    R,t=C[k]; pc=X@R.T+t; uv=pc[:,:2]/pc[:,2:]*FFULL+[1500,2000]; c=uv[[1,10,152,234,454]].mean(0); s=np.ptp(uv[:,1])*1.15
    box=(int(c[0]-s*0.5),int(c[1]-s*0.62),int(c[0]+s*0.5),int(c[1]+s*0.5)); views.append((R,t,box,360/(box[2]-box[0])))
os.makedirs(WD+'out',exist_ok=True); parts=[]
for si,(nm,a,b) in enumerate(seg):
    f0,f1=int(round(a*30)),int(round(b*30)); d=WD+'out/s%d/'%si; os.makedirs(d,exist_ok=True)
    for j,fi in enumerate(range(f0,f1)):
        w={k:float(Wt[fi,i]) for i,k in enumerate(names)}
        bl=(w['eyeBlinkLeft']+w['eyeBlinkRight'])/2   # he blinks both eyes together: share the blink, keep a little of each side
        w['eyeBlinkLeft']=0.8*bl+0.2*w['eyeBlinkLeft']; w['eyeBlinkRight']=0.8*bl+0.2*w['eyeBlinkRight']
        V=posed(w); tiles=[]
        fr=cv2.imread(WD+'frames/%05d.jpg'%(fi+1))[30:820,0:720]; tiles.append(cv2.resize(fr,(360,400)))
        for R,t,box,sc in views:
            im,_=render(V,F,R,t,box,sc,col=COL); tiles.append(cv2.resize(im,(360,400)))
        img=np.hstack(tiles); bar=np.full((40,1080,3),255,np.uint8)
        cv2.putText(bar,'%s   (left: his video, middle/right: new head)'%nm,(10,28),cv2.FONT_HERSHEY_SIMPLEX,0.7,(20,20,20),2,cv2.LINE_AA)
        cv2.imwrite(d+'%04d.jpg'%j,np.vstack([bar,img]))
    out=WD+'out/seg%d.mp4'%si
    subprocess.run(['ffmpeg','-loglevel','error','-y','-framerate','30','-i',d+'%04d.jpg','-ss',str(f0/30),'-t',str((f1-f0)/30),'-i','/tmp/claude-0/cohen/video/clip.mp4',
                    '-map','0:v','-map','1:a','-c:v','libx264','-pix_fmt','yuv420p','-crf','20','-c:a','aac','-shortest',out],check=True)
    parts.append(out); print('segment',nm,f1-f0,'frames done',flush=True)
open(WD+'out/list.txt','w').write(''.join("file '%s'\n"%p for p in parts))
subprocess.run(['ffmpeg','-loglevel','error','-y','-f','concat','-safe','0','-i',WD+'out/list.txt','-c','copy',WD+'out/cohen_head_video_test_1.mp4'],check=True)
