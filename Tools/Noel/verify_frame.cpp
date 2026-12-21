// CPU-only native comparison. No renderer, perception model, OS scheduling or GPU timings.
#include "../../native/sim_world.h"
#include <cassert>
#include <cstdio>
#include <cstring>
#include <algorithm>
#include <chrono>
#include <cmath>

using W = xmas::World;
using Clock = std::chrono::steady_clock;
#if defined(_MSC_VER)
#define OPAQUE __declspec(noinline)
#else
#define OPAQUE __attribute__((noinline))
#endif
static volatile float sink;
static OPAQUE void copy_frame(const float* data, int n) {
    static float copy[W::DISPLAY_SIZE];
    std::memcpy(copy, data, n*sizeof(float));
    sink=copy[n-1]+copy[W::OUT_CLOCK];
}
struct Feed {
    W world{};
    float in[W::CROWD_INPUT_SIZE]{}, out[W::DISPLAY_SIZE]{};
    Feed(){
        world.seed(0,1.6f,0,0,0,-1);
        in[W::IN_HEAD_Y]=1.6f;
        in[W::IN_FWD_Z]=-1;
        for(int i=0;i<5;i++) {
            int b=W::targetBase(i);
            in[b]=in[b+1]=in[b+8]=in[b+9]=in[b+10]=1;
            in[b+2]=.45f*(i-2);in[b+3]=1.6f;in[b+4]=-1.8f;
            in[W::IN_EPOCHS+i]=1.f;
        }
        advance(0,false);
        in[W::IN_COMMAND]=W::CMD_SWIPE_DRESS_ALL;
        advance(0,false);
        in[W::IN_COMMAND]=0;
        for(int i=0;i<180;i++)advance(i,false);
        assert(out[W::OUT_WORN_COUNT]==5);
    }
    void advance(int j,bool extra) {
        for(int i=0;i<5;i++){
            int b=W::targetBase(i);
            in[b+2]=(i-2)*.45f+.21f*std::sin(.028f*j+i);
            in[b+3]=1.6f+.045f*std::sin(.031f*j+2*i);
        }
        world.tick(1.f/90.f,in,W::CROWD_INPUT_SIZE,out,W::OUTPUT_SIZE);
        if(extra)world.writeDisplay(out);
        copy_frame(out,extra?W::DISPLAY_SIZE:W::OUTPUT_SIZE);
    }
    double sample(bool extra){
        auto start=Clock::now();
        for(int j=0;j<2000;j++)advance(j,extra);
        auto end=Clock::now();
        assert(out[W::OUT_WORN_COUNT]==5);
        return std::chrono::duration<double,std::micro>(end-start).count()/2000;
    }
};
int main(){
    Feed a,b;
    for(int i=0;i<1800;i++){
        a.advance(i,true);b.advance(i,false);
        assert(std::memcmp(a.out,b.out,sizeof(float)*W::OUTPUT_SIZE)==0);
        assert(a.out[W::OUT_WORN_COUNT]==5);
    }
    constexpr int n=31;
    double old[n],current[n];
    for(int j=0;j<n;j++){
        if(j%2){old[j]=a.sample(true);current[j]=b.sample(false);}
        else {current[j]=b.sample(false);old[j]=a.sample(true);}
    }
    std::sort(old,old+n);std::sort(current,current+n);
    std::printf("PASS 5 wearers, 1800 identical frames. Host CPU median of 31 x 2000 ticks (us/frame): old %.3f, compact %.3f. Frame payload %d -> %d bytes.\n",
        old[n/2],current[n/2],4*W::DISPLAY_SIZE,4*W::OUTPUT_SIZE);
}
