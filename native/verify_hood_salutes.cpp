#include "sim_world.h"
#include <cstdio>
#include <cassert>
using W=xmas::World;

struct Trial {
    W w;
    float in[W::CROWD_INPUT_SIZE]{},out[W::OUTPUT_SIZE]{};
    int b=W::targetBase(0);
    Trial(){
        in[W::IN_HEAD_Y]=1.6f;in[W::IN_FWD_Z]=-1.f;
        w.seed(0,1.6f,0,0,0,-1);
        in[b+8]=in[b+9]=in[b+10]=1.f;in[W::IN_EPOCHS]=1.f;
        in[b+3]=1.6f;in[b+4]=-2.f;
    }
    void visible(bool on){in[b]=in[b+1]=on?1.f:0.f;}
    void tick(int count=1){
        while(count--)w.tick(1.f/90,in,W::CROWD_INPUT_SIZE,out,W::OUTPUT_SIZE);
    }
    int fire(int key,bool lock,bool pending=false){
        int slot=-1;
        if(key<12){
            for(int j=0;j<W::HAT_COUNT;++j)if(w.hats[j].state==W::HAT_FLOATING){slot=j;break;}
        } else {
            for(int j=0;j<W::SNOWBALL_COUNT;++j)if(w.snowballs[j].state==W::SNOW_FLOATING){slot=j;break;}
        }
        assert(slot>=0);
        in[W::IN_COMMAND]=W::CMD_FIRE_LOAD;in[W::IN_COMMAND_ARG]=float(10*key+slot);
        in[W::IN_LAUNCH_RAY+1]=1.6f;in[W::IN_LAUNCH_RAY+5]=-1.f;
        in[W::IN_LAUNCH_TARGET]=lock?1.f:(pending?W::AWAIT_HEAD:-1.f);
        in[W::IN_LAUNCH_EPOCH]=1.f;in[W::IN_LAUNCH_RANGE]=2.f;
        tick();in[W::IN_COMMAND]=0;
        if(key==12)return slot;
        for(int i=0;i<W::HAT_COUNT;++i)if(w.hats[i].state==W::HAT_FLYING)return i;
        return -1;
    }
};

int main(){

    // A real camera can miss an entire inference cycle during a turn.
    for(int key=0;key<=17;++key)if(key!=12){
        Trial t;
        t.visible(true);t.tick(8);
        const int id=t.fire(key,true);assert(id>=0);
        t.tick(14);t.visible(false);
        t.tick(38);
        assert(t.w.hats[id].state==W::HAT_FLYING);
        t.visible(true);t.tick(90);
        assert(t.w.hats[id].state==W::HAT_WORN);
    }
    for(int key=0;key<=17;++key)if(key!=12){
        for(int scene=0;scene<6;++scene){
            Trial t;
            t.visible(false);t.tick(8);
            const int id=t.fire(key,false,true);
            assert(id>=0);
            t.tick(scene==4?36:8);
            if(scene==1)t.in[t.b+4]=-2.55f; // beyond the room surface
            if(scene==2)t.in[t.b+2]=.52f;   // wide of the beam
            if(scene==3)t.in[t.b+4]=-.19f;  // already passed
            t.visible(true);
            int landed=0;
            for(int frame=0;frame<145;++frame){
                if(scene==5 && frame==9)t.in[W::IN_EPOCHS]=98.f;
                t.tick();
                if(t.out[W::OUT_EVENT]==W::EVT_LANDED)++landed;
            }
            assert(landed==(scene==0?1:0));
            assert(t.out[W::OUT_WORN_COUNT]==float(landed));
            if(landed)assert(t.w.hats[id].state==W::HAT_WORN && t.w.hats[id].targetIndex==0);
        }
    }
    printf("17 wearables x 6 delayed acquisition and rejection cases PASS\n");
    enum Mode { noHead, tracked, blink, lost, recycled, replace };
    for(int key=0;key<=17;++key){
        if(key==12)continue;
        for(int mode=noHead;mode<=replace;++mode){
            Trial t;
            t.visible(mode!=noHead);
            t.tick(8);
            int prior=-1;
            if(mode==replace){
                prior=t.fire(key?0:1,true);assert(prior>=0);
                t.tick(100);
                assert(t.w.hats[prior].state==W::HAT_WORN);
            }
            const int id=t.fire(key,mode!=noHead);
            if(mode==noHead){
                assert(id>=0);
                auto& miss=t.w.hats[id];
                assert(miss.state==W::HAT_FLYING && miss.visible && miss.sighted);
                assert(miss.useFreeTarget && miss.targetIndex<0);
                t.tick(9);
                assert(miss.pos.z<-.1f && miss.pos.z>-2.f);
                assert(std::abs(miss.pos.y-1.6f)<.001f);
                assert(std::abs(miss.freeTargetPos.z+2.f)<.001f);
                // A bystander enters the ray after release.
                t.visible(true);
                for(int j=0;j<132;++j){
                    t.tick();assert(t.out[W::OUT_WORN_COUNT]==0.f);
                }
                assert(miss.state!=W::HAT_FLYING && miss.state!=W::HAT_BURST);
                continue;
            }
            assert(id>=0);
            auto& h=t.w.hats[id];
            assert(h.targetIndex==0 && !h.useFreeTarget);
            assert(h.fullHead()==(key==2 || key==3 || key==8 || key==9 || key>12));
            if(key>12)assert(h.hoodProp==key-12);
            else assert(h.winterId==key+1);
            for(int j=0;j<160;++j){
                if(j==23 && (mode==blink || mode==lost))t.visible(false);
                if(j==23 && mode==recycled)t.in[W::IN_EPOCHS]=2.f;
                if(j==33 && mode==blink)t.visible(true);
                t.tick();
                if(mode==blink && j<33)assert(h.state==W::HAT_FLYING && h.visible);
                if(mode==replace){
                    assert(t.out[W::OUT_WORN_COUNT]==1.f);
                    if(j<24)assert(t.w.hats[prior].state==W::HAT_WORN);
                }
                if(mode==lost || mode==recycled)assert(t.out[W::OUT_WORN_COUNT]==0.f);
            }
            if(mode==lost || mode==recycled){
                assert(h.state!=W::HAT_BURST && h.state!=W::HAT_FLYING);
                continue;
            }
            assert(h.state==W::HAT_WORN && h.visible && h.targetIndex==0);
            const float from=h.pos.x;
            for(int j=1;j<=90;++j){t.in[t.b+2]=.24f*j/90.f;t.tick();}
            assert(h.state==W::HAT_WORN && h.pos.x-from>.19f);
        }
        printf("key=%d free shot / lock / wear / 111ms loss / long loss / recycle / replace PASS\n",key);
    }
    Trial t;
    t.visible(false);t.tick(8);
    int slot=t.fire(12,false);
    assert(t.w.snowballs[slot].state==W::SNOW_FLYING);
    bool impact=false;
    for(int j=0;j<100;++j){
        t.tick();impact|=t.w.snowballs[slot].state==W::SNOW_IMPACTED;
        assert(t.out[W::OUT_WORN_COUNT]==0.f);
    }
    assert(impact);
    printf("snow free shot and impact PASS\n");
    Trial repeat;
    repeat.visible(false);repeat.tick(10);
    for(int pass=0;pass<5;++pass) for(int key=0;key<18;++key){
        const int j=repeat.fire(key,false);
        assert(j>=0);
        assert(repeat.out[W::OUT_EVENT]==(key==12?W::EVT_SNOWBALL_THROWN:W::EVT_LAUNCHED));
        assert(repeat.out[W::OUT_EVENT_HAT]==j);
        repeat.tick(330);
        assert(repeat.out[W::OUT_WORN_COUNT]==0.f);
    }
    repeat.visible(true);repeat.tick(10);
    const int hat=repeat.fire(4,true);
    assert(hat>=0);
    repeat.tick(330);
    assert(repeat.w.hats[hat].state==W::HAT_WORN);
    assert(repeat.fire(14,false)>=0);
    repeat.tick(330);
    assert(repeat.w.hats[hat].state==W::HAT_WORN && repeat.out[W::OUT_WORN_COUNT]==1.f);
    printf("90 consecutive free shots, then candy cane hit, clock miss preserves wearer PASS\n");
}
