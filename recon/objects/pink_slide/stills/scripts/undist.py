import pycolmap,sys,os,glob,cv2,shutil,numpy as np
S=sys.argv[1]; k=sys.argv[2] if len(sys.argv)>2 else '0'
rec=pycolmap.Reconstruction(S+'/sparse/'+k)
print(rec.summary())
shutil.rmtree(S+'/undist',ignore_errors=True)
pycolmap.undistort_images(S+'/undist',S+'/sparse/'+k,S+'/build')
# masks: same undistortion via fake images
os.makedirs(S+'/mjpg',exist_ok=True)
for im in rec.images.values():
    m=cv2.imread(S+'/mask/'+im.name[:3]+'.png',0); cv2.imwrite(S+'/mjpg/'+im.name,cv2.merge([m,m,m]),[cv2.IMWRITE_JPEG_QUALITY,100])
shutil.rmtree(S+'/undm',ignore_errors=True)
pycolmap.undistort_images(S+'/undm',S+'/sparse/'+k,S+'/mjpg')
os.makedirs(S+'/umask',exist_ok=True)
for f in glob.glob(S+'/undm/images/*.jpg'):
    m=cv2.imread(f,0); cv2.imwrite(S+'/umask/'+os.path.basename(f).replace('.jpg','.png'),((m>127)*255).astype(np.uint8))
