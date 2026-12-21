const {start,D}=require('./deck_test.cjs'),fs=require('fs'),path=require('path');
const dest=path.join(D,'safety');fs.mkdirSync(dest,{recursive:true});
(async()=>{
 const {br,p}=await start(1280,720);
 try{
 await p.evaluate(()=>{
  const f=document.createElement('canvas');f.width=1280;f.height=720;
  const ctx=f.getContext('2d',{alpha:false});
  const bg=ctx.createRadialGradient(592,290,0,670,370,821);
  bg.addColorStop(0,'#24526a');bg.addColorStop(.6,'#102d40');bg.addColorStop(1,'#061723');
  const names=['圣诞树','融雪人','麋鹿','姜饼人','拐杖糖','冰帽','铃铛贝雷','弹簧礼盒','苹果糖','圣诞球','圣诞袜','烟囱','雪球','小猪','闹钟','煤球','姜饼','火鸡'];
  window.take=n=>{
    const i=Math.floor(n/45),t=(n%45)/30;
    const r=qmul(X(.70),Y(.12));
    let barrel=pose(sub([.035,-.025,-.423],rot(r,[.1446,.114,0])),r);
    gl.uniform1f(uni.pitch,0);gl.clearColor(0,0,0,0);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
    game.cargo=i;game.locked=12;game.t=12+t-.445;
    game.arm.tube=pose(barrel.p,qmul(r,Y(PI/2)));
    boom.show(barrel,game.breech);
    let c=game.item(i,null);
    c.q=Y(-.21);
    if(t<.445){
       const u=S(t/.445);
       c.s=mul(c.s,1+.97*(1-u));
       c.p[1]+=.044*(1-u)
    }
    draw(i,c);
    ctx.fillStyle=bg;ctx.fillRect(0,0,1280,720);ctx.drawImage(canvas,0,0);
    ctx.fillStyle='#e1f7f7';ctx.font='600 27px Microsoft YaHei';ctx.fillText((i+1).toString().padStart(2,'0')+'  /  18   '+names[i],40,61);
    ctx.fillStyle='#b8d3de';ctx.font='17px Microsoft YaHei';ctx.fillText('HOYO-BooM   ·   逐件装填检查',40,96);
    ctx.textAlign='right';ctx.fillStyle='#ffe3ae';ctx.font='600 23px Microsoft YaHei';
    ctx.fillText(t<.445?'等比收小':t<.86?'落入舱内':t<1.29?'合盖':'锁定',1238,60);
    ctx.textAlign='left';
    return f.toDataURL('image/jpeg',.94).split(',')[1]
  }
 });
 for(let n=0;n<810;n++){
   let s=await p.evaluate(t=>take(t),n);
   fs.writeFileSync(path.join(dest,'f'+String(n).padStart(4,'0')+'.jpg'),Buffer.from(s,'base64'));
 }
 console.log(await p.evaluate(()=>gl.getError()));
 }finally{await br.close()}
})().catch(e=>{console.error(e);process.exit(1)})
