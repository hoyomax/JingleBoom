// Original local GLB payload, original texture bytes and 30 Hz animation channels.
const boom=(()=>{
 const raw=unpack(SOURCE,Uint8Array),len=new DataView(raw.buffer).getUint32(12,true);
 const g=JSON.parse(new TextDecoder().decode(raw.subarray(20,20+len)));
 function bytes(i){let v=g.bufferViews[i],off=28+len+(v.byteOffset||0);return raw.subarray(off,off+v.byteLength)}
 function array(i){let a=g.accessors[i],v=bytes(a.bufferView),T=({5126:Float32Array,5123:Uint16Array,5125:Uint32Array})[a.componentType];
   return new T(v.buffer,v.byteOffset+(a.byteOffset||0),a.count*({SCALAR:1,VEC2:2,VEC3:3,VEC4:4})[a.type])}
 const base=assets.images.length;
 for(let img of g.images)assets.images.push(new Blob([bytes(img.bufferView)],{type:img.mimeType}));
 const anim=g.animations[0],tx=t=>t?base+g.textures[t.index].source:-1;
 for(const c of anim.channels){
   let s=anim.samplers[c.sampler],v=array(s.output),width=v.length/192;
   let n=g.nodes[c.target.node];n.curves??={};n.curves[c.target.path]=(t)=>{
     let a=Math.floor(t),b=Math.min(191,a+1),k=t-a;
     return Array.from({length:width},(_,j)=>v[a*width+j]*(1-k)+v[b*width+j]*k)
   }
 }
 for(const n of g.nodes){
   if(n.mesh==null||n.name==='SM_Parcel_placeholder')continue;
   assets.models[n.name]=g.meshes[n.mesh].primitives.map(p=>{
     const v=array(p.attributes.POSITION),uv=array(p.attributes.TEXCOORD_0),nn=array(p.attributes.NORMAL);
     const m=g.materials[p.material],s=m.pbrMetallicRoughness||{},coat=m.extensions?.KHR_materials_clearcoat||{};
     const out=new Float32Array(v.length/3*11);
     for(let i=0;i<v.length/3;i++){
       const off=i*11;
       out.set(v.subarray(i*3,i*3+3),off);out.set(nn.subarray(i*3,i*3+3),off+3);
       out.set(uv.subarray(i*2,i*2+2),off+6);out.fill(1,off+8,off+11)
     }
     return {v:out,f:new Uint16Array(array(p.indices)),tex:tx(s.baseColorTexture),alpha:1,
        shapes:(p.targets||[]).map(d=>array(d.POSITION)),pbr:true,orm:tx(s.metallicRoughnessTexture),norm:tx(m.normalTexture),
        params:[s.roughnessFactor??1,s.metallicFactor??1,coat.clearcoatFactor||0,coat.clearcoatRoughnessFactor??.14],
        normalScale:m.normalTexture?.scale??1,base:(s.baseColorFactor||[1,1,1]).slice(0,3),
        emit:mul(m.emissiveFactor||[0,0,0],m.extensions?.KHR_materials_emissive_strength?.emissiveStrength??1)}
   })
 }
 function visit(i,m,t){
   const n=g.nodes[i];if(n.name==='SM_Parcel_placeholder')return;
   let c=n.curves||{},p=c.translation?.(t)||n.translation||[0,0,0],q=unit(c.rotation?.(t)||n.rotation||I);
   let obj=pose(local(m,mul(p,m.s[0])),qmul(m.q,q),m.s,c.weights?.(t));
   if(n.mesh!=null)draw(n.name,obj);
   for(const child of n.children||[])visit(child,obj,t)
 }
 function show(m,t){
    const root=g.nodes[g.scenes[0].nodes[0]];
    for(const i of root.children)visit(i,m,C(t-1,0,191))
 }
 return {show,meshes:g.meshes.length,images:g.images.length}
})();
function launcher(m){return pose(m.p,qmul(m.q,Y(-PI/2)),m.s[2])}
function gun(a){
 const o=a.tube;if(!o)return;
 const now=game.t;
 const settle=145/90,magnet=1.79,land=magnet+34/90+.257;
 let f=now<land?29:game.breech;
 let root=launcher(o);
 if(now<land){
    const j=now<magnet?Math.min(145,now*90):Math.min(179,145+(now-magnet)*90);
    const row=sample(game.d.landing,j);
    const at=pose(add([0,-1.6,0],row.slice(0,3)),unit(row.slice(3)),1.18);
    const u=C((now-magnet-34/90)/.257);
    const v=u*u*u*(4-3*u),arc=4*v*(1-v);
    root=blend(at,root,v);root.q=qmix(at.q,launcher(o).q,Math.sqrt(v));
    root.p[0]+=.14*arc;root.p[1]+=.16*arc;
    for(let i=1;i<=6;i++){
      const z=1+i*.09;
      draw('shadow',pose([row[0],-1.599+1e-5*i,row[2]],Y(.37),[.55*z,1,.18*z]),.10*(1-v)*C(1-(row[1]-.14)*1.85))
    }
    if(now>1.611&&now<land-.014){
       const hand=pose(add(o.p,[.105-.096*v,-.53*(1-S((now-1.611)/.14)),.031]),qmul(Y(-.55),qmul(Z(-.47),X(-.47))),1.19);
       draw("reach",hand)
    }
    if(now>magnet){
       glow();const intensity=S((now-magnet)/.32);
       for(let j=0;j<51;j++){
           const u=((now-magnet)*2.75+j*.618)%1,a=j*2.4+now*7.3;
           const d=.14*(1-u)+.028;
           let point=mix(root.p,o.p,u*u);
           point=add(point,[Math.cos(a)*d,Math.sin(a)*d,.022*Math.sin(j+u*8)]);
           draw('dot',pose(point,I,3.5+6*u),intensity*(1-u)*.94,1,j%2?[.55,1.35,1.65]:[1.57,1.06,.35])
       }glow(false)
    }
 }else {
    const age=now-land;
    root.p=add(root.p,rot(root.q,[.021*Math.sin(age*52)*Math.exp(-age*21),0,0]));
 }
 boom.show(root,f);
 if(now>land&&now<land+.23){
   let t=C((now-land)/.23);
   glow();
   for(let i=0;i<48;i++){
     let a=i*2.4,d=.122+t*(.07+.06*Math.cos(7*a));
     let p=local(o,[Math.cos(a)*d,Math.sin(a)*d,-.02+.12*t*Math.sin(6*a)]);
     draw('dot',pose(p,I,4+4*(1-t)),.9*(1-t),1,i%2?[.58,1.3,1.6]:[1.6,1.15,.62])
   }
   glow(false)
 }
 if(game.cargo>=0&&game.closeTime>.845){
   glow();draw("dot",pose(a.target('button'),o.q,8+2*Math.sin(game.t*10)),.57,1,[1.75,.28,.15]);glow(false)
 }
 let age=game.t-game.fireTime;
 if(age<.50){
   let f=age/.5;
   glow();
   for(let j=0;j<40;j++){
     let b=j*2.4,d=[.28*Math.cos(b),.28*Math.sin(b)-.35*f,-(.52+.47*Math.cos(17*b))];
     draw("dot",pose(add(a.target('muzzle'),rot(o.q,mul(d,f))),I,2+4*(1-f)),1-f,1,[1.75,1.23,.40])
   }glow(false)
 }
}
