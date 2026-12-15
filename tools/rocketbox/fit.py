# Reshape the Rocketbox clothes in rest pose (native world coords: model faces -Y, left +X).
import numpy as np
SH=np.array([.21,.025,1.428]); EL=np.array([.416,.019,1.23]); WR=np.array([.588,-.081,1.046])
HEM=.13
def arm_t(P):
  s=np.sign(P[:,0]); Q=P.copy(); Q[:,0]=np.abs(Q[:,0])
  ax=(EL-SH)/np.linalg.norm(EL-SH); rel=Q-SH; t=rel@ax
  return s,Q,ax,rel,t
def lerp(a,b,u): return a+(b-a)*np.clip(u,0,1)
def fit_vertices(P,dom_names,col=None):
  P=P.copy()
  if col is not None:
    rN=np.hypot(P[:,0],P[:,1]); cloth=col[:,2]>col[:,0]+5
    sel=cloth&(rN<.13)&(P[:,2]>1.465)
    zn=1.465+(P[:,2]-1.465)*.3
    k=np.where(rN>.072,(.072+(rN-.072)*.6)/np.maximum(rN,1e-6),1)
    P[:,2]=np.where(sel,zn,P[:,2]); P[:,0]=np.where(sel,P[:,0]*k,P[:,0]); P[:,1]=np.where(sel,P[:,1]*k,P[:,1])
    # press the front collar points flat into the chest (they sit in front of the V)
    fwd=-P[:,1]; flap=cloth&(P[:,2]>1.42)&(P[:,2]<1.56)&(np.abs(P[:,0])<.12)&(fwd>.055)
    w=np.clip((fwd-.055)/.02,0,1)
    P[:,1]=np.where(flap,P[:,1]+.022*w,P[:,1])
  armb=np.array([('UpperArm' in n) or ('Forearm' in n) for n in dom_names])
  # ---- sleeves: below the hem the baggy rolled sleeve becomes a tight compression sleeve
  s,Q,ax,rel,t=arm_t(P)
  perp=rel-np.outer(t,ax); r=np.linalg.norm(perp,axis=1)
  rt=np.interp(t,[HEM,.20,.29,.33],[.050,.047,.042,.041])
  sel=armb&(t>HEM-.005)&(t<.36)&(r>rt)
  w=np.clip((t-(HEM-.005))/.025,0,1)   # keep a slight lip at the hem
  newr=lerp(r,rt,w)
  f=np.where(sel,newr/np.maximum(r,1e-6),1)
  Qn=SH+np.outer(t,ax)+perp*f[:,None]
  Qn[:,0]*=s; P=np.where(sel[:,None],Qn,P)
  # ---- pant legs: bloused just below the knee, tight socks below
  legb=np.array([('Thigh' in n) or ('Calf' in n) for n in dom_names])
  z=P[:,2]; sx=np.sign(P[:,0])
  cx=np.interp(z,[.102,.497,.895],[.117,.109,.088])*sx; cy=np.interp(z,[.102,.497,.895],[.015,-.016,0])
  dx=P[:,0]-cx; dy=P[:,1]-cy; r=np.hypot(dx,dy)
  zs=[.13,.22,.30,.40,.43,.465,.50,.56,.64]
  rs=[.044,.050,.058,.058,.064,.074,.071,.075,None]
  tgt=np.interp(z,zs[:-1],rs[:-1])
  keep=np.clip((z-.56)/.08,0,1)
  newr=lerp(np.minimum(r,tgt) if False else tgt,r,keep)
  sel=legb&(z>.115)&(z<.64)&(r>.02)
  f=np.where(sel,newr/np.maximum(r,1e-6),1)
  P[:,0]=np.where(sel,cx+dx*f,P[:,0]); P[:,1]=np.where(sel,cy+dy*f,P[:,1])
  # ---- tuck the jersey: pull the hem in below the belt
  torso=np.array([n in ('Bip01 Pelvis','Bip01 Spine','Bip01 Spine1') for n in dom_names])
  z=P[:,2]; ff=np.interp(z,[.85,.95,1.02],[.90,.92,1.0])
  sel=torso&(z<1.02)&(z>.84)
  yc=.0
  P[:,0]=np.where(sel,P[:,0]*ff,P[:,0]); P[:,1]=np.where(sel,yc+(P[:,1]-yc)*ff,P[:,1])
  return P
def apply(body):
  import bpy
  from mathutils import Vector
  me=body.data; M=body.matrix_world; Mi=M.inverted()
  gn=[g.name for g in body.vertex_groups]
  dn=[gn[max(v.groups,key=lambda g:g.weight).group] if len(v.groups) else '' for v in me.vertices]
  # only cloth/skin of body material
  P=np.array([tuple(M@v.co) for v in me.vertices])
  bodyv=np.zeros(len(P),bool)
  for p in me.polygons:
    if p.material_index==0: bodyv[list(p.vertices)]=True
  from PIL import Image
  C=np.asarray(Image.open('/home/user/microsoft/microsoft-rocketbox/Assets/Avatars/Adults/Male_Adult_08/Textures/m014_body_color.tga').convert('RGB')).astype(int)
  uvl=me.uv_layers.active.data; col=np.zeros((len(P),3),int)
  for p in me.polygons:
    if p.material_index!=0: continue
    for li,vi in zip(p.loop_indices,p.vertices):
      u,v=uvl[li].uv; col[vi]=C[min(2047,int((1-v)*2048)),min(2047,int(u*2048))]
  Pn=fit_vertices(P,dn,col)
  for i,v in enumerate(me.vertices):
    if bodyv[i] and np.any(Pn[i]!=P[i]): v.co=Mi@Vector(Pn[i])
  me.update()
