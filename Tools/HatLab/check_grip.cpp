#include "../../native/sim_world.h"
#include <cstdio>
#include <vector>
#include <cstdlib>
using W=xmas::World; using V=xmas::Vec3; using Q=xmas::Quat;
#define CHECK(cond) if(!(cond)){printf("check failed: %d %s, id %d, Hz %d\n",__LINE__,#cond,id,hz); return 2;}
int main(int argc,char** argv) {
    if(argc!=2) return 1;
    FILE* f=std::fopen(argv[1],"rb"); if(!f) return 1;
    int n=0, scenarios=0, points=0;
    float worst=0,maxLaunch=0;
    for(int id=1;id<=12;++id){
        int header[13]; if(fread(header,4,13,f)!=13)return 1;
        points+=header[0];
        std::vector<float> v(header[0]*11);
        if(fread(v.data(),4,v.size(),f)!=v.size())return 1;
        for(int hz:{60,72,90,120}) for(int which=0;which<6;++which){
            const float dt=1.f/hz;
            W w; w.reset();w.seed(0,1.6f,0,0,0,-1);
            w.setPreferredStyle(220+(id-1)/2);
            int slot=(id-1)%2; auto& h=w.hats[slot];
            CHECK(h.winterId==id);
            float in[W::INPUT_SIZE]{},out[W::OUTPUT_SIZE]{};
            in[W::IN_HEAD_Y]=1.6f;in[W::IN_FWD_Z]=-1;
            int H=W::IN_RIGHT_HAND;
            in[H+13]=1;in[W::IN_GAZE_VALID]=1;in[W::IN_GAZE_OY]=1.6f;in[W::IN_GAZE_DZ]=-1;
            auto tick=[&](){w.tick(dt,in,W::INPUT_SIZE,out,W::OUTPUT_SIZE);};
            for(int k=0;k<hz;++k)tick();
            CHECK(((int(out[663])>>(slot*4))&15)==id);
            int j=0;
            for(int k=0;k<header[0];++k) {
                int d=which/2;
                if((v[k*11+d]-v[j+d])*(which%2?1:-1)>0)j=k*11;
            }
            V p{v[j],v[j+1],v[j+2]};
            auto finger=[&](V center,float sep){
                in[H]=1;
                for(int s:{1,4,7,14}){in[H+s]=center.x;in[H+s+1]=center.y+(s==1?sep/2:s==4?-sep/2:0.f);in[H+s+2]=center.z;}
            };
            auto grip=[&](){return h.pos+h.rot.rotate(p*h.scale);};
            in[W::IN_CONTACT_SLOT]=-1; finger(h.pos,.015f);tick();
            CHECK(h.state==W::HAT_FLOATING);
            finger(grip(),.090f);tick();
            const V start=grip();
            in[W::IN_CONTACT_SLOT]=float(slot+1); in[W::IN_CONTACT_METERS]=.002f;
            finger(start,.015f);tick();
            CHECK(h.state==W::HAT_HELD && (h.pinchLocal-p).norm()<.000002f);
            for(int k=1;k<=hz*2;++k) {
                float t=k*dt;
                V hand=start+V{.105f*std::sin(12*t),.06f*std::sin(10*t),.131f*std::sin(15*t)};
                auto rot=Q::fromEulerXYZ(.18f*t,1.4f*std::sin(5*t),-.26f*t);
                in[H+10]=rot.x; in[H+11]=rot.y; in[H+12]=rot.z; in[H+13]=rot.w;
                finger(hand,.013f);tick();
                CHECK(h.state==W::HAT_HELD && h.winterId==id);
                float err=(grip()-hand).norm();worst=std::max(err,worst);
                CHECK(err<.000002f);++n;
            }
            V steady=grip();
            for(int k=0;k<hz/3;k++){finger(steady,.016f);tick();}
            in[H]=0;
            const V frozen=h.pos;
            for(int loss=0;loss<hz/20;loss++) {
                in[W::IN_INTERRUPTED]=(which%2==0)?1.f:0.f;
                tick();
                CHECK(h.state==W::HAT_HELD && (h.pos-frozen).norm()<.000002f);
            }
            in[W::IN_INTERRUPTED]=0;
            finger(steady,.015f);tick();
            CHECK(h.state==W::HAT_HELD && (grip()-steady).norm()<.000002f);
            const bool toss=which%2;
            for(int k=1;k<=hz/6;k++) {
                finger(steady+V{0,0,(toss?-1.65f:0.f)*dt*k},.017f);tick();
                CHECK(h.state==W::HAT_HELD);
            }
            V release=steady+V{0,0,(toss?-1.65f:0.f)*dt*(hz/6+1)};
            V expected=release-h.rot.rotate(p*h.scale);
            finger(release,.093f);tick();
            if(toss){
                CHECK(h.state==W::HAT_FLYING);
                maxLaunch=std::max(maxLaunch,(expected-h.launchStart).norm());
                CHECK((expected-h.launchStart).norm()<.000002f);
            }else{CHECK(h.state==W::HAT_FLOATING);}
            ++scenarios;
        }
    }
    fclose(f);
    printf("PASS mesh samples %d, trials %d, held frames %d, worst anchor error %.6f mm, worst release error %.6f mm\n",points,scenarios,n,worst*1000,maxLaunch*1000);
}
