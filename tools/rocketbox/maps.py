import numpy as np, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter
T='/home/user/microsoft/microsoft-rocketbox/Assets/Avatars/Adults/Male_Adult_08/Textures/'
P=np.load('P0.npy'); Bm=np.load('B0.npy'); gn=[str(s) for s in np.load('mesh.npz')['gn']]
C=np.asarray(Image.open(T+'m014_body_color.tga')).astype(np.float32)
NAVY=np.array([18,38,74.]); RED=np.array([168,30,40.]); WHITE=np.array([236,234,226.])
x,y,z=P[...,0],P[...,1],P[...,2]; ok=np.isfinite(x)
x,y,z=[np.nan_to_num(a) for a in (x,y,z)]
r,g,b=C[...,0],C[...,1],C[...,2]; L=.3*r+.59*g+.11*b
bone=np.array(gn+['none'])[Bm]
isb=lambda *ks: np.any([np.char.find(bone,k)>=0 for k in ks],0)
shirt=ok&(b>r+12)&(b>110)
jeans=ok&(b>=r-4)&(L<100)&(z>0.11)&(z<1.15)&~shirt
skin=ok&(r>b+18)&(z>.5)
el=np.array([.416,.019,1.23]); wr0=np.array([.588,-.081,1.046]); fa=(wr0-el)/np.linalg.norm(wr0-el)
relw=np.stack([np.abs(x)-wr0[0],y-wr0[1],z-wr0[2]],-1); tw=relw@fa   # >0 past the wrist, <0 up the forearm
hand=ok&(z>.5)&(np.abs(x)>.42)&(tw>-.055)&~shirt
shoe=ok&(z<0.135)&~skin
def shade(mask,ref=None):
  m=np.median(L[mask]); return np.clip(L/m,.45,1.3)[...,None]
out=C.copy()
# ---- pants (jeans + tucked part of shirt below the belt)
belt_top=.995; belt_bot=.955
pants=jeans|(shirt&(z<belt_bot))
S=shade(jeans); Sp=np.where(shirt[...,None],shade(shirt),S)
Sp=1+(Sp-1)*.8
out[pants]=(WHITE*.97*Sp)[pants]
# pinstripes helper: arc coord around an axis
def stripes(u,period=.024,w=.0009):
  d=np.abs(((u/period)+.5)%1-.5)*period
  return np.clip((w-d)/.0006+.5,0,1)
# torso arc coord
th=np.arctan2(x,-(y-.0)); u_t=th*.16
legL=x>0
# legs: arc around leg axis
lc=np.where(legL,.1,-.1); u_l=np.arctan2(x-lc,-(y+.0))*.085
pin_p=stripes(u_l)*pants
out=out*(1-pin_p[...,None]*.85)+(NAVY*Sp)*pin_p[...,None]*.85
# belt
belt=(shirt|jeans)&(z>=belt_bot)&(z<belt_top)&(np.abs(x)<.3)
Sb=shade(shirt)
out[belt]=(NAVY*.8*np.clip(Sb,.8,1.15))[belt]
# socks: below knee
sock=pants&(z<.44)
hem=np.clip((z-.38)/.02,0,1)  # blouse edge
out[sock]=(NAVY*.85*np.clip(S,.6,1.2))[sock]
st=sock&(z>.33)&(z<.355)   # sock stripe
out[st]=(WHITE*.9*np.clip(S,.6,1.3))[st]
# ---- jersey
jer=shirt&(z>=belt_top)
Sj=shade(jer); Sj=1+(Sj-1)*.9
out[jer]=(WHITE*Sj)[jer]
arm=jer&(np.abs(x)>.19)
# sleeve arc around upper-arm axis (rest arms go down-out at ~45deg)
sx=np.sign(x); ax=np.array([.206,-.006,-.198]); ax/=np.linalg.norm(ax)
rel=np.stack([np.abs(x)-.21,y-.02,z-1.43],-1); t=rel@ax; perp=rel-t[...,None]*ax
e1=np.array([0,-1.,0]); e2=np.cross(ax,e1)
u_a=np.arctan2(perp@e2,perp@e1)*.06
u=np.where(arm,u_a,u_t)
pin=stripes(u)*jer
# sleeve trim: navy+red bands near the sleeve end
send=jer&arm&(t>.16)
# ---- text decals (planar projection, meters -> px)
def decal(draw_fn,cx,cz,wm,hm,ppm=2600,flip=False):
  W,H=int(wm*ppm),int(hm*ppm); im=Image.new('RGBA',(W,H),(0,0,0,0)); draw_fn(im); A=np.asarray(im).astype(np.float32)
  px=(((-1 if flip else 1)*(x-cx))*ppm+W/2).astype(int); pz=((cz-z)*ppm+H/2).astype(int)
  inb=(px>=0)&(px<W)&(pz>=0)&(pz<H)
  res=np.zeros(x.shape+(4,),np.float32); res[inb]=A[pz[inb],px[inb]]; return res
FB='/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf'
FS='/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf'
def wordmark(im):
  W,H=im.size; big=Image.new('RGBA',(W*2,H*2),(0,0,0,0)); d=ImageDraw.Draw(big)
  txt='Ospreys'; fs=int(H*1.2)
  while True:
    f=ImageFont.truetype('/usr/share/fonts/truetype/freefont/FreeSerifBoldItalic.ttf',fs); bb=d.textbbox((0,0),txt,font=f); tw=bb[2]-bb[0]
    if tw<W*1.6 or fs<10: break
    fs-=4
  ox=(W*2-tw)//2-bb[0]; oy=int(H*.55)-bb[1]
  d.text((ox,oy),txt,font=f,fill=tuple(NAVY.astype(int))+(255,),stroke_width=int(H*.035),stroke_fill=tuple(RED.astype(int))+(255,))
  # tail swoosh under the word
  d.line([(ox+tw*.18,oy+H*1.12),(ox+tw*.62,oy+H*1.06),(ox+tw*1.0,oy+H*.82)],fill=tuple(NAVY.astype(int))+(255,),width=int(H*.11),joint='curve')
  big=big.rotate(11,resample=Image.BICUBIC,center=(W,H))
  im.paste(big.resize((W,H),Image.LANCZOS),(0,0))
def number(txt,h_px_frac=.9):
  def f_(im):
    W,H=im.size; d=ImageDraw.Draw(im); f=ImageFont.truetype(FS,int(H*h_px_frac))
    bb=d.textbbox((0,0),txt,font=f); d.text(((W-(bb[2]-bb[0]))//2-bb[0],(H-(bb[3]-bb[1]))//2-bb[1]),txt,font=f,fill=tuple(NAVY.astype(int))+(255,),stroke_width=max(2,int(H*.045)),stroke_fill=tuple(RED.astype(int))+(255,))
  return f_
def name(txt):
  def f_(im):
    W,H=im.size; big=Image.new('RGBA',(W,H*3),(0,0,0,0)); d=ImageDraw.Draw(big); f=ImageFont.truetype(FS,int(H*.8))
    # arch: draw letters individually
    n=len(txt); ws=[d.textlength(c,font=f) for c in txt]; sp=H*.12; tot=sum(ws)+sp*(n-1); xx=(W-tot)/2
    for c,w in zip(txt,ws):
      cxn=(xx+w/2-W/2)/(W/2); yo=H+ (cxn**2)*H*.35
      L_=Image.new('RGBA',(int(w*1.6),H*2),(0,0,0,0)); ImageDraw.Draw(L_).text((int(w*.3),int(H*.3)),c,font=f,fill=tuple(NAVY.astype(int))+(255,))
      L_=L_.rotate(-cxn*9,resample=Image.BICUBIC); big.alpha_composite(L_,(int(xx-w*.3),int(yo-H*.3-H)))
      xx+=w+sp
    im.paste(big.crop((0,0,W,H)),(0,0))
  return f_
front=jer&(y<-.02)&~arm
back=jer&(y>.03)&~arm
D1=decal(wordmark,0,1.31,.44,.13)
D2=decal(number('27'),0,1.17,.26,.22,flip=True)
D3=decal(name('VALDEZ'),0,1.355,.30,.055,flip=True)
D4=decal(number('27'),0,1.29,.15,.10)   # small front number, lower left (batter's)
D4p=decal(number('27'),.10,1.18,.08,.075)
def comp(mask,D):
  a=(D[...,3:4]/255.)*mask[...,None]
  return a,D[...,:3]
base=out.copy()
pinA=pin[...,None]*.85
base=base*(1-pinA)+(NAVY*Sj)*pinA
for m,D in [(front,D1),(back,D2),(back,D3),(front,D4p)]:
  a,col=comp(m,D); a=a*(~(np.char.find(bone,'Head')>=0))[...,None]
  base=base*(1-a)+(col*Sj)*a
out=base
# sleeve trim
HEM=.13
cmp=ok&(np.abs(x)>.19)&(z>.5)&(t>HEM)&~hand&((jer)|skin|shirt)
Sc=np.clip(L/np.median(L[cmp]),.75,1.15)[...,None]
out[cmp]=(NAVY*.85*Sc)[cmp]
for lo,hi,col in [(HEM-.016,HEM-.009,NAVY),(HEM-.009,HEM-.004,RED),(HEM-.004,HEM,NAVY)]:
  m=arm&(t>lo)&(t<hi); out[m]=(col*Sj)[m]
NM=np.asarray(Image.open(T+'m014_body_normal.tga').convert('RGB')).copy()
flat=cmp
NM[flat]=(NM[flat].astype(np.float32)*.25+np.array([128,128,255])*.75).astype(np.uint8)
Image.fromarray(NM).save('/tmp/rb/body_normal.png')
# ---- batting gloves: white leather, navy back panel, wrist strap
Sh=shade(hand); Sh=1+(Sh-1)*.55
gl=np.where(hand[...,None],WHITE*.95*Sh,out); out=gl
# back of hand panel (hand bone only, top side). rest hands: palm faces medial; back faces lateral
bk=hand&isb('Hand')&(np.abs(x)>.6)
# wrist strap: distance from wrist joint
wr=np.array([.588,-.081,1.046])
dw=np.sqrt((np.abs(x)-wr[0])**2+(y-wr[1])**2+(z-wr[2])**2)
strap=hand&(tw<-.012)
out[strap]=(NAVY*np.clip(shade(hand),.7,1.2))[strap]
out[shoe]=out[shoe]*.35
left=ok&(C[...,2]>C[...,0]+12)&~jeans&~jer&~pants&~belt
out[left]=(WHITE*np.clip(L/np.median(L[shirt]),.5,1.2)[...,None])[left]
# ---- jersey neckline: V-neck in front, navy undershirt above it, navy+red piping on the edge
lat=np.abs(x); fwd=-y
rN=np.hypot(lat,(y-.0)*1.05)
neck_sh=ok&~skin&(z>1.33)&(lat<.2)
under=neck_sh&(((rN<.088)&(z>1.44))|((fwd>.0)&(lat<(z-1.38)/1.35)&(z>1.38)&(rN<.14))|((fwd>.0)&(rN<.115)&(z>1.405)&(lat<.06)))
def dil(m,n):
  m=m.copy()
  for _ in range(n):
    m2=m.copy(); m2[1:]|=m[:-1]; m2[:-1]|=m[1:]; m2[:,1:]|=m[:,:-1]; m2[:,:-1]|=m[:,1:]; m=m2
  return m
d1=dil(under,14)&neck_sh&~under; d2=dil(under,21)&neck_sh&~under&~d1
Su=np.clip(L/np.median(L[shirt]),.35,1.2)[...,None]
out[under]=(NAVY*.9*Su)[under]
out[d1]=(NAVY*Su)[d1]
out[d2]=(RED*Su)[d2]


# ================= runtime maps for the game =================
import os
OD='/tmp/rb/maps'; os.makedirs(OD,exist_ok=True)
REG=np.zeros(x.shape,np.uint8); SH=np.full(x.shape,1.0,np.float32)
def setr(m,code,sh=None):
  REG[m]=code
  if sh is not None: SH[m]=np.asarray(sh)[...,0][m] if np.ndim(sh)==3 else sh
setr(pants,2,Sp); setr(belt,4,np.clip(Sb,.8,1.15)); setr(sock,3,np.clip(S,.6,1.2)); setr(st,7,np.clip(S,.6,1.3))
setr(jer,1,Sj); setr(left,1,np.clip(L/np.median(L[shirt]),.5,1.2)[...,None])
setr(cmp,3,Sc)
for lo,hi,code in [(HEM-.016,HEM-.009,5),(HEM-.009,HEM-.004,6),(HEM-.004,HEM,5)]:
  m=arm&(t>lo)&(t<hi); setr(m,code,Sj)
setr(hand,8,Sh); setr(strap,5,np.clip(shade(hand),.7,1.2))
setr(shoe,10)
setr(under,3,Su); setr(d1,5,Su); setr(d2,6,Su)
STR=np.zeros(x.shape,np.float32); STR[REG==1]=pin[REG==1]; STR[REG==2]=pin_p[REG==2]
DEC=np.zeros(x.shape,np.uint8); DEC[front&(REG==1)]=1; DEC[back&(REG==1)]=2
U=np.where(DEC==2,(-x+.25)/.5,(x+.25)/.5); V_=(1.52-z)/.5
inr=(U>=0)&(U<=1)&(V_>=0)&(V_<=1); DEC[~inr]=0
rg=np.stack([REG,np.clip(SH*180,0,255).astype(np.uint8),DEC,np.clip(STR*255,0,255).astype(np.uint8)],-1)
# pad: grow regions into empty texels so seams/mips don't bleed black
okm=ok.copy()
Image.fromarray(rg,'RGBA').save(OD+'/region.png',optimize=False)
U16=(np.clip(U,0,1)*65535).astype(np.uint32); V16=(np.clip(V_,0,1)*65535).astype(np.uint32)
uv=np.stack([U16>>8,U16&255,V16>>8,V16&255],-1).astype(np.uint8); uv[DEC==0]=0
Image.fromarray(uv,'RGBA').save(OD+'/decaluv.png')
photo=C.copy(); photo[shoe]*=.35
Image.fromarray(np.clip(photo,0,255).astype(np.uint8)).save(OD+'/photo.jpg',quality=88)
Image.open('/tmp/rb/body_normal.png').save(OD+'/body_n.jpg',quality=90)
HC=Image.open(T+'m014_head_color.tga').convert('RGB'); HC.resize((1024,1024),Image.LANCZOS).save(OD+'/head.jpg',quality=88)
HN=Image.open(T+'m014_head_normal.tga').convert('RGB'); HN.resize((1024,1024),Image.LANCZOS).save(OD+'/head_n.jpg',quality=90)
OP=Image.open(T+'m014_opacity_color.tga'); OP.resize((512,512),Image.LANCZOS).save(OD+'/opacity.png')
print({c:int((REG==c).sum()) for c in range(12)})
