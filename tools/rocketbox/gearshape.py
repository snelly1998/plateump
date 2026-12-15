# clean parametric gear shells fitted to the body by ray casts (rest pose, native coords: front = -Y, left = +X)
import bpy, bmesh, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
def body_bvh(body):
  dg=bpy.context.evaluated_depsgraph_get(); ob=body.evaluated_get(dg); me=ob.to_mesh(); M=ob.matrix_world
  V=[M@v.co for v in me.vertices]; me.calc_loop_triangles()
  T=[tuple(t.vertices) for t in me.loop_triangles if t.material_index==0]
  bvh=BVHTree.FromPolygons(V,T); ob.to_mesh_clear(); return bvh
def smooth_grid(G,n,it=6):
  import copy
  for _ in range(it):
    H=[row[:] for row in G]
    for i in range(len(G)):
      for j in range(n):
        acc=[];
        for di,dj in ((0,0),(1,0),(-1,0),(0,1),(0,-1)):
          a,b=i+di,j+dj
          if 0<=a<len(G) and 0<=b<n: acc.append(G[a][b])
        H[i][j]=sum(acc)/len(acc)
    G=H
  return G
def mesh_from_grid(name,P,closed_u=False,thick=.014,mat=None,arm=None,bone=None,body=None):
  rows=len(P); cols=len(P[0])
  bm=bmesh.new(); vs=[[bm.verts.new(p) for p in row] for row in P]
  for i in range(rows-1):
    for j in range(cols-1):
      bm.faces.new((vs[i][j],vs[i][j+1],vs[i+1][j+1],vs[i+1][j]))
  bm.normal_update()
  bmesh.ops.solidify(bm,geom=bm.faces[:],thickness=thick)
  for f in bm.faces: f.smooth=True
  me=bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
  ob=bpy.data.objects.new(name,me); bpy.context.scene.collection.objects.link(ob)
  if mat: me.materials.append(mat)
  # skin it rigidly to one bone, sharing the body's armature
  if arm is not None:
    ob.parent=arm; ob.matrix_parent_inverse=arm.matrix_world.inverted()
    vg=ob.vertex_groups.new(name=bone); vg.add(list(range(len(me.vertices))),1.0,'REPLACE')
    mo=ob.modifiers.new('arm','ARMATURE'); mo.object=arm
  return ob
def chest_panels(body,arm,mat):
  bvh=body_bvh(body)
  def panel(name,zb,zt,wtop,wbot,bone,off,notch=0,nu=22,nv=10,p=4):
    P=[]
    for i in range(nv+1):
      v=i/nv; row=[]
      for j in range(nu+1):
        u=-1+2*j/nu
        W=wbot+(wtop-wbot)*v
        # rounded corners: superellipse in (u, 2v-1)
        sv=2*v-1; k=(max(0,1-abs(sv)**p))**(1/p); x=u*W*(.82+.18*k)
        zt_=zt-notch*max(0,1-abs(x)/.085)**2
        z=zb+(zt_-zb)*v
        hit=bvh.ray_cast(Vector((x,-1,z)),Vector((0,1,0)))
        y=(hit[0].y if hit[0] is not None else -.10)-off
        row.append([x,y,z])
      P.append(row)
    Y=smooth_grid([[q[1] for q in r] for r in P],nu+1,it=10)
    # hard shell: flatten toward a gentle barrel curve
    for i,r in enumerate(P):
      for j,q in enumerate(r): q[1]=Y[i][j]
    return mesh_from_grid(name,[[Vector(q) for q in r] for r in P],mat=mat,arm=arm,bone=bone,thick=.016)
  out=[]
  out.append(panel('cp_chest',1.15,1.47,.20,.19,'Bip01 Spine2',.038,notch=.06))
  out.append(panel('cp_belly',.99,1.24,.185,.175,'Bip01 Spine1',.031))
  out.append(panel('cp_groin',.87,1.06,.16,.12,'Bip01 Pelvis',.025))
  return out
def shin_guard(body,arm,mat,side):
  bvh=body_bvh(body); A=arm.matrix_world; b=arm.data.bones
  K=A@b[f'Bip01 {side} Calf'].head_local; F=A@b[f'Bip01 {side} Foot'].head_local
  ax=(F-K).normalized(); fr=Vector((0,-1,0)); fr=(fr-ax*fr.dot(ax)).normalized(); lt=ax.cross(fr).normalized()
  nt,na=14,24; P=[]
  for i in range(nt+1):
    row=[]
    for j in range(na+1):
      th=math.radians(-92+184*j/na); t0=.07+.16*(abs(th)/math.radians(92))**2; t=t0+(.90-t0)*i/nt; c=K+(F-K)*t
      d=(fr*math.cos(th)+lt*math.sin(th)).normalized()
      hit=bvh.ray_cast(c+d*.3,-d); r=((hit[0]-c).length if hit[0] is not None else .06)
      row.append(r)
    P.append(row)
  R=smooth_grid(P,na+1,it=8)
  G=[]
  for i in range(nt+1):
    row=[]
    for j in range(na+1):
      th=math.radians(-92+184*j/na); t0=.07+.16*(abs(th)/math.radians(92))**2; t=t0+(.90-t0)*i/nt; c=K+(F-K)*t
      d=(fr*math.cos(th)+lt*math.sin(th)).normalized()
      row.append(c+d*(max(R[i][j],.045)+.022+.012*math.cos(th)))
    G.append(row)
  ob=mesh_from_grid(f'shin{side}',G,mat=mat,arm=arm,bone=f'Bip01 {side} Calf',thick=.012)
  # knee cap: a dome over the front of the knee
  bm=bmesh.new(); bmesh.ops.create_uvsphere(bm,u_segments=24,v_segments=14,radius=1)
  cen=K+fr*.05+ax*.02
  for v in bm.verts:
    q=v.co; v.co=cen+lt*(q.x*.062)+(-ax)*(q.z*.075)+fr*(q.y*.04 if q.y>0 else q.y*.03)
  me=bpy.data.meshes.new(f'knee{side}'); bm.to_mesh(me); bm.free(); k=bpy.data.objects.new(f'knee{side}',me); bpy.context.scene.collection.objects.link(k); me.materials.append(mat)
  for p in me.polygons: p.use_smooth=True
  k.parent=arm; k.matrix_parent_inverse=arm.matrix_world.inverted(); vg=k.vertex_groups.new(name=f'Bip01 {side} Calf'); vg.add(list(range(len(me.vertices))),1.0,'REPLACE'); mo=k.modifiers.new('arm','ARMATURE'); mo.object=arm
  return ob,k
