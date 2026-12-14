# stick-figure contact sheet: python preview.py dump.json out.png clip:frame ...
import sys, json
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
d = json.load(open(sys.argv[1]))['clips']; out = sys.argv[2]; items = sys.argv[3:]
SEG = [('pelvis', 'neck', 'k'), ('thigh_F', 'thigh_B', 'k'), ('uarm_F', 'uarm_B', 'k'), ('thigh_F', 'shin_F', 'r'), ('shin_F', 'foot_F', 'r'), ('thigh_B', 'shin_B', 'b'), ('shin_B', 'foot_B', 'b'),
       ('uarm_F', 'farm_F', 'r'), ('farm_F', 'hand_F', 'r'), ('uarm_B', 'farm_B', 'b'), ('farm_B', 'hand_B', 'b'), ('neck', 'headc', 'k'), ('knob', 'tip', 'brown')]
views = [('ump (from behind catcher)', lambda p: (p[0], p[2])), ('side (from the plate)', lambda p: (-p[1], p[2])), ('top', lambda p: (p[0], p[1]))]
fig, axs = plt.subplots(len(views), len(items), figsize=(2.6 * len(items), 2.9 * len(views)), squeeze=False)
for c, it in enumerate(items):
    nm, f = it.split(':'); J = d[nm][int(f)]
    for r, (vn, pr) in enumerate(views):
        ax = axs[r][c]
        for a, b, col in SEG:
            A, B = pr(J[a]), pr(J[b]); ax.plot([A[0], B[0]], [A[1], B[1]], color=col, lw=3 if col == 'brown' else 2)
        h = pr(J['headc']); ax.add_patch(plt.Circle(h, .38, fill=False))
        ax.set_aspect('equal'); ax.set_xlim(-2.5, 4) if r != 1 else ax.set_xlim(-3, 3)
        ax.set_ylim(-.2, 7.5) if r < 2 else ax.set_ylim(-2.5, 2.5)
        if r == 2: ax.axvspan(2.04, 3.46, color='#ddd')   # plate
        if r < 2: ax.axhline(0, color='#888', lw=.5)
        ax.set_title(f'{it}\n{vn}' if r == 0 else vn, fontsize=7); ax.tick_params(labelsize=5)
plt.tight_layout(); plt.savefig(out, dpi=70)
