import sys, json, math; sys.path.insert(0,'/tmp/rb')
from swingrig import *
VS=json.load(open('/tmp/rb/variants.json')); base=json.load(open('/tmp/rb/p.json'))
arm,body,bat=build()
def score(r): return sum(max(0,n-6)*.002+max(0,d-.02) for n,d in r.values())
for vk,K in VS.items():
  for ki in (5,6):   # contact, extension
    nm,ov=K['keys'][ki]; P=dict(base); P.update(ov); r=apply_pose(arm,bat,P)
    knob0=Vector(r['knob']); chy=math.radians(sum(P['yaw'])); f=Vector((math.cos(chy),math.sin(chy),0))
    pF0=Vector(P['poleArmF']); pB0=Vector(P['poleArmB']); best=None
    for pr in (22,32,42):
     for pf in (pF0,pF0.normalized()+f*.8,pF0.normalized()+Vector((0,0,-1)),pF0.normalized()+f*1.5+Vector((0,0,-.5))):
      for pb in (pB0,pB0.normalized()+f*.6,pB0.normalized()+Vector((0,-.5,-.5))):
        P['protF']=pr; P['poleArmF']=list(pf); P['poleArmB']=list(pb); rr=apply_pose(arm,bat,P); rep=clip_report(body,arm)
        sc=score(rep)+ (rr['missF']+rr['missB'])*2+(pr-22)*.0003
        if best is None or sc<best[0]: best=(sc,list(pf),list(pb),rep,rr['missF'],rr['missB'],pr)
    ov['poleArmF']=best[1]; ov['poleArmB']=best[2]; ov['protF']=best[6]; P['protF']=best[6]
    P['poleArmF']=best[1]; P['poleArmB']=best[2]; P['knob']=list(knob0); rr=apply_pose(arm,bat,P); it=0
    while (rr['missF']>.008 or rr['missB']>.008) and it<20:
      sh=(rr['shF']+rr['shB'])*.5; kn=Vector(P['knob']); kn=kn+(sh-kn).normalized()*.015; P['knob']=list(kn); rr=apply_pose(arm,bat,P); it+=1
    ov['knob']=P['knob']; best=(best[0],best[1],best[2],clip_report(body,arm),rr['missF'],rr['missB'])
    print('VAR',vk,nm,'prot',ov['protF'],best[3],'miss %.3f %.3f'%(best[4],best[5]))
json.dump(VS,open('/tmp/rb/variants_fixed.json','w'))
