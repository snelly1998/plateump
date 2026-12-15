import numpy as np
from PIL import Image, ImageFilter
R=np.asarray(Image.open('maps/region.png')).copy()
reg=R[...,0]; G=R[...,1].astype(np.float32)
def blur(a,r,sc=1):
  return np.asarray(Image.fromarray(np.clip(a*sc,0,255).astype(np.uint8),'L').filter(ImageFilter.GaussianBlur(r)),np.float32)/sc
for code,rad,keep in [(2,4.0,.25),(1,2.0,.45)]:
  m=(reg==code).astype(np.float32)
  num=blur(G*m,rad); den=blur(m,rad,255)+1e-3
  sm=num/den
  G=np.where(reg==code,sm+(G-sm)*keep,G)
R[...,1]=np.clip(G,0,255).astype(np.uint8)
Image.fromarray(R,'RGBA').save('/home/user/plateump/assets/batter/region.png',optimize=True)
