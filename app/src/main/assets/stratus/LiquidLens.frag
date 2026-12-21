#version 300 es
precision highp float;
in vec2 uv;
out vec4 pixel;
uniform vec3 eye,baseline;
uniform vec4 shape; // metres, metres, selected, opacity
float bell(float x){return exp2(-x*x);}
void main(){
 vec2 p=(vec2(fract(uv.x*2.),uv.y)-.5)*shape.xy;
 float span=.5*(shape.x-shape.y);
 vec2 radial=(p-vec2(clamp(p.x,-span,span),0.))*2./shape.y;
 float r=length(radial);
 float aa=max(.008,fwidth(r));
 float mask=1.-smoothstep(1.-aa,1.,r);
 if(mask<=0.){pixel=vec4(0);return;}
 vec2 unit=radial/max(r,.001);
 vec2 xy=2.*p/shape.xy;
 vec3 I=normalize(vec3(p,0.)-eye-(uv.x<.5?-baseline:baseline));
 float shoulder=max(0.,(r-.39)/.61);
 float slope=.16*r+.82*shoulder*shoulder;
 vec3 N=normalize(vec3(unit*slope+vec2(.105*xy.x,0.),sqrt(max(.015,1.-slope*slope))));
 vec3 R=reflect(I,N);
 vec3 T=refract(I,N,1./1.47);
 // Intersect the bent ray with the rear of the lens, then project the
 // skylight beyond it. The caustic folds back on itself at the ends.
 vec2 exitXY=xy+T.xy/max(.2,-T.z)*vec2(shape.y/shape.x,1.)*(.48-.25*slope);
 vec2 sky=exitXY+T.xy*1.38;
 float horizon=sky.y+.22*sky.x+.12*sky.x*sky.x;
 float sun=dot(R,normalize(vec3(-.73,.76,.76)));
 float lower=dot(R,normalize(vec3(.70,-.84,.48)));
 float endcap=abs(unit.x)*smoothstep(.26,.73,r);
 float rim=smoothstep(.65,.96,r);
 float activeMix=shape.z;
 vec3 tint=mix(vec3(.089,.16,.25),vec3(.055,.25,.422),activeMix);
 vec3 blue=mix(vec3(.37,.52,.63),vec3(.12,.62,.94),activeMix);
 float skyLight=smoothstep(-.34,.92,horizon);
 vec3 c=mix(tint,blue,.47*skyLight+.15*endcap);
 float alpha=mix(.48,.52,activeMix)-.14*endcap-.08*skyLight;
 // Broad internal caustic under the lower edge and inside each rounded end.
 float fold=bell((horizon+.44)*5.7)*smoothstep(.34,.79,r);
 float side=bell((abs(sky.x)-.67)*6.5)*endcap;
 float caustic=clamp(.73*fold+.92*side,0.,1.);
 // The reflection of a second soft sky opening rolls off across the dome.
 float opening=smoothstep(.07,.64,R.y-.54*R.x+.16*xy.y-.14*xy.x);
 float feather=opening*(1.-smoothstep(.38,.92,r))*(.55-.44*xy.x);
 c=mix(c,vec3(.57,.81,.92),.47*feather);
 alpha+=.14*feather;
 c+=caustic*mix(vec3(.28,.36,.43),vec3(.08,.41,.53),activeMix);
 alpha+=.17*caustic;
 // Dark return at the back surface, silver daylight on the front.
 c*=1.-.55*bell((r-.874)*18.);
 float fresnel=pow(1.-clamp(dot(-I,N),0.,1.),3.);
 float strip=R.y-.68+.31*R.x+.19*xy.x;
 float windowLight=bell(strip*6.)*smoothstep(.04,.61,R.z);
 float glint=pow(max(0.,sun),22.)+.84*pow(max(0.,lower),26.);
 // A tall opening in the skylight becomes two crescent images on the
 // interior wall. Vary the incidence with viewing angle, never elapsed time.
 float aperture=abs(R.x+.17*R.y)-.76+.21*R.y*R.y;
 float wall=endcap*smoothstep(.0,.52,R.z);
 float crescent=wall*(.32*bell(aperture*5.2)+.75*bell((aperture+.095)*24.));
 float bounce=bell((R.y-.18*R.x+.68)*12.)*smoothstep(.4,.75,R.z);
 float cold=clamp(.97*crescent+.42*bounce*(.62+.38*xy.x),0.,1.);
 c=mix(c,vec3(.57,.917,1.),cold);
 alpha=mix(alpha,.92,cold);
 float edge=bell((r-.963)*54.)*(.14+.76*abs(dot(unit,vec2(-.77,.64))));
 float shine=clamp(.32*windowLight+glint+.36*fresnel+edge,0.,1.);
 c=mix(c,vec3(.91,.986,1.),shine);
 alpha=mix(alpha,.97,shine);
 c+=vec3(.07,.12,.17)*rim;
 pixel=vec4(clamp(c,0.,1.),shape.w*mask*clamp(alpha,0.,1.));
}
