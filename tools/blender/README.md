# Batter animation clips (Blender, headless)

The batter's stance, load/stride and swing are real animation clips authored in Blender on the game's own
skeleton and embedded in `index.html` as a GLB (`BATTER_GLB`), loaded with three.js r128 `GLTFLoader`.

- `rig.py` builds the rig from the game's skeleton (`meta.json` = `HUMAN.meta` plus the head centre): IK arms on the bat
  (front hand at the knob, back hand above it), IK legs to foot controls, the bat bone riding on the chest.
- `pose.py`, `clips.py` key the clips: 9 stances (crouched/normal/upright x hands low/normal/high), 3 loads
  (leg kick, toe tap, no stride) ending at one launch pose, and 9 swings (low/middle/high x inside/middle/outside contact).
- `compact.py` packs all clips into one animation (clip table in `extras`), rotations as normalized int16 (~62 KB).
- `bcl.js` is the runtime (spliced in by `build.py`): an `AnimationMixer` blends the clips per hitter and pitch, then the feet
  go to his own stance/stride, knees and elbows are re-solved at true bone lengths, and the hands go back on the bat.

Rebuild (Blender 5.1 as a Python module: `pip install bpy==5.1.2`, Python 3.13):

    python clips.py batter_raw.glb dump.json      # dump.json feeds preview.py stick figures
    python compact.py batter_raw.glb batter.glb
    GLTF_LOADER=GLTFLoader.min.js BATTER_GLB=batter.glb python build.py index.base.html index.html

`build.py` expects the game source from before the splice (it adds the loader, the GLB and the hooks).
