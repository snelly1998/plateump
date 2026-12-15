# Realistic batter (Rocketbox + hand-keyed swings)

Body: Microsoft Rocketbox avatar `Male_Adult_08` (MIT licence, github.com/microsoft/Microsoft-Rocketbox).
Run with Blender 5.1 as a Python module (`pip install bpy==5.1.2`).

1. `fit.py` reshapes the rest mesh (flat neckband, compression sleeves, bloused pants, tucked jersey).
2. `rast.py` / `dumpmesh.py` map each texel to its 3D point; `maps.py` paints the uniform and writes the runtime maps
   (`region.png`: R region code, G shading, B decal plane, A pinstripe; `decaluv.png`: 16-bit decal u,v).
   `smooth_reg.py` softens the denim weave in the pants/jersey shading.
3. `keys.json` holds the 8 approved swing keyframes; `fixkeys.py` and `fixvar.py` clear arm/torso clipping;
   `variants.py` makes the 9 contact-spot variants (low/mid/high x in/middle/away).
4. `bake.py` bakes the 9 swings at 60 fps into actions, `export.py` writes the GLB; it ships as `assets/batter/batter.json` (glTF JSON, buffer embedded).

In the game, `glBatterRB` samples and blends the clips by pitch location and pitch timing, and the body
shader paints team colours, pinstripes (home), the wordmark, name and number per batter. Lefties are mirrored.
`opts.oldBodies` switches back to the old procedural body.
