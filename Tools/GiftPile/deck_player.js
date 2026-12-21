const canvas=document.querySelector("canvas"),gl=canvas.getContext("webgl2",{antialias:true,alpha:true,preserveDrawingBuffer:true});
if(!gl)throw Error("需要 WebGL 2");
function shader(type,s){
    const a=gl.createShader(type);gl.shaderSource(a,"#version 300 es\n"+s);gl.compileShader(a);
    if(!gl.getShaderParameter(a,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(a));return a
}
const pr=gl.createProgram();
gl.attachShader(pr,shader(gl.VERTEX_SHADER,`
precision highp float;
layout(location=0) in vec3 v;
layout(location=1) in vec3 n;
layout(location=2) in vec2 uv;
layout(location=3) in vec3 rgb;
uniform vec4 q;
uniform vec3 xyz,sz;
uniform vec2 screen;
uniform float pitch;
out vec2 st;out vec3 N,color,world;
vec3 turn(vec3 a){return a+2.*cross(q.xyz,cross(q.xyz,a)+q.w*a);}
void main(){
    vec3 p=xyz+turn(v*sz);
    world=p;st=uv;N=turn(n/max(vec3(.001),sz));color=rgb;
    p.yz=mat2(cos(pitch),sin(pitch),-sin(pitch),cos(pitch))*p.yz;
    gl_Position=vec4(p.xy*screen,-1.001*p.z-.028,-p.z);
}`));
gl.attachShader(pr,shader(gl.FRAGMENT_SHADER,`
precision highp float;
in vec2 st;in vec3 N,color,world;
uniform sampler2D tex;uniform float alpha,gain;uniform vec3 tint;
out vec4 frag;
/*PBR*/
void main(){
 vec4 albedo=texture(tex,st);
 vec3 p=albedo.rgb*color;
 vec3 v=normalize(-world),n=normalize(N),l=normalize(vec3(-.48,.76,.57));
 if(dot(v,n)<-.48)n=-n;
 if(pbr){frag=vec4(shade(n,v,p),1.);return;}
 float a=max(0.,dot(n,l));
 float rim=pow(1.-abs(dot(n,v)),3.);
 vec3 c=pow(p,vec3(2.2))*(vec3(.42,.47,.53)+a*vec3(1.01,.93,.82)+.14*n.y);
 float spec=pow(max(0.,dot(n,normalize(v+l))),36.);
 c+=spec*.12*vec3(1.,.83,.60)+rim*vec3(.13,.17,.18);
 vec3 srgb=pow(max(c,vec3(0.))/(.97+.14*c),vec3(.454545));
 frag=vec4(mix(srgb,p,gain)*tint,alpha*albedo.a);
}`));
gl.linkProgram(pr);if(!gl.getProgramParameter(pr,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(pr));gl.useProgram(pr);
const uni=Object.fromEntries(['q','xyz','sz','pitch','screen','tex','alpha','gain','tint','base','params','emit','pbr','nm','orm','hasNorm','normalScale'].map(s=>[s,gl.getUniformLocation(pr,s)]));
const assets=DATA.geom;
const unpack=(s,T)=>typeof s!="string"?s:new T(Uint8Array.from(atob(s),c=>c.charCodeAt(0)).buffer);
function texture(img){
 const t=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,t);
 if(img)gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,img);
 else gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,1,1,0,gl.RGBA,gl.UNSIGNED_BYTE,new Uint8Array([255,255,255,255]));
 gl.generateMipmap(gl.TEXTURE_2D);return t
}
const white=texture(),texes=[];
/*ORIGINAL*/
gl.uniform1i(uni.nm,1);gl.uniform1i(uni.orm,2);
for(let parts of Object.values(assets.models))for(let a of parts){
 a.raw=unpack(a.v,Float32Array);a.out=a.raw.slice();a.tris=unpack(a.f,Uint16Array);a.vao=gl.createVertexArray();gl.bindVertexArray(a.vao);
 a.buffer=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,a.buffer);gl.bufferData(gl.ARRAY_BUFFER,a.raw,gl.DYNAMIC_DRAW);
 gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,gl.createBuffer());gl.bufferData(gl.ELEMENT_ARRAY_BUFFER,a.tris,gl.STATIC_DRAW);
 for(let [i,l,off] of [[0,3,0],[1,3,12],[2,2,24],[3,3,32]]){
   gl.enableVertexAttribArray(i);gl.vertexAttribPointer(i,l,gl.FLOAT,false,44,off)
 }
 a.keys=a.shapes.map(x=>unpack(x,Float32Array));delete a.v;delete a.f;delete a.shapes
}
let game=new GiftDeck(DATA.track);
let manual=false,paused=false,aim=[0,0],handPoint=null,pressing=false,touch=false,roll=0,spin=0,sticky=-1,hideHand=false;
let pitch=0,fy=1.49,fx=1;
function resize(){
 let w=Math.min(innerWidth*devicePixelRatio,1920),h=w*innerHeight/innerWidth;
 canvas.width=w;canvas.height=h;gl.viewport(0,0,w,h);
 fx=fy*h/w;gl.uniform2f(uni.screen,fx,fy);
}
resize();addEventListener('resize',resize);
gl.enable(gl.DEPTH_TEST);gl.enable(gl.BLEND);gl.blendFuncSeparate(gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA,gl.ONE,gl.ONE_MINUS_SRC_ALPHA);
function draw(key,p,alpha=1,glow=0,tint=[1,1,1]){
 if(p.s[0]<.0001||alpha<.001)return;
 gl.uniform3fv(uni.xyz,p.p);gl.uniform4fv(uni.q,p.q);gl.uniform3fv(uni.sz,p.s);
 gl.uniform1f(uni.gain,glow);gl.uniform3fv(uni.tint,tint);
 for(let a of assets.models[key]){
   gl.bindVertexArray(a.vao);
   if(p.w&&a.keys.length||a.dirty){
     let changed=false;a.out.set(a.raw);
     if(p.w)for(let i=0;i<a.keys.length;i++){
       let k=p.w[i],u=a.keys[i];if(k<.0001)continue;
       changed=true;
       for(let j=0,v=0;j<u.length;j+=3,v+=11){
          a.out[v]+=u[j]*k;a.out[v+1]+=u[j+1]*k;a.out[v+2]+=u[j+2]*k;
       }
     }
     gl.bindBuffer(gl.ARRAY_BUFFER,a.buffer);gl.bufferSubData(gl.ARRAY_BUFFER,0,a.out);a.dirty=changed
   }
   gl.uniform1i(uni.pbr,a.pbr?1:0);
   if(a.pbr){
     gl.uniform3fv(uni.base,a.base);gl.uniform3fv(uni.emit,a.emit);gl.uniform4fv(uni.params,a.params);
     gl.uniform1f(uni.normalScale,a.normalScale);gl.uniform1i(uni.hasNorm,a.norm>=0?1:0);
     gl.activeTexture(gl.TEXTURE1);gl.bindTexture(gl.TEXTURE_2D,texes[a.norm]||white);
     gl.activeTexture(gl.TEXTURE2);gl.bindTexture(gl.TEXTURE_2D,texes[a.orm]||white);
     gl.activeTexture(gl.TEXTURE0)
   }
   gl.bindTexture(gl.TEXTURE_2D,texes[a.tex]||white);
   gl.uniform1f(uni.alpha,alpha*a.alpha);
   if(a.blend){gl.depthMask(false);gl.enable(gl.CULL_FACE)}
   gl.drawElements(gl.TRIANGLES,a.tris.length,gl.UNSIGNED_SHORT,0);
   if(a.blend){gl.depthMask(true);gl.disable(gl.CULL_FACE)}
 }
}
function glow(on=true){
 gl.depthMask(!on);gl.blendFuncSeparate(gl.SRC_ALPHA,on?gl.ONE:gl.ONE_MINUS_SRC_ALPHA,gl.ONE,gl.ONE_MINUS_SRC_ALPHA)
}
function project(p){
 let [x,y,z]=p, c=Math.cos(pitch),s=Math.sin(pitch),d=-(s*y+c*z);
 return [.5+.5*fx*x/d,.5-.5*fy*(c*y-s*z)/d,d]
}
function pointer(x,y,depth){
 let c=Math.cos(pitch),s=Math.sin(pitch),a=(1-2*y)*depth/fy;
 return [(2*x-1)*depth/fx,c*a-s*depth,-s*a-c*depth]
}
function render(){
 const t=game.t;pitch=.075+.657*S((t-.10)/.54)-.597*S((t-2.085)/.98);
 gl.uniform1f(uni.pitch,pitch);
 gl.clearColor(0,0,0,0);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
 let b=game.state();if(b.body.s[0]>.001){draw("body",b.body);draw("lid",b.lid);draw("tray",b.tray)}


 gun(game.arm);
 for(let i of game.index){
    if(game.held===i)continue;
    draw(i,game.item(i,b.body));
 }
 if(game.held>=0)draw(game.held,game.current);
 document.querySelector('#state').textContent=t<1.6?'礼篮与炮筒落地':t<2.42?'右手张开 · 磁吸装备':t<readyTime?'礼物入仓':game.cargo>=0?(game.closeTime<.845?'入舱 · 锁盖':'已装填  ·  按下红钮'):game.held>=0?(game.near?'松手装填':'捏取中  ·  松手回架'):game.t-game.fireTime<1.16?'发射 · 前筒复位':game.t-game.fireTime<3.16?'空舱 · 等待两秒':game.t-game.fireTime<3.66?'自动开盖':manual?'自由体验':'动作预演'
}
function right(t){
 let offset=manual?aim:[.037*Math.sin(t*1.85),.02*Math.sin(t*1.41)];
 let elbow=[.372,-.233,-.286],delta=[-.086+offset[0],.106+offset[1],-.292];
 let f=S((t-2.08)/1.01);
 elbow[1]-=.385*(1-f);elbow[0]-=.074*(1-f);elbow[2]-=.012*(1-f);
 return {elbow,wrist:add(elbow,mul(unit(delta),.295))}
}
function finger(p,pinch,q=I){
 let d=rot(q,pinch?[0,.004,-.006]:[0,.036,-.009]);
 return {thumb:sub(p,d),index:add(p,d),q}
}
function animateInput(t){
 if(t<readyTime+.15)return null;
 let target=game.slot(2).p,home=[-.59,-.30,-.28],middle=[-.072,-.062,-.505],hat=add(target,[-.068,.021,.049]),
 p=mix(home,hat,S((t-3.92)/.72)),grab=false,w=0;
 if(t>=4.73&&t<6.74){
    p=mix(hat,middle,S((t-4.73)/.68));grab=t<6.18;
    w=Math.sin(S((t-5.04)/1.15)*TAU)*.74;
    if(!grab){p=mix(middle,home,S((t-6.18)/.54));p[2]+=.18*Math.sin(PI*C((t-6.18)/.54))}
 }
 if(t>=6.74){
   let ammo=add(game.slot(12).p,[-.027,.001,.05]);
   p=mix(home,ammo,S((t-6.74)/.45));p[2]+=.105*Math.sin(PI*C((t-6.74)/.45));
   if(t>7.28){
      let where=game.arm.target('mouth');
      p=mix(ammo,where,S((t-7.28)/.94));p[1]+=.086*Math.sin(C((t-7.28)/.94)*PI);
      grab=t<8.49;
      if(t>8.49)p=mix(where,[.012,-.015,-.30],S((t-8.49)/.42));
      if(t>8.97){
         let button=sub(game.arm.target('button'),[0,.036,-.009]);
         p=mix([.012,-.015,-.30],button,S((t-8.97)/.51));
         if(t>9.72)p=mix(button,home,S((t-9.72)/.44))
      }
   }
 }
 if(t>10.15){
    p=mix(home,[-.438,.002,-.45],S((t-10.15)/.47));
    if(t>10.64)p=mix([-.438,.002,-.45],[-.157,.003,-.43],S((t-10.64)/.32));
    if(t>10.97)return null;
 }
 const input=finger(p,grab,Y(w)); input.sweep=t>10.59; return input
}
function next(dt){
 const t=game.t;
 if(manual){
    let h=handPoint?finger(handPoint,pressing,qmul(Y(spin),Z(roll))):null;
    if(h){h.touch=touch;h.clicked=clicked}
    game.step(dt,right(t),h);
 }else game.step(dt,right(t),animateInput(t));
 soundTick();
}
function reset(demo){
 game=new GiftDeck(DATA.track);soundQueue=[];events=[];grabbing=false;lifted=!demo;manual=!demo;clicked=-1;document.querySelector("#pause").textContent="暂停";paused=false;handPoint=null;pressing=false;touch=false;spin=roll=0;
 if(manual){game.t=readyTime+.1;game.arm.update(right(game.t).elbow,right(game.t).wrist,.01)}
 document.querySelector('#help').hidden=!manual;
}
function nearest(x,y){
 let pick=-1,best=.119;
 for(let i of game.index){
   const s=game.slot(i),d=project(s.p),m=Math.hypot((d[0]-x)*innerWidth/innerHeight,d[1]-y);
   if(m<best&&m<.65*game.d.size[i]*s.s[0]*fy/d[2]){best=m;pick=i}
 }
 return pick
}
let clicked=-1,holdRot=false;
function move(e){
 if(!manual)return;
 if(holdRot){spin+=e.movementX*.017;roll-=e.movementY*.011;return}
 let x=e.clientX/innerWidth,y=e.clientY/innerHeight;
 if(e.shiftKey){aim=[C((x-.72)*.66,-.085,.12),C((.65-y)*.48,-.068,.088)];return}
 let t=game.arm.target(game.cargo>=0?"button":"mouth");
 let m=project(t),dist=Math.hypot((m[0]-x)*innerWidth/innerHeight,m[1]-y);
 if(dist<(game.cargo>=0?.088:.144)&&x>.5){
    handPoint=game.cargo>=0?sub(t,[0,.036,-.009]):t;return
 }
 let depth=game.held>=0?.46:.45;
 handPoint=pointer(x,y,depth)
}
canvas.addEventListener('contextmenu',e=>e.preventDefault());
canvas.addEventListener('pointerdown',e=>{
 if(!manual){reset(false);return}
 canvas.setPointerCapture(e.pointerId);
 if(e.button===2){holdRot=true;return}
 touch=true;move(e);pressing=game.cargo<0;spin=roll=0;
 const hit=rayItem(e.clientX/innerWidth,e.clientY/innerHeight);
 clicked=hit?.id??-1;
 if(hit&&pressing)handPoint=hit.p;
 if(!paused)next(1/180)
});
canvas.addEventListener('pointermove',move);
canvas.addEventListener('pointerup',e=>{if(e.button===2)holdRot=false;else {pressing=false;touch=false;clicked=-1;if(!paused)next(1/180)}});
canvas.addEventListener('pointercancel',()=>{pressing=false;handPoint=null});
canvas.addEventListener('wheel',e=>{e.preventDefault();if(!manual)return;if(game.held>=0)spin+=e.deltaY*.005;else game.rings[e.clientY/innerHeight>.535?1:0].drive=C(e.deltaY*.042,-6,6)},{passive:false});
window.addEventListener('blur',()=>{handPoint=null;pressing=false;touch=false;holdRot=false});
document.querySelector('#demo').onclick=()=>reset(true);
document.querySelector('#play').onclick=()=>reset(false);
document.querySelector('#pause').onclick=()=>{paused=!paused;document.querySelector('#pause').textContent=paused?'继续':'暂停'};
addEventListener('keydown',e=>{if(e.key===' ')paused=!paused;if(e.key==='Escape')reset(false)});
let last=0;
function loop(t){
 let dt=C((t-last)*.001,0,.055);last=t;
 if(!paused&&!window.sampling){while(dt>.0001){let step=Math.min(dt,1/90);next(step);dt-=step}
 if(!manual&&game.t>=14.85)reset(false)}
 if(!window.sampling){render();requestAnimationFrame(loop)}
}
Promise.all(assets.images.map(async (s,i)=>{let im=new Image();im.src=typeof s=='string'?(s.startsWith('iVBOR')?'data:image/png;base64,':'data:image/jpeg;base64,')+s:URL.createObjectURL(s);await im.decode();texes[i]=texture(im);if(typeof s!='string')URL.revokeObjectURL(im.src)})).then(()=>{
 window.ready=true;reset(true);
 window.captureAt=t=>{window.sampling=true;if(t<game.t)reset(true);while(game.t<t-1e-7)next(Math.min(t-game.t,1/90));render();return game.history};
 requestAnimationFrame(loop)
})

