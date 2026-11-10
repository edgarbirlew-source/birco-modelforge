import pycolmap,sys,os,time,sqlite3
W=sys.argv[1]; db=W+'/db.db'; img=W+'/sel'
c=sqlite3.connect(db); c.execute('delete from matches'); c.execute('delete from two_view_geometries'); c.commit()
names=sorted(r[0] for r in c.execute('select name from images')); c.close()
pairs=set()
for v in 'AB':
    L=[n for n in names if n.startswith(v+'/')]
    for i in range(len(L)):
        for j in range(i+1,min(i+13,len(L))): pairs.add((L[i],L[j]))
sub=names[::4]
for i in range(len(sub)):
    for j in range(i+1,len(sub)): pairs.add((sub[i],sub[j]))
open(W+'/pairs.txt','w').write('\n'.join(f'{a} {b}' for a,b in sorted(pairs)))
print('pairs',len(pairs),flush=True)
t=time.time()
mo=pycolmap.FeatureMatchingOptions(); mo.num_threads=4
po=pycolmap.ImportedPairingOptions(); po.match_list_path=W+'/pairs.txt'
pycolmap.match_image_pairs(db,matching_options=mo,pairing_options=po,device=pycolmap.Device.cpu)
print('match',time.time()-t,flush=True)
os.makedirs(W+'/sparse',exist_ok=True)
recs=pycolmap.incremental_mapping(db,img,W+'/sparse')
for k,r in recs.items(): print(k,r.summary(),flush=True)
print('done',time.time()-t)
