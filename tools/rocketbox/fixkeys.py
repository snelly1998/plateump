import sys, json, math; sys.path.insert(0,'/tmp/rb')
from swingrig import *
K=json.load(open('/tmp/rb/anim_keys.json')); base=json.load(open('/tmp/rb/'+K['base']))
arm,body,bat=build()
def score(r): return sum(max(0,n-6)*.002+max(0,d-.02) for n,d in r.values())
out=[]
for nm,ov in K['keys']:
  P=dict(base); P.update(ov); r=apply_pose(arm,bat,P)
  knob0=Vector(r['knob']); P.pop('knob_off',None); ov=dict(ov); ov.pop('knob_off',None)
  chy=math.radians(sum(P.get('yaw'))); f=Vector((math.cos(chy),math.sin(chy),0))
  pF0=Vector(P.get('poleArmF',[.15,.1,-1])); pB0=Vector(P.get('poleArmB',[-.25,-.7,-.55]))
  best=None
  for push in (0,.03,.06,.09,.12,.15):
    for pf in (pF0, pF0.normalized()+f*.8, pF0.normalized()+f*1.6):
      for pb in (pB0, pB0.normalized()+f*.6):
        P['knob']=list(knob0+f*push+Vector((0,0,push*.15))); P['poleArmF']=list(pf); P['poleArmB']=list(pb)
        apply_pose(arm,bat,P); rep=clip_report(body,arm); sc=score(rep)+push*.05
        if best is None or sc<best[0]: best=(sc,push,list(pf),list(pb),rep,P['knob'])
    if best[0]-best[1]*.05<1e-4: break
  sc,push,pf,pb,rep,kn=best
  ov['knob']=[round(v,4) for v in kn]; ov['poleArmF']=[round(v,3) for v in pf]; ov['poleArmB']=[round(v,3) for v in pb]
  print('FIX',nm,'push %.2f'%push,'poleF',[round(v,2) for v in pf],rep)
  out.append([nm,ov])
K['keys']=out; json.dump(K,open('/tmp/rb/anim_keys_fixed.json','w'),indent=0)
