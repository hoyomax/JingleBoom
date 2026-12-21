const {GiftDeck,Arm,I,rot,add,sub,len,dot,unit,readyTime}=require('./deck.js');
const data=require('../../output/GiftPile/LeftDeck/track.json'),fs=require('fs'),assert=require('assert');
const input={elbow:[.33,-.22,-.28],wrist:[.25,-.12,-.55]},dt=1/90;
function hand(p,close=false){let d=close?[0,.004,-.005]:[0,.036,-.009];return {thumb:sub(p,d),index:add(p,d),q:I}}
const mount=new Arm();
let residual=0;
for(let t=0;t<720;t++){
    const axis=unit([.42*Math.sin(t*.05),.45*Math.cos(t*.018),-.77]);
    const d=axis.map(k=>k*.29);
    mount.update(input.elbow,add(input.elbow,d),dt);
    residual=Math.max(residual,len(sub(rot(mount.tube.q,[0,0,-1]),axis)));
}
assert(residual<1e-6);
let passed=0;
for(let id=0;id<18;id++){
  let g=new GiftDeck(data);g.t=readyTime+1;
  g.ring(id).phase=(id>=12?12:2)-id;
  let open=(p,n=1)=>{for(let k=0;k<n;k++)g.step(dt,input,hand(p))};
  let pinch=(p,n=1)=>{for(let k=0;k<n;k++)g.step(dt,input,hand(p,true))};
  open(g.slot(id).p);assert(g.held<0);
  pinch([.04,-.12,-.4]);pinch(g.slot(id).p);assert(g.held<0);
  open(g.slot(id).p);g.ring(id).velocity=.66;
  pinch(g.slot(id).p);assert.equal(g.held,id);assert.equal(g.ring(id).velocity,0);
  pinch([0,0,-.5],30);open([0,0,-.5],40);assert.equal(g.cargo,-1);
  g.ring(id).phase=(id>=12?12:2)-id;
  pinch(g.slot(id).p);assert.equal(g.held,id);
  const chamber=g.arm.target('mouth');
  pinch(chamber,20);open(chamber);assert.equal(g.cargo,id);
  let button=sub(g.arm.target('button'),[0,.036,-.009]);
  open(button,15);assert.equal(g.trigger,-100);
  open([0,0,-.5],80);open(button,32);assert.equal(g.cargo,-1);
  assert(g.shot.id===id);open([0,0,-.5],274);assert(g.hatch===0);open([0,0,-.5],64);assert.equal(g.hatch,1);
  passed++;
}
let q={ids:passed,axisSamples:720,axisMaxError:residual,holdAndReturn:true,pinchEdge:true,relock:true};
console.log(q);fs.writeFileSync('output/GiftPile/LeftDeck/gestures.json',JSON.stringify(q,null,2))

