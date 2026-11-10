import pycolmap,os,sys,json,cv2,numpy as np,shutil,time
S=sys.argv[1]
hold=['P04','P12','P20','P27','P35','P41']; drop=['P33']
os.makedirs(S+'/build',exist_ok=True); os.makedirs(S+'/bmask',exist_ok=True)
for f in sorted(os.listdir(S+'/img')):
    k=f[:3]
    if k in hold or k in drop: continue
    if not os.path.exists(S+'/build/'+f): os.symlink(S+'/img/'+f,S+'/build/'+f)
    m=cv2.imread(S+'/mask/'+k+'.png',0); m=cv2.dilate(m,np.ones((9,9),np.uint8))
    cv2.imwrite(S+'/bmask/'+f+'.png',m)
json.dump({'holdout':hold,'dropped':drop,'reason_dropped':{'P33':'underexposed, cut-out failed'}},open(S+'/split.json','w'),indent=1)
db=S+'/db.db'
if os.path.exists(db): os.remove(db)
t=time.time()
ro=pycolmap.ImageReaderOptions(); ro.mask_path=S+'/bmask'; ro.camera_model='OPENCV'
eo=pycolmap.FeatureExtractionOptions(); eo.sift.max_num_features=12000; eo.num_threads=4
pycolmap.extract_features(db,S+'/build',camera_mode=pycolmap.CameraMode.SINGLE,reader_options=ro,extraction_options=eo,device=pycolmap.Device.cpu)
print('extract',time.time()-t,flush=True)
mo=pycolmap.FeatureMatchingOptions(); mo.num_threads=4
pycolmap.match_exhaustive(db,matching_options=mo,device=pycolmap.Device.cpu)
print('match',time.time()-t,flush=True)
shutil.rmtree(S+'/sparse',ignore_errors=True); os.makedirs(S+'/sparse')
recs=pycolmap.incremental_mapping(db,S+'/build',S+'/sparse')
for k,r in recs.items(): print(k,r.summary(),sorted(i.name for i in r.images.values()),flush=True)
