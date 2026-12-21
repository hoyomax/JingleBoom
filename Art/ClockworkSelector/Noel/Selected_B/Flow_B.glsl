// NOEL | B. GLSL ES 3.0 function library for a custom emissive material.
// Supply glTF TEXCOORD_0, top-left origin, and a shared clock modulo two seconds.
// Texture import: sRGB RGB, linear alpha, linear filter/no mips/clamp to edge.
// Draw with additive blending (ONE, ONE), depth test ON, depth writes OFF, two-sided.
// Use one clock for all materials. Do not apply KHR offsets on top of this function.
// Existing Blender previews use identical sampled frames at 30 fps.
highp vec3 bCell(sampler2D atlas, highp vec2 uv, highp vec2 sizePx,
                 highp vec2 grid, highp float f) {
    highp vec2 cell=vec2(mod(f,grid.x),floor(f/grid.x+0.00001));
    highp vec2 guard=0.5/sizePx;
    highp vec2 p=(cell+clamp(uv,guard,vec2(1.0)-guard))/grid;
    highp vec4 sample0=textureLod(atlas,p,0.0);
    return sample0.rgb*sample0.a;
}
highp vec3 bFlow(sampler2D atlas,highp vec2 uv,highp vec2 sizePx,highp vec2 grid,
                 highp float seconds,highp float phase) {
    highp float f=mod(30.0*seconds+phase,60.0);
    highp vec3 a=bCell(atlas,uv,sizePx,grid,floor(f));
#ifndef NOEL_SINGLE_SAMPLE
    highp vec3 b=bCell(atlas,uv,sizePx,grid,mod(floor(f)+1.0,60.0));
    return mix(a,b,fract(f));
#else
    return a;
#endif
}
highp float bFacing(highp vec3 N, highp vec3 V) {
    return smoothstep(0.025,0.595,abs(dot(normalize(N),normalize(V))));
}
// Use phases 0, 13, 33, 46 for L_Front, L_Rear, R_Front, R_Rear.
// Use strengths 2.857, 2.252, 1.344 for Core, Veil, Mist.
highp vec3 bJet(sampler2D mapJet, highp vec2 uv, highp float timeSec, highp float phase,
                highp float strength, highp vec3 N, highp vec3 V) {
    return bFlow(mapJet,uv,vec2(192.,320.),vec2(10.,6.),timeSec,phase)*strength*bFacing(N,V);
}
// Ground_B.png already encodes the matching nozzle's brightness response.
highp vec3 bGround(sampler2D mapBounce, highp vec2 uv, highp float timeSec, highp float phase) {
    return bFlow(mapBounce,uv,vec2(192.,192.),vec2(10.,6.),timeSec,phase)*1.76;
}
// Fixed SM_Stream_0/1/2. Use phases 0/21/43 and strengths 1.94/1.31/1.29.
// Set charge to 0 in idle or ease 0 -> 1 -> 0 around the dispense event.
highp vec3 bPort(sampler2D mapFlux, highp vec2 uv, highp float timeSec, highp float phase,
                 highp float strength, highp float charge, highp vec3 N, highp vec3 V) {
    highp vec3 outflow=bFlow(mapFlux,uv,vec2(384.,192.),vec2(6.,10.),timeSec,phase);
    return outflow*strength*(1.0+0.47*clamp(charge,0.0,1.0))*bFacing(N,V);
}
