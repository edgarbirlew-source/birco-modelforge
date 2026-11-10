# Whole-scene solve (table + background + quarter, no cut-out): finds which photos share one placement of the slide,
# and gives the table/quarter frame for scale.
import pycolmap,os,sys,shutil
S=sys.argv[1]; db=S+'/scene.db'
if os.path.exists(db): os.remove(db)
ro=pycolmap.ImageReaderOptions(); ro.camera_model='OPENCV'
eo=pycolmap.FeatureExtractionOptions(); eo.sift.max_num_features=8000; eo.num_threads=4
pycolmap.extract_features(db,S+'/build',camera_mode=pycolmap.CameraMode.SINGLE,reader_options=ro,extraction_options=eo,device=pycolmap.Device.cpu)
mo=pycolmap.FeatureMatchingOptions(); mo.num_threads=4
pycolmap.match_exhaustive(db,matching_options=mo,device=pycolmap.Device.cpu)
out=S+'/scene'; shutil.rmtree(out,ignore_errors=True); os.makedirs(out)
o=pycolmap.IncrementalPipelineOptions(); o.min_model_size=2
recs=pycolmap.incremental_mapping(db,S+'/build',out,options=o)
for k,r in recs.items(): print(k,r.num_reg_images(),r.num_points3D(),round(r.compute_mean_reprojection_error(),3),sorted(i.name[:3] for i in r.images.values()),flush=True)
