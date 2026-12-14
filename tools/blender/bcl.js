// ================= batter animation clips (authored in Blender, see tools/blender) =================
// One GLB holds the batter's clips on the game's own skeleton: 9 stances (posture x hands), 3 loads (leg kick, toe tap, no stride)
// that end at the same launch pose, and 9 swings (contact spot: low/middle/high x inside/middle/outside) that start from it.
// Each frame the mixer blends them for this hitter and this pitch; then the feet are moved to his own stance and stride,
// the knees and elbows are re-solved at true bone lengths, and the hands are put back on the blended bat.
const BCL={ready:false,init:false};
function bclInit(){if(BCL.init||!GL||typeof BATTER_GLB==='undefined'||!THREE.GLTFLoader)return;BCL.init=true;
  try{const u=b64(BATTER_GLB,Uint8Array);
    new THREE.GLTFLoader().parse(u.buffer,'',g=>{const T=THREE,root=g.scene,A=g.animations[0],ex=g.parser.json.animations[0].extras,mixer=new T.AnimationMixer(root),acts={},bone={};
      root.traverse(o=>{bone[o.name]=o});root.updateMatrixWorld(true);
      const rp=n=>new T.Vector3().setFromMatrixPosition(bone[n].matrixWorld),len=(a,b)=>rp(a).distanceTo(rp(b));
      for(const n in ex.clips){const [a,b]=ex.clips[n],c=T.AnimationUtils.subclip(A,n,a-.5,b+.5,ex.fps),ac=mixer.clipAction(c);ac.setLoop(T.LoopOnce);ac.clampWhenFinished=true;ac.play();ac.setEffectiveWeight(0);acts[n]={ac,dur:c.duration}}
      Object.assign(BCL,{root,mixer,acts,bone,fps:ex.fps,v:new T.Vector3(),q:new T.Quaternion(),
        L:{th:len('thigh_F','shin_F'),sh:len('shin_F','foot_F'),ua:len('uarm_F','farm_F'),fa:len('farm_F','hand_F')},ank:rp('foot_F').y,ready:true})},e=>console.warn('batter clips',e))}
  catch(e){console.warn('batter clips',e)}}
const BCL_FC=10/60,BCL_REL=.38,BCL_LAND=.62,BCL_BA=[1.95,2.75,3.5],BCL_BY=[1.65,2.5,3.35];
function bclTri(x,g){const w=[0,0,0];if(x<=g[1]){const t=clamp((x-g[0])/(g[1]-g[0]),0,1);w[0]=1-t;w[1]=t}else{const t=clamp((x-g[1])/(g[2]-g[1]),0,1);w[1]=1-t;w[2]=t}return w}
function bclStance(B){ // posture (crouched / normal / upright) and hands (low / normal / high) from the hitter's own numbers
  const c=B.crouch,h=B.hands,P=c<.91?[clamp((.91-c)/.085,0,1),1-clamp((.91-c)/.085,0,1),0]:[0,1-clamp((c-.91)/.07,0,1),clamp((c-.91)/.07,0,1)],
    Hh=h<4.9?[clamp((4.9-h)/.5,0,1),1-clamp((4.9-h)/.5,0,1),0]:[0,1-clamp((h-4.9)/.55,0,1),clamp((h-4.9)/.55,0,1)],o=[];
  'cnu'.split('').forEach((pk,i)=>'lnh'.split('').forEach((hk,j)=>{const w=P[i]*Hh[j];if(w>1e-4)o.push(['stance_'+pk+hk,w])}));return o}
function bclPose(B,now){if(!BCL.ready)return null;
  const W={},put=(n,w,t)=>{if(w>1e-4){const o=W[n];W[n]=o?[o[0]+w,t]:[w,t]}},kind=B.kick>.3?'kick':B.kick>.05?'tap':'none',ld='load_'+kind,dirA=-B.sgn,sc=B.h/6.05,r=(B.h/6.1)/sc;
  let tl=-1,sT=-1,sw8=0,back=0,hbp=false,miss=0,pz=2.5,px=B.x0+2.75*dirA*sc;
  if(cur&&state!=='between'&&state!=='idle'){const rel=cur.release;
    if(now>=rel-380){const fl=(now-rel)/1000/cur.Tc,act=cur.act||{};
      tl=now<rel?(now-(rel-380))/1000:BCL_REL+clamp(fl/.55,0,1)*(BCL_LAND-BCL_REL);pz=cur.pz;px=cur.cross?cur.cross.x:px;
      if(now>=rel){
        if(/whiff|tip|foul|play/.test(act.kind)){miss=act.kind==='whiff'?(act.under??((cur.num||cur.release)%2?.32:-.28)):act.kind==='foul'?.07:act.kind==='tip'?.05:0;
          if(fl>=.6){sT=fl<1?(fl-.6)/.4*BCL_FC:BCL_FC+(now-rel-cur.Tc*1000)/1000;sw8=1}}
        else if(act.check){const s=fl<1?.42*ease(clamp((fl-.62)/.33,0,1)):.42;sT=s*BCL_FC;sw8=fl<1?(s>0?1:0):1-ease(clamp((now-rel-cur.Tc*1000)/450,0,1));miss=.2}
        else{back=clamp((now-rel-cur.Tc*1000-500)/600,0,1);hbp=act.kind==='hbp'&&fl>.75}}}}
  // stance <-> load, then the swing on top
  const ws=tl<0?1:Math.max(1-ease(clamp(tl/.15,0,1)),ease(back)),base=1-sw8;
  for(const [n,w] of bclStance(B))put(n,w*ws*base,0);
  if(tl>=0)put(ld,(1-ws)*base,tl);
  if(sw8>0){const ba=(px-B.x0)*dirA/sc,by=(pz+miss)/sc,wx=bclTri(ba,BCL_BA),wy=bclTri(by,BCL_BY);
    'lmh'.split('').forEach((yk,i)=>'imo'.split('').forEach((xk,j)=>put('swing_'+yk+xk,wx[j]*wy[i]*sw8,sT)))}
  for(const n in BCL.acts){const a=BCL.acts[n],w=W[n];a.ac.setEffectiveWeight(w?w[0]:0);a.ac.time=w?clamp(w[1],0,a.dur-1e-4):0}
  BCL.mixer.update(0);BCL.root.updateMatrixWorld(true);
  const P=n=>{const v=BCL.v.setFromMatrixPosition(BCL.bone[n].matrixWorld);return[v.x,-v.z,v.y]}; // a, f, y in rig feet
  // his own feet: the whole body slides so the clip's stance is centred on his, and each foot carries its own offset (front: stance -> stride)
  const T0=[B.open*r/2-.015,0],fB=[0,-B.w/2*r],fS=[B.open*r,B.w/2*r],fL=[B.open*.4*r,(B.w/2+B.stride)*r];
  const offB=[fB[0]-T0[0],fB[1]+1],u=ease(clamp((tl-BCL_REL)/(BCL_LAND-BCL_REL),0,1))*(1-ease(back)),offF=[lerp(fS[0]-.03-T0[0],fL[0]-T0[0],u),lerp(fS[1]-1,fL[1]-1.45,u)];
  const J3=(v,o,dy)=>J((v[0]+T0[0]+(o?o[0]:0))/r,(v[1]+T0[1]+(o?o[1]:0))/r,(v[2]+(dy||0))/r),hO=o=>[o[0]*.5,o[1]*.5];
  const kn=P('bat'),tp=P('battip'),bd=nrm(J(tp[0]-kn[0],tp[1]-kn[1],tp[2]-kn[2])),hc=P('headc'),hf=P('headf');
  const p={fB:J3(P('foot_B'),offB,-BCL.ank),fF:J3(P('foot_F'),offF,-BCL.ank),kB:J3(P('shin_B'),hO(offB)),kF:J3(P('shin_F'),hO(offF)),
    hB:J3(P('thigh_B')),hF:J3(P('thigh_F')),sB:J3(P('uarm_B'),0,.2),sF:J3(P('uarm_F'),0,.2),hd:J3(hc),
    eB:J3(P('farm_B')),eF:J3(P('farm_F')),hn:J3([kn[0]+bd.a*.15,kn[1]+bd.f*.15,kn[2]+bd.y*.15]),bat:bd};
  if(hbp){p.hd.a-=.5;p.sB.a-=.4;p.sF.a-=.4;p.hn.a-=.5}
  const hb=P('thigh_B'),hfr=P('thigh_F'),tB=P('toe_B'),aB=P('foot_B'),tF=P('toe_F'),aF=P('foot_F'),sk=1/r;
  Object.defineProperty(p,'clip',{value:{hf:[hf[0]-hc[0],hf[1]-hc[1]],face:[hfr[1]-hb[1],-(hfr[0]-hb[0])],toeB:[(tB[0]-aB[0])*sk,(tB[1]-aB[1])*sk,(tB[2]-aB[2])*sk],toeF:[(tF[0]-aF[0])*sk,(tF[1]-aF[1])*sk,(tF[2]-aF[2])*sk]},enumerable:false});
  return p}
function glBatterClip(B,team,p,q,dirA,k,W3){const sc=B.h/6.05,L=BCL.L,home=team===G.home,dn=[0,-.2*sc,0];
  // knees at true bone lengths, bent the way the clip had them, so each foot lands on his own spot
  for(const s of ['B','F'])q['k'+s]=armIK(q['h'+s],add3(q['f'+s],[0,BCL.ank*sc,0]),q['k'+s],L.th*sc,L.sh*sc);
  // both fists on the bat: the front (bottom) hand at the knob, the back hand above it; elbows re-solved toward the clip's
  const bd=p.bat,hnd=W3(J(p.hn.a-bd.a*.15,p.hn.f-bd.f*.15,p.hn.y-bd.y*.15)),tip=W3(J(p.hn.a+bd.a*2.8,p.hn.f+bd.f*2.8,p.hn.y+bd.y*2.8)),bv=sub3(tip,hnd),bl=Math.hypot(...bv)||1,bu=bv.map(v=>v/bl);
  const hF=add3(hnd,bu.map(v=>v*.17*k)),hB=add3(hnd,bu.map(v=>v*.45*k));
  q.eB=armIK(add3(q.sB,dn),hB,q.eB,L.ua*sc,L.fa*sc);q.eF=armIK(add3(q.sF,dn),hF,q.eF,L.ua*sc,L.fa*sc);
  const C=p.clip,toW=v=>[v[0]*dirA*k,v[2]*k,v[1]*k],face=[C.face[0]*dirA,0,C.face[1]],belt=(q.hB[1]+q.hF[1])/2+.27*sc,sh=(q.sB[1]+q.sF[1])/2,hf=p.clip.hf,hface=blW()?batterLook(q.hd,dirA):[hf[0]*dirA,0,hf[1]];
  glBody({hipL:q.hB,hipR:q.hF,kL:q.kB,kR:q.kF,fL:q.fB,fR:q.fF,shL:q.sB,shR:q.sF,eL:q.eB,eR:q.eF,hL:hB,hR:hF,hd:q.hd},
    {uni:home?'#f1efe8':'#a7acb2',pants:home?'#f7f5ee':'#b9bec4',cap:team.c1,skin:B.skin,k:1,face,toe:{L:toW(C.toeB),R:toW(C.toeF)},hface,helmet:[0,0,1],bat:[hnd,tip],sleeve:team.c1,sock:team.c1,lk:lookOf(B),pk:(home?'h|':'r|')+team.c1+'|'+lookOf(B).dirt.toFixed(1),wbC:B.num%4===0?team.c1:'#f2f1ec',
     jt:(home?'h|':'r|')+team.c1+'|'+B.num+'|'+(home?team.name:team.city).toUpperCase()+'|'+clamp((B.top-belt)/(sh-.14*k-belt),.05,.6).toFixed(3),gloves:B.num%2?'#151515':team.c1,grip:[hB,hF,bu],
     lm:{belt,crease:home?'#a9a69c':'#7d8288',bf:(B.belt-3*B.crouch*k)/(B.shoulder-3*B.crouch*k),hol:1.78*B.crouch*k-B.bot,socks:B.num%3===0}})}
