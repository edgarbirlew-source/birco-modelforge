set -e
O=/home/claude/g10out
cd /home/claude/birco-modelforge
G14_PIECES=2 G14_J=6 G14_EDGE=1.0 G14_K=16 G14_KC=10 G14_INIT=$O/tkC/fit_mesh.npz G14_LR=0 G14_LOCK_FROM=$O/tkC/fit_mesh.npz G14_EDIT_BOX='-63,-40,20,-32,40,41' G14_DETAIL_BOX='-63,17,20,-32,40,41' G14_DETAIL_S=4 G9_LR_CAM=0 G14_HUBER=3 python -m recon.g14.fit recon/g9/photos $O/masks13cK $O/tkC/fit.json sports $O/tkHA 300 > $O/tkHA.log 2>&1
B="G14_LIVERY=voxel G14_LIVERY_SIGMA=3 G9_TAUBIN=0 G9_VOTE_BLUR=3 G9_GLASS=0.3 G13_ADDONS=$O/addons_carved3.json G14_WHEELS=detailed G9_BODY_TRIS=73000 G14_GLASS_CLEAR=6 G14_ADDON_CLEAN=1 G14_DECALS=vector G9_VOTE_ALIGN=1 G14_FEATURES=$O/feat_tkC.npz G14_FEAT_MARGIN=0.6 G14_MIRROR=20,28.5,2.4"
env $B python -m recon.g9.build recon/g9/photos $O/masks13cK $O/tkHA $O/buildtkHA > $O/buildtkHA.log 2>&1
G9_HOLDOUT_CAMS=$O/evtk12Ck/cameras.json G9_REGION_REF=evidence/gt40_g14_step12/region_ref.json G9_HOLDOUT_SEEDS=3 G13_SEGS=$O/addsegs2,$O/addsegsH G9_HOLDOUT_OUTLINE=1 G9_CAMFIT=$O/tkC/fit.json python -m recon.g9.holdout recon/g9/photos $O/masks13cK /home/claude/g9out/wseed.json /home/claude/g9out/seeds.json evidence/gt40_g9/holdout.json $O/tkHA $O/buildtkHA $O/evtkHA /home/claude/g9out/g6_roughness.json evidence/gt40_g3/livery_atlas_G3_8k.png > $O/evtkHA.log 2>&1
python /tmp/claude-0/-home-claude-birco-modelforge/4e070ee4-28a1-5d7c-9092-18e870b03ff4/scratchpad/summ.py $O/evtkHA | grep -v " vs spec"
cp $O/buildtkHA/gt40_g9_lod0.glb $O/evtkHA/; python -m engine.trust.attribution $O/evtkMS $O/evtkHA $O/attr_MS_HA.json | grep -A4 lead_cause
