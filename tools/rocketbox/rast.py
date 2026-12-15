import numpy as np
d=np.load('mesh.npz'); V,tri,tl,mat,uv,dom=d['V'],d['tri'],d['tl'],d['mat'],d['uv'],d['dom']
N=2048
for m in (0,1):
  P=np.full((N,N,3),np.nan,np.float32); Bm=np.full((N,N),-1,np.int16)
  for t in np.where(mat==m)[0]:
    q=uv[tl[t]]*N; q[:,1]=N-q[:,1]
    x0,y0=np.floor(q.min(0)).astype(int); x1,y1=np.ceil(q.max(0)).astype(int)
    x0=max(x0-1,0);y0=max(y0-1,0);x1=min(x1+1,N);y1=min(y1+1,N)
    xs,ys=np.meshgrid(np.arange(x0,x1)+.5,np.arange(y0,y1)+.5)
    a,b,c=q; den=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1])
    if abs(den)<1e-9: continue
    l1=((b[1]-c[1])*(xs-c[0])+(c[0]-b[0])*(ys-c[1]))/den
    l2=((c[1]-a[1])*(xs-c[0])+(a[0]-c[0])*(ys-c[1]))/den
    l3=1-l1-l2; e=-1.5/ max(abs(den)**.5,1)
    ins=(l1>=e)&(l2>=e)&(l3>=e)
    if not ins.any(): continue
    W=np.stack([l1,l2,l3],-1)[ins]; pv=V[tri[t]]
    yy=(ys[ins]-.5).astype(int); xx=(xs[ins]-.5).astype(int)
    P[yy,xx]=W@pv; Bm[yy,xx]=dom[tri[t]][np.argmax(W,1)]
  np.save(f'P{m}.npy',P); np.save(f'B{m}.npy',Bm)
  print(m, np.isfinite(P[...,0]).mean())
