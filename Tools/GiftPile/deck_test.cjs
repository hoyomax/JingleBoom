const path=require('path'),fs=require('fs'),{pathToFileURL}=require('url');
const {chromium}=require(path.join(path.dirname(process.execPath),'../node_modules/playwright'));
const D=path.resolve('output/GiftPile/LeftDeck');
async function start(width=1024,height=576,freeze=true){
 const br=await chromium.launch({executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true,args:['--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--enable-webgl','--allow-file-access-from-files','--disable-background-networking']});
 const p=await br.newPage({viewport:{width,height}});
 p.on('pageerror',e=>console.error(e));p.on('console',c=>{if(c.type()==='error')console.error(c.text())});
 if(freeze)await p.addInitScript(()=>{window.sampling=true});
 await p.goto(pathToFileURL(path.join(D,'ChristmasDeck.html')).href);
 await p.waitForFunction(()=>window.ready,null,{timeout:10000});
 return {br,p}
}
if(require.main===module)(async()=>{
 const {br,p}=await start();
 try {
 for (let t of process.argv.slice(2).map(Number)){
  let info=await p.evaluate(t=>[window.captureAt(t),game.rings.map(a=>+a.phase.toFixed(2)),game.held,game.cargo,gl.getError()],t);
  console.log(t,JSON.stringify(info));
  await p.screenshot({path:path.join(D,'t'+t+'.jpg'),quality:92});
 }
 console.log(await p.evaluate(()=>[game.order,project(game.slot(2).p),project(game.slot(12).p),project(game.arm.target('button'))]));
 }finally{await br.close()}
})().catch(e=>{console.error(e);process.exit(1)});
module.exports={start,D};
