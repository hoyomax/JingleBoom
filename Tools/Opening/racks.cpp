#include "../../native/sim_world.h"
#include <cstdio>
using W=xmas::World;
int main(int argc, char** argv) {
    if (argc!=2) return 1;
    FILE* file=fopen(argv[1],"w");
    if (!file) return 2;
    W w; w.reset(); w.seed(0,1.60f,0,0,0,-1);
    float in[W::INPUT_SIZE]{}, out[W::DISPLAY_SIZE]{};
    in[W::IN_HEAD_Y]=in[W::IN_GAZE_OY]=1.60f;
    in[W::IN_FWD_Z]=in[W::IN_GAZE_DZ]=-1;
    in[W::IN_GAZE_VALID]=in[W::IN_INTERRUPTED]=1;
    in[W::IN_PROP_READY]=127;
    for(int f=0;f<720;f++){
        w.tick(1.f/90.f,in,W::INPUT_SIZE,out,W::OUTPUT_SIZE);
        w.writeDisplay(out);
        for(int id=0;id<18;id++){
            auto rack=out+W::OUTPUT_SIZE+id*8;
            if(!(rack[7]>.01f))return 3;
            fprintf(file,"%d",id);
            for(int j=0;j<8;++j)fprintf(file," %.8f",rack[j]);
            fprintf(file,"\n");
        }
        fprintf(file,"-1\n");
    }
    fclose(file);
    FILE* capture=fopen("output/OpeningQA/loop.f32","wb");
    if(!capture)return 4;
    // Step through both full catalogues and verify near and distant pose continuity.
    for(int turn=0;turn<12;turn++){
        for(int f=0;f<36;f++) {
            if(f==8){ w.hatRing.nudge(1); w.propRing.nudge(1); }
            w.tick(1.f/90.f,in,W::INPUT_SIZE,out,W::OUTPUT_SIZE);
            w.writeDisplay(out);
            for(int s=0;s<3;s++){
                const auto& h=w.hats[s];
                const auto& b=w.snowballs[s];
                auto matches=[&](int id,xmas::Vec3 p,float sc){
                    const float* q=out+W::OUTPUT_SIZE+8*id;
                    return (p-xmas::Vec3{q[0],q[1],q[2]}).norm()<.00002f && std::abs(q[7]-sc)<.00002f;
                };
                if(!matches(h.winterId-1,h.pos,h.scale) || !matches(12+b.propId,b.pos,b.radius/(b.propId==0?.0504f:.059f))) return 5;
            }
            for(int i=0;i<18;i++){
                const float* q=out+W::OUTPUT_SIZE+8*i;
                if(!std::isfinite(q[0]+q[1]+q[2]+q[3]+q[4]+q[5]+q[6]+q[7])||q[7]<=.001f||
                    (i<12?q[0]>-.19f:q[0]<.19f))return 6;
            }
            if(fwrite(out+W::OUTPUT_SIZE,sizeof(float),18*8,capture)!=144)return 7;
        }
    }
    fclose(capture);
    if(w.hatRing.detent!=0 || w.propRing.detent!=0)return 8;
    puts("PASS 432 ticks, 12 left and 12 right rotations, all near poses and 18 visible scales");
}
