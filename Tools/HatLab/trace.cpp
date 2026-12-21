// Standalone host for the shipping world. No changes to the Android ABI.
#include "../../native/sim_world.h"
#include <cstdio>
using W=xmas::World; using V=xmas::Vec3; using Q=xmas::Quat;
float ease(float t,float a,float b){float k=std::clamp((t-a)/(b-a),0.f,1.f);return k*k*(3-2*k);}
int main(){
    // Closest available fabric / rigid profiles, not production style IDs.
    const int proxy[12]={2,3,1,3,7,6,8,1,7,4,0,8};
    for(int k=0;k<12;k++){
        W w; w.reset();w.seed(0,1.6,0,0,0,-1);w.hats[0].styleId=proxy[k];
        float a[W::INPUT_SIZE]{},b[W::OUTPUT_SIZE]{};
        a[W::IN_HEAD_Y]=1.6f;a[W::IN_FWD_Z]=-1;a[W::IN_FLOOR_Y]=0;
        const int T=W::IN_TARGETS_BASE,H=W::IN_RIGHT_HAND;
        a[T]=a[T+1]=a[T+9]=a[T+10]=1;
        a[W::IN_GAZE_VALID]=1;a[W::IN_GAZE_OY]=1.6;
        auto put=[&](int base,V p){a[base]=p.x;a[base+1]=p.y;a[base+2]=p.z;};
        int prev=-1;
        for(int frame=-90;frame<540;frame++){
            float t=frame/90.f,life=ease(t,2.16,2.54)*(1-ease(t,5.32,5.9));
            float u=(t-2.24f)*4.6f,osc=std::sin(u)*life,rot=std::sin(u-.28f)*life;
            Q q=Q::fromEulerXYZ(.10f*std::sin(2*u)*life,.49f*rot,-.28f*osc);
            V target={.255f+.14f*osc,1.615f+.023f*life*std::sin(2*u+.5f),-1.51f+.04f*life*std::sin(u*.5f)};
            put(T+2,target);a[T+5]=q.x;a[T+6]=q.y;a[T+7]=q.z;a[T+8]=q.w;
            put(W::IN_GAZE_DX,(target-V{0,1.6f,0}).normalizedOr({0,0,-1}));
            float reach=ease(t,.05,.47), pin=ease(t,.4,.57)*(1-ease(t,1.395,1.485));
            float lift=ease(t,.57,1.02),flick=ease(t,1.275,1.535),ret=ease(t,1.55,1.98);
            V hand=V::lerp({.31,1.32,-.32},{-.195,1.493,-.504},reach)+V{.122f*lift+.023f*std::sin(11*t)*lift+.142f*flick,.105f*lift+.087f*flick+.018f*lift*std::sin(10*t),.028f*lift-.179f*flick};
            hand=V::lerp(hand,{.45f,1.20f,-.34f},ret);
            float sep=.099f-.083f*pin;
            V fingers{.001f,sep*.24f,-sep*.43863f};
            a[H]=(frame>=0&&t<2)?1:0;put(H+1,hand-fingers);put(H+4,hand+fingers);
            put(H+7,hand+V{.075f,.08f,0});a[H+13]=1;put(H+14,hand+V{.112f,.028f,0});a[H+17]=1;
            w.tick(1.f/90.f,a,W::INPUT_SIZE,b,W::OUTPUT_SIZE);
            if(frame<0)continue;
            int state=(int)b[W::OUT_HEADER_SIZE];
            if(state!=prev){printf("%d %.3f -> %d, profile %d, id %.0f\n",k+1,t,state,w.hats[0].styleId,b[W::OUT_HEADER_SIZE+2]);prev=state;}
            float line[120]={t,target.x,target.y,target.z,q.x,q.y,q.z,q.w,hand.x,hand.y,hand.z,sep,b[24],b[W::OUT_EVENT],float(w.hats[0].styleId),b[W::OUT_FOCUSED_TARGET]};
            std::memcpy(line+16,b+W::OUT_HEADER_SIZE,sizeof(float)*96);
            line[112]=w.hats[0].pinchLocal.x;line[113]=w.hats[0].pinchLocal.y;line[114]=w.hats[0].pinchLocal.z;
            static FILE* stream=std::fopen("native.f32","wb");
            if(!stream||std::fwrite(line,sizeof(line),1,stream)!=1)return 2;
        }
    }
}
