import bpy, numpy as np
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath='/home/user/microsoft/microsoft-rocketbox/Assets/Avatars/Adults/Male_Adult_08/Export/Male_Adult_08.fbx')
o=bpy.data.objects['m014_hipoly_81_bones_opacity']; print('parent',o.parent)
me=o.data; me.calc_loop_triangles()
M=o.matrix_world
V=np.array([tuple(M@v.co) for v in me.vertices])
tri=np.array([t.vertices[:] for t in me.loop_triangles]); tl=np.array([t.loops[:] for t in me.loop_triangles])
mat=np.array([t.material_index for t in me.loop_triangles])
uv=np.array([d.uv[:] for d in me.uv_layers.active.data])
gn=[g.name for g in o.vertex_groups]
dom=np.array([max(v.groups,key=lambda g:g.weight).group if len(v.groups) else -1 for v in me.vertices])
np.savez('mesh.npz',V=V,tri=tri,tl=tl,mat=mat,uv=uv,dom=dom,gn=np.array(gn))
print(V.shape,tri.shape,uv.shape,np.bincount(mat), V.min(0),V.max(0))
