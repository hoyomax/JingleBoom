uniform sampler2D nm,orm;
uniform vec3 base,emit;
uniform float normalScale;
uniform bool pbr,hasNorm;
uniform vec4 params;
vec3 studio(vec3 n,vec3 v,vec3 diff,vec3 F,float rough,vec3 axis,vec3 col,float size){
 float ndl=max(dot(n,axis),0.);
 vec3 r=reflect(-v,n);
 float dist=1.-clamp(dot(r,axis),-1.,1.);
 float a=size*size+.55*rough*rough;
 float spec=exp(-dist/a)*size*size/a;
 float edge=pow(1.-clamp(dot(n,v),0.,1.),5.);
 vec3 fr=F+(max(vec3(1.-rough),F)-F)*edge;
 return col*(diff*(ndl+.075)*size*size*1.68+fr*spec*smoothstep(-.1,.12,dot(n,axis)+size));
}
vec3 coatLight(vec3 n,vec3 v,vec3 d,vec3 f,float r){
 vec3 c=(d+f)*vec3(.209,.228,.255);
 c+=studio(n,v,d,f,r,normalize(vec3(-3,6.8,4.5)),vec3(7.07,6.31,5.73),.218);
 c+=studio(n,v,d,f,r,normalize(vec3(4,2,5)),vec3(4.11,3.86,3.51),.228);
 c+=studio(n,v,d,f,r,normalize(vec3(1,5.2,-3)),vec3(17.82,19.65,21.22),.209);
 c+=studio(n,v,d,f,r,normalize(vec3(-5,1.9,-2)),vec3(10,7.89,6.44),.191);
 c+=studio(n,v,d,f,r,normalize(vec3(-3,-4,3)),vec3(3.62,3.31,3.11),.181);
 return c;
}
vec3 shade(vec3 n,vec3 v,vec3 p){
 if(hasNorm){
  vec3 dp1=dFdx(world),dp2=dFdy(world);
  vec2 u=dFdx(st),w=dFdy(st);
  vec3 a=cross(dp2,n),b=cross(n,dp1);
  vec3 t=a*u.x+b*w.x,bt=a*u.y+b*w.y;
  float z=inversesqrt(max(1e-20,max(dot(t,t),dot(bt,bt))));
  vec3 q=texture(nm,st).rgb*2.-1.;
  n=normalize(n*q.z+(t*q.x+bt*q.y)*z*normalScale);
 }
 vec2 data=texture(orm,st).gb*params.xy;
 vec3 color=pow(p,vec3(2.2))*base;
 vec3 diffuse=color*(1.-data.y), f=mix(vec3(.04),color,data.y);
 vec3 c=coatLight(n,v,diffuse,f,max(.04,data.x));
 if(params.z>0.) c=c*(1.-.04*params.z)+params.z*coatLight(n,v,vec3(0.),vec3(.04),params.w);
 c+=emit;c*=.93;
 return pow(clamp(c*(2.51*c+.03)/(c*(2.43*c+.59)+.14),0.,1.),vec3(1./2.2));
}
