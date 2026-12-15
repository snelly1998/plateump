import json, math, copy
K=json.load(open('/tmp/rb/anim_keys_fixed.json'))
names=[k[0] for k in K['keys']]
def nrm(v): l=math.sqrt(sum(c*c for c in v)); return [c/l for c in v]
H={'l':(.55,-.45,-.04,6,40),'m':(.80,-.15,0,0,30),'h':(1.05,.05,.02,-4,15)}   # spot z, dB z, pelvis dz, lean+, head tilt
S={'i':(.66,.70,[.55,.83]),'m':(.855,.353,[.978,.147]),'o':(1.05,.18,[.93,-.30])}  # spot a, spot f, dB xy
out={}
ci=names.index('Contact'); ei=names.index('Extension')
c0=K['keys'][ci][1]; e0=K['keys'][ei][1]
spot0=[.855,.353,.797]
for hk,(sz,dz,pdz,ln,ht) in H.items():
  for sk,(sa,sf,dxy) in S.items():
    V=copy.deepcopy(K)
    dB=nrm([dxy[0],dxy[1],dz]); spot=[sa,sf,sz]
    knob=[spot[i]-.70*dB[i] for i in range(3)]
    c=V['keys'][ci][1]; c['batdir']=dB; c['knob']=knob
    c['pelvis']=[c0['pelvis'][0],c0['pelvis'][1],c0['pelvis'][2]+pdz]
    c['lean']=[base+ (ln if j<2 else ln*.5) for j,base in enumerate(c0.get('lean',[12,5,4,2]))]
    c['headtilt']=ht; c['headyaw']=40+(10 if sk=='o' else -5 if sk=='i' else 0)
    if sk=='i': c['yaw']=[c0['yaw'][0]+10,c0['yaw'][1]+8,c0['yaw'][2]+4,c0['yaw'][3]+2]
    e=V['keys'][ei][1]; d=[spot[i]-spot0[i] for i in range(3)]
    e['knob']=[e0['knob'][i]+d[i]*.45 for i in range(3)]
    e['pelvis']=[e0['pelvis'][0],e0['pelvis'][1],e0['pelvis'][2]+pdz*.7]
    eb=e0['batdir']; e['batdir']=nrm([eb[0]+(dB[0]-.978)*.5,eb[1]+(dB[1]-.147)*.5,eb[2]+(dz+.15)*.6])
    out[hk+sk]=V
json.dump(out,open('/tmp/rb/variants.json','w'))
print(list(out))
