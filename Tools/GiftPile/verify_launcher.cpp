#include "../../native/sim_world.h"
#include <cassert>
#include <cstdio>
#include <cmath>

using W=xmas::World;
struct Case {
    W w;
    float in[W::INPUT_SIZE]{};
    float out[W::OUTPUT_SIZE]{};
    void tick(){
        w.tick(1.f/90.f,in,W::INPUT_SIZE,out,W::OUTPUT_SIZE);
        in[W::IN_COMMAND]=0;
    }
    Case(){
        w.seed(0,1.6f,0,0,0,-1);
        in[W::IN_HEAD_Y]=1.6f;
        in[W::IN_FWD_Z]=-1;
        in[W::IN_GAZE_OY]=1.6f;
        in[W::IN_GAZE_DY]=-1;
        in[W::IN_GAZE_VALID]=1;
        for(int j=0;j<2;j++){
            int t=W::IN_TARGETS_BASE+j*11;
            in[t]=1;in[t+1]=1;in[t+2]=j?.38f:-.45f;
            in[t+3]=1.6f;in[t+4]=-2.f;in[t+8]=1;in[t+9]=1;in[t+10]=1;
        }
        int r=W::IN_LAUNCH_RAY;
        in[r]=.38f;in[r+1]=1.49f;in[r+2]=-.70f;in[r+5]=-1;
        for(int j=0;j<24;j++)tick();
    }
    void fire(bool h,int slot){
        in[W::IN_COMMAND]=float(h?W::CMD_FIRE_HAT:W::CMD_FIRE_PROP);in[W::IN_COMMAND_ARG]=float(slot);tick();
    }
};
int main(){
    Case c;c.fire(true,0);
    auto& h=c.w.hats[0];
    assert(h.state==W::HAT_FLYING && h.targetIndex==1);
    assert(std::abs(h.pos.x-.38f)<.001f && h.pos.z<-.70f && std::abs(h.pos.y-1.49f)<.003f);
    for(int i=0;i<90;i++)c.tick();
    assert(h.state==W::HAT_WORN && h.targetIndex==1);
    c.fire(true,1);
    assert(h.state==W::HAT_WORN && c.w.hats[1].state==W::HAT_FLYING);
    for(int i=0;i<90;i++){
        c.tick();int count=0;
        for(auto& a:c.w.hats)if(a.state==W::HAT_WORN && a.targetIndex==1)count++;
        assert(count==1);
    }
    assert(c.w.hats[1].state==W::HAT_WORN);
    Case b;
    b.fire(false,0);
    auto& s=b.w.snowballs[0];
    assert(s.state==W::SNOW_FLYING && s.targetIndex==1 && std::abs(s.pos.y-1.49f)<.001f);
    for(int i=0;i<15;i++)b.tick();
    assert(s.state==W::SNOW_IMPACTED);
    Case u;
    u.in[W::IN_LAUNCH_RAY+4]=.8f;u.in[W::IN_LAUNCH_RAY+5]=-.6f;
    u.fire(true,0);
    assert(u.w.hats[0].targetIndex==-1 && u.w.hats[0].freeTargetPos.y>3.f);
    assert(u.w.lastGazeDir.y<-.99f);
    bool popped=false;
    for(int i=0;i<250;i++){
        u.tick();
        assert(u.w.hats[0].state!=W::HAT_WORN);
        popped |= u.w.hats[0].state==W::HAT_BURST;
    }
    assert(popped && u.w.hats[0].state!=W::HAT_BURST);
    Case later;
    later.in[W::IN_TARGETS_BASE+11]=0;
    later.fire(true,0);later.in[W::IN_TARGETS_BASE+11]=1;
    for(int i=0;i<86;i++)later.tick();
    assert(later.w.hats[0].state==W::HAT_WORN && later.w.hats[0].targetIndex==1);
    puts("OK: miss pops, late acquisition, no air anchor.");
    puts("OK: opposing gaze, muzzle trajectory, target 1 of 2, continuous replacement, prop impact, upward shot.");
}
