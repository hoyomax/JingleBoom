#include <android/log.h>
#include <jni.h>

#include "sim_world.h"

namespace {

xmas::World gWorld;

#define BRIDGE(name) Java_com_hoyomax_xmasspace_spatial_NativeBridge_##name
#define LOGI(...) __android_log_print(ANDROID_LOG_INFO, "XmasSpace", __VA_ARGS__)

} // namespace

extern "C" {

JNIEXPORT jint JNICALL BRIDGE(version)(JNIEnv*, jobject) {
    return 1;
}

JNIEXPORT void JNICALL BRIDGE(reset)(JNIEnv*, jobject) {
    gWorld.reset();
    LOGI("Native simulation reset");
}

JNIEXPORT void JNICALL BRIDGE(seed)(
    JNIEnv*, jobject,
    jfloat hx, jfloat hy, jfloat hz,
    jfloat fx, jfloat fy, jfloat fz
) {
    gWorld.seed(hx, hy, hz, fx, fy, fz);
    LOGI("Native anchor seeded at (%.2f, %.2f, %.2f)", gWorld.anchorPos.x, gWorld.anchorPos.y, gWorld.anchorPos.z);
}

JNIEXPORT void JNICALL BRIDGE(recenter)(
    JNIEnv*, jobject,
    jfloat hx, jfloat hy, jfloat hz,
    jfloat fx, jfloat fz
) {
    gWorld.recenter(hx, hy, hz, fx, fz);
    LOGI("Native anchor recentered at (%.2f, %.2f, %.2f)", gWorld.anchorPos.x, gWorld.anchorPos.y, gWorld.anchorPos.z);
}

JNIEXPORT void JNICALL BRIDGE(setFloor)(JNIEnv*, jobject, jfloat floorY) {
    gWorld.setFloor(floorY);
}

JNIEXPORT void JNICALL BRIDGE(tick)(
    JNIEnv* env, jobject,
    jfloat dt, jfloatArray input, jfloatArray output
) {
    if (!input || !output) return;
    const jsize inLen = env->GetArrayLength(input);
    const jsize outLen = env->GetArrayLength(output);
    if (inLen < xmas::World::INPUT_SIZE || outLen < xmas::World::OUTPUT_SIZE) return;

    const int count = inLen >= xmas::World::CROWD_INPUT_SIZE ?
        xmas::World::CROWD_INPUT_SIZE : xmas::World::INPUT_SIZE;
    float inBuf[xmas::World::CROWD_INPUT_SIZE]{};
    float outBuf[xmas::World::DISPLAY_SIZE]{};
    const bool display=outLen>=xmas::World::DISPLAY_SIZE;
    env->GetFloatArrayRegion(input, 0, count, inBuf);
    gWorld.tick(dt, inBuf, count, outBuf, xmas::World::OUTPUT_SIZE);
    if (display) gWorld.writeDisplay(outBuf);
    env->SetFloatArrayRegion(output, 0, display?xmas::World::DISPLAY_SIZE:xmas::World::OUTPUT_SIZE, outBuf);
}

} // extern "C"
