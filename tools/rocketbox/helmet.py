import bpy, bmesh, math
from mathutils import Vector, Matrix
C=Vector((.018,0,1.708)); A,Bs,Cz=.124,.108,.128
def zedge(th):
  d=math.degrees(th)%360
  if d>180: d-=360
  pts=[(-180,1.600),(-130,1.615),(-95,1.635),(-60,1.675),(-30,1.708),(0,1.716),(30,1.708),(45,1.685),(57,1.585),(75,1.545),(112,1.545),(138,1.59),(158,1.605),(180,1.600)]
  for (a,za),(b,zb) in zip(pts,pts[1:]):
    if a<=d<=b: t=(d-a)/(b-a); t=t*t*(3-2*t); return za+(zb-za)*t
def surf(th,z):
  if z>=C.z:
    s=max(0,1-((z-C.z)/Cz)**2)**.5
  else:
    q=(C.z-z)/.16; s=1-.10*q*q
  # flap hugs the cheek a little tighter at the front
  return Vector((C.x+A*s*math.cos(th),C.y+Bs*s*math.sin(th),z))
def build(arm):
  bm=bmesh.new(); NT=72; NZ=22; grid=[]
  top=bm.verts.new(C+Vector((0,0,Cz)))
  for i in range(NT):
    th=2*math.pi*i/NT; ze=zedge(th); col=[]
    for k in range(1,NZ+1):
      # parameterise by angle from top for even spacing
      u=k/NZ; z=C.z+Cz-(C.z+Cz-ze)*(1-math.cos(u*math.pi/2))**.0*u
      col.append(bm.verts.new(surf(th,z)))
    grid.append(col)
  for i in range(NT):
    a=grid[i]; b=grid[(i+1)%NT]
    bm.faces.new((top,b[0],a[0]))
    for k in range(NZ-1): bm.faces.new((a[k],b[k],b[k+1],a[k+1]))
  me=bpy.data.meshes.new('helmet'); bm.to_mesh(me); o=bpy.data.objects.new('helmet',me); bpy.context.scene.collection.objects.link(o)
  for p in me.polygons: p.use_smooth=True
  so=o.modifiers.new('s','SOLIDIFY'); so.thickness=.007; so.offset=1
  ss=o.modifiers.new('ss','SUBSURF'); ss.levels=1; ss.render_levels=2
  # bill
  bm=bmesh.new(); rows=[]
  for i in range(-14,15):
    th=math.radians(i*3.4); ze=zedge(th)-.002; p=surf(th,ze)
    d=Vector((math.cos(th),math.sin(th)*1.1,0)).normalized(); L=.062*math.cos(math.radians(i*3.4))**1.5
    rows.append((bm.verts.new(p-d*.004),bm.verts.new(p+d*L*.55+Vector((0,0,-.004))),bm.verts.new(p+d*L+Vector((0,0,-.012)))))
  for r1,r2 in zip(rows,rows[1:]):
    for k in range(2): bm.faces.new((r1[k],r2[k],r2[k+1],r1[k+1]))
  me2=bpy.data.meshes.new('bill'); bm.to_mesh(me2); b=bpy.data.objects.new('bill',me2); bpy.context.scene.collection.objects.link(b)
  for p in me2.polygons: p.use_smooth=True
  so=b.modifiers.new('s','SOLIDIFY'); so.thickness=.006; ss=b.modifiers.new('ss','SUBSURF'); ss.levels=1; ss.render_levels=2
  m=bpy.data.materials.new('helm'); m.use_nodes=True; bs=m.node_tree.nodes['Principled BSDF']
  bs.inputs['Base Color'].default_value=(.004,.011,.038,1); bs.inputs['Roughness'].default_value=.38
  try: bs.inputs['Coat Weight'].default_value=.45; bs.inputs['Coat Roughness'].default_value=.12; bs.inputs['Specular IOR Level'].default_value=.25
  except: pass
  o.data.materials.append(m); b.data.materials.append(m)
  for ob in (o,b):
    mw=ob.matrix_world.copy(); ob.parent=arm; ob.parent_type='BONE'; ob.parent_bone='Bip01 Head'; bpy.context.view_layer.update(); ob.matrix_world=mw
  return o,b
