import json,numpy as np,fast_simplification as fs
V=[];groups={};cur=None;faces={}
for line in open('base.obj'):
    if line.startswith('v '):V.append([float(x) for x in line.split()[1:4]])
    elif line.startswith('g '):cur=line.split()[1];groups.setdefault(cur,[])
    elif line.startswith('f '):groups[cur].append([int(t.split('/')[0])-1 for t in line.split()[1:]])
V=np.array(V);print('verts',len(V))
import gzip
for fn,w in [('caucasian-male-young.target.gz',1.0),('universal-male-young-maxmuscle-averageweight.target.gz',.6)]:
    for line in gzip.open(fn,'rt'):
        if line.startswith('#') or not line.strip():continue
        a=line.split();V[int(a[0])]+=w*np.array([float(x) for x in a[1:4]])
gv={g:sorted(set(i for f in fl for i in f)) for g,fl in groups.items()}
rig=json.load(open('rig.game_engine.json'));W=json.load(open('weights.game_engine.json'))['weights']
def pt(s):
    if s['strategy']=='CUBE':return V[gv[s['cube_name']]].mean(0)
    return V[s['vertex_indices']].mean(0)
J={b:(pt(v['head']),pt(v['tail'])) for b,v in rig.items()}
body=groups['body'];tris=[]
for f in body:
    if len(f)==4:tris+= [[f[0],f[1],f[2]],[f[0],f[2],f[3]]]
    else:tris.append(f[:3])
bv=sorted(set(i for t in tris for i in t));remap={o:n for n,o in enumerate(bv)}
P=V[bv];T=np.array([[remap[i] for i in t] for t in tris])
print('body verts',len(P),'tris',len(T))
red={'pelvis':'hips','spine_01':'spine','spine_02':'spine','spine_03':'chest','clavicle_l':'chest','clavicle_r':'chest','neck_01':'neck','head':'head'}
for s in 'lr':
    red.update({'upperarm_'+s:'uarm'+s,'lowerarm_'+s:'farm'+s,'hand_'+s:'hand'+s,'thigh_'+s:'thigh'+s,'calf_'+s:'shin'+s,'foot_'+s:'foot'+s,'ball_'+s:'foot'+s})
    for fn in ['index','middle','ring','pinky','thumb']:
        for k in '123':red[f'{fn}_0{k}_{s}']='hand'+s
red['Root']='hips'
BONES=['hips','spine','chest','neck','head','uarml','farml','handl','uarmr','farmr','handr','thighl','shinl','footl','thighr','shinr','footr']
bi={b:i for i,b in enumerate(BONES)}
wv=np.zeros((len(V),len(BONES)))
for b,lst in W.items():
    for i,w in lst:wv[i,bi[red[b]]]+=w
wv=wv[bv];s=wv.sum(1,keepdims=True);print('unweighted',(s[:,0]==0).sum());wv/=np.maximum(s,1e-9)
# bone head/tail in model space for the reduced bones
BH={'hips':J['pelvis'][0],'spine':J['spine_01'][0],'chest':J['spine_03'][0],'neck':J['neck_01'][0],'head':J['head'][0]}
BT={'hips':J['spine_01'][0],'spine':J['spine_03'][0],'chest':J['neck_01'][0],'neck':J['head'][0],'head':J['head'][1]}
for s in 'lr':
    for a,b,t in [('uarm','upperarm_','lowerarm_'),('farm','lowerarm_','hand_'),('thigh','thigh_','calf_'),('shin','calf_','foot_')]:BH[a+s]=J[b+s][0];BT[a+s]=J[t+s][0]
    BH['hand'+s]=J['hand_'+s][0];BT['hand'+s]=J['middle_01_'+s][1] if 'middle_01_'+s in J else J['hand_'+s][1]
    BH['foot'+s]=J['foot_'+s][0];BT['foot'+s]=J['ball_'+s][1]
# units: soles to crown = 6 ft for now (the game rescales per player)
ymin=P[:,1].min();ymax=P[:,1].max();sc=6.0/(ymax-ymin);print('height units',ymax-ymin)
f=lambda p:((np.array(p)-[0,ymin,0])*sc)
P2=f(P)
# decimate
for target in [.62,.75]:
    Pd,Td=fs.simplify(P2.astype(np.float32),T.astype(np.int32),target_reduction=target)
    print('target',target,len(Pd),len(Td))
Pd,Td=fs.simplify(P2.astype(np.float32),T.astype(np.int32),target_reduction=float(__import__('os').environ.get('RED','.62')))
# nearest original vertex for weights
idx=np.zeros(len(Pd),int)
for i in range(0,len(Pd),2000):
    d=((Pd[i:i+2000,None,:]-P2[None,:,:])**2).sum(2);idx[i:i+2000]=d.argmin(1)
wd=wv[idx]
top=np.argsort(-wd,1)[:,:4];tw=np.take_along_axis(wd,top,1);tw/=tw.sum(1,keepdims=True)
eyes={s:f(V[gv[f'joint-{s}-eye']].mean(0)).tolist() for s in 'lr'}
out={'pos':np.round(Pd,4).tolist(),'idx':Td.flatten().tolist(),'si':top.flatten().tolist(),'sw':np.round(tw,3).flatten().tolist(),
 'bones':BONES,'bh':{b:f(BH[b]).round(4).tolist() for b in BONES},'bt':{b:f(BT[b]).round(4).tolist() for b in BONES},'eyes':eyes}
json.dump(out,open(__import__('os').environ.get('OUT','human.json'),'w'))
print('front axis check: nose z',P2[P2[:,1].argmax()],'eye',eyes)
