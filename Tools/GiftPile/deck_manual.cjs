const {start,D}=require('./deck_test.cjs'),fs=require('fs'),path=require('path'),assert=require('assert');
(async()=>{
 const {br,p}=await start(1280,720);
 try{
 const wait=n=>p.evaluate(n=>{for(let i=0;i<n;i++)next(1/90);render()},n);
 const mouse=p.mouse,at=(i)=>p.evaluate(i=>{let s=project(typeof i==='string'?game.arm.target(i):game.slot(i).p);return [s[0]*innerWidth,s[1]*innerHeight]},i);
 await p.evaluate(()=>{reset(false);render()});
 await wait(5);
 await mouse.move(630,219);await mouse.down();await wait(6);
 assert.equal(await p.evaluate(()=>game.held),-1);await mouse.up();
 await mouse.move(...await at(2));await wait(2);await mouse.down();await wait(5);
 assert.equal(await p.evaluate(()=>game.held),2);
 await mouse.move(601,317);await wait(18);await mouse.wheel(0,140);await wait(3);await mouse.up();await wait(41);
 assert.equal(await p.evaluate(()=>game.held),-1);
 await mouse.move(...await at(12));await wait(2);await mouse.down();await wait(8);
 assert.equal(await p.evaluate(()=>game.held),12);
 await mouse.move(...await at('mouth'));await wait(18);await mouse.up();await wait(95);
 assert.equal(await p.evaluate(()=>game.cargo),12);
 await mouse.move(...await at('button'));await wait(12);
 assert.equal(await p.evaluate(()=>game.cargo),12);
 await mouse.click(...await at('button'));await wait(37);
 let state=await p.evaluate(()=>({history:game.history,events,mounted:game.arm.valid,fired:game.shot?.id,gl:gl.getError()}));
 assert.equal(state.fired,12);assert.equal(state.gl,0);
 await wait(265);assert.equal(await p.evaluate(()=>game.hatch),0);
 await wait(75);assert.equal(await p.evaluate(()=>game.hatch),1);
 for(let i=0;i<=17;i++){
   const point=await p.evaluate(i=>project([-.437+.015*i,.024,-.45]).slice(0,2).map((x,j)=>x*(j?innerHeight:innerWidth)),i);
   await mouse.move(...point);await wait(2)
 }
 state.swipe=await p.evaluate(()=>game.rings.map(r=>r.velocity));assert(state.swipe[0]>.1);assert(Math.abs(state.swipe[1])<.05);
 console.log(state);fs.writeFileSync(path.join(D,'manual.json'),JSON.stringify(state,null,2))
 }finally{await br.close()}
})().catch(e=>{console.error(e);process.exit(1)})
