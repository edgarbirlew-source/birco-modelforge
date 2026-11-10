import cv2,glob,os,shutil,json,sys
W=sys.argv[1]; out=W+'/sel'; ho=W+'/holdout'
for d in (out,ho): os.makedirs(d,exist_ok=True)
res={'used':[],'holdout':[]}
for v in 'AB':
    fs=sorted(glob.glob(f'{W}/all/{v}_*.jpg'))
    sh=[]
    for f in fs:
        g=cv2.imread(f,0); g=cv2.resize(g,(960,540))
        sh.append(cv2.Laplacian(g,cv2.CV_64F).var())
    picks=[]
    for i in range(0,len(fs),3):
        grp=list(range(i,min(i+3,len(fs)))); b=max(grp,key=lambda j:sh[j]); picks.append(b)
    n=len(picks)
    # 4 contiguous blocks of 4 picks (2 s each), evenly spread
    hold=set()
    for k in range(4):
        s=int((k+0.5)*n/4)-2
        hold.update(range(s,s+4))
    for idx,j in enumerate(picks):
        name=os.path.basename(fs[j]); t=j/6.0
        if idx in hold: shutil.copy(fs[j],f'{ho}/{name}'); res['holdout'].append([name,round(t,2)])
        else: shutil.copy(fs[j],f'{out}/{name}'); res['used'].append([name,round(t,2)])
json.dump(res,open(W+'/split.json','w'),indent=1)
print(len(res['used']),len(res['holdout']))
