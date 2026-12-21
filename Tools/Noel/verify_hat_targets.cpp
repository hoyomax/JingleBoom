// Exercise the runtime command and packed head input, including promoted launcher gifts.
// This feeds synthetic poses. It neither requests camera access nor emulates the detector.
#include "../../native/sim_world.h"
#include <cassert>
#include <cmath>
#include <cstdio>
using W = xmas::World;
enum Path { Follow, Miss, Drop, NewPerson, Stale };
// Optional binary stream for TrailReplay.java, consumed before the build cache is cleared.
static std::FILE *capture=nullptr;
static void fire(int key, Path scenario) {
    W w;
    float in[W::CROWD_INPUT_SIZE]{}, out[W::OUTPUT_SIZE]{};
    in[W::IN_HEAD_Y] = 1.6f;
    in[W::IN_FWD_Z] = -1.f;
    const int b = W::targetBase(0);
    for (int i=0; i<2; ++i) {
        const int t = W::targetBase(i);
        in[t]=in[t+1]=in[t+8]=in[t+9]=in[t+10]=1.f;
        in[t+2]=.31f*i;
        in[t+3]=1.65f;
        in[t+4]=-2.5f;
        in[W::IN_EPOCHS+i]=7.f+i;
    }
    w.seed(0,1.6f,0,0,0,-1);
    auto step = [&](){
        w.tick(1.f/90,in,W::CROWD_INPUT_SIZE,out,W::OUTPUT_SIZE);
        for(auto x:out)assert(std::isfinite(x));
    };
    step();
    in[W::IN_COMMAND]=W::CMD_FIRE_LOAD;
    in[W::IN_COMMAND_ARG]=float(key*10+1);
    auto ray=in+W::IN_LAUNCH_RAY;
    ray[1]=1.65f; ray[2]=-.5f; ray[5]=-1.f;
    in[W::IN_LAUNCH_RANGE]=2.f;
    in[W::IN_LAUNCH_TARGET]=scenario==Miss ? -1.f : 1.f;
    in[W::IN_LAUNCH_EPOCH]=scenario==Stale ? 6.f : 7.f;
    step();
    in[W::IN_COMMAND]=0;
    int slot=-1;
    for(int i=0;i<W::HAT_COUNT;++i) if(w.hats[i].state==W::HAT_FLYING) slot=i;
    if(scenario==Stale) { assert(slot<0);return; }
    assert(slot>=0);
    const auto& h=w.hats[slot];
    assert(key<12 ? h.winterId==key+1 : h.hoodProp==key-12);
    for(int f=1;f<=180;++f) {
        if(f==15 && scenario==Drop) in[b+1]=0;
        if(f==15 && scenario==NewPerson) in[W::IN_EPOCHS]=19;
        const float u=std::min(f/45.f,1.f), v=std::clamp((f-75)/35.f,0.f,1.f);
        in[b+2]=.18f*u-.27f*v;
        in[b+6]=std::sin(.17f*u-.38f*v);
        in[b+8]=std::cos(.17f*u-.38f*v);
        step();
        if(capture && scenario==Follow) {
            std::fwrite(&key,sizeof(int),1,capture);
            std::fwrite(&slot,sizeof(int),1,capture);
            std::fwrite(out,sizeof(float),W::OUTPUT_SIZE,capture);
        }
        for(auto& a:w.hats)if(a.state==W::HAT_WORN)
            assert(scenario==Follow && a.targetIndex==0 && &a==&h);
        if(scenario==Follow && f>=70) {
            assert(h.visible && h.state==W::HAT_WORN && h.targetIndex==0);
            if(f==70 || f==180) {
                assert(std::fabs(h.pos.x-in[b+2])<.012f);
                assert(std::fabs(h.rot.y-in[b+6])<.025f);
            }
        }
    }
}
int main(int argc,char **argv) {
    if(argc==2) {
        capture=std::fopen(argv[1],"wb");
        if(!capture)return 1;
    }
    for(int k=0;k<18;++k) if(k!=12) {
        for(auto path:{Follow,Miss,Drop,NewPerson,Stale})fire(k,path);
        std::printf("PASS %02d moving, worn, miss, lost, replaced, stale\n",k);
    }
    if(capture && std::fclose(capture))return 2;
    std::puts("PASS 17 wearables x 5 paths = 85 cases");
}
