import bpy, math, mathutils as mu
from mathutils import Vector, Matrix
RB='/home/user/microsoft/microsoft-rocketbox/Assets/Avatars/Adults/Male_Adult_08/'
def setup(body_png='/tmp/rb/body_color.png'):
  bpy.ops.wm.read_factory_settings(use_empty=True)
  bpy.ops.import_scene.fbx(filepath=RB+'Export/Male_Adult_08.fbx')
  arm=bpy.data.objects['Bip01']; body=bpy.data.objects['m014_hipoly_81_bones_opacity']
  for mat in body.data.materials:
    nt=mat.node_tree; bs=[n for n in nt.nodes if n.type=='BSDF_PRINCIPLED'][0]
    for n in nt.nodes:
      if n.type=='TEX_IMAGE':
        fn=n.image.filepath.split('/')[-1]
        if fn=='m014_body_color.tga': n.image=bpy.data.images.load(body_png)
        elif fn=='m014_body_normal.tga' and __import__('os').path.exists('/tmp/rb/body_normal.png'): n.image=bpy.data.images.load('/tmp/rb/body_normal.png')
        else: n.image=bpy.data.images.load(RB+'Textures/'+fn)
        if 'normal' in fn or 'specular' in fn: n.image.colorspace_settings.name='Non-Color'
    bs.inputs['Roughness'].default_value=.62 if mat.name!='m014_head' else .5
    # specular map -> drive specular IOR level lightly
    for l in list(nt.links):
      if l.to_node==bs and l.to_socket.name.startswith('Specular'): nt.links.remove(l)
    bs.inputs['Specular IOR Level'].default_value=.35
    if mat.name=='m014_opacity':
      mat.blend_method='HASHED' if hasattr(mat,'blend_method') else None
  return arm, body
def world_and_ground(sun_el=48, sun_az=200):
  sc=bpy.context.scene
  w=bpy.data.worlds.new('W'); sc.world=w; w.use_nodes=True; nt=w.node_tree
  sky=nt.nodes.new('ShaderNodeTexSky')
  try: sky.sky_type='NISHITA'
  except: pass
  try:
    sky.sun_elevation=math.radians(sun_el); sky.sun_rotation=math.radians(sun_az)
  except: pass
  bg=nt.nodes['Background']; nt.links.new(sky.outputs[0],bg.inputs[0]); bg.inputs[1].default_value=.22
  bpy.ops.object.light_add(type='SUN'); s=bpy.context.object; s.data.energy=3.2; s.data.angle=math.radians(1.5)
  s.rotation_euler=(math.radians(90-sun_el),0,math.radians(sun_az))
  # dirt ground
  bpy.ops.mesh.primitive_plane_add(size=400); g=bpy.context.object
  m=bpy.data.materials.new('dirt'); m.use_nodes=True; nt=m.node_tree; b=nt.nodes['Principled BSDF']
  nz=nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=60; nz.inputs['Detail'].default_value=8
  cr=nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color=(.30,.17,.09,1); cr.color_ramp.elements[1].color=(.46,.29,.17,1)
  nt.links.new(nz.outputs[0],cr.inputs[0])
  cr.color_ramp.elements[0].color=(.20,.10,.05,1); cr.color_ramp.elements[1].color=(.33,.18,.09,1)
  tc=nt.nodes.new('ShaderNodeTexCoord'); vl=nt.nodes.new('ShaderNodeVectorMath'); vl.operation='LENGTH'; nt.links.new(tc.outputs['Object'],vl.inputs[0])
  gm=nt.nodes.new('ShaderNodeMapRange'); gm.inputs[1].default_value=5.4; gm.inputs[2].default_value=5.6; nt.links.new(vl.outputs[1],gm.inputs[0])
  gz=nt.nodes.new('ShaderNodeTexNoise'); gz.inputs['Scale'].default_value=300
  gr=nt.nodes.new('ShaderNodeValToRGB'); gr.color_ramp.elements[0].color=(.03,.11,.025,1); gr.color_ramp.elements[1].color=(.06,.19,.04,1); nt.links.new(gz.outputs[0],gr.inputs[0])
  mx=nt.nodes.new('ShaderNodeMix'); mx.data_type='RGBA'; nt.links.new(gm.outputs[0],mx.inputs[0]); nt.links.new(cr.outputs[0],mx.inputs[6]); nt.links.new(gr.outputs[0],mx.inputs[7])
  nt.links.new(mx.outputs[2],b.inputs['Base Color'])
  # chalk box lines
  for (x0,y0,x1,y1) in [(-.3,-1.25,-.3,1.25)]: pass; b.inputs['Roughness'].default_value=.95
  bm=nt.nodes.new('ShaderNodeBump'); bm.inputs['Strength'].default_value=.3; nt.links.new(nz.outputs[0],bm.inputs['Height']); nt.links.new(bm.outputs[0],b.inputs['Normal'])
  g.data.materials.append(m)
  # outfield wall + stands silhouette ring to hide the horizon
  bpy.ops.mesh.primitive_cylinder_add(radius=120,depth=14,location=(0,0,7),vertices=96,end_fill_type='NOTHING'); wl=bpy.context.object
  mw_=bpy.data.materials.new('wall'); mw_.use_nodes=True; bw=mw_.node_tree.nodes['Principled BSDF']; bw.inputs['Base Color'].default_value=(.05,.07,.09,1); bw.inputs['Roughness'].default_value=.9
  wl.data.materials.append(mw_)
  for p in wl.data.polygons: p.use_smooth=True
  return g
def cam(loc,look,lens=50,name='cam'):
  c=bpy.data.cameras.new(name); c.lens=lens; o=bpy.data.objects.new(name,c); bpy.context.scene.collection.objects.link(o)
  o.location=loc; d=Vector(look)-Vector(loc); o.rotation_euler=d.to_track_quat('-Z','Y').to_euler(); return o
def render(path,camo,res=(800,1000),samples=48):
  sc=bpy.context.scene; sc.camera=camo; sc.render.engine='CYCLES'; sc.cycles.device='CPU'; sc.cycles.samples=samples
  sc.cycles.use_denoising=True; sc.render.resolution_x,sc.render.resolution_y=res; sc.render.resolution_percentage=100
  sc.view_settings.view_transform='AgX' if 'AgX' in [i.identifier for i in sc.view_settings.bl_rna.properties['view_transform'].enum_items] else 'Filmic'
  sc.view_settings.look='None'
  sc.render.filepath=path; bpy.ops.render.render(write_still=True)
