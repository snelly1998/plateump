import bpy, math, sys, json, bmesh
sys.path.insert(0,'/tmp/rb')
from scene import *; from posing import *
from mathutils import Vector, Matrix
X,Y,Z=Vector((1,0,0)),Vector((0,1,0)),Vector((0,0,1))
def build():
  arm,body=setup()
  import fit; fit.apply(body)
  emp=bpy.data.objects.new('root',None); bpy.context.scene.collection.objects.link(emp)
  mw=arm.matrix_world.copy(); arm.parent=emp; arm.matrix_parent_inverse=Matrix.Identity(4); arm.matrix_world=mw
  bpy.context.view_layer.update(); emp.rotation_euler=(0,0,math.radians(90)); bpy.context.view_layer.update()
  import helmet; helmet.build(arm); bpy.context.view_layer.update()
  bat=make_bat()
  return arm,body,bat
def make_bat():
  prof=[(0,0),(0,1.0),(.15,1.2),(.45,1.15),(.7,.55),(1.2,.47),(9,.50),(12,.58),(15,.72),(18,.92),(21,1.12),(24,1.25),(26,1.3),(32.5,1.3),(33.6,1.22),(34,1.0),(33.8,.6),(33.6,0)]
  bm=bmesh.new(); seg=40; rings=[]
  for (zi,ri) in prof:
    rings.append([bm.verts.new((ri*.0254*math.cos(2*math.pi*k/seg),ri*.0254*math.sin(2*math.pi*k/seg),zi*.0254)) for k in range(seg)])
  for a,b in zip(rings,rings[1:]):
    for k in range(seg): bm.faces.new((a[k],a[(k+1)%seg],b[(k+1)%seg],b[k]))
  me=bpy.data.meshes.new('bat'); bm.to_mesh(me); bat=bpy.data.objects.new('bat',me); bpy.context.scene.collection.objects.link(bat)
  for p in me.polygons: p.use_smooth=True
  m=bpy.data.materials.new('wood'); m.use_nodes=True; nt=m.node_tree; b=nt.nodes['Principled BSDF']
  wv=nt.nodes.new('ShaderNodeTexWave'); wv.wave_type='BANDS'; wv.bands_direction='Z'; wv.inputs['Scale'].default_value=3; wv.inputs['Distortion'].default_value=6; wv.inputs['Detail'].default_value=4
  tc=nt.nodes.new('ShaderNodeTexCoord'); nt.links.new(tc.outputs['Object'],wv.inputs['Vector'])
  cr=nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color=(.30,.16,.06,1); cr.color_ramp.elements[1].color=(.50,.30,.13,1)
  nt.links.new(wv.outputs[1],cr.inputs[0])
  sep=nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Object'],sep.inputs[0])
  mr=nt.nodes.new('ShaderNodeMapRange'); mr.inputs[1].default_value=.40; mr.inputs[2].default_value=.43; nt.links.new(sep.outputs[2],mr.inputs[0])
  mx=nt.nodes.new('ShaderNodeMix'); mx.data_type='RGBA'; nt.links.new(mr.outputs[0],mx.inputs[0]); nt.links.new(cr.outputs[0],mx.inputs[6]); mx.inputs[7].default_value=(.025,.02,.018,1)
  nt.links.new(mx.outputs[2],b.inputs['Base Color']); b.inputs['Roughness'].default_value=.35
  try: b.inputs['Coat Weight'].default_value=.6
  except: pass
  me.materials.append(m); return bat
def apply_pose(arm,bat,P):
  g=lambda k,d: P.get(k,d)
  for pb in arm.pose.bones: pb.matrix_basis=Matrix.Identity(4)
  bpy.context.view_layer.update()
  ps=Poser(arm); R=ps.rw
  pel=Vector(g('pelvis',[-.08,-.02,.775]))
  lean=g('lean',[12,5,4,2]); yaw=g('yaw',[-6,-5,-5,-4]); side=g('side',[0,0,0,0])
  D=rot(Z,yaw[0])@rot(Y,lean[0])@rot(X,side[0]); ps.set('Pelvis',D,loc=pel)
  Dacc=D
  for i,n in enumerate(['Spine','Spine1','Spine2']):
    Dacc=rot(Z,yaw[i+1])@rot(Y,lean[i+1])@rot(X,side[i+1])@Dacc; ps.set(n,Dacc)
  Dch=Dacc
  ps.set('L Clavicle',rot(Z,-g('protF',22))@rot(X,-g('elevF',0))@Dch)
  ps.set('R Clavicle',rot(Z,g('protB',8))@rot(X,g('elevB',6))@Dch)
  hy=g('headyaw',78); ht=g('headtilt',-10); hr=g('headroll',8)
  chy=sum(yaw)
  Dn=rot(Z,chy+(hy-chy)*.35)@rot(Y,sum(lean)*.4)
  ps.set('Neck',Dn)
  ps.set('Head',rot(Z,hy)@rot(X,hr)@rot(Y,ht))
  def leg(s_,ankle,yawf,pitch,pole):
    S,E,W=ps.ik2(s_+' Thigh',s_+' Calf',s_+' Foot',ankle,pole)
    a1=E-S; ps.aim(s_+' Thigh',s_+' Calf',a1,X,orth(pole,a1))
    a1=W-E; ps.aim(s_+' Calf',s_+' Foot',a1,X,orth(pole,a1))
    a0=R(s_+' Toe0')-R(s_+' Foot')
    base=math.atan2(a0.z,a0.xy.length)   # rest toe-down angle
    ang=base-math.radians(pitch)
    fd=Vector((math.cos(math.radians(yawf))*math.cos(ang),math.sin(math.radians(yawf))*math.cos(ang),math.sin(ang)))
    up=Vector((-math.sin(ang)*math.cos(math.radians(yawf)),-math.sin(ang)*math.sin(math.radians(yawf)),math.cos(ang)))
    ps.aim(s_+' Foot',s_+' Toe0',fd,Z,up)
  leg('R',g('footB',[-.04,-.34,.102]),g('yawB',-4),g('pitchB',0),Vector(g('poleB',[1,.25,0])))
  leg('L',g('footF',[-.02,.33,.102]),g('yawF',22),g('pitchF',0),Vector(g('poleF',[1,-.35,0])))
  dB=nrm(g('batdir',[-.25,-.55,.80]))
  shB=ps.head('R UpperArm')
  knob=Vector(P['knob']) if 'knob' in P else shB+Vector(g('knob_off',[.12,.02,.07]))
  def handinfo(s_):
    h=R(s_+' Hand'); f0=R(s_+' Finger2')-h; ac=R(s_+' Finger1')-R(s_+' Finger4')
    n=f0.cross(ac).normalized(); med=Vector((0,-1 if s_=='L' else 1,0))
    c=1 if n.dot(med)>0 else -1; return f0,ac,c*n,c
  def grip(s_,center,pole):
    f0,ac0,n0,c=handinfo(s_); across=-dB
    sh=ps.head(s_+' UpperArm'); guess=orth(center-sh,dB)
    for it in range(5):
      f=orth(guess,dB); n=(c*f.cross(across)).normalized()
      W=center-n*g('palm',.024)-f*g('palmf',.072)
      S,E,Wp=ps.ik2(s_+' UpperArm',s_+' Forearm',s_+' Hand',W,pole)
      guess=orth(Wp-E,dB)
    a1=E-S; a0=R(s_+' Forearm')-R(s_+' UpperArm')
    ps.aim(s_+' UpperArm',s_+' Forearm',a1,orth(X,a0),orth(Wp-E,a1))
    a1=Wp-E; a0=R(s_+' Hand')-R(s_+' Forearm')
    Dup=ps.D[s_+' UpperArm']; nmin=orth(Dup@n0,a1); ntw=orth(n,a1)
    ps.aim(s_+' Forearm',s_+' Hand',a1,orth(n0,a0),(nmin+ntw*g('twist',.6)).normalized())
    Dh=frame(f,n)@frame(f0,n0).inverted(); ps.set(s_+' Hand',Dh)
    return n0, (Wp-W).length
  curl=g('curl',[[35,35,30],[75,80,40],[78,82,42],[80,84,44],[82,86,46]])
  def fingers(s_,Dh,n0):
    for fi in range(5):
      acc=0
      for j in range(3):
        bname=f'{s_} Finger{fi}' if j==0 else f'{s_} Finger{fi}{j}'
        cname=f'{s_} Finger{fi}{j+1}' if j<2 else None
        pn=f'{s_} Finger{fi}' if j==1 else (f'{s_} Finger{fi}1' if j==2 else s_+' Hand')
        fr=(R(cname)-R(bname)) if cname else (R(bname)-R(pn))
        if fi==0:
          tm=g('thumbmix',-.7); acr=(R(s_+' Finger1')-R(s_+' Finger4')).normalized()
          k=(fr.cross(n0).normalized()*(1-abs(tm))+acr*tm).normalized()
        else: k=fr.cross(n0).normalized()
        acc+=curl[fi][j]; ps.set(bname,Dh@rot(k,acc))
  kB=knob+dB*g('kb',.035); kT=knob+dB*g('kt',.125)
  n0F,missF=grip('L',kB,Vector(g('poleArmF',[.15,.1,-1]))); fingers('L',ps.D['L Hand'],n0F)
  n0B,missB=grip('R',kT,Vector(g('poleArmB',[-.25,-.7,-.55]))); fingers('R',ps.D['R Hand'],n0B)
  bat.matrix_world=Matrix.Translation(knob)@dB.to_track_quat('Z','X').to_matrix().to_4x4()
  bpy.context.view_layer.update()
  return {'knob':knob,'dB':dB,'missF':missF,'missB':missB,'shF':ps.head('L UpperArm'),'shB':ps.head('R UpperArm')}

VERB=False
def clip_report(body,arm=None):
  import numpy as np
  from mathutils.bvhtree import BVHTree
  dg=bpy.context.evaluated_depsgraph_get(); ob=body.evaluated_get(dg); me=ob.to_mesh()
  M=ob.matrix_world; V=[M@v.co for v in me.vertices]
  gn=[g.name for g in body.vertex_groups]; src=body.data
  dom=[gn[max(v.groups,key=lambda g:g.weight).group] if len(v.groups) else '' for v in src.vertices]
  torso_b=('Bip01 Pelvis','Bip01 Spine','Bip01 Spine1','Bip01 Spine2','Bip01 Neck','Bip01 L Clavicle','Bip01 R Clavicle')
  tris=[];
  me.calc_loop_triangles()
  for t in me.loop_triangles:
    if all(dom[i] in torso_b for i in t.vertices) and t.material_index==0: tris.append(tuple(t.vertices))
  bvh=BVHTree.FromPolygons(V,tris)
  res={}
  shp={}
  if arm is not None:
    for sd in ('L','R'): shp[sd]=arm.matrix_world@arm.pose.bones['Bip01 '+sd+' UpperArm'].head
  for side in ('L','R'):
    worst=0; n=0
    for i,d in enumerate(dom):
      if not any(k in d for k in (side+' Forearm',side+' Hand',side+' Finger',side+' UpperArm')): continue
      if side+' UpperArm' in d:
        # upper arm near the shoulder legitimately touches the torso; only check its lower half
        pass
      if side in shp and (V[i]-shp[side]).length<.09: continue
      loc,nor,idx,dist=bvh.find_nearest(V[i])
      if loc is None: continue
      dep=(loc-V[i]).dot(nor)
      if dep>.006 and dist<.08:
        n+=1; worst=max(worst,dep)
        if VERB: print('  in',d,round(dep,3),[round(c,2) for c in V[i]])
    res[side]=(n,round(worst,3))
  ob.to_mesh_clear(); return res

def key_params(arm,bat,K,base):
  FK=[]
  for nm,ov in K['keys']:
    P=dict(base); P.setdefault('protF',22); P.update(ov); r=apply_pose(arm,bat,P); P=dict(P); P['knob']=list(r['knob']); P.pop('knob_off',None); FK.append(P)
  return FK
def interp_params(FK,T,t):
  import numpy as np
  t=min(max(t,T[0]),T[-1])
  i=max(0,min(len(T)-2,[j for j in range(len(T)-1) if T[j]<=t][-1]))
  u=(t-T[i])/(T[i+1]-T[i]); h=T[i+1]-T[i]
  def tan(j,a):
    if j==0 or j==len(T)-1: return 0*a[j]
    return (a[j+1]-a[j-1])/(T[j+1]-T[j-1])
  P={}
  for k,v in FK[i].items():
    if k not in FK[i+1]: P[k]=v; continue
    try: arr=[np.array(FK[j].get(k,FK[i][k]),dtype=float) for j in range(len(T))]
    except Exception: P[k]=v; continue
    if arr[0].dtype==object: P[k]=v; continue
    m0=tan(i,arr)*h; m1=tan(i+1,arr)*h
    h00=2*u**3-3*u**2+1; h10=u**3-2*u**2+u; h01=-2*u**3+3*u**2; h11=u**3-u**2
    r=h00*arr[i]+h10*m0+h01*arr[i+1]+h11*m1
    P[k]=r.tolist() if r.ndim else float(r)
  return P
