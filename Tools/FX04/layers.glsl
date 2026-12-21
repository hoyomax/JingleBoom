// Sampling reference. Input uv is normalized with top-left origin.
// Decoded H.264 frame, BT.709 limited -> display RGB. Use bilinear clamp.
// Pass the real packed dimensions and the height of the back layer in px.
// Lite = vec2(1920,1360), 1080.  HQ = vec2(2560,1800), 1440.
// Input centers are expressed in display UV. Pass a separate live center per eye.
vec2 trackedUV(vec2 screenUV, vec2 liveCenter, vec2 authoredCenter,
               float displayAspect, float scale, float angle) {
    vec2 offset = (screenUV-liveCenter)*vec2(displayAspect,1.);
    float c=cos(angle),s=sin(angle);
    offset=mat2(c,-s,s,c)*offset/max(.001,scale);
    return authoredCenter+offset/vec2(16./9.,1.);
}
vec3 readFX(sampler2D frameRGB, vec2 uv, vec2 dims, float backHeight, bool front) {
    if (any(lessThan(uv,vec2(0.))) || any(greaterThan(uv,vec2(1.)))) return vec3(0.);
    vec2 size=vec2(dims.x,backHeight);
    vec2 origin=vec2(0.);
    if(front){
        float halfIndex=step(.5,uv.y);
        uv.y=uv.y*2.-halfIndex;
        size*=vec2(.5,.25);
        origin=vec2(halfIndex*size.x,backHeight);
    }
    return texture(frameRGB,(origin+clamp(uv*size,vec2(.5),size-.5))/dims).rgb;
}
vec3 screenLight(vec3 baseRGB,vec3 lightRGB){
    return baseRGB+(1.-baseRGB)*lightRGB;
}
