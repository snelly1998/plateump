# Authors the batter's animation clips on the rig and exports them as one GLB.
# Run: python clips.py out.glb [dump.json]
import sys; import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, math, json
from mathutils import Vector, Matrix, Quaternion
bpy.ops.wm.read_factory_settings(use_empty=True)
import rig, pose
D = math.pi / 180
FPS = 60
sc = bpy.context.scene; sc.render.fps = FPS
ob, rest = rig.build(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'meta.json')); P = ob.pose.bones; po = pose.Poser(ob, rest)
for n in ('farm_B', 'shin_F', 'shin_B'): P[n].constraints['IK'].pole_angle = 0
P['farm_F'].constraints['IK'].pole_angle = math.pi

def Rw(yaw=0, side=0, fwd=0):  # turn about the body's own vertical, then tip in the world (toward the plate / the catcher)
    return Matrix.Rotation(fwd * D, 4, 'Y') @ Matrix.Rotation(side * D, 4, 'X') @ Matrix.Rotation(yaw * D, 4, 'Z')
def Rb(yaw=0, side=0, fwd=0):  # head: chin down in the direction it faces
    return Matrix.Rotation(yaw * D, 4, 'Z') @ Matrix.Rotation(side * D, 4, 'X') @ Matrix.Rotation(fwd * D, 4, 'Y')
def V(*a): return Vector(a)
def sph(az, el):  # direction from azimuth (deg, from +X toward +Y) and elevation
    return V(math.cos(el * D) * math.cos(az * D), math.cos(el * D) * math.sin(az * D), math.sin(el * D))

REST_FOOT = rest['foot_F'][1] - rest['foot_F'][0]     # ankle -> toe at rest
ANK = rest['foot_F'][0].z
def foot_at(toe_xy, yaw=0, lift=0):
    """Ankle position and foot rotation for a foot whose toe sits at toe_xy, turned by yaw and heel lifted by lift degrees."""
    q = (Matrix.Rotation(yaw * D, 3, 'Z') @ Matrix.Rotation(-lift * D, 3, 'Y')).to_quaternion()
    toe = V(toe_xy[0], toe_xy[1], rest['foot_F'][1].z)
    return toe - q @ REST_FOOT, q
def foot_flat(ank_xy, yaw=0):
    q = Matrix.Rotation(yaw * D, 3, 'Z').to_quaternion(); a = V(ank_xy[0], ank_xy[1], ANK)
    return a, q

def pole_from(hint, a, b, far=2.5):
    m = (a + b) / 2; d = hint - m
    ab = (b - a).normalized(); d = d - ab * d.dot(ab)
    if d.length < 1e-4: d = V(1, 0, 0)
    return hint + d.normalized() * far

REACH = 1.6
def reach_clamp(knob, bd):
    """Slide the bat toward the shoulders until both hands can hold it without the arms stretching."""
    knob = knob.copy(); shF = po.wpos('uarm_F'); shB = po.wpos('uarm_B')
    for it in range(60):
        gF = knob + bd * rig.GRIP_F; gB = knob + bd * rig.GRIP_B
        eF = (gF - shF).length - REACH; eB = (gB - shB).length - REACH
        if eF <= 0 and eB <= 0: break
        if eF > 0: knob += (shF - gF).normalized() * min(eF, .03)
        if eB > 0: knob += (shB - gB).normalized() * min(eB, .03)
    return knob

def apply(S):
    """S: a pose spec. Torso by world rotations, the bat by knob + direction, feet by ankle + rotation, elbows/knees by hints."""
    pl = S['pel']; po.seg('pelvis', Rw(*pl[1:]), loc=pl[0])
    po.seg('spine', Rw(*S['spine'])); po.seg('chest', Rw(*S['chest'])); po.seg('neck', Rb(*S['neck'])); po.seg('head', Rb(*S['head']))
    knob = reach_clamp(S['knob'], S['bdir'])
    po.ctl('ctl_bat', knob, pose.look_quat(S['bdir']))
    for s in 'FB':
        a, q = S['foot' + s]; po.ctl('ik_foot_' + s, a, q)
        hip = po.wpos('thigh_' + s); po.ctl('pole_knee_' + s, pole_from(S['knee' + s], hip, a))
        sh = po.wpos('uarm_' + s); g = po.wpos('grip_' + s); po.ctl('pole_elbow_' + s, pole_from(S['elb' + s], sh, g))
    po.upd()

CTL = ['pelvis', 'spine', 'chest', 'neck', 'head', 'ctl_bat', 'ik_foot_F', 'ik_foot_B', 'pole_knee_F', 'pole_knee_B', 'pole_elbow_F', 'pole_elbow_B']
def shoulder_c():
    return (po.wpos('uarm_F') + po.wpos('uarm_B')) / 2

# ---------------- stance ----------------
AB = (0, -1.0); AF = (.03, 1.0)          # ankles: back and front (the game moves them per hitter)
POST = {  # posture: pelvis (loc, yaw, side, fwd), spine, chest
    'c': dict(pel=(V(-.27, 0, 2.80), -2, 0, 27), spine=(-4, 0, 26), chest=(-7, 0, 24)),
    'n': dict(pel=(V(-.20, 0, 2.975), 0, 0, 22), spine=(-3, 0, 22), chest=(-6, 0, 20)),
    'u': dict(pel=(V(-.13, 0, 3.13), 0, 0, 18), spine=(-2, 0, 18), chest=(-5, 0, 16)),
}
HANDS = {  # knob offset from the shoulder centre, bat direction, elbow hints (relative to the shoulder centre)
    'l': dict(off=V(.16, -.59, -.55), bdir=V(-.13, -.46, .88), eB=V(.05, -1.2, -.45), eF=V(.2, .05, -.95)),
    'n': dict(off=V(.06, -.66, -.23), bdir=V(-.2, -.2, .96), eB=V(-.05, -1.29, .04), eF=V(.16, .01, -.63)),
    'h': dict(off=V(.02, -.71, .02), bdir=V(-.06, -.1, .99), eB=V(-.05, -1.25, .3), eF=V(.2, .05, -.35)),
}
def stance_spec(pk='n', hk='n'):
    p = POST[pk]; h = HANDS[hk]
    S = dict(pel=p['pel'], spine=p['spine'], chest=p['chest'], neck=(18, 0, 2), head=(74, 0, 2),
             footF=foot_flat(AF), footB=foot_flat(AB), kneeF=V(.45, .7, 1.75), kneeB=V(.45, -.7, 1.75))
    # torso first so the hands can be placed off the shoulders
    pl = S['pel']; po.seg('pelvis', Rw(*pl[1:]), loc=pl[0]); po.seg('spine', Rw(*S['spine'])); po.seg('chest', Rw(*S['chest']))
    c = shoulder_c(); S['knob'] = c + h['off']; S['bdir'] = h['bdir'].normalized(); S['elbB'] = c + h['eB']; S['elbF'] = c + h['eF']
    return S

def blend(A, B, t):
    """Mix two specs (used to build in-between keys)."""
    o = {}
    for k in A:
        a, b = A[k], B[k]
        if k in ('footF', 'footB'): o[k] = (a[0].lerp(b[0], t), a[1].slerp(b[1], t))
        elif k == 'pel': o[k] = (a[0].lerp(b[0], t),) + tuple(x + (y - x) * t for x, y in zip(a[1:], b[1:]))
        elif isinstance(a, Vector): o[k] = a.lerp(b, t)
        else: o[k] = tuple(x + (y - x) * t for x, y in zip(a, b))
    o['bdir'] = o['bdir'].normalized()
    return o

def new_clip(name):
    act = bpy.data.actions.new(name); act.use_fake_user = True
    ob.animation_data_create(); ob.animation_data.action = act
    return act

clips = {}
def key_spec(frame, S):
    sc.frame_set(frame); apply(S); po.key(frame, CTL)

def make_static(name, S):
    new_clip(name); key_spec(0, S); key_spec(1, S); clips[name] = (0, 1)

for pk in 'cnu':
    for hk in 'lnh':
        make_static(f'stance_{pk}{hk}', stance_spec(pk, hk))

# ---------------- load + stride (stance -> load at release -> front foot down) ----------------
ST = stance_spec('n', 'n')
LAND_F = (.0, 1.45)
def launch_spec():
    S = dict(ST)
    S['pel'] = (V(-.17, .12, 2.86), -10, 0, 23); S['spine'] = (-16, 0, 22); S['chest'] = (-22, 2, 20)
    S['neck'] = (26, 0, 6); S['head'] = (70, 0, 10)
    S['footF'] = foot_flat(LAND_F, 18); S['kneeF'] = V(.55, 1.1, 1.8); S['kneeB'] = V(.5, -.75, 1.7)
    S['knob'] = V(.2, -.66, 4.3); S['bdir'] = sph(205, 52); S['elbB'] = V(-.3, -1.4, 4.15); S['elbF'] = V(.45, -.1, 3.75)
    return S
LAUNCH = launch_spec()
T_REL, T_LAND = .38, .62   # seconds: release, front foot down (the game maps its own timing onto these)
def load_clip(kind):
    new_clip('load_' + kind); f = lambda t: round(t * FPS)
    key_spec(0, ST)
    # load: weight back, hands back, hips and shoulders coil
    L = dict(ST); L['pel'] = (V(-.22, -.12, 2.94), -8, 0, 22); L['spine'] = (-12, 0, 22); L['chest'] = (-18, 1, 20)
    L['knob'] = ST['knob'] + V(.0, -.22, .05); L['bdir'] = sph(210, 62); L['elbB'] = ST['elbB'] + V(0, -.1, -.05)
    L['kneeB'] = V(.42, -.72, 1.72)
    if kind == 'kick':   # front knee lifts and turns in
        mid = blend(ST, L, .5); mid['footF'] = foot_at((AF[0] + .45, AF[1] - .05), 0, 25); mid['kneeF'] = V(.6, .6, 2.0)
        key_spec(f(.2), mid)
        L['footF'] = (V(.05, .72, ANK + .62), Matrix.Rotation(-25 * D, 3, 'Y').to_quaternion()); L['kneeF'] = V(.55, .45, 2.55)
        key_spec(f(T_REL), L)
        S2 = blend(L, LAUNCH, .55); S2['footF'] = (V(.0, 1.2, ANK + .32), Matrix.Rotation(-12 * D, 3, 'Y').to_quaternion()); S2['kneeF'] = V(.55, .95, 2.15)
        key_spec(f(.52), S2)
    elif kind == 'tap':  # front foot pulls in and taps on the toe
        L['footF'] = foot_at((AF[0] + .42, AF[1] - .2), 0, 28); L['kneeF'] = V(.55, .5, 1.85)
        key_spec(f(T_REL), L)
        S2 = blend(L, LAUNCH, .5); S2['footF'] = foot_at((.4, 1.25), 8, 18); S2['kneeF'] = V(.6, .85, 1.85)
        key_spec(f(.52), S2)
    else:                # no stride: the front heel lifts and drops, hands and hips do the loading
        L['footF'] = foot_at((AF[0] + .47, AF[1]), 0, 14); L['kneeF'] = V(.55, .6, 1.8)
        key_spec(f(T_REL), L)
    key_spec(f(T_LAND), LAUNCH); key_spec(f(T_LAND) + 1, LAUNCH)
    clips['load_' + kind] = (0, f(T_LAND) + 1)
for kind in ('kick', 'tap', 'none'):
    load_clip(kind)

# ---------------- swings: launch -> contact -> finish, one per contact spot ----------------
BA = {'i': 1.95, 'm': 2.75, 'o': 3.5}    # distance out toward the plate (inside edge, middle, outside edge)
BY = {'l': 1.65, 'm': 2.5, 'h': 3.35}    # height
BF = {'i': 1.2, 'm': .85, 'o': .5}       # how far out front it's met
SWEET = 2.25
FC = 10   # contact frame (1/6 s after foot-down launch at 60 fps)
contacts = {}
def swing_clip(xk, yk):
    name = f'swing_{yk}{xk}'; new_clip(name)
    ba, by, bf = BA[xk], BY[yk], BF[xk]
    phi = max(-.25, min(.95, .3 + (2.75 - ba) * .45)); vy = -(.12 + (3.1 - by) * .3); hz = math.sqrt(max(.2, 1 - vy * vy))
    bd = V(math.cos(phi) * hz, math.sin(phi) * hz, vy).normalized()
    ball = V(ba, bf, by)
    ins = {'i': 1, 'm': 0, 'o': -1}[xk]; low = {'l': 1, 'm': 0, 'h': -1}[yk]
    # contact pose
    C = dict(LAUNCH)
    C['pel'] = (V(-.02, .22, 2.93 - .14 * max(low, 0) + .04 * min(low, 0)), 80 + 10 * ins, 0, 18 + 4 * low)
    C['spine'] = (72 + 12 * ins, 8 + 8 * low, 20 + 5 * low); C['chest'] = (62 + 15 * ins, 14 + 10 * low, 22 + 6 * low)
    C['neck'] = (45, 0, 15); C['head'] = (30 + 8 * ins, 0, 22 + 8 * low)
    C['footF'] = foot_flat(LAND_F, 30); C['kneeF'] = V(.6, 1.5, 1.9)
    C['footB'] = foot_at((AB[0] + .47 + .05, AB[1] + .1), 55, 38); C['kneeB'] = V(1.0, -.25, 1.5)
    C['bdir'] = bd
    # torso first, then find a knob spot the arms can actually reach, as close to the sweet-spot contact as possible
    pl = C['pel']; po.seg('pelvis', Rw(*pl[1:]), loc=pl[0]); po.seg('spine', Rw(*C['spine'])); po.seg('chest', Rw(*C['chest']))
    shF = po.wpos('uarm_F'); shB = po.wpos('uarm_B'); reach = 1.58
    knob = ball - bd * SWEET
    for it in range(40):
        gF = knob + bd * rig.GRIP_F; gB = knob + bd * rig.GRIP_B
        eF = (gF - shF).length - reach; eB = (gB - shB).length - reach
        if eF <= 0 and eB <= 0: break
        if eF > 0: knob += (shF - gF).normalized() * min(eF, .05)
        if eB > 0: knob += (shB - gB).normalized() * min(eB, .05)
    C['knob'] = knob
    contacts[name] = list(knob + bd * SWEET) + list(bd)
    C['elbF'] = shF.lerp(knob, .5) + V(0, .4, .5); C['elbB'] = shB.lerp(knob, .5) + V(.1, -.35, -.55)
    # the slot: hips well open, shoulders still back, hands down by the back shoulder with the barrel lagging behind toward the catcher
    S1 = dict(LAUNCH)
    S1['pel'] = (V(-.13, .16, 2.86), 18, 0, 22); S1['spine'] = (-4, 2, 22); S1['chest'] = (-14, 4, 21)
    S1['knob'] = V(.24, -.62, 4.05 - .08 * low); S1['bdir'] = sph(228, 42); S1['elbB'] = V(-.1, -1.15, 3.7); S1['elbF'] = V(.6, .05, 3.7)
    S1['footB'] = foot_at((AB[0] + .47, AB[1]), 10, 6); S1['kneeB'] = V(.6, -.65, 1.65)
    S2 = dict(LAUNCH)
    S2['pel'] = (V(-.07, .2, 2.88 - .06 * max(low, 0)), 52 + 6 * ins, 0, 21); S2['spine'] = (32 + 6 * ins, 5 + 5 * low, 22); S2['chest'] = (20 + 8 * ins, 9 + 6 * low, 22 + 3 * low)
    S2['neck'] = (40, 0, 10); S2['head'] = (45, 0, 18 + 5 * low)
    S2['knob'] = LAUNCH['knob'].lerp(knob, .55) + V(-.05, -.1, .15); S2['bdir'] = sph(268, 22 - 10 * low)
    S2['elbB'] = V(.35, -.75, 3.35 - .2 * low); S2['elbF'] = V(.75, .45, 3.75)
    S2['footB'] = foot_at((AB[0] + .5, AB[1] + .05), 30, 20); S2['kneeB'] = V(.8, -.5, 1.55)
    S2['footF'] = foot_flat(LAND_F, 25); S2['kneeF'] = V(.6, 1.35, 1.85)
    # just before contact: the barrel releases
    S3 = blend(S2, C, .6); az_c = math.degrees(math.atan2(bd.y, bd.x)); el_c = math.degrees(math.asin(bd.z))
    S3['bdir'] = sph((268 + 360 + az_c) / 2 if az_c < 0 else (268 + 360 + az_c) / 2, (22 - 10 * low + el_c) / 2)
    S3['knob'] = S2['knob'].lerp(knob, .75)
    # extension through the ball
    E = dict(C); E['pel'] = (C['pel'][0] + V(0, .03, .03), 92 + 5 * ins, 0, 16); E['spine'] = (95, 6, 18); E['chest'] = (98, 8, 18)
    E['head'] = (32, 0, 20); E['bdir'] = sph(az_c + 55, el_c + 12)
    E['knob'] = knob + V(.25, .55, .2); E['elbF'] = E['knob'] + V(-.4, .3, .6); E['elbB'] = E['knob'] + V(-.5, -.5, -.3)
    E['footB'] = foot_at((AB[0] + .55, AB[1] + .15), 75, 45); E['kneeB'] = V(1.0, -.05, 1.45)
    # finish: hands high over the front shoulder, bat wrapped behind the back
    F = dict(E); F['pel'] = (C['pel'][0] + V(.02, .06, .06), 98, 0, 14); F['spine'] = (106, 4, 14); F['chest'] = (112, 2, 12)
    F['neck'] = (70, 0, 8); F['head'] = (62, 0, 10)
    F['knob'] = V(-.15, .55, 4.85); F['bdir'] = sph(250, -25); F['elbF'] = V(-.2, 1.25, 4.25); F['elbB'] = V(.9, .75, 4.55)
    F['footB'] = foot_at((AB[0] + .6, AB[1] + .2), 88, 50); F['kneeB'] = V(.9, .2, 1.45)
    F['footF'] = foot_flat(LAND_F, 40); F['kneeF'] = V(.45, 1.55, 1.95)
    W = blend(E, F, .5); W['bdir'] = sph(az_c + 120, 5); W['knob'] = E['knob'].lerp(F['knob'], .5) + V(.15, .25, .1)
    key_spec(0, LAUNCH); key_spec(4, S1); key_spec(7, S2); key_spec(9, S3); key_spec(FC, C); key_spec(13, E); key_spec(19, W); key_spec(28, F); key_spec(40, F)
    clips[name] = (0, 40)
for yk in 'lmh':
    for xk in 'imo':
        swing_clip(xk, yk)

# ---------------- checks and a joint dump for previews ----------------
JN = ['thigh_F', 'thigh_B', 'shin_F', 'shin_B', 'foot_F', 'foot_B', 'uarm_F', 'uarm_B', 'farm_F', 'farm_B', 'hand_F', 'hand_B', 'headc', 'neck', 'pelvis']
dump = {}; bad = []
for name, (f0, f1) in clips.items():
    ob.animation_data.action = bpy.data.actions[name]; fr = []
    for f in range(f0, f1 + 1):
        sc.frame_set(f); po.upd(); J = {n: list(po.wpos(n)) for n in JN}
        J['knob'] = list(po.wpos('bat')); J['tip'] = list(po.wpos('bat', True))
        for s in 'FB':
            err = (po.wpos('hand_' + s) - po.wpos('grip_' + s)).length
            if err > .03: bad.append((name, f, s, round(err, 3)))
        fr.append(J)
    dump[name] = fr
print('reach misses:', bad[:20], len(bad))
if len(sys.argv) > 2: json.dump({'clips': dump, 'contacts': contacts, 'fps': FPS, 't_rel': T_REL, 't_land': T_LAND, 'fc': FC}, open(sys.argv[2], 'w'))
# ---------------- export ----------------
ob.animation_data.action = None
for name in clips:  # each clip on its own NLA track so the exporter sees them all
    tr = ob.animation_data.nla_tracks.new(); tr.name = name; st = tr.strips.new(name, int(clips[name][0]), bpy.data.actions[name]); tr.mute = True
bpy.ops.object.mode_set(mode='OBJECT')
bpy.ops.export_scene.gltf(filepath=sys.argv[1], export_format='GLB', export_animations=True, export_animation_mode='ACTIONS',
    export_force_sampling=True, export_def_bones=True, export_optimize_animation_size=True, export_bake_animation=False,
    export_frame_step=1, export_skins=True, export_morph=False, export_yup=True, export_apply=False, use_selection=False)
print('exported', sys.argv[1])
