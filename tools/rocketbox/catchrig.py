# Catcher on the Rocketbox body: skinned gear cut from the body surface, rigid helmet/mask and mitt, squat + receiving poses.
# Frame after build: X = toward the pitcher, Y = catcher's left, Z up (metres). Origin = the game's catcher spot.
import bpy, bmesh, math, sys
sys.path.insert(0,'/tmp/rb')
from scene import *; from posing import *
from mathutils import Vector, Matrix
X,Y,Z=Vector((1,0,0)),Vector((0,1,0)),Vector((0,0,1))
def mat(name,col,rough=.5,coat=0,metal=0):
  m=bpy.data.materials.new(name); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']
  b.inputs['Base Color'].default_value=(*col,1); b.inputs['Roughness'].default_value=rough; b.inputs['Metallic'].default_value=metal
  try: b.inputs['Coat Weight'].default_value=coat
  except: pass
  return m
def body_world(body):
  M=body.matrix_world; return [M@v.co for v in body.data.vertices]
def dom_bone(body):
  gn=[g.name for g in body.vertex_groups]
  return [gn[max(v.groups,key=lambda g:g.weight).group] if len(v.groups) else '' for v in body.data.vertices]
def cut_piece(body,name,keep_fn,offset,thick,material,subdiv=1,smooth=0,trim=None,weights=None):
  """copy the body surface where keep_fn(world_pos, world_normal, bone) holds, push it out along the normals and give it thickness; stays skinned"""
  ob=body.copy(); ob.data=body.data.copy(); ob.name=name; bpy.context.scene.collection.objects.link(ob)
  ob.data.materials.clear(); ob.data.materials.append(material)
  bm=bmesh.new(); bm.from_mesh(ob.data)
  # only the body material (index 0) faces
  bmesh.ops.delete(bm,geom=[f for f in bm.faces if f.material_index!=0],context='FACES')
  if subdiv: bmesh.ops.subdivide_edges(bm,edges=bm.edges[:],cuts=subdiv,use_grid_fill=True,smooth=0.0)
  bm.normal_update(); M=ob.matrix_world; R3=M.to_3x3(); Mi=M.inverted(); dl=bm.verts.layers.deform.active
  gn=[g.name for g in ob.vertex_groups]
  def bone(v):
    d=v[dl]; return gn[max(d.items(),key=lambda kv:kv[1])[0]] if d else ''
  keep=set()
  for v in bm.verts:
    if keep_fn(M@v.co,(R3@v.normal).normalized(),bone(v)): keep.add(v)
  bmesh.ops.delete(bm,geom=[f for f in bm.faces if not all(v in keep for v in f.verts)],context='FACES')
  bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS')
  # hard shell, not skin: smooth away the body's folds and muscle detail
  for _ in range(smooth):
    bmesh.ops.smooth_laplacian_vert(bm,verts=[v for v in bm.verts if not v.is_boundary],lambda_factor=.6,lambda_border=0,use_x=True,use_y=True,use_z=True,preserve_volume=True)
  bm.normal_update()
  if trim is not None:
    ob.data.materials.append(trim); bnd=set(v for v in bm.verts if v.is_boundary)
    ring=set(bnd)
    for v in bnd:
      for e in v.link_edges: ring.add(e.other_vert(v))
    for f in bm.faces:
      if any(v in ring for v in f.verts): f.material_index=1
  if weights:
    # a hard shell rides a few bones smoothly instead of crumpling with the skin underneath
    for v in bm.verts:
      d=v[dl]; d.clear()
      for bn,w in weights(M@v.co).items():
        if w>1e-3: d[ob.vertex_groups[bn].index]=w
  for v in bm.verts:
    wn=(R3@v.normal).normalized(); off=offset(M@v.co,wn) if callable(offset) else offset
    v.co=Mi@((M@v.co)+wn*off)
  r=bmesh.ops.solidify(bm,geom=bm.faces[:],thickness=thick/ M.to_scale().x)
  for f in bm.faces: f.smooth=True
  bm.to_mesh(ob.data); bm.free(); return ob
def gear(arm,body,team=(0.08,0.16,0.42)):
  cg=mat('cgear',team,.32,.6); cp=mat('cpad',(.03,.03,.035),.8); cm=mat('cmask',(.05,.05,.055),.35,0,.6)
  def chest(p,n,b):
    x,y,z=p; fr=n.y<-.25 or (y<-.07 and n.y<0)
    if not fr or z<.86 or z>1.49: return False
    w=.205 if z>1.15 else .205-(1.15-z)*.28
    if z>1.40: w=min(w,.205-(z-1.40)*1.2) if abs(x)<.07 else w   # neck notch
    if z>1.44 and abs(x)<.075: return False
    return abs(x)<w and ('Spine' in b or 'Pelvis' in b or 'Clavicle' in b or 'Neck' in b)
  import gearshape
  gearshape.chest_panels(body,arm,cg)
  def straps(p,n,b):
    x,y,z=p
    if n.y<.15 or z<1.0 or z>1.47: return False
    for s in (1,-1):
      a=Vector((s*.15,1.43)); c=Vector((-s*.11,1.05)); q=Vector((x,z)); d=(c-a); t=max(0,min(1,(q-a).dot(d)/d.length_squared))
      if (q-(a+d*t)).length<.022: return True
    return abs(z-1.07)<.02 and abs(x)<.17
  cut_piece(body,'harness',straps,.006,.004,cp)
  import gearshape
  for sd in ('L','R'): gearshape.shin_guard(body,arm,cg,sd)
  def kneesaver(p,n,b):
    x,y,z=p; return ('Calf' in b) and n.y>.4 and .30<z<.46
  cut_piece(body,'savers',kneesaver,.03,.03,cp,weights=lambda p:{('Bip01 L Calf' if p.x>0 else 'Bip01 R Calf'):1})
  helmet_mask(arm,cg,cp,cm)
  mitt(arm)
def helmet_mask(arm,cg,cp,cm):
  C=Vector((0,-.012,1.705))
  # hockey-style shell: ellipsoid cut open at the face
  bm=bmesh.new(); bmesh.ops.create_uvsphere(bm,u_segments=48,v_segments=28,radius=1)
  for v in bm.verts: v.co=Vector((v.co.x*.112,v.co.y*.128,v.co.z*.135))+C
  dele=[f for f in bm.faces if (lambda c:(c.y<C.y-.04 and c.z<C.z+.035) or c.z<1.565)(f.calc_center_median())]
  bmesh.ops.delete(bm,geom=dele,context='FACES')
  bmesh.ops.solidify(bm,geom=bm.faces[:],thickness=.008)
  me=bpy.data.meshes.new('chelm'); bm.to_mesh(me); bm.free(); sh=bpy.data.objects.new('chelm',me); bpy.context.scene.collection.objects.link(sh); me.materials.append(cg)
  for p in me.polygons: p.use_smooth=True
  # cage: bars arcing across the face
  parts=[sh]
  def bar(pts,r,name,m):
    cu=bpy.data.curves.new(name,'CURVE'); cu.dimensions='3D'; cu.bevel_depth=r; cu.bevel_resolution=3
    sp=cu.splines.new('POLY'); sp.points.add(len(pts)-1)
    for i,q in enumerate(pts): sp.points[i].co=(*q,1)
    o=bpy.data.objects.new(name,cu); bpy.context.scene.collection.objects.link(o); cu.materials.append(m); parts.append(o); return o
  def arcpt(z,ang,rr): return Vector((math.sin(ang)*rr*.95,C.y-math.cos(ang)*rr,z))
  for i,z in enumerate([1.575,1.615,1.655,1.70]):
    rr=.135 if z<1.66 else .128; A=1.15
    bar([arcpt(z,-A+2*A*k/16,rr) for k in range(17)],.0045,f'cbar{i}',cm)
  for ang in (-.42,0,.42):
    bar([arcpt(z,ang,.135 if z<1.66 else .128) for z in (1.56,1.60,1.64,1.68,1.72)],.0045,f'cvb{ang}',cm)
  # chin cup + throat guard
  bm=bmesh.new(); bmesh.ops.create_uvsphere(bm,u_segments=24,v_segments=12,radius=1)
  for v in bm.verts: v.co=Vector((v.co.x*.07,v.co.y*.05,v.co.z*.035))+Vector((0,C.y-.105,1.565))
  me=bpy.data.meshes.new('chin'); bm.to_mesh(me); bm.free(); o=bpy.data.objects.new('chin',me); bpy.context.scene.collection.objects.link(o); me.materials.append(cp); parts.append(o)
  bm=bmesh.new(); bmesh.ops.create_cube(bm,size=1)
  for v in bm.verts: v.co=Vector((v.co.x*.07,v.co.y*.008,v.co.z*.085))+Vector((0,C.y-.10,1.49))
  me=bpy.data.meshes.new('throat'); bm.to_mesh(me); bm.free(); o=bpy.data.objects.new('throat',me); bpy.context.scene.collection.objects.link(o); me.materials.append(cm); parts.append(o)
  # pads inside the mask (sides of the face)
  for s in (1,-1):
    bm=bmesh.new(); bmesh.ops.create_uvsphere(bm,u_segments=16,v_segments=10,radius=1)
    for v in bm.verts: v.co=Vector((v.co.x*.022,v.co.y*.05,v.co.z*.06))+Vector((s*.088,C.y-.055,1.64))
    me=bpy.data.meshes.new('mpad'); bm.to_mesh(me); bm.free(); o=bpy.data.objects.new('mpad',me); bpy.context.scene.collection.objects.link(o); me.materials.append(cp); parts.append(o)
  for o in parts:
    o.parent=arm; o.parent_type='BONE'; o.parent_bone='Bip01 Head'; bpy.context.view_layer.update()
    b=arm.data.bones['Bip01 Head']; Mb=arm.matrix_world@b.matrix_local@Matrix.Translation((0,b.length,0))
    o.matrix_parent_inverse=Mb.inverted()
def mitt(arm):
  b=arm.data.bones; A=arm.matrix_world
  h=A@b['Bip01 L Hand'].head_local; f0=(A@b['Bip01 L Finger2'].head_local-h).normalized(); ac=(A@b['Bip01 L Finger1'].head_local-A@b['Bip01 L Finger4'].head_local)
  n=f0.cross(ac).normalized()
  if n.dot(Vector((-1,0,0)))<0: n=-n   # palm normal toward the body midline (rest A-pose, left hand at +x)
  a=ac.normalized(); a=(a-f0*a.dot(f0)).normalized()
  if f0.cross(a).dot(n)<0: a=-a   # keep the basis right-handed so the mitt's faces point outward
  cen=h+f0*.07+n*.045
  lm=mat('mitt',(.06,.035,.02),.5); dk=mat('mittd',(.03,.022,.018),.6)
  bm=bmesh.new(); bmesh.ops.create_uvsphere(bm,u_segments=40,v_segments=24,radius=1)
  for v in bm.verts:
    c=v.co; r=math.hypot(c.x,c.y)
    dent=.15*max(0,1-r*r) if c.z>0 else .2*max(0,1-r*r)   # pocket on the palm side
    p=f0*(c.y*.15)+a*(c.x*.14)+n*((c.z+dent*c.z)*(.075 if c.z>0 else .055))
    v.co=cen+p
  me=bpy.data.meshes.new('mitt'); bm.to_mesh(me); bm.free(); o=bpy.data.objects.new('mitt',me); bpy.context.scene.collection.objects.link(o); me.materials.append(lm)
  for p in me.polygons: p.use_smooth=True
  bm=bmesh.new(); bmesh.ops.create_torus(bm,major_segments=48,minor_segments=10,major_radius=1,minor_radius=.1) if hasattr(bmesh.ops,'create_torus') else None
  objs=[o]
  # rolled rim around the pocket
  cu=bpy.data.curves.new('rim','CURVE'); cu.dimensions='3D'; cu.bevel_depth=.022; cu.bevel_resolution=3
  sp=cu.splines.new('POLY'); N=40; sp.points.add(N); sp.use_cyclic_u=True
  for i in range(N+1):
    t=2*math.pi*i/N; q=cen+f0*(math.sin(t)*.142)+a*(math.cos(t)*.132)+n*.03
    sp.points[i].co=(*q,1)
  r=bpy.data.objects.new('mittrim',cu); bpy.context.scene.collection.objects.link(r); cu.materials.append(dk); objs.append(r)
  for ob in objs:
    ob.parent=arm; ob.parent_type='BONE'; ob.parent_bone='Bip01 L Hand'
    bb=b['Bip01 L Hand']; Mb=A@bb.matrix_local@Matrix.Translation((0,bb.length,0)); ob.matrix_parent_inverse=Mb.inverted()
  return cen,f0,a,n
def build():
  arm,body=setup()
  import fit; fit.apply(body)
  gear(arm,body)
  emp=bpy.data.objects.new('root',None); bpy.context.scene.collection.objects.link(emp)
  mw=arm.matrix_world.copy(); arm.parent=emp; arm.matrix_parent_inverse=Matrix.Identity(4); arm.matrix_world=mw
  bpy.context.view_layer.update(); emp.rotation_euler=(0,0,math.radians(90)); bpy.context.view_layer.update()
  return arm,body
# ---------------- pose
MITT=None
def pose(arm,P):
  g=lambda k,d: P.get(k,d)
  for pb in arm.pose.bones: pb.matrix_basis=Matrix.Identity(4)
  bpy.context.view_layer.update()
  ps=Poser(arm); R=ps.rw
  T=Vector(g('mitt',[.35,.05,.75]))
  lo=max(0,min(1,(.78-T.z)/.48)); hi=max(0,min(1,(T.z-.85)/.3))
  ty=max(-1,min(1,T.y/.45))
  lean=[l+e for l,e in zip(g('lean',[-4,22,18,12]),[2*lo,13*lo-4*hi,12*lo-4*hi,8*lo])]
  yaw=[ty*a for a in (7,12,12,8)] if ty<0 else [ty*a for a in (2,4,4,3)]
  side=[-ty*a for a in (3,8,8,6)]
  pel=Vector(g('pelvis',[-.17,0,.41]))+Vector((.05*lo,.10*ty,-.04*lo+.05*hi))
  D=rot(Z,yaw[0])@rot(Y,lean[0])@rot(X,side[0]); ps.set('Pelvis',D,loc=pel)
  Dacc=D
  for i,n in enumerate(['Spine','Spine1','Spine2']):
    Dacc=rot(Z,yaw[i+1])@rot(Y,lean[i+1])@rot(X,side[i+1])@Dacc; ps.set(n,Dacc)
  ps.set('L Clavicle',rot(Z,-12*max(0,-ty)-6*lo)@rot(X,-g('elevL',4)+10*hi)@Dacc); ps.set('R Clavicle',rot(X,g('elevR',2))@Dacc)
  tl=sum(lean[1:])+lean[0]
  ps.set('Neck',rot(Y,-tl*.55)@Dacc); ps.set('Head',rot(Z,g('hyaw',0)+sum(yaw)*.3)@rot(Y,g('hpitch',6)+8*lo))
  def leg(s_,ankle,yawf,pitch,pole):
    S,E,W=ps.ik2(s_+' Thigh',s_+' Calf',s_+' Foot',ankle,pole)
    a1=E-S; ps.aim(s_+' Thigh',s_+' Calf',a1,X,orth(pole,a1))
    a1=W-E; ps.aim(s_+' Calf',s_+' Foot',a1,X,orth(pole,a1))
    a0=R(s_+' Toe0')-R(s_+' Foot'); base=math.atan2(a0.z,a0.xy.length); ang=base-math.radians(pitch)
    fd=Vector((math.cos(math.radians(yawf))*math.cos(ang),math.sin(math.radians(yawf))*math.cos(ang),math.sin(ang)))
    up=Vector((-math.sin(ang)*math.cos(math.radians(yawf)),-math.sin(ang)*math.sin(math.radians(yawf)),math.cos(ang)))
    ps.aim(s_+' Foot',s_+' Toe0',fd,Z,up)
  leg('L',Vector(g('footL',[-.04,.31,.13])),g('yawL',28),g('pitchL',38),Vector(g('poleL',[1,.9,0])))
  leg('R',Vector(g('footR',[-.04,-.31,.13])),g('yawR',-28),g('pitchR',38),Vector(g('poleR',[1,-.9,0])))
  def arm_to(s_,W,pole,f,nrm_):
    S,E,Wp=ps.ik2(s_+' UpperArm',s_+' Forearm',s_+' Hand',W,pole)
    a1=E-S; ps.aim(s_+' UpperArm',s_+' Forearm',a1,X,orth(pole,a1))
    a1=Wp-E; ps.aim(s_+' Forearm',s_+' Hand',a1,X,orth(nrm_,a1))
    h=R(s_+' Hand'); f0=R(s_+' Finger2')-h; ac=R(s_+' Finger1')-R(s_+' Finger4'); n0=f0.cross(ac).normalized()
    med=Vector((0,-1 if s_=='L' else 1,0))   # after the root turn, the body midline from the left hand is -Y
    if n0.dot(Rr@med)<0: pass
    Dh=frame(f,nrm_)@frame(f0,n0).inverted(); ps.set(s_+' Hand',Dh); return (Wp-W).length,Dh,n0
  global Rr
  Rr=Matrix.Identity(3)
  # glove: palm toward the pitcher, fingers up (and out for low or outside pitches)
  fz=max(0,min(1,(T.z-.35)/.5)); fdir=nrm(Vector((.15,.35,1))*fz+Vector((.25,.9,.1))*(1-fz))
  pal=nrm(Vector((1,0,0))-fdir*fdir.dot(Vector((1,0,0))))
  # the pocket sits ~.085 out along the fingers and just off the palm
  W=T-fdir*.07-pal*.075
  for it in range(3):
    miss,Dh,n0=arm_to('L',W,Vector(g('poleGL',[-.2,.6,-1])),fdir,_palm_sign('L',ps)*pal)
  # throwing hand tucked behind the back
  arm_to('R',Vector(g('handR',[-.30,-.10,.62])),Vector((0,-1,.2)),nrm(Vector((0,.3,-1))),nrm(Vector((-1,0,0))))
  # fingers: glove hand curled into the mitt, bare hand a fist
  for s_,cv in (('L',[6,10,8]),('R',[80,95,70])):
    Dh=ps.D[s_+' Hand']
    h=R(s_+' Hand'); n0=(R(s_+' Finger2')-h).cross(R(s_+' Finger1')-R(s_+' Finger4')).normalized()
    for fi in range(5):
      acc=0
      for j in range(3):
        bn=f'{s_} Finger{fi}' if j==0 else f'{s_} Finger{fi}{j}'
        cn=f'{s_} Finger{fi}{j+1}' if j<2 else None; pn=f'{s_} Finger{fi}' if j==1 else (f'{s_} Finger{fi}1' if j==2 else s_+' Hand')
        fr=(R(cn)-R(bn)) if cn else (R(bn)-R(pn)); k=fr.cross(n0).normalized()
        acc+=cv[j]*(.5 if fi==0 else 1); ps.set(bn,Dh@rot(k,acc))
  bpy.context.view_layer.update()
  return miss
def _palm_sign(s_,ps):
  return 1
