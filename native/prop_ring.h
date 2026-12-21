#pragma once
#include "sim_math.h"
#include <algorithm>
#include <cmath>

namespace xmas {

// The palm changes orientation, but the contact point stays under the fingers.
struct InspectionGrip {
    Quat relative{};
    Vec3 local{};
    void begin(Quat palm, Vec3 point, Vec3 origin, Quat rot, float scale) {
        relative = (palm.conjugate() * rot).normalized();
        local = rot.conjugate().rotate(point-origin) * (1.f/std::max(scale,.001f));
    }
    Quat orientation(Quat palm) const { return (palm * relative).normalized(); }
    Vec3 origin(Vec3 point, Quat rot, float scale) const {
        return point - rot.rotate(local*scale);
    }
};

// Three interactive slots sample the front of the same continuous loop
// that supplies all 12 + 6 catalogue transforms to the renderer.
struct PropRing {
    int count;
    int first = 0;
    int detent = 0;
    int direction = 0;
    float time = 0;
    static constexpr float duration = .225f;
    explicit PropRing(int size) : count(size) {}
    void reset(int focus) { first=focus; detent=direction=0; time=0; }
    bool nudge(int dir) {
        if (direction || !dir) return false;
        direction = dir > 0 ? 1 : -1;
        return true;
    }
    void step(float dt) {
        if (!direction) return;
        time += dt;
        if (time >= duration) {
            detent = (detent + direction + count) % count;
            direction = 0;
            time = 0;
        }
    }
    float phase() const {
        const float t = time/duration;
        return detent + direction*t*t*(3.f-2.f*t);
    }
    int index(int slot) const {
        const int turns = int(std::floor((slot - phase() + 1.5f)/3.f));
        return (first + slot - 3*turns + count)%count;
    }
    float offset(int slot) const {
        const float d = slot - phase();
        return d - 3.f*std::floor((d+1.5f)/3.f);
    }
    // Project the catalogue onto a tilted loop. x and y are ratios of depth;
    // a perspective projection therefore keeps the outer arc separated even
    // for a mix of tall hats and round props. Each entry is one real item.
    struct Stop { float x,y,depth,size; };
    Stop sample(float distance) const {
        static constexpr Stop hats[]={
            {.546f,-.492f,.423f,1.f}, {.459f,-.051f,.498f,.66f},
            {.420f,.178f,.612f,.58f}, {.625f,.295f,.695f,.55f},
            {.793f,.217f,.761f,.53f}, {.852f,.023f,.795f,.55f},
            {.877f,-.178f,.822f,.56f}, {.879f,-.386f,.789f,.57f},
            {.865f,-.594f,.756f,.59f}, {.852f,-.787f,.728f,.56f},
            {.670f,-.902f,.657f,.56f}, {.435f,-.777f,.485f,.64f}
        };
        static constexpr Stop props[]={
            {.546f,-.357f,.423f,1.f}, {.490f,.011f,.479f,.77f},
            {.693f,.271f,.629f,.80f}, {.838f,-.070f,.715f,.86f},
            {.902f,-.527f,.641f,.83f}, {.474f,-.734f,.478f,.72f}
        };
        const Stop* ring=count==12?hats:props;
        const int lo=int(std::floor(distance));
        const int i=(lo%count+count)%count;
        const float t=distance-lo;
        const auto& a=ring[i]; const auto& b=ring[(i+1)%count];
        const auto& prev=ring[(i+count-1)%count]; const auto& next=ring[(i+2)%count];
        // Rounded bends preserve spacing as neighbours turn the corners together.
        auto arc=[t](float p,float x,float y,float q) {
            return x+.5f*t*((y-p)+t*((2*p-5*x+4*y-q)+t*(3*(x-y)+q-p)));
        };
        // Bow out through the tight bends so adjacent brims clear each other
        // in projection. Both value and slope vanish at a resting slot.
        float dx=0.f, dy=0.f;
        if (count==12) {
            if (i==10) { dx=.052f; dy=-.035f; }
            if (i==11) { dx=-.043f; dy=.024f; }
            if (i==1)  { dx=-.023f; }
            if (i==2)  { dx=.024f; dy=.014f; }
        } else {
            if (i==4)  { dx=.051f; dy=-.047f; }
            if (i==5)  { dx=-.039f; dy=.040f; }
        }
        float bend=16.f*t*t*(1.f-t)*(1.f-t);
        return {arc(prev.x,a.x,b.x,next.x)+bend*dx,arc(prev.y,a.y,b.y,next.y)+bend*dy,
                a.depth+t*(b.depth-a.depth),a.size+t*(b.size-a.size)};
    }
    float size(int slot) const { return sample(offset(slot)).size; }
    static Vec3 at(Vec3 eye, Vec3 front, Stop p, bool left) {
        const Vec3 forward=Vec3{front.x,0,front.z}.normalizedOr({0,0,-1});
        const Vec3 right{-forward.z,0,forward.x};
        return eye + right*((left?-1.f:1.f)*p.depth*p.x)
            + forward*p.depth + Vec3{0,p.y*p.depth,0};
    }
    Vec3 position(Vec3 eye, Vec3 front, int slot, bool left) const {
        return at(eye,front,sample(offset(slot)),left);
    }
};

// Latch a side for the entire stroke, including the inertial settle.
// Measure motion in stage space, so a head turn alone cannot spin the rack.
struct RingSwipe {
    Vec3 start{}, previous{};
    int side=0;
    float age=0, lock=0;
    int update(float dt, bool valid, Vec3 point, Vec3 eye, Vec3 fwd) {
        lock=std::max(0.f,lock-dt);
        if (!valid || lock>0 || !std::isfinite(point.normSq())) { side=0; return 0; }
        const Vec3 dir=Vec3{fwd.x,0,fwd.z}.normalizedOr({0,0,-1});
        const Vec3 delta=point-eye;
        const float x=delta.dot({-dir.z,0,dir.x});
        const float depth=delta.dot(dir);
        const int zone=x<-.07f ? -1 : x>.07f ? 1 : 0;
        if (!zone || std::abs(x)>.46f || depth<.19f || depth>.66f ||
            delta.y<-.52f || delta.y>.13f) { side=0; return 0; }
        age+=dt;
        if (side!=zone || age>.36f || (point-previous).normSq()>.105f*.105f) {
            start=point;
            side=zone;
            age=0;
        }
        previous=point;
        const Vec3 d=point-start;
        if (std::abs(d.y)<.071f || age<.024f || d.y*d.y<.82f*(d.x*d.x+d.z*d.z)) return 0;
        lock=.32f;
        side=0;
        return zone * (d.y>0 ? 1 : 2);
    }
};
} // namespace xmas
