// Per-point capture for the animator. The 120-float layout is identical to trace.cpp.
#include "../../native/sim_world.h"
#include <cstdio>
using W=xmas::World; using V=xmas::Vec3;
float ease(float t,float a,float b) {float k=std::clamp((t-a)/(b-a),0.f,1.f);return k*k*(3-2*k);}
int main(int argc, char** argv) {
    if(argc!=2)return 1;
    FILE* file=std::fopen(argv[1],"wb"); if(!file)return 1;
    V sites[]={{-.12988438f,.04473216f,.03754121f},{-.00250927f,.32799441f,.05356212f},{.13150841f,.03834453f,.04490461f}};
    float maxErr=0;
    for(int k=0;k<3;++k){
        W w;w.reset();w.preferredStyle=201;w.seed(0,1.6f,0,0,0,-1);
        float a[W::INPUT_SIZE]{},b[W::OUTPUT_SIZE]{};
        const int T=W::IN_TARGETS_BASE,H=W::IN_RIGHT_HAND;
        V target{.255f,1.615f,-1.51f},site=sites[k];
        auto put=[&](int base,V p){a[base]=p.x;a[base+1]=p.y;a[base+2]=p.z;};
        a[W::IN_HEAD_Y]=1.6f;a[W::IN_FWD_Z]=-1;a[W::IN_FLOOR_Y]=0;
        a[T]=a[T+1]=a[T+8]=a[T+9]=a[T+10]=1;
        put(T+2,target);
        a[W::IN_GAZE_VALID]=1;a[W::IN_GAZE_OY]=1.6f;
        put(W::IN_GAZE_DX,(target-V{0,1.6f,0}).normalizedOr({0,0,-1}));
        V pivot{};
        auto& h=w.hats[0];
        int prev=-1;
        for(int j=-90;j<270;j++){
            const float t=j/90.f;
            if(j<=46)pivot=h.pos+h.rot.rotate(site*h.scale);
            float side=k-1.f;
            V enter{.21f*side,k==1?.15f:.04f,.145f};
            float lift=ease(j,46,86),shake=ease(j,73,90)*(1-ease(j,141,164));
            float flick=ease(j,162,194);
            V hand=pivot+enter*(1-ease(j,3,45))+V{.054f*lift+.069f*shake*std::sin(18*t)+.14f*flick,
                    (k==1?.041f:.105f)*lift+.032f*shake*std::sin(14*t)+.086f*flick,.012f*lift-.21f*flick};
            hand=hand+enter*ease(j,184,206);
            float sep=j<46?.102f-.054f*ease(j,35,46):(.016f+.024f*(1-ease(j,46,52))+.082f*ease(j,173,183));
            V gap{0,.24f*sep,-.43863f*sep};
            a[H]=(j>=0&&j<211)?1:0;put(H+1,hand-gap);put(H+4,hand+gap);
            put(H+7,hand+V{.075f,.08f,0});a[H+13]=1;put(H+14,hand+V{.112f,.028f,0});a[H+17]=1;
            a[W::IN_CONTACT_SLOT]=(j==46?1.f:-1.f);a[W::IN_CONTACT_METERS]=0;
            w.tick(1.f/90.f,a,W::INPUT_SIZE,b,W::OUTPUT_SIZE);
            if(j<0)continue;
            if(h.state!=prev){printf("%d frame %d -> %d\n",k,j,h.state);prev=h.state;}
            if(h.state==W::HAT_HELD)maxErr=std::max(maxErr,(h.pos+h.rot.rotate(site*h.scale)-hand).norm());
            if((j>=46&&j<180&&h.state!=W::HAT_HELD)||h.winterId!=2)return 2;
            float line[120]={t,target.x,target.y,target.z,0,0,0,1,hand.x,hand.y,hand.z,sep,b[24],b[W::OUT_EVENT],float(h.styleId),b[W::OUT_FOCUSED_TARGET]};
            std::memcpy(line+16,b+W::OUT_HEADER_SIZE,sizeof(float)*96);
            line[112]=site.x;line[113]=site.y;line[114]=site.z;
            if(std::fwrite(line,sizeof(line),1,file)!=1)return 3;
        }
    }
    fclose(file);
    printf("peak error %.7f mm\n",maxErr*1000);
    return maxErr<.000002f?0:4;
}
