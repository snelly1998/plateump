// runs in page: returns clipping report for the current frame
window.__clip=function(opts){opts=opts||{};const GL=window.__bp.gl(),T=THREE,out=[];const v=new T.Vector3();
const rigs=[];for(const r of GL.rigs){if(!r.g.visible)continue;const m=r.parts.humanhi&&r.parts.humanhi.visible?r.parts.humanhi:r.parts.humanlo&&r.parts.humanlo.visible?r.parts.humanlo:null;if(!m)continue;
  m.updateMatrixWorld(true);m.skeleton.update();const g=m.geometry,n=g.attributes.position.count,P=new Float32Array(n*3),pa=g.attributes.position;
  for(let i=0;i<n;i++){v.fromBufferAttribute(pa,i);m.boneTransform(i,v);v.applyMatrix4(m.matrixWorld);P[i*3]=v.x;P[i*3+1]=v.y;P[i*3+2]=v.z}
  const N=new Float32Array(n*3),I=g.index.array;for(let t=0;t<I.length;t+=3){const a=I[t]*3,b=I[t+1]*3,c=I[t+2]*3;const ux=P[b]-P[a],uy=P[b+1]-P[a+1],uz=P[b+2]-P[a+2],wx=P[c]-P[a],wy=P[c+1]-P[a+1],wz=P[c+2]-P[a+2];
    const nx=uy*wz-uz*wy,ny=uz*wx-ux*wz,nz=ux*wy-uy*wx;for(const k of [a,b,c]){N[k]+=nx;N[k+1]+=ny;N[k+2]+=nz}}
  // weld normals by source vertex
  const H=m.__H||(m.__H=(window.__bp.ev('humanBase')(r.parts.humanhi===m?'hi':'lo')));const src=H.src,acc=new Map();for(let i=0;i<n;i++){const s=src[i];let q=acc.get(s);if(!q){q=[0,0,0];acc.set(s,q)}q[0]+=N[i*3];q[1]+=N[i*3+1];q[2]+=N[i*3+2]}
  for(let i=0;i<n;i++){const q=acc.get(src[i]),l=Math.hypot(q[0],q[1],q[2])||1;N[i*3]=q[0]/l;N[i*3+1]=q[1]/l;N[i*3+2]=q[2]/l}
  const grp=new Uint8Array(n);for(let i=0;i<n;i++){const d=H.dom[src[i]];grp[i]=d<=2?0:d<=4?1:d<=7?2:d<=10?3:d<=13?4:5} // 0 torso 1 head/neck 2 armL 3 armR 4 legL 5 legR
  const dm=new Uint8Array(n);for(let i=0;i<n;i++)dm[i]=H.dom[src[i]];
  let mn=[1e9,1e9,1e9],mx=[-1e9,-1e9,-1e9];for(let i=0;i<n;i++)for(let k=0;k<3;k++){mn[k]=Math.min(mn[k],P[i*3+k]);mx[k]=Math.max(mx[k],P[i*3+k])}
  rigs.push({r,m,P,N,grp,dm,n,mn,mx,id:GL.rigs.indexOf(r)})}
// spatial hash per rig
const C=.12;const key=(x,y,z)=>((Math.floor(x/C)*73856093)^(Math.floor(y/C)*19349663)^(Math.floor(z/C)*83492791));
for(const R of rigs){const h=new Map();for(let i=0;i<R.n;i++){const k=key(R.P[i*3],R.P[i*3+1],R.P[i*3+2]);let a=h.get(k);if(!a){a=[];h.set(k,a)}a.push(i)}R.h=h}
const near=(R,x,y,z,filt)=>{let best=-1,bd=1e9;const cx=Math.floor(x/C),cy=Math.floor(y/C),cz=Math.floor(z/C);for(let a=-2;a<=2;a++)for(let b=-2;b<=2;b++)for(let c=-2;c<=2;c++){const L=R.h.get(((cx+a)*73856093)^((cy+b)*19349663)^((cz+c)*83492791));if(!L)continue;
  for(const j of L){if(filt&&!filt(j))continue;const d=(R.P[j*3]-x)**2+(R.P[j*3+1]-y)**2+(R.P[j*3+2]-z)**2;if(d<bd){bd=d;best=j}}}return best};
const depth=(R,i,S,filt)=>{const x=R.P[i*3],y=R.P[i*3+1],z=R.P[i*3+2],j=near(S,x,y,z,filt);if(j<0)return 0;const d=(x-S.P[j*3])*S.N[j*3]+(y-S.P[j*3+1])*S.N[j*3+1]+(z-S.P[j*3+2])*S.N[j*3+2];
  const dist=Math.hypot(x-S.P[j*3],y-S.P[j*3+1],z-S.P[j*3+2]);return d<0&&dist<.3?-d:0};
const MK=[];const rep=(kind,who,dd,cnt,extra)=>{if(cnt>=(opts.minCount||3)&&dd>(opts.minDepth||.04))out.push({kind,who,depth:+dd.toFixed(3),cnt,...(extra||{})})};
const nm=['torso','head','armL','armR','legL','legR'];
for(const R of rigs){const who='rig'+R.id+'@'+R.mn.map((a,k)=>((a+R.mx[k])/2).toFixed(1)).join(',');
  // self: forearm/hand vs torso, head, legs, other arm; shin/foot vs other leg
  const tests=[[2,[0,1,3,4,5]],[3,[0,1,2,4,5]],[4,[5]],[5,[4]]];
  for(const [g,targets] of tests)for(const tg of targets){let dd=0,cnt=0;
    for(let i=0;i<R.n;i++){if(R.grp[i]!==g)continue;const d=R.dm[i];if((g===2||g===3)&&(d===5||d===8))continue;if((g===2||g===3)&&(tg===2||tg===3)&&(d===7||d===10||d===6||d===9)&&opts.handsOK!==false){/* hands and forearms on the same bat touch */if((R.r.parts.bat&&R.r.parts.bat.visible)||(R.r.parts.glove&&R.r.parts.glove.visible))continue} // upper arms touch the torso naturally
      if((g===4||g===5)&&(d===11||d===14))continue; // thighs touch each other at the crotch
      const e=depth(R,i,R,j=>R.grp[j]===tg);if(e>0){cnt++;dd=Math.max(dd,e);if(e>.04)MK.push(R.P[i*3],R.P[i*3+1],R.P[i*3+2])}}
    rep('self',who,dd,cnt,{part:nm[g],into:nm[tg]})}
  // ground
  let low=1e9;for(let i=0;i<R.n;i++)low=Math.min(low,R.P[i*3+1]);if(low<-.05)out.push({kind:'ground',who,depth:+(-low).toFixed(3)});
  // other rigs
  for(const S of rigs){if(S===R)continue;if(R.mx[0]<S.mn[0]||S.mx[0]<R.mn[0]||R.mx[1]<S.mn[1]||S.mx[1]<R.mn[1]||R.mx[2]<S.mn[2]||S.mx[2]<R.mn[2])continue;
    let dd=0,cnt=0;for(let i=0;i<R.n;i++){const e=depth(R,i,S);if(e>0){cnt++;dd=Math.max(dd,e);if(e>.04)MK.push(R.P[i*3],R.P[i*3+1],R.P[i*3+2])}}rep('players',who,dd,cnt,{into:'rig'+S.id})}
  // bats
  for(const Q of GL.rigs){if(!Q.g.visible)continue;const bat=Q.parts.bat;if(!bat||!bat.visible)continue;bat.updateMatrixWorld(true);const inv=bat.matrixWorld.clone().invert();let dd=0,cnt=0;
    const s=new T.Vector3();bat.matrixWorld.decompose(new T.Vector3(),new T.Quaternion(),s);
    for(let i=0;i<R.n;i++){if(Q===R.r&&(R.dm[i]===7||R.dm[i]===10||R.dm[i]===6||R.dm[i]===9))continue;v.set(R.P[i*3],R.P[i*3+1],R.P[i*3+2]).applyMatrix4(inv);if(Math.abs(v.y)>.5)continue;const rad=.71+v.y*.58,rr=Math.hypot(v.x,v.z);if(rr<rad){cnt++;dd=Math.max(dd,(rad-rr)*s.x)}}
    rep('bat',who,dd,cnt,{bat:'rig'+GL.rigs.indexOf(Q)})}
}
if(opts.mark){if(window.__mk)GL.S.remove(window.__mk);const g=new T.BufferGeometry();g.setAttribute('position',new T.Float32BufferAttribute(MK,3));window.__mk=new T.Points(g,new T.PointsMaterial({color:0xff0000,size:4,sizeAttenuation:false,depthTest:false}));window.__mk.renderOrder=999;GL.S.add(window.__mk)}
return out};
