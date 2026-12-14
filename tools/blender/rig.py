# Builds the batter rig in Blender from the game's own skeleton (HUMAN.meta, three.js model space, 6 ft, facing +z).
# Batter frame in Blender: X = toward the plate (a), Y = toward the pitcher (f), Z = up. A right-handed hitter faces +X,
# so the model's left side (the 'l' bones) is his front side (.F) and the right side is his back side (.B).
import bpy, json, math
from mathutils import Vector, Matrix, Quaternion, Euler

H = 6.05                      # rig height in feet; the game scales by B.h/6.05
BAT_LEN = 2.93                # knob end to the tip
GRIP_F, GRIP_B = .17, .45     # bottom (front) and top (back) hand along the bat from the knob end

def load_meta(path):
    return json.load(open(path))

def M2B(p, s):  # three.js model coords -> Blender batter frame
    return Vector((p[2] * s, p[0] * s, p[1] * s))

DEFORM = ['root', 'pelvis', 'spine', 'chest', 'neck', 'head', 'headc',
          'uarm_F', 'farm_F', 'hand_F', 'uarm_B', 'farm_B', 'hand_B',
          'thigh_F', 'shin_F', 'foot_F', 'thigh_B', 'shin_B', 'foot_B', 'bat']

def build(meta_path, name='Batter'):
    M = load_meta(meta_path); s = H / 6.0
    bh = {k: M2B(v, s) for k, v in M['bh'].items()}; bt = {k: M2B(v, s) for k, v in M['bt'].items()}
    # shoulder joints a touch narrower than the mesh's (real joint spacing is about 1.3 ft on a 6 ft man)
    for side in 'lr':
        d = Vector((0, bh['uarm' + side].y * .08, 0))
        for k in ('uarm', 'farm', 'hand'):
            bh[k + side] -= d; bt[k + side] -= d
    # pre-bend elbows (back) and knees (forward) a touch so the IK chains know which way to fold
    for side in 'lr':
        bt['uarml' if side == 'l' else 'uarmr'] += Vector((-.06, 0, 0)); bh['farm' + side] = bt['uarm' + side].copy()
        bt['thigh' + side] += Vector((.06, 0, 0)); bh['shin' + side] = bt['thigh' + side].copy()
    arm = bpy.data.armatures.new(name); ob = bpy.data.objects.new(name, arm)
    bpy.context.scene.collection.objects.link(ob); bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode='EDIT'); E = arm.edit_bones
    def bone(n, h, t, parent=None, deform=True, conn=False):
        b = E.new(n); b.head = h; b.tail = t; b.use_deform = deform; b.roll = 0
        if parent: b.parent = E[parent]; b.use_connect = conn
        return b
    bone('root', Vector((0, 0, 0)), Vector((0, 0, .5)))
    hipc = (bh['thighl'] + bh['thighr']) / 2
    bone('pelvis', hipc, bh['spine'], 'root')
    bone('spine', bh['spine'], bh['chest'], 'pelvis', conn=True)
    bone('chest', bh['chest'], bh['neck'], 'spine', conn=True)
    bone('neck', bh['neck'], bh['head'], 'chest', conn=True)
    bone('head', bh['head'], bt['head'], 'neck', conn=True)
    hc = M2B(M['hc'], s); bone('headc', hc, hc + Vector((0, 0, .1)), 'head')
    for sd, S in (('l', 'F'), ('r', 'B')):
        bone('uarm_' + S, bh['uarm' + sd], bt['uarm' + sd], 'chest')
        bone('farm_' + S, bh['farm' + sd], bt['farm' + sd], 'uarm_' + S, conn=True)
        bone('hand_' + S, bh['hand' + sd], bt['hand' + sd], 'farm_' + S, conn=True)
        bone('thigh_' + S, bh['thigh' + sd], bt['thigh' + sd], 'pelvis')
        bone('shin_' + S, bh['shin' + sd], bt['shin' + sd], 'thigh_' + S, conn=True)
        bone('foot_' + S, bh['foot' + sd], bt['foot' + sd], 'shin_' + S, conn=True)
        bone('toe_' + S, bt['foot' + sd], bt['foot' + sd] + Vector((.1, 0, 0)), 'foot_' + S, conn=True)
    # the bat rides on the chest in the exported clips, so hands-and-bat move with the torso when clips blend
    bone('bat', Vector((0, 0, 0)), Vector((0, 0, BAT_LEN)), 'chest')
    bone('battip', Vector((0, 0, BAT_LEN)), Vector((0, 0, BAT_LEN + .1)), 'bat')
    bone('headf', hc + Vector((.5, 0, 0)), hc + Vector((.5, 0, .1)), 'head')
    # ---- controls (not exported)
    bone('ctl_bat', Vector((0, 0, 0)), Vector((0, 0, BAT_LEN)), 'root', deform=False)
    bone('grip_F', Vector((0, 0, GRIP_F)), Vector((0, 0, GRIP_F + .1)), 'ctl_bat', deform=False)
    bone('grip_B', Vector((0, 0, GRIP_B)), Vector((0, 0, GRIP_B + .1)), 'ctl_bat', deform=False)
    for S in 'FB':
        a = E['foot_' + S].head.copy()
        bone('ik_foot_' + S, a, a + (E['foot_' + S].tail - a), 'root', deform=False)
        k = E['shin_' + S].head.copy(); bone('pole_knee_' + S, k + Vector((2, 0, 0)), k + Vector((2, 0, .2)), 'root', deform=False)
        e = E['farm_' + S].head.copy(); bone('pole_elbow_' + S, e + Vector((-2, 0, 0)), e + Vector((-2, 0, .2)), 'root', deform=False)
    rest = {b.name: (b.head.copy(), b.tail.copy()) for b in E}
    bpy.ops.object.mode_set(mode='POSE'); P = ob.pose.bones
    for b in P: b.rotation_mode = 'QUATERNION'
    for S in 'FB':
        c = P['shin_' + S].constraints.new('IK'); c.target = ob; c.subtarget = 'ik_foot_' + S; c.chain_count = 2
        c.pole_target = ob; c.pole_subtarget = 'pole_knee_' + S; c.pole_angle = -math.pi / 2
        c = P['foot_' + S].constraints.new('COPY_ROTATION'); c.target = ob; c.subtarget = 'ik_foot_' + S
        c = P['farm_' + S].constraints.new('IK'); c.target = ob; c.subtarget = 'grip_' + S; c.chain_count = 2
        c.pole_target = ob; c.pole_subtarget = 'pole_elbow_' + S; c.pole_angle = -math.pi / 2
        c = P['hand_' + S].constraints.new('COPY_ROTATION'); c.target = ob; c.subtarget = 'ctl_bat'
    c = P['bat'].constraints.new('COPY_TRANSFORMS'); c.target = ob; c.subtarget = 'ctl_bat'
    return ob, rest
