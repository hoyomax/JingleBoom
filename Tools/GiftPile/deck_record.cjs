const {start,D}=require('./deck_test.cjs'),fs=require('fs'),path=require('path');
const dest=path.join(D,'frames');
(async()=>{
 const {br,p}=await start(1440,810);
 fs.mkdirSync(dest,{recursive:true});
 try{
 await p.evaluate(()=>{
   const f=document.createElement('canvas');f.width=canvas.width;f.height=canvas.height;
   const ctx=f.getContext('2d',{alpha:false});
   const bg=ctx.createRadialGradient(693,360,0,670,370,870);
   bg.addColorStop(0,'#1d5066');bg.addColorStop(.64,'#0b2a40');bg.addColorStop(1,'#061723');
   window.encode=t=>{
      window.captureAt(t);
      ctx.fillStyle=bg;ctx.fillRect(0,0,f.width,f.height);
      ctx.drawImage(canvas,0,0);
      let headline=t<.57?'礼篮与炮筒一起落下':t<1.61?'触地 · 回弹':t<1.79?'右手五指张开':t<2.17?'磁吸蓄力':t<2.83?'吸附至右前臂':t<3.78?'自动开盖':t<4.73?'左手双层轮盘':t<6.18?'捏住 · 转动查看':t<6.76?'松开回架':t<8.09?'捏取雪球':t<8.5?'吸入装填舱':t<8.95?'礼物入舱':t<9.36?'舱盖锁定':t<9.67?'左手按下红钮':t<10.84?'发射 · 前筒复位':t<12.84?'空舱 · 等待两秒':t<13.35?'自动开盖':'等待下一次装填';
      ctx.textAlign='right';ctx.shadowColor='#071620';ctx.shadowBlur=9;
      ctx.fillStyle='#f7e3ba';ctx.font="600 24px Microsoft YaHei";ctx.fillText(headline,1394,54);
      ctx.fillStyle='#d7eaf0';ctx.font="16px Microsoft YaHei";ctx.fillText('HOYO-BooM    /    离线交互预演',1394,84);
      ctx.shadowBlur=0;
      return f.toDataURL("image/jpeg",.955).split(',')[1]
   };
 });
 const one=async n=>{
   const s=await p.evaluate(t=>window.encode(t),n/30);
   fs.writeFileSync(path.join(dest,'f'+String(n).padStart(4,'0')+'.jpg'),Buffer.from(s,'base64'));
 };
 for(const n of [115,164,253,271,292,340,379,432])await one(n);
 const info=await p.evaluate(()=>({history:game.history,events,order:game.order,gl:gl.getError(),loaded:[boom.meshes,boom.images],upper:game.rings[0].phase,lower:game.rings[1].phase}));
 console.log(info);
 fs.writeFileSync(path.join(D,'events.json'),JSON.stringify(info,null,2));
 if(!process.argv.includes('--render'))return;
 let start=Date.now();
 for(let n=0;n<444;n++){
   await one(n);
   if(n%60===0)console.log(n,Math.round((Date.now()-start)/1000))
 }
 const log=await p.evaluate(()=>({history:game.history,events,order:game.order,gl:gl.getError(),loaded:[boom.meshes,boom.images],upper:game.rings[0].phase,lower:game.rings[1].phase}));
 fs.writeFileSync(path.join(D,'events.json'),JSON.stringify(log,null,2));
 }finally{await br.close()}
})().catch(e=>{console.error(e);process.exit(1)})
