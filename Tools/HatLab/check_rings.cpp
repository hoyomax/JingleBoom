#include "../../native/sim_world.h"
#include <cstdio>
#include <cstdlib>
using W=xmas::World;
using V=xmas::Vec3;
using Q=xmas::Quat;
static_assert(W::INPUT_SIZE==128 && W::OUTPUT_SIZE==664 && W::HAT_COUNT==6 &&
              W::TRAY_SLOTS==3 && W::SNOWBALL_COUNT==4 && W::BONE_COUNT==12);
static int checks=0, frames=0, hz=60, id=-1;
static float maxAnchor=0;
static FILE* record=nullptr;
#define CHECK(x) do{ ++checks; if(!(x)){std::printf("FAIL line %d: %s Hz=%d id=%d frame=%d\n",__LINE__,#x,hz,id,frames);std::exit(2);} }while(false)
float similarity(Q a,Q b) {return std::abs(a.x*b.x+a.y*b.y+a.z*b.z+a.w*b.w);}
struct Test {
    W w;
    float in[W::INPUT_SIZE]{},out[W::OUTPUT_SIZE]{};
    Test() {
        w.reset(); w.seed(0,1.6f,0,0,0,-1);
        in[W::IN_HEAD_Y]=1.6f; in[W::IN_FWD_Z]=-1;
        in[W::IN_GAZE_VALID]=1; in[W::IN_GAZE_OY]=1.6f; in[W::IN_GAZE_DZ]=-1;
        in[W::IN_PROP_READY]=127;
        step(hz/2);
    }
    void step(int n=1) {
        while(n-->0) {
            ++frames;
            w.tick(1.f/hz,in,W::INPUT_SIZE,out,W::OUTPUT_SIZE);
            if(record)CHECK(std::fwrite(out,sizeof(float),W::OUTPUT_SIZE,record)==W::OUTPUT_SIZE);
            for(float v:out) CHECK(std::isfinite(v));
            const V lateral{-w.playerFwd.z,0,w.playerFwd.x};
            int mask=0;
            for(int i=0;i<W::SNOWBALL_COUNT;++i){
                auto& b=w.snowballs[i];
                if(b.state==W::SNOW_IMPACTED || b.state==W::SNOW_INACTIVE) continue;
                int k=W::OUT_SNOWBALL_BASE+12*i;
                CHECK(((int(out[31])>>(8+i*3))&7)==b.propId);
                CHECK(!(mask & (1<<b.propId)));
                mask |= 1<<b.propId;
                Q r{out[k+9],out[k+10],out[k+11],0};
                r.w=std::sqrt(std::max(0.f,1-r.x*r.x-r.y*r.y-r.z*r.z));
                CHECK(similarity(r,b.rot)>.99999f);
                if(b.state==W::SNOW_FLOATING && !b.returning) CHECK((b.pos-w.playerEye).dot(lateral)>.19f);
            }
            for(auto& a:w.hats)
                if (a.state==W::HAT_FLOATING && !a.returning) CHECK((a.pos-w.playerEye).dot(lateral)<-.19f);
        }
    }
    void hand(int offset,V p,bool close=false,Q rot={}) {
        float* h=in+offset; h[0]=1;
        for(int i:{1,4,7,14,18,21,24,27,30,33}){
            h[i]=p.x; h[i+1]=p.y; h[i+2]=p.z;
        }
        h[2]+=close?.007f:.05f; h[5]-=close?.007f:.05f;
        h[10]=rot.x;h[11]=rot.y;h[12]=rot.z;h[13]=rot.w;h[17]=1;
    }
    void swipe(bool left,int direction=1) {
        in[0]=0;step();
        for(int j=0;j<=hz/6;++j){
            const float dy=(j*6.f/hz-.5f)*-.14f*direction;
            hand(0,{left?-.23f:.22f,1.43f+dy,-.39f});
            step();
        }
        in[0]=0; step(hz/2);
    }
    int centreHat() {
        for(auto& a:w.hats) if(a.state==W::HAT_FLOATING && std::abs(w.hatRing.offset(a.traySlot))<.01f) return a.winterId;
        return -1;
    }
    int centreProp() {
        for(int i=0;i<W::SNOWBALL_COUNT;++i) {
            auto& b=w.snowballs[i];
            if(b.state==W::SNOW_FLOATING && std::abs(w.propRing.offset(b.traySlot))<.01f)return i;
        }
        return -1;
    }
    void right(V point,bool closed,Q rot={}) {hand(36,point,closed,rot);step();}
};
void regression(){
    Test t;
    // Make a target disappear during a flight, after its hanger has detached.
    const int k=W::IN_TARGETS_BASE;
    t.in[k]=1; t.in[k+1]=1; t.in[k+3]=1.6f; t.in[k+4]=-1.8f;
    t.in[k+8]=1;t.in[k+9]=1;t.in[k+10]=1;
    t.step();
    t.w.launchHatToTarget(0,0,false);
    CHECK(t.w.hats[0].state==W::HAT_FLYING);
    t.step(hz/12);
    t.in[k]=0;t.step(hz);
    int trayMask=0;
    for(auto& a:t.w.hats)if(a.state==W::HAT_FLOATING){
        CHECK(a.traySlot>=0 && a.traySlot<3 && !(trayMask&(1<<a.traySlot)));
        trayMask|=1<<a.traySlot;
    }
    CHECK(trayMask==7);
    for(int arg:{-1,0,1,8,100,108,200,205,211,220,225}){
        t.in[W::IN_COMMAND]=W::CMD_SET_STYLE;t.in[W::IN_COMMAND_ARG]=float(arg);
        t.step(); t.in[W::IN_COMMAND]=0;t.step(hz/3);
        int mask=0;
        for(auto& a:t.w.hats)if(a.state==W::HAT_FLOATING){
            CHECK(a.winterId>0 && a.winterId<=12 && !(mask&(1<<a.winterId)));
            mask|=1<<a.winterId;
        }
        if(arg>=200 && arg<=211)CHECK(t.centreHat()==arg-199);
    }
    // A stationary hand, headset yaw, and an isolated tracking teleport are not strokes.
    for(int i=0;i<hz;++i) {
        float angle=.16f*std::sin(6.28f*i/hz);
        t.in[W::IN_FWD_X]=std::sin(angle); t.in[W::IN_FWD_Z]=-std::cos(angle);
        t.hand(0,{-.24f,1.45f+.006f*std::sin(i*1.f),-.4f});t.step();
    }
    t.hand(0,{-.24f,1.23f,-.4f});t.step(hz/2);
    CHECK(t.w.hatRing.detent==0 && t.w.propRing.detent==0);
    t.in[0]=0;t.in[W::IN_COMMAND]=W::CMD_RECALL_ALL;t.step();
    t.in[W::IN_COMMAND]=0;t.step(hz/2);
    CHECK(t.centreProp()>=0 && t.centreHat()==11);
}
void rotations(bool hat,bool toss) {
    Test t;
    if(hat) t.w.setPreferredStyle(220+id/2);
    else t.w.propRing.reset(id);
    t.step(hz/2);
    int index=hat?id%2:t.centreProp();
    CHECK(index>=0);
    auto& a=t.w.hats[index];
    auto& b=t.w.snowballs[index];
    Q rot=hat?a.rot:b.rot;
    V loc=hat?V{.085f,.04f,.03f}:V{.81f,.16f,.08f};
    V p=hat?a.pos+rot.rotate(loc*a.scale):b.pos+rot.rotate(loc*b.radius);
    if(hat){t.in[W::IN_CONTACT_SLOT]=index+1.f; t.in[W::IN_CONTACT_METERS]=.005f;}
    Q start=Q::fromEulerXYZ(.37f,-.68f,.1f);
    t.right(p,true,start);
    for(int i=0;i<=hz;++i) {
        float u=6.2831853f*i/hz;
        Q delta=Q::fromEulerXYZ(u,u*2,-u);
        V target=p+V{.09f*std::sin(2*u),.03f*std::sin(u),.09f*std::sin(3*u)};
        t.right(target,true,delta*start);
        CHECK(hat?a.state==W::HAT_HELD:b.state==W::SNOW_HELD);
        CHECK(hat?a.winterId==id+1:b.propId==id);
        CHECK(similarity(hat?a.rot:b.rot,delta*rot)>.99998f);
        V contact=hat?a.pos+a.rot.rotate(loc*a.scale):b.pos+b.rot.rotate(loc*b.radius);
        maxAnchor=std::max(maxAnchor,(contact-target).norm());
        CHECK((contact-target).norm()<.00001f);
    }
    t.in[36]=0;t.step(hz/25);
    t.right(p,true,start);
    t.swipe(hat);t.swipe(hat);
    CHECK(hat?(a.state==W::HAT_HELD && a.winterId==id+1):(b.state==W::SNOW_HELD && b.propId==id));
    for(int j=0;j<hz/6;++j) {
        if(toss)p.z-=1.6f/hz;
        t.right(p,true,start);
        CHECK(hat?a.state==W::HAT_HELD:b.state==W::SNOW_HELD);
    }
    t.right(p,false,start);
    if(toss) {
        if(!hat && id>0) {
            int promoted=0;
            for(const auto& h:t.w.hats) promoted+=h.state==W::HAT_FLYING && h.hoodProp==id;
            CHECK(promoted==1 && b.state!=W::SNOW_FLYING);
        } else {
            CHECK(hat?a.state==W::HAT_FLYING:b.state==W::SNOW_FLYING);
            CHECK(hat?a.winterId==id+1:b.propId==0);
        }
    } else CHECK(hat?a.state==W::HAT_FLOATING:b.state==W::SNOW_FLOATING);
    t.step(hz*2);
    int hats=0, props=0;
    for(auto& v:t.w.hats) hats+=v.state==W::HAT_FLOATING;
    for(auto& v:t.w.snowballs) props+=v.state==W::SNOW_FLOATING;
    CHECK(hats==3 && props==3);
}
// Record real 664-float frames driven through the public hand input buffer.
void trace(const char* path){
    hz=90;
    Test t;
    record=std::fopen(path,"wb");
    CHECK(record);
    t.step(45);
    for(int i=0;i<12;++i)t.swipe(true);
    for(int i=0;i<4;++i)t.swipe(false);
    for(bool hat:{false,true}){
        int slot=hat?0:t.centreProp();
        CHECK(slot>=0);
        auto& a=t.w.hats[slot];
        auto& b=t.w.snowballs[slot];
        V loc=hat?V{.095f,.04f,.02f}:V{.63f,-.45f,.12f};
        V begin=hat?a.pos+a.rot.rotate(loc*a.scale):b.pos+b.rot.rotate(loc*b.radius);
        Q r=hat?a.rot:b.rot;
        id=hat?a.winterId-1:b.propId;
        if(hat){t.in[W::IN_CONTACT_SLOT]=slot+1.f;t.in[W::IN_CONTACT_METERS]=.01f;}
        t.right(begin,true);
        CHECK(hat?a.state==W::HAT_HELD:b.state==W::SNOW_HELD);
        V p=begin;
        for(int i=0;i<240;i++) {
            float u=std::clamp((i-42)/171.f,0.f,1.f);u=u*u*(3.f-2.f*u);
            float mix=std::min(1.f,i/42.f); mix=mix*mix*(3.f-2*mix);
            Q target=Q::fromEulerXYZ(.39f*std::sin(6.28f*u),6.2831853f*u,.3f*std::sin(12.566f*u));
            Q rot=Q::nlerp(r,target,mix);
            V center=hat?V{0,1.34f,-.47f}:V{0,1.48f,-.34f};
            p=V::lerp(begin,center+rot.rotate(loc*(hat?.94f:.072f)),mix);
            t.right(p,true,rot*r.conjugate());
        }
        for(int j=0;j<10;++j){
            p.z-=.017f;p.y+=.004f;
            t.right(p,true,r.conjugate());
        }
        t.right(p,false,r.conjugate());
        if(!hat && id>0) {
            int promoted=0;
            for(const auto& h:t.w.hats)promoted+=h.state==W::HAT_FLYING && h.hoodProp==id;
            CHECK(promoted==1);
        } else CHECK(hat?a.state==W::HAT_FLYING:b.state==W::SNOW_FLYING);
        t.in[36]=0;
        t.step(hz);
        if(!hat)for(int j=0;j<2;++j)t.swipe(false);
    }
    std::fclose(record);record=nullptr;
}
int main(int argc,char**argv){
    if(argc==2)trace(argv[1]);
    for(int rate:{60,72,90,120}) {
        hz=rate;
        regression();
        Test t;
        for(int dir:{1,-1}) for(int i=1;i<=12;++i){
            t.swipe(true,dir);
            CHECK(t.centreHat()==1+(12+dir*i)%12);
            CHECK(t.centreProp()>=0 && t.w.snowballs[t.centreProp()].propId==0);
        }
        for(int dir:{1,-1}) for(int i=1;i<=6;++i){
            t.swipe(false,dir);
            CHECK(t.centreProp()>=0 && t.w.snowballs[t.centreProp()].propId==(6+dir*i)%6);
            CHECK(t.centreHat()==1);
        }
        V p=t.w.snowballs[t.centreProp()].pos;
        t.hand(0,p,true);t.step(hz/4);
        CHECK(t.centreProp()>=0);
        t.in[W::IN_PROP_READY]=64; t.right(p,true);
        CHECK(t.centreProp()>=0);
        t.right(p,false);t.in[W::IN_PROP_READY]=127;
        t.right(p,true); CHECK(t.centreProp()<0);
        t.in[W::IN_INTERRUPTED]=1; t.step(hz/5);
        CHECK(t.centreProp()>=0);
        t.in[W::IN_INTERRUPTED]=0; t.in[36]=0;
        for(int j=0;j<hz;++j) {
            t.hand(0,{0.f,1.5f-.18f*std::sin(j*.11f),-.39f});
            t.hand(36,{.23f,1.5f-.18f*std::sin(j*.11f),-.39f});
            t.step();
        }
        CHECK(t.w.propRing.detent==0 && t.w.hatRing.detent==0);
        for(bool hat:{true,false}) for(id=0;id<(hat?12:6);++id)
            for(bool toss:{false,true}) rotations(hat,toss);
    }
    std::printf("PASS 12+6 items, 4 frame rates, 144 inspection/release scenarios, 144 catalogue swipes, %d frames; peak anchor error %.6f mm\n",frames,maxAnchor*1000);
}
