#include <cstdint>
#include "../../native/sim_world.h"

extern "C" {

__declspec(dllexport) void* xmas_create() {
    auto* w = new xmas::World();
    w->reset();
    return w;
}

__declspec(dllexport) void xmas_destroy(void* ptr) {
    delete static_cast<xmas::World*>(ptr);
}

__declspec(dllexport) void xmas_seed(void* ptr, float hx, float hy, float hz, float fx, float fy, float fz) {
    if (!ptr) return;
    static_cast<xmas::World*>(ptr)->seed(hx, hy, hz, fx, fy, fz);
}

__declspec(dllexport) void xmas_reset(void* ptr) {
    if (!ptr) return;
    static_cast<xmas::World*>(ptr)->reset();
}

__declspec(dllexport) void xmas_tick(void* ptr, float dt, const float* inBuf, int inLen, float* outBuf, int outLen) {
    if (!ptr) return;
    static_cast<xmas::World*>(ptr)->tick(dt, inBuf, inLen, outBuf, outLen);
}

} // extern "C"
