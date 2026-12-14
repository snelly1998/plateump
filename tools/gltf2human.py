# Convert a rigged humanoid glTF/GLB (Quaternius UE-style or Mixamo names) into the game's HUMAN format:
# positions scaled to 6 ft soles-to-crown, facing +z, weights merged onto the game's 17 bones.
import json,struct,sys,base64,numpy as np,os
src,out=sys.argv[1],sys.argv[2]
def load(p):
    b=open(p,'rb').read()
    if b[:4]==b'glTF':
        jl=struct.unpack('<I',b[12:16])[0];J=json.loads(b[20:20+jl]);o=20+jl;bl=struct.unpack('<I',b[o:o+4])[0];bins=[b[o+8:o+8+bl]]
    else:
        J=json.loads(b);bins=[]
        for bf in J['buffers']:
            u=bf['uri'];bins.append(base64.b64decode(u.split(',',1)[1]) if u.startswith('data:') else open(os.path.join(os.path.dirname(p),u),'rb').read())
    return J,bins
J,bins=load(src)
CT={5120:np.int8,5121:np.uint8,5122:np.int16,5123:np.uint16,5125:np.uint32,5126:np.float32};NC={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}
def acc(i):
    a=J['accessors'][i];v=J['bufferViews'][a['bufferView']];dt=CT[a['componentType']];n=NC[a['type']];off=v.get('byteOffset',0)+a.get('byteOffset',0)
    st=v.get('byteStride',0);isz=np.dtype(dt).itemsize*n;buf=bins[v.get('buffer',0)]
    if st and st!=isz:arr=np.array([np.frombuffer(buf,dt,n,off+k*st) for k in range(a['count'])])
    else:arr=np.frombuffer(buf,dt,a['count']*n,off).reshape(a['count'],n)
    if a.get('normalized') and dt!=np.float32:arr=arr/np.iinfo(dt).max
    return np.array(arr,np.float64 if dt==np.float32 else arr.dtype)
skin=J['skins'][0];joints=skin['joints'];names=[J['nodes'][j].get('name','') for j in joints]
IBM=acc(skin['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1);BW=np.linalg.inv(IBM);heads=BW[:,:3,3]
# all skinned primitives
P=[];I=[];JS=[];WS=[];EX=[];base=0;EYE=None
for ni,nd in enumerate(J['nodes']):
    if 'mesh' in nd and 'skin' in nd:
        nm=nd.get('name','').lower()
        for pr in J['meshes'][nd['mesh']]['primitives']:
            at=pr['attributes'];pos=acc(at['POSITION'])
            if 'eye' in nm and 'brow' not in nm:EYE=pos;continue  # the game draws its own eyeballs; keep only where they sit
            P.append(pos);JS.append(acc(at['JOINTS_0']).astype(int));WS.append(acc(at['WEIGHTS_0']).astype(float));EX.append(np.full(len(pos),1 if 'brow' in nm else 0,np.uint8))
            idx=acc(pr['indices']).reshape(-1) if 'indices' in pr else np.arange(len(pos));I.append(idx.reshape(-1,3)+base);base+=len(pos)
P=np.vstack(P);I=np.vstack(I);JS=np.vstack(JS);WS=np.vstack(WS);EX=np.concatenate(EX);print('verts',len(P),'tris',len(I),'joints',len(names))
def key(n):return n.lower().replace('mixamorig:','').replace('mixamorig_','').replace('.','_').replace(' ','_')
MAP=[('hips',['pelvis','hips','root']),('chest',['spine_03','spine2','chest','upperchest']),('spine',['spine_01','spine','spine_02','spine1']),('chest',['spine_03','spine2','chest','upperchest','clavicle','shoulder']),('neck',['neck']),('head',['head','eye','jaw','headtop'])]
SIDE=[('uarm',['upperarm','arm']),('farm',['lowerarm','forearm']),('hand',['hand','thumb','index','middle','ring','pinky']),('thigh',['thigh','upleg']),('shin',['calf','leg']),('foot',['foot','ball','toe'])]
def side(k):
    if k.endswith('_l') or k.startswith('left') or k.endswith('left') or '_l_' in k:return 'l'
    if k.endswith('_r') or k.startswith('right') or k.endswith('right') or '_r_' in k:return 'r'
    return None
def bone_of(n):
    k=key(n);s=side(k);kk=k.replace('left','').replace('right','')
    if s:
        for b,pats in SIDE:
            if any(kk.startswith(p) or ('_'+p) in kk or kk.replace('_l','').replace('_r','')==p for p in pats):
                if b=='uarm' and ('fore' in kk or 'lower' in kk):continue
                if b=='shin' and ('up' in kk):continue
                return b+s
        if 'clavicle' in kk or 'shoulder' in kk:return 'chest'
    for b,pats in MAP:
        if any(p in kk for p in pats):return b
    return 'hips'
BONES=['hips','spine','chest','neck','head','uarml','farml','handl','uarmr','farmr','handr','thighl','shinl','footl','thighr','shinr','footr']
red=[BONES.index(bone_of(n)) for n in names];print({n:BONES[r] for n,r in zip(names,red)})
W=np.zeros((len(P),17))
for c in range(4):np.add.at(W,(np.arange(len(P)),np.array(red)[JS[:,c]]),WS[:,c])
W/=np.maximum(W.sum(1,keepdims=True),1e-9)
def jpos(*cands):
    for c in cands:
        for i,n in enumerate(names):
            if key(n)==c or key(n).replace('left','_l').replace('right','_r').strip('_')==c:return heads[i]
    raise KeyError(cands)
BH={'hips':jpos('pelvis','hips'),'spine':jpos('spine_01','spine'),'chest':jpos('spine_03','spine2'),'neck':jpos('neck_01','neck'),'head':jpos('head')}
for s,S in (('l','left'),('r','right')):
    BH['uarm'+s]=jpos('upperarm_'+s,S+'arm');BH['farm'+s]=jpos('lowerarm_'+s,S+'forearm');BH['hand'+s]=jpos('hand_'+s,S+'hand')
    BH['thigh'+s]=jpos('thigh_'+s,S+'upleg');BH['shin'+s]=jpos('calf_'+s,S+'leg');BH['foot'+s]=jpos('foot_'+s,S+'foot')
BT={'hips':BH['spine'],'spine':BH['chest'],'chest':BH['neck'],'neck':BH['head']}
top=P[:,1].max();BT['head']=np.array([BH['head'][0],top,BH['head'][2]])
for s,S in (('l','left'),('r','right')):
    BT['uarm'+s]=BH['farm'+s];BT['farm'+s]=BH['hand'+s];BT['thigh'+s]=BH['shin'+s];BT['shin'+s]=BH['foot'+s]
    try:BT['hand'+s]=jpos('middle_01_'+s,S+'handmiddle1')
    except KeyError:BT['hand'+s]=BH['hand'+s]+(BH['hand'+s]-BH['farm'+s])*.45
    try:BT['foot'+s]=jpos('ball_'+s,S+'toebase')
    except KeyError:BT['foot'+s]=BH['foot'+s]+np.array([0,-1,0])*0+np.array([0,0,1])*np.linalg.norm(BH['foot'+s]-BH['shin'+s])*.35
# facing: toes in front of ankles = +z; character's left on +x
fz=np.sign((BT['footl']-BH['footl'])[2]) or 1;lx=np.sign(BH['uarml'][0]-BH['uarmr'][0]) or 1
F=np.diag([fz,1,fz]) if True else None
if lx*fz<0:print('WARNING: left side is on -x after facing fix; mirroring x');F=F@np.diag([-1,1,1]);I=I[:,::-1]
P=P@F.T;BH={k:v@F.T for k,v in BH.items()};BT={k:v@F.T for k,v in BT.items()}
# clothes, not skin: the base body is sculpted bare (abs, pecs, glutes). A uniform hangs off that, so smooth the torso, hips and
# thighs (Taubin, which doesn't shrink) on a welded copy, then trim the seat and push the jersey out a touch.
dom=np.argmax(W,1)
_,wid,inv_=np.unique(np.round(P,5),axis=0,return_index=True,return_inverse=True);inv_=inv_.reshape(-1);Q=P[wid].copy();nq=len(Q)
E_=np.vstack([inv_[I[:,[0,1]]],inv_[I[:,[1,2]]],inv_[I[:,[2,0]]]]);E_=np.unique(np.sort(E_,1),axis=0);E_=E_[E_[:,0]!=E_[:,1]]
deg=np.bincount(E_.ravel(),minlength=nq).astype(float)
cl=np.zeros(nq);np.maximum.at(cl,inv_,np.isin(dom,[BONES.index(b) for b in ('hips','spine','chest','thighl','thighr')]).astype(float))
np.maximum.at(cl,inv_,(np.isin(dom,[BONES.index(b) for b in ('uarml','uarmr','shinl','shinr')])*.6).astype(float))
cl[EX[wid]==1]=0
def lap(X):
    S=np.zeros_like(X);np.add.at(S,E_[:,0],X[E_[:,1]]);np.add.at(S,E_[:,1],X[E_[:,0]]);return S/np.maximum(deg,1)[:,None]-X
it=int(os.environ.get('SMOOTH','12'))
for k in range(it):
    Q+=cl[:,None]*.55*lap(Q);Q+=cl[:,None]*-.58*lap(Q)
# an athlete, not a superhero: thin the chest and lats (depth and width) between the waist and the collarbones
ys=(Q[:,1]-Q[:,1].min())*6.0/(Q[:,1].max()-Q[:,1].min());xs=np.abs(Q[:,0])*6.0/(Q[:,1].max()-Q[:,1].min())
wy=np.clip((ys-3.3)/.45,0,1)*np.clip((5.2-ys)/.3,0,1);wx=np.clip((.85-xs)/.3,0,1);wt=wy*wx*(EX[wid]==0)
zc0=np.interp(ys,[3.3,4.4,5.1],[BH['spine'][2],BH['chest'][2],BH['neck'][2]])
Q[:,2]=zc0+(Q[:,2]-zc0)*(1-float(os.environ.get('CHEST_Z','.16'))*wt);Q[:,0]=Q[:,0]*(1-float(os.environ.get('CHEST_X','.07'))*wt)
# trim the seat: pull the back of the hips in toward the body
sc0=6.0/(Q[:,1].max()-Q[:,1].min());yq=(Q[:,1]-Q[:,1].min())*sc0
zb=BH['hips'][2]-.06/sc0;bump=np.clip(1-np.abs(yq-3.0)/.6,0,1)**1.5*(np.abs(Q[:,0])*sc0<.62)
back=Q[:,2]<zb;Q[back,2]=zb+(Q[back,2]-zb)*(1-float(os.environ.get('SEAT','.3'))*bump[back])
P=Q[inv_]
ymin=P[:,1].min();sc=6.0/(P[:,1].max()-ymin);f=lambda p:((np.array(p)-[0,ymin,0])*sc)
P2=f(P);top4=np.argsort(-W,1)[:,:4];tw=np.take_along_axis(W,top4,1);tw/=tw.sum(1,keepdims=True)
if EYE is not None:
    E2=f(EYE@F.T);eyes={k:E2[(E2[:,0]>0) if k=='l' else (E2[:,0]<0)].mean(0).round(4).tolist() for k in 'lr'};er=float((E2[E2[:,0]>0].max(0)-E2[E2[:,0]>0].min(0)).mean()/2)
else:
    hd=f(BH['head']);eyes={'l':(hd+[.1,.14,.4]).tolist(),'r':(hd+[-.1,.14,.4]).tolist()};er=.052
q=np.round(P2*4000).astype(np.int16);SW=np.round(tw*255).astype(np.uint8)
assert len(P2)<65536
b64=lambda a:base64.b64encode(a.tobytes()).decode()
meta={'bones':BONES,'bh':{k:f(BH[k]).round(4).tolist() for k in BONES},'bt':{k:f(BT[k]).round(4).tolist() for k in BONES},'eyes':eyes,'er':round(er,4)}
NAME=sys.argv[3] if len(sys.argv)>3 else 'HUMAN'
open(out,'w').write("const %s={pos:'%s',idx:'%s',si:'%s',sw:'%s',ex:'%s',meta:%s}; // CC0 Quaternius Universal Base Characters (Superhero_Male_FullBody), reduced to 17 bones by tools/gltf2human.py\n"%(NAME,b64(q),b64(I.astype(np.uint16)),b64(top4.astype(np.uint8)),b64(SW),b64(EX),json.dumps(meta,separators=(',',':'))))
print('wrote',out,os.path.getsize(out),'bytes; bones',json.dumps(meta['bh'])[:300])
