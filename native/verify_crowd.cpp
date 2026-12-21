#include <cassert>
#include <cmath>
#include <cstdio>
#include "sim_world.h"

using W = xmas::World;

int main() {
    static_assert(W::INPUT_SIZE == 128 && W::OUTPUT_SIZE == 664);
    static_assert(W::targetBase(3) == 128 && W::targetBase(4)+11 == W::IN_EPOCHS);
    W w;
    float in[W::CROWD_INPUT_SIZE]{}, out[W::OUTPUT_SIZE]{};
    in[W::IN_HEAD_Y] = 1.6f;
    in[W::IN_FWD_Z] = -1.f;
    w.seed(0,1.6f,0,0,0,-1);
    auto tick = [&](int cmd=0,int arg=-1) {
        in[W::IN_COMMAND] = float(cmd);
        in[W::IN_COMMAND_ARG] = float(arg);
        w.tick(1.f/90.f,in,W::CROWD_INPUT_SIZE,out,W::OUTPUT_SIZE);
        for (auto n: out) assert(std::isfinite(n));
        bool used[W::MAX_TARGETS]{};
        for (auto& h:w.hats) {
            if (h.state!=W::HAT_WORN && h.state!=W::HAT_FLYING) continue;
            assert(!h.useFreeTarget && h.targetIndex>=0 && h.targetIndex<W::MAX_TARGETS);
            assert(!used[h.targetIndex]);
            used[h.targetIndex] = true;
        }
    };
    auto owner = [&](int i) {
        for (int h=0;h<W::HAT_COUNT;h++)
            if (w.hats[h].targetIndex==i && (w.hats[h].state==W::HAT_WORN ||
                w.hats[h].state==W::HAT_FLYING)) return h;
        return -1;
    };
    for(int i=0;i<5;i++) {
        const int b=W::targetBase(i);
        in[b]=in[b+1]=in[b+8]=in[b+9]=in[b+10]=1.f;
        in[b+2]=(i-2)*.45f;
        in[b+3]=1.6f;
        in[b+4]=-1.8f;
        in[W::IN_EPOCHS+i]=1.f;
    }
    in[W::targetBase(4)] = 0.f;
    tick();
    tick(W::CMD_SWIPE_DRESS_ALL);
    int same=owner(2);
    assert(same>=0);
    const float flight = w.hats[same].flightTime;
    w.recenter(.005f,1.6f,0,0,-1);
    assert(owner(2)==same && w.hats[same].flightTime==flight);
    tick(W::CMD_THROW_HAT);
    assert(owner(2)==same && w.hats[same].flightTime>.015f);
    tick(W::CMD_SWIPE_DRESS_ALL);
    assert(owner(2)==same && w.hats[same].flightTime>.025f);
    for(int i=0;i<150;i++) tick();
    assert(out[W::OUT_WORN_COUNT]==4.f);
    in[W::targetBase(4)]=1.f;
    tick(W::CMD_SWIPE_DRESS_ALL);
    for(int i=0;i<150;i++) tick();
    assert(out[W::OUT_WORN_COUNT]==5.f);
    int original[5];
    for(int i=0;i<5;i++) original[i]=owner(i);
    for(int i=0;i<900;i++){
        in[W::targetBase(0)+2]=-.65f*std::cos(i*.015f);
        in[W::targetBase(1)+2]=-in[W::targetBase(0)+2];
        in[W::targetBase(1)+4]=-2.1f;
        if (i%90==0) tick(W::CMD_SWIPE_DRESS_ALL);
        else if (i%90==5) tick(W::CMD_RECENTER);
        else if (i%90==7) { w.recenter(0,1.6f,0,0,-1); tick(); }
        else if (i%90==12) tick(W::CMD_THROW_HAT);
        else if (i%90==20) tick(W::CMD_THROW_HAT,same);
        else tick();
        for(int j=0;j<5;j++) assert(owner(j)==original[j] && w.hats[original[j]].state==W::HAT_WORN);
    }
    in[W::targetBase(1)]=0;
    for(int i=0;i<28;i++) tick();
    assert(w.hats[original[1]].visible);
    w.recenter(0,1.6f,0,0,-1);
    assert(owner(1)==original[1]);
    in[W::targetBase(1)]=1;
    tick();
    assert(owner(1)==original[1] && w.hats[original[1]].visible);
    in[W::IN_EPOCHS+1]=2;
    tick();
    assert(owner(1)==-1 && out[W::OUT_WORN_COUNT]==4.f);
    tick(W::CMD_SWIPE_DRESS_ALL);
    for(int i=0;i<130;i++) tick();
    assert(out[W::OUT_WORN_COUNT]==5.f);
    in[W::targetBase(3)]=0;
    for(int i=0;i<230;i++) tick();
    assert(owner(3)==original[3] && !w.hats[original[3]].visible);
    for(int i=0;i<2700;++i)tick();
    assert(owner(3)==original[3]);
    in[W::targetBase(3)]=1;tick();
    assert(owner(3)==original[3] && w.hats[original[3]].visible);
    tick(W::CMD_RECALL_ALL);
    assert(out[W::OUT_WORN_COUNT]==0.f);
    std::puts("PASS 4/5 moving targets, duplicate launch and sweep, recenter, crossing, occlusion, epoch, 30 s persistence and recall");
}
