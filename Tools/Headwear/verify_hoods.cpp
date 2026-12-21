#include "../../native/sim_world.h"
#include <cassert>
#include <cmath>
#include <cstdio>
using W=xmas::World;
struct Rig {
    W w;
    float in[W::CROWD_INPUT_SIZE]{},out[W::OUTPUT_SIZE]{};
    int hz;
    Rig(int fps):hz(fps){
        w.reset();w.seed(0,1.6f,0,0,0,-1);
        in[W::IN_HEAD_Y]=1.6f;in[W::IN_FWD_Z]=-1;
        in[W::IN_GAZE_OY]=1.6f;in[W::IN_GAZE_DZ]=-1;in[W::IN_GAZE_VALID]=1;
        in[W::IN_PROP_READY]=127;
        in[W::IN_LAUNCH_RAY+1]=1.52f;in[W::IN_LAUNCH_RAY+2]=-.38f;
        in[W::IN_LAUNCH_RAY+5]=-1;
        person(0);step(8);
    }
    void person(int i) {
        int b=W::targetBase(i);
        in[b]=in[b+1]=in[b+8]=in[b+9]=in[b+10]=1;
        in[b+2]=.6f*i;in[b+3]=1.6f;in[b+4]=-1.88f;
        in[W::IN_EPOCHS+i]=1;
    }
    void step(int n=1) {
        for(int k=0;k<n;k++) {
            w.tick(1.f/hz,in,W::CROWD_INPUT_SIZE,out,W::OUTPUT_SIZE);
            in[W::IN_COMMAND]=0;
            for(const auto& b:w.snowballs)
                assert(b.propId==0 || (b.state!=W::SNOW_FLYING && b.state!=W::SNOW_IMPACTED));
            for(float x:out) assert(std::isfinite(x));
        }
    }
    int shoot(int key,int slot=0) {
        in[W::IN_COMMAND]=W::CMD_FIRE_LOAD;in[W::IN_COMMAND_ARG]=key*10+slot;step();
        return out[W::OUT_EVENT]==W::EVT_LAUNCHED ? (int)out[W::OUT_EVENT_HAT] : -1;
    }
    void sight(int i,bool snow=false) {
        int b=W::targetBase(i);
        float* p=in+W::IN_LAUNCH_RAY;
        xmas::Vec3 delta{in[b+2]-p[0],in[b+3]-p[1]-(snow?.11f*in[b+9]:0.f),in[b+4]-p[2]};
        const auto dir=delta.normalizedOr({0,0,-1});
        p[3]=dir.x;p[4]=dir.y;p[5]=dir.z;
        in[W::IN_LAUNCH_RANGE]=delta.norm();
        in[W::IN_LAUNCH_TARGET]=float(i+1);
        in[W::IN_LAUNCH_EPOCH]=in[W::IN_EPOCHS+i];
    }
};
int main(){
    float maxError=0;
    int swaps=0,shots=0;
    for(int hz:{60,72,90,120}) {
        for(int k=0;k<18;k++) {
            Rig t(hz);
            // Deliberately pick a slot different from the model on the physical hanger.
            int j=t.shoot(k,k%3);
            if(k==12){
                assert(j<0 && t.out[W::OUT_EVENT]==W::EVT_SNOWBALL_THROWN);
                bool hit=false;
                for(int z=0;z<hz;z++){ t.step();hit|=t.out[W::OUT_EVENT]==W::EVT_SNOWBALL_HIT; }
                assert(hit && t.out[W::OUT_WORN_COUNT]==0);
                continue;
            }
            assert(j>=0);
            const auto& h=t.w.hats[j];
            assert(h.state==W::HAT_FLYING && h.targetIndex==0);
            assert(h.fullHead()==(k>12 || k==2 || k==3 || k==8 || k==9));
            assert(k<12?h.winterId==k+1:h.hoodProp==k-12);
            int hits=0;
            for(int f=0;f<hz*3;f++){
                int b=W::targetBase(0);
                float a=std::sin(4.2f*f/hz);
                t.in[b+2]=.18f*a;t.in[b+4]=-2.22f-.62f*a;
                t.in[b+6]=std::sin(.5f*a);t.in[b+8]=std::cos(.5f*a);t.in[b+9]=1.f+.17f*a;
                t.step();
                assert((int(t.out[W::OUT_HAT_STYLE_BASE+j])>>4)==h.hoodProp);
                assert(t.out[W::OUT_EVENT]!=W::EVT_SNOWBALL_HIT);
                hits+=t.out[W::OUT_EVENT]==W::EVT_LANDED;
                if(f>hz){assert(h.state==W::HAT_WORN && h.visible && h.targetIndex==0);}
            }
            assert(hits==1 && t.out[W::OUT_WORN_COUNT]==1);
            // Replace only on arrival, including ordinary hat <-> promoted hood.
            t.sight(0);
            int next=t.shoot(k==14?2:14,1);
            assert(next>=0 && next!=j && h.state==W::HAT_WORN);
            assert(t.shoot(13,2)<0); // two simultaneous incoming gifts are still disallowed
            t.step(hz);
            assert(t.w.hats[next].state==W::HAT_WORN && h.state!=W::HAT_WORN);
            assert(t.out[W::OUT_WORN_COUNT]==1);
            t.in[W::IN_EPOCHS]=2; t.step(2);
            assert(t.out[W::OUT_WORN_COUNT]==0);
        }
        for(int first:{0,2,14}) for(int next:{1,3,15}) {
            Rig t(hz);
            t.sight(0);
            int j=t.shoot(first);assert(j>=0);t.step(hz);
            int k=t.shoot(next,1);assert(k>=0 && j!=k);
            while(t.w.hats[k].state==W::HAT_FLYING){
                assert(t.w.hats[j].state==W::HAT_WORN);
                t.step();assert(t.out[W::OUT_WORN_COUNT]==1);
            }
            assert(t.w.hats[k].state==W::HAT_WORN);
            swaps++;
        }
        for(int key=0;key<18;key++) for(float distance:{.6f,1.5f,4.f,7.2f}) {
            Rig t(hz);
            t.person(4);
            int b=W::targetBase(4);
            t.in[b+2]=.19f*distance;t.in[b+3]=1.52f+.18f*distance;t.in[b+4]=-.38f-distance;
            t.sight(4,key==12);
            const float* p=t.in+W::IN_LAUNCH_RAY;
            const xmas::Vec3 start{p[0],p[1],p[2]},dir{p[3],p[4],p[5]};
            int j=t.shoot(key);
            if(key!=12) assert(j>=0);
            bool hit=false;
            for(int frame=0;frame<hz;frame++){
                const bool snow=key==12;
                const auto pos=snow?t.w.snowballs[0].pos:t.w.hats[j].pos;
                assert((snow?t.w.snowballs[0].targetIndex:t.w.hats[j].targetIndex)==4);
                const auto diff=pos-start;
                const auto error=(diff-dir*diff.dot(dir)).norm();
                maxError=std::max(maxError,error);
                assert(error<.0001f);
                if(snow?t.w.snowballs[0].state==W::SNOW_IMPACTED:t.w.hats[j].state==W::HAT_WORN){
                    assert((diff-dir*t.in[W::IN_LAUNCH_RANGE]).norm()<.0001f);
                    hit=true;break;
                }
                t.step();
            }
            assert(hit);shots++;
        }
        {
            Rig t(hz);
            t.sight(0);t.in[W::IN_EPOCHS]=2;
            assert(t.shoot(0)<0);
            t.sight(0);t.in[W::IN_LAUNCH_RAY+3]=.05f;
            assert(t.shoot(0)<0);
            t.in[W::IN_LAUNCH_TARGET]=-1;t.in[W::IN_LAUNCH_RANGE]=1.2f;
            int j=t.shoot(0);assert(j>=0);
            for(int f=0;f<hz;f++){t.step();assert(t.w.hats[j].targetIndex==-1);}
        }
        for(int k:{2,3,8,9,13,14,15,16,17}){
            Rig t(hz);t.in[W::targetBase(0)]=0;
            int j=t.shoot(k);assert(j>=0);
            // A miss has a brief release animation. It never becomes a worn
            // item, awards a salute or masquerades as a snowball impact.
            bool dissipated=false;
            for(int f=0;f<2*hz;f++){
                t.step();
                assert(t.out[W::OUT_WORN_COUNT]==0 && t.out[W::OUT_EVENT]!=W::EVT_LANDED);
                assert(t.out[W::OUT_EVENT]!=W::EVT_SNOWBALL_HIT);
                dissipated |= t.w.hats[j].state==W::HAT_BURST;
            }
            assert(dissipated && t.w.hats[j].state!=W::HAT_FLYING && t.w.hats[j].state!=W::HAT_BURST);
        }
        Rig crowd(hz);
        for(int i=0;i<5;i++){
            crowd.person(i);crowd.in[W::IN_LAUNCH_RAY]=i*.6f;
            int j=crowd.shoot(13+i);assert(j>=0);crowd.step(hz);
            assert(crowd.w.hats[j].targetIndex==i && crowd.out[W::OUT_WORN_COUNT]==i+1);
        }
        crowd.in[W::IN_COMMAND]=W::CMD_RECALL_ALL;crowd.step(2);
        assert(crowd.out[W::OUT_WORN_COUNT]==0);
    }
    printf("PASS: %d sighted shots, max lateral error %.6f mm, %d swaps, 18 items, 5 wearers, epochs, recall, 4 frame rates\n",shots,maxError*1000,swaps);
}
