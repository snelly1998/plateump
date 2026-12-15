import sys, json, math; sys.path.insert(0,'/tmp/rb')
from swingrig import *
import bpy
from mathutils import Matrix, Vector
VS=json.load(open('/tmp/rb/variants_fixed.json')); base=json.load(open('/tmp/rb/p.json')); base['protF']=22
only=sys.argv[sys.argv.index('--')+1].split(',') if '--' in sys.argv else list(VS)
FPS=60; NF=int(1.45*FPS)+1
arm,body,bat=build()
# ---- bat bone
bpy.context.view_layer.objects.active=arm; arm.select_set(True)
bpy.ops.object.mode_set(mode='EDIT')
eb=arm.data.edit_bones.new('Bat'); eb.head=(0,0,0); eb.tail=(0,30,0); eb.roll=0
bpy.ops.object.mode_set(mode='OBJECT')
bpy.context.view_layer.update()
A=arm.matrix_world.copy(); Ai=A.inverted()
dummy=bpy.data.objects.new('batT',None); bpy.context.scene.collection.objects.link(dummy)
# rest: bat at its stance place
P=dict(base); apply_pose(arm,dummy,P)
Mrest=dummy.matrix_world.copy()
for pb in arm.pose.bones: pb.matrix_basis=Matrix.Identity(4)
bpy.context.view_layer.update()
bat.matrix_world=Mrest
mw=bat.matrix_world.copy(); bat.parent=arm; bat.parent_type='BONE'; bat.parent_bone='Bat'; bpy.context.view_layer.update(); bat.matrix_world=mw
bpy.context.view_layer.update()
Wb_rest=A@arm.data.bones['Bat'].matrix_local
for pb in arm.pose.bones: pb.rotation_mode='QUATERNION'
arm.animation_data_create()
T=None
for vk in only:
  K=VS[vk]; T=K['times']
  for pb in arm.pose.bones: pb.matrix_basis=Matrix.Identity(4)
  FK=key_params(arm,dummy,K,base)
  act=bpy.data.actions.new('swing_'+vk); act.use_fake_user=True; arm.animation_data.action=act
  for f in range(NF):
    t=f/FPS
    apply_pose(arm,dummy,interp_params(FK,T,t))
    Wb=dummy.matrix_world@Mrest.inverted()@Wb_rest
    arm.pose.bones['Bat'].matrix=Ai@Wb
    bpy.context.view_layer.update()
    for pb in arm.pose.bones:
      pb.keyframe_insert('rotation_quaternion',frame=f); pb.keyframe_insert('location',frame=f)
  print('BAKED',vk,flush=True)
arm.animation_data.action=None
for pb in arm.pose.bones: pb.matrix_basis=Matrix.Identity(4)
bpy.context.scene.render.fps=FPS
bpy.data.objects.remove(dummy)
bpy.ops.wm.save_as_mainfile(filepath='/tmp/rb/batter_baked.blend')
