import sys,json;sys.path.insert(0,'/tmp/rb')
from catchrig import *
arm,body=build()
for pb in arm.pose.bones: pb.rotation_mode='QUATERNION'
arm.animation_data_create()
YS=[.45,0,-.45]; ZS=[.30,.55,.85,1.15]
for zi,z in enumerate(ZS):
  for yi,y in enumerate(YS):
    act=bpy.data.actions.new(f'rc_{zi}{yi}'); act.use_fake_user=True; arm.animation_data.action=act
    pose(arm,{'mitt':[.35,y,z]})
    for f in (0,1):
      for pb in arm.pose.bones: pb.keyframe_insert('rotation_quaternion',frame=f); pb.keyframe_insert('location',frame=f)
arm.animation_data.action=None
for pb in arm.pose.bones: pb.matrix_basis=Matrix.Identity(4)
for a in list(bpy.data.actions):
  if not a.name.startswith('rc_'): bpy.data.actions.remove(a)
root=arm.parent
bpy.ops.object.select_all(action='DESELECT')
def sel(o):
  o.select_set(True)
  for c in o.children: sel(c)
sel(root)
bpy.ops.export_scene.gltf(filepath='/tmp/rb/catcher.glb',export_format='GLB',use_selection=True,export_image_format='NONE',export_animations=True,
  export_animation_mode='ACTIONS',export_skins=True,export_morph=False,export_apply=False,export_force_sampling=True,export_optimize_animation_size=True,export_def_bones=False,export_yup=True)
