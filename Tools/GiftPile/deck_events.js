let audioCtx=null,sounds={},sfx=true;
function enableSound(){
 if(!audioCtx){
    audioCtx=new AudioContext();
    for(const [key,data] of Object.entries(soundData))audioCtx.decodeAudioData(unpack(data,Uint8Array).buffer).then(v=>sounds[key]=v)
 }
 audioCtx.resume();
}
function playCue(name){
 if(!sfx||!sounds[name])return;
 const a=audioCtx.createBufferSource();a.buffer=sounds[name];a.connect(audioCtx.destination);a.start()
}
const soundBtn=document.querySelector('#sound');
soundBtn.onclick=()=>{if(audioCtx)sfx=!sfx;enableSound();soundBtn.textContent=sfx?'静音':'打开原声';if(sfx&&!manual)reset(true)};
document.addEventListener('pointerdown',e=>{if(e.target!==soundBtn){enableSound();if(sfx)soundBtn.textContent='静音'}});
let soundQueue=[],lifted=false,grabbing=false,events=[],lastAim=null,lastBell=-2;
function cue(name,after=0){soundQueue.push([game.t+after,name])}
function soundTick(){
 if(!lifted){lifted=true;cue('seat',.556);cue('bell',.556);cue('snap',.877);cue('press',1.77);cue('lift',1.98);cue('lock',2.406);cue('open',2.84);cue('stop',3.23)}
 if(game.near&&!grabbing)cue('draw');
 grabbing=game.near;
 if(game.arm.tube && manual){
   const dir=game.arm.axis;
   if(lastAim&&len(sub(dir,lastAim))>.045&&game.t-lastBell>.6){cue('bell');lastBell=game.t}
   lastAim=dir
 }
 if(Math.abs(game.locked-game.t)<.00001 && game.cargo>=0){cue('seat',.198);cue('close',.445);cue('lock',.708)}
 if(Math.abs(game.trigger-game.t)<.00001){cue('press');cue('snap',.19)}
 if(Math.abs(game.fireTime-game.t)<.00001){cue('boom');cue('open',3.16);cue('stop',3.55)}
 for(let i=soundQueue.length-1;i>=0;i--)if(soundQueue[i][0]<=game.t){
   let [t,name]=soundQueue.splice(i,1)[0];events.push([game.t,name]);playCue(name)
 }
}
function rayItem(x,y){
 let dir=pointer(x,y,1),best=Infinity,id=-1;
 for(let i of game.index){
  const s=game.slot(i),v=project(s.p);
  if(Math.hypot((v[0]-x)*innerWidth/innerHeight,v[1]-y)>game.d.size[i]*s.s[0]*fy*.60/v[2])continue;
  const q=inv(s.q),o=mul(rot(q,s.p),-1/s.s[0]),d=mul(rot(q,dir),1/s.s[0]);
  for(const a of assets.models[i]){
    const pos=j=>{const k=a.tris[j]*11;return [a.raw[k],a.raw[k+1],a.raw[k+2]]};
    for(let j=0;j<a.tris.length;j+=3){
      const A=pos(j),U=sub(pos(j+1),A),V=sub(pos(j+2),A),P=cross(d,V),den=dot(U,P);
      if(Math.abs(den)<1e-12)continue;
      const R=sub(o,A),u=dot(R,P)/den;if(u<0||u>1)continue;
      const T=cross(R,U),v=dot(d,T)/den;if(v<0||v+u>1)continue;
      const dist=dot(V,T)/den;if(dist>0&&dist<best){best=dist;id=i}
    }
  }
 }
 return id<0?null:{id,p:mul(dir,best)}
}
