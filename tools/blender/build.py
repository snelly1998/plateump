# build.py in.html out.html : splice GLTFLoader, the batter GLB and the clip runtime into the game
import sys, os, base64
s = open(sys.argv[1]).read()
def R(a, b, n=1):
    global s
    assert s.count(a) == n, (a[:80], s.count(a)); s = s.replace(a, b)
three = '<script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js"></script>'
gl = open(os.environ.get('GLTF_LOADER', 'GLTFLoader.min.js')).read().strip()
assert '</script' not in gl
R(three, three + '\n<script>/* three.js r128 GLTFLoader (MIT) */\nif(window.THREE){' + gl + '}</script>')
glb = base64.b64encode(open(os.environ.get('BATTER_GLB', 'batter.min.glb'), 'rb').read()).decode()
js = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'bcl.js')).read()
anchor = 'function glBatter(now){'
R(anchor, '// batter clips: tools/blender/clips.py builds this GLB (base64)\nconst BATTER_GLB=\'' + glb + '\';\n' + js + anchor)
R("q={};for(const key in p)if(key!=='bat')q[key]=W3(p[key]);\n", "q={};for(const key in p)if(key!=='bat')q[key]=W3(p[key]);\n  if(p.clip)return glBatterClip(B,team,p,q,dirA,k,W3);\n")
R("function batterPose(now){const p0=batterPose0(now),w=blW();return w?lerpPose(p0,blPose(G.batter,p0,G.bl.kind),ease(w)):p0}",
  "function batterPose(now){const p0=batterPose0(now),w=blW();if(!w)return p0;const o=lerpPose(p0,blPose(G.batter,p0,G.bl.kind),ease(w));if(p0.clip)Object.defineProperty(o,'clip',{value:p0.clip,enumerable:false});return o}")
R("function batterPose0(now){\n  const B=G.batter;", "function batterPose0(now){\n  const B=G.batter;if(GL&&BCL.ready&&!opts.oldBodies&&!opts.codeSwing&&typeof HUMAN!=='undefined'){const p=bclPose(B,now);if(p)return p}\n  ")
R("    buildField();resizeGL();\n", "    buildField();resizeGL();bclInit();\n")
R("if(hv[0]*lv[0]+hv[2]*lv[2]<0)for(const n of ['hip','k','f','sh','e','h']){const t=J[n+'L'];J[n+'L']=J[n+'R'];J[n+'R']=t}",
  "if(hv[0]*lv[0]+hv[2]*lv[2]<0){for(const n of ['hip','k','f','sh','e','h']){const t=J[n+'L'];J[n+'L']=J[n+'R'];J[n+'R']=t}if(st.toe)st={...st,toe:{L:st.toe.R,R:st.toe.L}}}")
R("set(HB['foot'+s],an,[an[0]+ff[0]*fh,an[1]+fv[1]*s0,an[2]+ff[2]*fh],[0,1,0],null,s0,s0)}",
  "const tv=st.toe&&st.toe[S];set(HB['foot'+s],an,tv?[an[0]+tv[0],an[1]+tv[1],an[2]-tv[2]]:[an[0]+ff[0]*fh,an[1]+fv[1]*s0,an[2]+ff[2]*fh],[0,1,0],null,s0,s0)}")
open(sys.argv[2], 'w').write(s)
print('ok', len(s))
