"use strict";
const PI=Math.PI, TAU=2*PI, C=(n,l=0,h=1)=>Math.min(h,Math.max(l,n)),S=x=>C(x)**2*(3-2*C(x));
const add=(a,b)=>a.map((x,i)=>x+b[i]),sub=(a,b)=>a.map((x,i)=>x-b[i]),mul=(a,b)=>a.map(x=>x*b);
const dot=(a,b)=>a.reduce((d,x,i)=>d+x*b[i],0),len=a=>Math.sqrt(dot(a,a)),unit=a=>mul(a,1/(len(a)||1));
const cross=([a,b,c],[x,y,z])=>[b*z-c*y,c*x-a*z,a*y-b*x];
const mix=(a,b,t)=>a.map((x,i)=>x+(b[i]-x)*t),qmix=(a,b,t)=>unit(mix(a,dot(a,b)<0?mul(b,-1):b,t));
const qmul=(a,b)=>[...add(cross(a,b),add(mul(a.slice(0,3),b[3]),mul(b.slice(0,3),a[3]))),a[3]*b[3]-dot(a.slice(0,3),b)];
const inv=q=>[-q[0],-q[1],-q[2],q[3]],rot=(q,v)=>add(v,mul(cross(q,add(cross(q,v),mul(v,q[3]))),2));
const axis=(v,a)=>[...mul(unit(v),Math.sin(a/2)),Math.cos(a/2)],X=a=>axis([1,0,0],a),Z=a=>axis([0,0,1],a),Y=a=>axis([0,1,0],a),I=[0,0,0,1];
const pose=(p,q=I,s=1,w=null)=>({p,q,s:typeof s==="number"?[s,s,s]:s,w});
function local(o,p){return add(o.p,rot(o.q,p))}
function parent(o,r){return pose(local(o,r.p),qmul(o.q,r.q),r.s,r.w)}
function blend(a,b,t){return pose(mix(a.p,b.p,t),qmix(a.q,b.q,t),mix(a.s,b.s,t),a.w)}
const sample=(r,t)=>{let k=Math.floor(C(t,0,r.length-1));return mix(r[k],r[Math.min(k+1,r.length-1)],C(t-k))};
const valid=a=>Array.isArray(a)&&a.length===3&&a.every(Number.isFinite);
const launch=32/30, startShake=26/30, spacing=.106, glide=.894, readyTime=launch+17*spacing+glide;
class Wheel {
 constructor(hats){
    this.hats=hats;this.n=hats?12:6;this.first=hats?2:0;
    this.phase=0;this.velocity=0;this.drive=0;this.stopped=false;
    this.origin=hats?[-.562,.374,-.721]:[-.521,-.158,-.723];this.tilt=hats?.625:.094;this.radius=hats?.385:.322;
 }
 swipe(dx,dt){if(!this.stopped&&dt>.0001) this.drive=C(dx/dt*5.2,-6.2,6.2)}
 update(dt){
   if(this.stopped)return;
   let v=this.velocity;
   if(Math.abs(this.drive)>.05)v+=(this.drive-v)*(1-Math.exp(-dt*10));
   else v*=Math.exp(-dt*2.55);
   this.drive*=Math.exp(-dt*16);
   if(Math.abs(v)<.43&&Math.abs(this.drive)<.15){
      let off=Math.round(this.phase)-this.phase;
      v+=dt*(off*73-v*11);
      if(Math.abs(off)<.00045&&Math.abs(v)<.01){this.phase=Math.round(this.phase);v=0}
   }
   this.velocity=v;this.phase+=v*dt;
 }
 stop(){this.velocity=this.drive=0;this.stopped=true}
 item(id,clock,width){
   const index=id-this.first-(this.hats?0:12);
   const a=(index+this.phase)*TAU/this.n;
   const ph=.652+a;
   const f=Math.exp(-Math.pow(Math.atan2(Math.sin(a),Math.cos(a))/(TAU/this.n*.47),2));
   const bob=Math.sin(clock*2.71+id*.71);
   let pt=add(this.origin,rot(X(this.tilt),[(this.hats?this.radius:.434)*Math.sin(ph),0,this.radius*Math.cos(ph)]));
   let size=this.hats?.186:.081;
   if(this.hats)size*=1+.56*f;
   else {
      // Each unselected payload uses exactly 3.5x the previous diameter. Cosine
      // interpolation keeps the front snowball at its approved size on every turn.
      const dist=Math.abs(Math.atan2(Math.sin(a),Math.cos(a)))*this.n/TAU;
      const front=1-S(dist);
      const b=[0,-.076,.056,-.012,-.022,0];
      const i=((index+this.phase)%6+6)%6,j=Math.floor(i);
      const t=S(i-j);
      size*=1.48*front+3.50*(1-front);
      pt[0]+=-.017-.051*front+.137*(1-S(Math.abs(i-4)));
      pt[1]+=b[j]*(1-t)+b[(j+1)%6]*t;
   }
   pt=add(pt,[.016*f,-.52*size-.007+.0035*bob+.006*f*bob,.047*f]);
   let q=qmul(Y(Math.atan2(-pt[0],-pt[2])+.043*Math.sin(clock*1.65+id)),qmul(X(-.04),Z(.044*Math.sin(clock*2.1+id))));
   return pose(pt,q,size/width)
 }
}
class Arm {
 constructor(){this.age=1;this.tube=null;this.valid=false}
 update(elbow,wrist,dt){
   if(valid(elbow)&&valid(wrist)){
     let v=sub(wrist,elbow),l=len(v);
     if(l>.135&&l<.46){
       let d=unit(v), q=unit([d[1],-d[0],0,1-d[2]]);
       if(d[2]>.999999)q=Y(PI);
       this.tube=pose(wrist,qmul(q,Z(-.25)),[1,1,Math.max(1.18,(l+.035)/.342)]);
       this.axis=d;this.age=0;this.valid=true;return
     }
   }
   this.valid=false;this.age+=dt;
   if(this.age>.16)this.tube=null;
 }
 target(which){
   if(!this.tube)return null;
   let p=which==='mouth'?[-.0205,.19830,.1446]:which==='button'?[-.1397,-.0033,-.0018]:[0,.1105,-.39846];
   p=mul(p,this.tube.s[2]);
   return local(this.tube,p)
 }
}
class GiftDeck{
 constructor(data){
   this.d=data;this.t=0;this.arm=new Arm();this.rings=[new Wheel(true),new Wheel(false)];
   this.index=[...Array(18)].map((_,i)=>i);
   this.order=this.index.slice().sort((a,b)=>data.frames[36][b][1]-data.frames[36][a][1]||a-b);
   this.rank=this.index.map(i=>this.order.indexOf(i));this.pin=false;this.held=-1;
   this.back=null;this.cargo=-1;this.locked=-1;this.shot=null;this.hand=null;this.drag=-1;this.history=[];
   this.press=false;this.snap=0;this.last=null;this.trigger=-100;this.fireTime=-100;this.hint='';
 }
 event(e,id){this.history.push([+this.t.toFixed(3),e,id])}
 ring(id){return this.rings[id>=12?1:0]}
 slot(i){return this.ring(i).item(i,this.t,this.d.size[i])}
 state(){
    let j=this.t*30;
    let b=sample(this.d.body,j),u=C((j-23)/19);
    let l=sample(this.d.lid,j<23?j:j<42?23+10*u:j-9);
    let ground=[0,-1.60,-1.23],scale=1-S((this.t-(launch+17*spacing+.42))/.51);
    let body=pose(add(ground,b.slice(0,3)),unit(b.slice(3)),scale*.75);
    let lp=add(ground,add(mul(l.slice(0,3),.75),mul(b.slice(0,3),(1-S((j-23)/3))*.25)));
    lp[1]+=.35*Math.sin(PI*u)**2;lp[1]=ground[1]+(lp[1]-ground[1])*scale;
    let lid=pose(lp,unit(l.slice(3)),scale*.75,sample(this.d.ribbon,j));
    let ty=sample([this.d.trayY.map(x=>x)],0);
    let h=ty[Math.min(95,Math.floor(j))]+(ty[Math.min(95,Math.floor(j)+1)]-ty[Math.min(95,Math.floor(j))])*(j%1);
    let tray=pose(local(body,[0,h*scale,0]),body.q,scale);
    return {body,lid,tray}
 }
 start(i,b){
   let f=C(this.t*30,0,95),k=Math.floor(f),a=mix(this.d.frames[k][i],this.d.frames[Math.min(k+1,95)][i],f-k);
   const wait=launch+spacing*this.rank[i]-this.t;
   // Every gift comes alive, with a short wave immediately before it leaves.
   let live=S((this.t-startShake-.007*this.rank[i])/.135);
   let wind=live*(.13+.87*S((.235-wait)/.21))*(1-S(-wait/.154));
   let phase=this.t*TAU*(6+i%4*.44)+i*1.26;
   let jiggle=Math.sin(phase)*wind;
   let p=add(a.slice(0,3),[.005*jiggle,.0048*wind*(.55+.45*Math.sin(phase+.36)),0]);
   return parent(b,pose(p,qmul(unit(a.slice(3,7)),Z(.065*jiggle)),a.slice(7).map((v,id)=>v*(1+(.014*jiggle)*(id===1?-2:1))),sample(this.d.morph,f).slice(6*i,6*i+6)))
 }
 item(i,b){
    let goal=this.slot(i),age=this.t-launch-spacing*this.rank[i];
    if(age<glide){
       let obj=this.start(i,b);
       if(age<=0)return obj;
       let u=C(age/glide),lift=S(u/.46),travel=S((u-.13)/.87),arc=4*travel*(1-travel);
       let r=blend(obj,goal,travel);
       let height=Math.max(.12,-obj.p[1]+.055+(.014*(this.rank[i]%3)));
       r.p[1]+=lift*(1-travel)*height+arc*(i>=12?.01:.08);
       r.p[0]-=.066*arc+.045*lift*(1-travel);
       r.p[2]+=(this.rank[i]%2?.046:-.04)*arc;
       r.q=qmul(Z(.18*Math.sin(i+.5)*arc),r.q);
       r.s=mix(obj.s,goal.s,S(u/.8));
       let strain=.13*Math.sin(PI*C(u/.41))-.06*Math.sin(PI*C((u-.4)/.45));
       r.s=r.s.map((v,j)=>v*(1+(j===1?strain:-strain*.42)));
       return r
    }
    if(i===this.held)return this.current;
    if(this.back&&i===this.back.id)return blend(this.back.src,goal,S((this.t-this.back.time)/.36));
    if(i===this.cargo){
       let c=this.arm.target('mouth');if(!c)return pose([0,0,1],I,0);
       const t=this.arm.tube,q=qmul(t.q,Y(-PI/2)),s=t.s[2];
       const p=sample(this.d.parcel.points,Math.max(66,this.breech-1));
       const held=this.loaded?.s[0]||this.slot(i).s[0]*1.14,seat=Math.min(held,.168*s/this.d.size[i]);
       const entering=held+(seat-held)*S(this.closeTime/.175),size=entering+(Math.min(seat,s*this.d.parcel.sizes[i])-entering)*S((this.closeTime-.643)/.18);
       let locked=pose(add(t.p,rot(q,mul(p,s))),q,size);
       return this.loaded&&this.closeTime<.09?blend(this.loaded,locked,S(this.closeTime/.09)):locked;
    }
    if(this.shot&&i===this.shot.id){
       let t=this.t-this.shot.time;
       if(t<.78)return pose(add(this.shot.p,mul(this.shot.dir,t*4.6)),qmul(Y(t*7.1),Z(.23)),(this.d.parcel.sizes[i]*(1-S(t/.08))+S(t/.08)*.12/this.d.size[i])*(1-S((t-.5)/.26)));
       goal.s=mul(goal.s,S((t-.78)/.22))
    }
    return goal
 }
 pick(p){
    let best=Infinity,id=-1;
    for(const i of this.index){
       if(i===this.cargo||this.shot&&i===this.shot.id||this.back&&i===this.back.id)continue;
       let s=this.slot(i),delta=rot(inv(s.q),sub(p,s.p)),diam=s.s[0]*this.d.size[i];
       let norm=len(delta);
       if(norm>diam*.69)continue;
       if(this.nearest&&!this.nearest(i,delta,s.s[0]))continue;
       if(norm<best){best=norm;id=i}
    }
    return id
 }
 grip(id,pt,q){
   this.held=id;this.ring(id).stop();
   this.current=this.slot(id);this.atGrip=this.current.s;this.pinAt=this.t;
   this.rel=qmul(inv(q),this.current.q);this.anchor=rot(inv(q),sub(this.current.p,pt));
   this.snap=0;this.event('pinch',id)
 }
 release(lost=false){
    if(this.held<0)return;
    const i=this.held;this.held=-1;this.ring(i).stopped=false;
    if(!lost&&this.snap>.05&&this.near&&this.arm.valid&&this.cargo<0){
       this.cargo=i;this.locked=this.t;this.loaded=this.current;this.event('load',i)
    }else{
       this.back={id:i,time:this.t,src:this.current};this.event('return',i)
    }
    this.snap=0;this.near=false;
 }
 get breech(){
   const age=this.t-this.fireTime;
   if(this.trigger>=0)return 114+25*S((this.t-this.trigger)/.293);
   if(this.cargo>=0)return this.closeTime<.415?67+21*S(this.closeTime/.415):88+25*S((this.closeTime-.445)/.4);
   if(age<1.16)return 139+53*age/1.16;
   if(age<3.16)return 192;
   if(age<3.66)return 30+27*S((age-3.16)/.5);
   return 30+27*S((this.t-2.85)/.58)
 }
 get hatch(){return this.cargo<0?S((this.t-this.fireTime-3.16)/.5):1-S((this.t-this.locked-.445)/.4)}
 get closeTime(){return this.cargo>=0?this.t-this.locked:-1}
 step(dt,right,left){
   this.t+=dt;this.arm.update(right?.elbow,right?.wrist,dt);
   let usable=this.t>=readyTime;
   for(const ring of this.rings)ring.update(dt);
   if(this.back&&this.t-this.back.time>=.36)this.back=null;
   if(this.shot&&this.t-this.shot.time>=1)this.shot=null;
   if(this.trigger>=0&&(!this.arm.valid||!left))this.trigger=-100;
   if(!usable||!left||!valid(left.thumb)||!valid(left.index)){
       this.release(true);this.pin=false;this.hand=this.last=null;this.press=false;return
   }
   let p=mix(left.thumb,left.index,.5),q=left.q||I;
   let gap=len(sub(left.thumb,left.index)),was=this.pin;
   this.pin=gap<(was?.037:.022);
   this.hand={p,q,gap,index:left.index};
   if(!was&&this.pin && this.cargo<0&&this.t-this.fireTime>1.65){
       let id=left.clicked??this.pick(p);if(id>=0)this.grip(id,p,q)
   }
   if(this.held>=0){
       let expansion=1+S((this.t-this.pinAt)/.31)*.14;
       let obj=pose(add(p,rot(q,mul(this.anchor,expansion))),qmul(q,this.rel),mul(this.atGrip,expansion));
       let c=this.arm.valid&&this.arm.target('mouth');
       const distance=c?len(sub(obj.p,c)):10,radius=this.d.size[this.held]*obj.s[0]*.5;
       const fit=obj.s[0];
       this.near=!!c&&this.cargo<0&&this.hatch>.96&&distance<(.082+radius);

       this.snap=C(this.snap+(this.near?1:-1)*dt*10);
       this.current=c?blend(obj,pose(c,qmul(this.arm.tube.q,Y(-PI/2)),fit),S(this.snap)):obj;
       if(!this.pin)this.release()
   }else if(left.sweep!==false&&!this.pin&&this.last&&this.t-this.last.t<.09&&gap>.046){
       const band=p[1]>-.095?0:1;
       if(p[0]<-.138&&p[0]>-.60&&p[2]<-.32&&p[2]>-.575&&Math.abs(p[1]-(band?-.236:.043))<.107){
         let move=sub(p,this.last.p);
         if(Math.abs(move[0])>.00028&&Math.abs(move[0])>Math.hypot(move[1],move[2])*2.10&&len(move)<.09)this.rings[band].swipe(move[0],dt);
       }
   }
   let push=left.touch!==false&&this.arm.valid&&!this.pin&&this.held<0&&len(sub(left.index,this.arm.target('button')))<(this.press?.049:.032);
   if(push&&!this.press&&this.cargo>=0&&this.closeTime>=.845&&this.trigger<0)this.trigger=this.t;
   if(this.trigger>=0&&this.arm.valid&&this.t-this.trigger>.293){
       this.trigger=-100;
       this.shot={id:this.cargo,p:this.arm.target('muzzle'),dir:this.arm.axis,time:this.t};
       this.event('fire',this.cargo);this.fireTime=this.t;this.cargo=-1;
   }
   this.press=push;this.last={p,t:this.t};
 }
}
if(typeof module!=='undefined')module.exports={GiftDeck,Arm,Wheel,I,Y,X,Z,readyTime,rot,local,sub,add,len,unit,dot,mix,S,pose,qmul};

