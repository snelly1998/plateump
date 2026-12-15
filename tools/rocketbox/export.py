import bpy
bpy.ops.wm.open_mainfile(filepath='/tmp/rb/batter_baked.blend')
for a in list(bpy.data.actions):
    if not a.name.startswith('swing_'): bpy.data.actions.remove(a)
for o in bpy.data.objects: print(o.name,o.type,o.parent.name if o.parent else None, o.parent_bone)
arm=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]
root=arm.parent
bpy.ops.object.select_all(action='DESELECT')
def sel(o):
    o.select_set(True)
    for c in o.children: sel(c)
sel(root)
bpy.ops.export_scene.gltf(filepath='/tmp/rb/batter.glb',export_format='GLB',use_selection=True,
  export_image_format='NONE',export_animations=True,export_animation_mode='ACTIONS',
  export_skins=True,export_morph=False,export_apply=False,export_force_sampling=True,
  export_optimize_animation_size=True,export_def_bones=False,export_yup=True)
