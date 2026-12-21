"""OpenGL 3.3 preview pipeline. Linear lighting with sRGB inputs / output."""
VERT = """
#version 330
uniform mat4 obj, vp, lightvp;
in vec3 p, n, colour;
in vec2 uv;
out vec3 wn, wp, tint;
out vec2 st;
out vec4 shadowCoord;
void main(){
    vec4 pt=obj*vec4(p,1.);
    wp=pt.xyz;
    gl_Position=vp*pt;
    shadowCoord=lightvp*pt;
    wn=mat3(obj)*n;
    st=uv;
    tint=colour;
}
"""
FRAG = """
#version 330
uniform vec3 eye, source, emission;
uniform sampler2D albedo, orm, normalMap, glowMap;
uniform sampler2DShadow depth;
uniform vec4 factor;
uniform float metallic, roughness, cutoff, normalScale, glass;
uniform int maps;
in vec3 wp, wn, tint;
in vec2 st;
in vec4 shadowCoord;
out vec4 frag;
vec3 lit(vec3 n, vec3 v, vec3 l, vec3 c, float r, vec3 f) {
    float nl=max(dot(n,l),0.);
    vec3 h=normalize(v+l);
    float nh=max(dot(n,h),0.);
    float power=max(3.,2./pow(r,3.)-2.);
    float spec=pow(nh,power)*(power+6.)*.074;
    return c*(nl+.035)+min(vec3(3.),f*spec*nl);
}
float shade(vec3 n) {
    vec3 q=shadowCoord.xyz/shadowCoord.w*.5+.5;
    if(any(lessThan(q,vec3(0)))||any(greaterThan(q,vec3(1))))return 1.;
    q.z-=.00044+.00042*(1.-max(0.,dot(n,source)));
    float a=0.;
    for(int i=-1;i<=1;i++)for(int j=-1;j<=1;j++)
        a+=texture(depth,q+vec3(float(i),float(j),0.)/2048.);
    return a/9.;
}
void main(){
    vec3 n=normalize(wn);
    vec3 v=normalize(eye-wp);
    vec4 c=factor*vec4(pow(tint,vec3(2.2)),1.);
    if((maps&1)!=0) {
        vec4 base=texture(albedo,st);
        c*=vec4(pow(base.rgb,vec3(2.2)),base.a);
    }
    if(c.a<cutoff)discard;
    float m=metallic, r=roughness;
    if((maps&2)!=0) {
        vec4 pbr=texture(orm,st);
        m*=pbr.b; r*=pbr.g;
    }
    if((maps&4)!=0) {
        vec3 dp1=dFdx(wp),dp2=dFdy(wp);
        vec2 du1=dFdx(st),du2=dFdy(st);
        vec3 x=cross(dp2,n),y=cross(n,dp1);
        vec3 T=x*du1.x+y*du2.x;
        vec3 B=x*du1.y+y*du2.y;
        float z=inversesqrt(max(1.e-18,max(dot(T,T),dot(B,B))));
        vec3 normal=texture(normalMap,st).xyz*2.-1.;
        n=normalize(n*normal.z+z*normalScale*(normal.x*T+normal.y*B));
    }
    r=clamp(r,.19,.96);
    vec3 al=c.rgb*(1.-m*.89);
    vec3 f=mix(vec3(.042),c.rgb,m);
    float ao=shade(n);
    vec3 fill=normalize(vec3(.78,.3,.55));
    vec3 rim=normalize(vec3(.55,.75,-.6));
    vec3 L=lit(n,v,source,al,r,f)*vec3(.97,.87,.76)*(.08+.92*ao);
    L+=lit(n,v,fill,al,r+.03,f)*vec3(.24,.33,.465);
    L+=lit(n,v,rim,al,r+.08,f)*vec3(.55,.60,.77);
    L+=mix(vec3(.135,.095,.106),vec3(.29,.36,.44),n.y*.5+.5)*al*(.72+.28*ao);
    vec3 refl=reflect(-v,n);
    float edge=pow(1.-clamp(dot(n,v),0.,1.),3.);
    float stripe=smoothstep(.0,.045+1.3*r,abs(refl.y-.31));
    vec3 env=mix(vec3(.22,.10,.072),vec3(.44,.55,.74),smoothstep(-.28,.24,refl.y));
    env+=vec3(1.75,1.6,1.23)*(1.-stripe)+vec3(.9,.82,.6)*smoothstep(.74,.99,refl.x);
    L+=env*f*(1.-.6*r);
    L+=vec3(.27,.48,.61)*edge*max(0.,n.y*.5+.5)*(.55+.46*ao);
    L+=emission*((maps&8)!=0?pow(texture(glowMap,st).rgb,vec3(2.2)):vec3(1.));
    L+=glass*edge*vec3(.39,.52,.62);
    float v0=max(L.r,max(L.g,L.b));
    if(v0>.82)L*= (.82+.18*(1.-exp(-4.*(v0-.82))))/v0;
    frag=vec4(pow(max(vec3(0.),L),vec3(1./2.2)),glass>0.?clamp(c.a+.45*glass*edge,glass<1.?.002:.12,.95):1.);
}
"""
DEPTH = """
#version 330
uniform mat4 obj, vp;
in vec3 p;
void main(){gl_Position=vp*obj*vec4(p,1.);}
"""
QUAD = """
#version 330
out vec2 st;
void main(){
   vec2 p=vec2((gl_VertexID<<1)&2,gl_VertexID&2);
   st=p;
   gl_Position=vec4(p*2.-1.,0.,1.);
}
"""
IMAGE = """
#version 330
uniform sampler2D img;
uniform vec2 offset;
in vec2 st;
out vec4 frag;
void main(){frag=texture(img,vec2(st.x,1.-st.y)+offset);}
"""
