import pycolmap,sys,os,shutil
S=sys.argv[1]; out=S+'/'+sys.argv[2]; mode=sys.argv[3]
shutil.rmtree(out,ignore_errors=True); os.makedirs(out)
if mode=='inc':
    o=pycolmap.IncrementalPipelineOptions(); o.min_model_size=3; o.mapper.abs_pose_min_num_inliers=12; o.mapper.abs_pose_min_inlier_ratio=0.15
    o.mapper.init_min_num_inliers=50; o.mapper.init_min_tri_angle=6; o.mapper.filter_min_tri_angle=1.0; o.mapper.abs_pose_max_error=8
    o.triangulation.min_angle=1.0
    recs=pycolmap.incremental_mapping(S+'/db.db',S+'/build',out,options=o)
else:
    recs=pycolmap.global_mapping(S+'/db.db',S+'/build',out)
for k,r in recs.items(): print(k,r.num_reg_images(),r.num_points3D(),round(r.compute_mean_reprojection_error(),3),sorted(i.name[:3] for i in r.images.values()),flush=True)
