# Shrinks the exported GLB for embedding: drops scale tracks and constant tracks, removes keys that linear
# interpolation already reproduces, and stores rotations as normalized int16 (all plain glTF 2.0).
import sys, json, struct
import numpy as np
src, dst = sys.argv[1], sys.argv[2]
b = open(src, 'rb').read()
jl = struct.unpack('<I', b[12:16])[0]; J = json.loads(b[20:20 + jl]); bo = 20 + jl; bl = struct.unpack('<I', b[bo:bo + 4])[0]; BIN = b[bo + 8:bo + 8 + bl]
CT = {5126: np.float32, 5123: np.uint16, 5122: np.int16}; NC = {'SCALAR': 1, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}
def read(ai):
    a = J['accessors'][ai]; v = J['bufferViews'][a['bufferView']]; n = NC[a['type']]
    off = v.get('byteOffset', 0) + a.get('byteOffset', 0)
    return np.frombuffer(BIN, CT[a['componentType']], a['count'] * n, off).reshape(a['count'], n).astype(np.float64)
def reduce(t, v, tol, quat):
    keep = [0]; i = 0; n = len(t)
    while i < n - 1:
        j = i + 2
        while j < n:
            seg = (t[i + 1:j] - t[i]) / (t[j] - t[i])
            interp = v[i] + (v[j] - v[i]) * seg[:, None]
            if quat: interp /= np.linalg.norm(interp, axis=1, keepdims=True)
            if np.abs(interp - v[i + 1:j]).max() > tol: break
            j += 1
        keep.append(j - 1); i = j - 1
    return np.array(keep)
nodes = J['nodes']; out = bytearray(); views = []; accs = []
def add(arr, ctype, typ, normalized=False, minmax=False):
    while len(out) % 4: out.append(0)
    raw = arr.astype({5126: np.float32, 5122: np.int16}[ctype]).tobytes(); views.append({'buffer': 0, 'byteOffset': len(out), 'byteLength': len(raw)}); out.extend(raw)
    a = {'bufferView': len(views) - 1, 'componentType': ctype, 'count': len(arr), 'type': typ}
    if normalized: a['normalized'] = True
    if minmax: a['min'] = [float(arr.min())]; a['max'] = [float(arr.max())]
    accs.append(a); return len(accs) - 1
# all clips go back to back in one animation (a 2-frame gap between them); the clip table rides in its extras
KEEP = {'pelvis': ('translation', 'rotation'), 'spine': ('rotation',), 'chest': ('rotation',), 'neck': ('rotation',), 'head': ('rotation',), 'bat': ('translation', 'rotation')}
for s_ in ('F', 'B'):
    for bn in ('uarm', 'farm', 'thigh', 'shin', 'foot'): KEEP[bn + '_' + s_] = ('rotation',)
FPS = 60.; table = {}; tracks = {}; start = 0
for an in sorted(J['animations'], key=lambda a: a['name']):
    ts = [read(an['samplers'][c['sampler']]['input'])[:, 0] for c in an['channels']]
    f0 = int(round(min(t[0] for t in ts) * FPS)); n0 = int(round(max(t[-1] for t in ts) * FPS)) - f0 + 1
    for c in an['channels']:
        s = an['samplers'][c['sampler']]; path = c['target']['path']; nm = nodes[c['target']['node']]['name']
        if path not in KEEP.get(nm, ()): continue
        t = np.round(read(s['input'])[:, 0] * FPS).astype(int); v = read(s['output'])
        full = np.array([v[max(0, min(np.searchsorted(t, f + f0, 'right') - 1, len(v) - 1))] for f in range(n0)])   # step-fill (exporter dropped repeats)
        tracks.setdefault((c['target']['node'], path), []).append((start, full))
    table[an['name']] = [int(start), int(start + n0 - 1)]; start = int(start + n0 + 2)
ch2 = []; sm2 = []; nk = 0
for (node, path), parts in tracks.items():
    T = []; Vv = []; force = set()
    for st, full in parts:
        T += [st + i for i in range(len(full))]; Vv += list(full); force |= {len(T) - len(full), len(T) - 1}
    T = np.array(T, float); Vv = np.array(Vv)
    if path == 'rotation':
        for i in range(1, len(Vv)):
            if np.dot(Vv[i], Vv[i - 1]) < 0: Vv[i] = -Vv[i]
    keep = set()
    # reduce each clip separately so the clip ends stay exact
    for st, full in parts:
        i0 = int(np.searchsorted(T, st)); i1 = i0 + len(full)
        k = reduce(T[i0:i1], Vv[i0:i1], .0025 if path == 'rotation' else .003, path == 'rotation'); keep |= {i0 + x for x in k}
    k = np.array(sorted(keep)); nk += len(k)
    ta = add(T[k] / FPS, 5126, 'SCALAR', minmax=True)
    va = add(np.round(Vv[k] * 32767), 5122, 'VEC4', normalized=True) if path == 'rotation' else add(Vv[k], 5126, 'VEC3')
    sm2.append({'input': ta, 'output': va, 'interpolation': 'LINEAR'}); ch2.append({'sampler': len(sm2) - 1, 'target': {'node': node, 'path': path}})
anims = [{'name': 'batter', 'channels': ch2, 'samplers': sm2, 'extras': {'fps': FPS, 'clips': table}}]
# a scene of just the armature's joints: no skin, no mesh
J2 = {'asset': J['asset'], 'scene': 0, 'scenes': J['scenes'], 'nodes': [{k: v for k, v in n.items() if k not in ('skin', 'mesh')} for n in nodes],
      'animations': anims, 'accessors': accs, 'bufferViews': views, 'buffers': [{'byteLength': len(out)}]}
js = json.dumps(J2, separators=(',', ':')).encode()
while len(js) % 4: js += b' '
while len(out) % 4: out.append(0)
glb = struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(out)) + struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(out), 0x004E4942) + bytes(out)
open(dst, 'wb').write(glb); print('keys', nk, 'bytes', len(glb), 'json', len(js), 'bin', len(out))
