#include <cassert>
#include <cmath>
#include <cstdio>

#include "sim_world.h"

int main() {
    xmas::World world;
    float in[xmas::World::INPUT_SIZE]{};
    float out[xmas::World::OUTPUT_SIZE]{};

    // Player standing at origin, eye height 1.60m, looking along -Z
    in[xmas::World::IN_HEAD_X] = 0.0f;
    in[xmas::World::IN_HEAD_Y] = 1.60f;
    in[xmas::World::IN_HEAD_Z] = 0.0f;
    in[xmas::World::IN_FWD_X] = 0.0f;
    in[xmas::World::IN_FWD_Z] = -1.0f;
    in[xmas::World::IN_FLOOR_Y] = 0.0f;

    // One tracked person standing 1.8m in front of player, head at (0, 1.65, -1.8)
    const int t0 = xmas::World::IN_TARGETS_BASE;
    in[t0 + 0] = 1.0f; // valid
    in[t0 + 1] = 1.0f; // inFrame
    in[t0 + 2] = 0.0f;
    in[t0 + 3] = 1.65f;
    in[t0 + 4] = -1.80f;
    in[t0 + 8] = 1.0f; // identity quat w=1
    in[t0 + 9] = 1.0f; // scale
    in[t0 + 10] = 0.98f;

    // Eye gaze looking directly at target person 0
    in[xmas::World::IN_GAZE_OX] = 0.0f;
    in[xmas::World::IN_GAZE_OY] = 1.60f;
    in[xmas::World::IN_GAZE_OZ] = 0.0f;
    in[xmas::World::IN_GAZE_DX] = 0.0f;
    in[xmas::World::IN_GAZE_DY] = 0.02f;
    in[xmas::World::IN_GAZE_DZ] = -1.0f;
    in[xmas::World::IN_GAZE_VALID] = 1.0f;

    // 1. Seed world -> 3 distinct winter hats floating in tray, eye gaze locks target 0
    world.seed(0.0f, 1.60f, 0.0f, 0.0f, 0.0f, -1.0f);
    world.tick(1.0f / 60.0f, in, xmas::World::INPUT_SIZE, out, xmas::World::OUTPUT_SIZE);
    assert(out[xmas::World::OUT_CALIBRATED] == 1.0f);
    assert(out[xmas::World::OUT_FOCUSED_TARGET] == 0.0f);
    const int hat1Base = xmas::World::OUT_HEADER_SIZE + 1 * xmas::World::OUT_HAT_STRIDE;
    assert(out[hat1Base + 0] == static_cast<float>(xmas::World::HAT_FLOATING));
    assert(out[hat1Base + 1] == 1.0f); // visible
    // All seasonal meshes retain their authored colour. Check unique catalogue IDs.
    const int c0 = static_cast<int>(out[xmas::World::OUT_HAT_COLOR_BASE + 0]);
    const int c1 = static_cast<int>(out[xmas::World::OUT_HAT_COLOR_BASE + 1]);
    const int c2 = static_cast<int>(out[xmas::World::OUT_HAT_COLOR_BASE + 2]);
    assert(c0 == 0 && c1 == 0 && c2 == 0);
    assert(world.hats[0].winterId != world.hats[1].winterId &&
           world.hats[1].winterId != world.hats[2].winterId &&
           world.hats[0].winterId != world.hats[2].winterId);

    // 2. Right hand pinches center floating hat (hat 1)
    const float h1x = out[hat1Base + 3];
    const float h1y = out[hat1Base + 4] + 0.11f;
    const float h1z = out[hat1Base + 5];
    const int rh = xmas::World::IN_RIGHT_HAND;
    in[xmas::World::IN_CONTACT_SLOT] = 2.0f;
    in[xmas::World::IN_CONTACT_METERS] = .003f;
    in[rh + 0] = 1.0f; // valid
    in[rh + 1] = h1x; in[rh + 2] = h1y; in[rh + 3] = h1z;         // thumb tip
    in[rh + 4] = h1x + 0.015f; in[rh + 5] = h1y; in[rh + 6] = h1z; // index tip (1.5cm pinch!)
    in[rh + 13] = 1.0f; // palm quat w=1
    in[rh + 14] = h1x; in[rh + 15] = h1y - 0.04f; in[rh + 16] = h1z;

    world.tick(1.0f / 60.0f, in, xmas::World::INPUT_SIZE, out, xmas::World::OUTPUT_SIZE);
    assert(out[xmas::World::OUT_HELD_HAT] == 1.0f);
    assert(out[hat1Base + 0] == static_cast<float>(xmas::World::HAT_HELD));
    assert(out[xmas::World::OUT_EVENT] == static_cast<float>(xmas::World::EVT_GRABBED));

    // Move hand briskly sideways -> verify bone deformation (pinchAmount > 0 & pom_pom rotated)
    for (int f = 0; f < 6; ++f) {
        in[rh + 1] += 0.025f;
        in[rh + 4] += 0.025f;
        // Forward motion, not a wrist turn, commits a hand throw.
        in[rh + 3] -= .025f;
        in[rh + 6] -= .025f;
        world.tick(1.0f / 60.0f, in, xmas::World::INPUT_SIZE, out, xmas::World::OUTPUT_SIZE);
    }
    assert(out[hat1Base + 11] > 0.5f); // pinch deformation active
    const int pomBone = hat1Base + xmas::World::OUT_HAT_HEADER + xmas::World::BONE_POM_POM * xmas::World::OUT_BONE_STRIDE;
    const float pomRotMag = std::fabs(out[pomBone + 3]) + std::fabs(out[pomBone + 5]);
    assert(pomRotMag > 0.01f); // pom-pom swings dynamically under hand inertia!

    // 3. Open fingers (release pinch) -> hat launches with Disney magic trail & tray auto-replenishes!
    in[rh + 4] = in[rh + 1] + 0.11f; // open hand > 6.8cm
    world.tick(1.0f / 60.0f, in, xmas::World::INPUT_SIZE, out, xmas::World::OUTPUT_SIZE);
    assert(out[hat1Base + 0] == static_cast<float>(xmas::World::HAT_FLYING));
    assert(out[xmas::World::OUT_EVENT] == static_cast<float>(xmas::World::EVT_LAUNCHED));
    assert(out[xmas::World::OUT_HAT_MAGIC_BASE + 1] > 0.9f); // magic flight trail active!

    // Advance ~1.0s while person walks sideways -> hat lands, tracks moving head, AND tray auto-replenishes to 3 floating hats!
    for (int f = 0; f < 60; ++f) {
        in[t0 + 2] += 0.005f;
        world.tick(1.0f / 60.0f, in, xmas::World::INPUT_SIZE, out, xmas::World::OUTPUT_SIZE);
    }
    assert(out[hat1Base + 0] == static_cast<float>(xmas::World::HAT_WORN));
    assert(out[hat1Base + 1] == 1.0f); // visible on person's head
    assert(out[xmas::World::OUT_WORN_COUNT] == 1.0f);
    assert(std::fabs(out[hat1Base + 3] - in[t0 + 2]) < 0.05f);
    // Verify foreground tray automatically replenished back to 3 floating hats!
    int floatingCount = 0;
    for (int i = 0; i < xmas::World::HAT_COUNT; ++i) {
        const int hb = xmas::World::OUT_HEADER_SIZE + i * xmas::World::OUT_HAT_STRIDE;
        if (static_cast<int>(out[hb + 0]) == xmas::World::HAT_FLOATING && out[hb + 1] > 0.5f) {
            floatingCount++;
        }
    }
    assert(floatingCount == xmas::World::TRAY_SLOTS);

    // 4. Person leaves camera FOV (inFrame = 0) -> hat automatically goes out-of-frame (visible = 0)!
    in[t0 + 1] = 0.0f;
    for (int f = 0; f < 15; ++f) {
        world.tick(1.0f / 60.0f, in, xmas::World::INPUT_SIZE, out, xmas::World::OUTPUT_SIZE);
    }
    assert(out[hat1Base + 0] == static_cast<float>(xmas::World::HAT_WORN));
    assert(out[hat1Base + 1] == 0.0f); // hidden when person exits frame!

    // Person re-enters frame -> hat reappears cleanly on head
    in[t0 + 1] = 1.0f;
    world.tick(1.0f / 60.0f, in, xmas::World::INPUT_SIZE, out, xmas::World::OUTPUT_SIZE);
    assert(out[hat1Base + 1] == 1.0f);

    // 5. Doubao interaction: gaze at worn hat 1 -> "帮我改个颜色" (CMD_RECOLOR_HAT) changes color + sparkle!
    const float w1x = out[hat1Base + 3];
    const float w1y = out[hat1Base + 4] + 0.11f;
    const float w1z = out[hat1Base + 5];
    in[xmas::World::IN_GAZE_DX] = w1x;
    in[xmas::World::IN_GAZE_DY] = w1y - 1.60f;
    in[xmas::World::IN_GAZE_DZ] = w1z;
    in[xmas::World::IN_GAZE_VALID] = 1.0f;
    world.tick(1.0f / 60.0f, in, xmas::World::INPUT_SIZE, out, xmas::World::OUTPUT_SIZE);
    assert(static_cast<int>(out[xmas::World::OUT_FOCUSED_HAT]) == 1);
    const int beforeCol = static_cast<int>(out[xmas::World::OUT_HAT_COLOR_BASE + 1]);
    in[xmas::World::IN_COMMAND] = static_cast<float>(xmas::World::CMD_RECOLOR_HAT);
    in[xmas::World::IN_COMMAND_ARG] = -1.0f; // auto-target eye-gazed hat!
    world.tick(1.0f / 60.0f, in, xmas::World::INPUT_SIZE, out, xmas::World::OUTPUT_SIZE);
    in[xmas::World::IN_COMMAND] = 0.0f;
    const int afterCol = static_cast<int>(out[xmas::World::OUT_HAT_COLOR_BASE + 1]);
    assert(afterCol != beforeCol);
    assert(static_cast<int>(out[xmas::World::OUT_EVENT]) == xmas::World::EVT_RECOLORED);
    assert(static_cast<int>(out[xmas::World::OUT_EVENT_HAT]) == 1);

    // 6. Doubao interaction: "收!" / "帽子收回" (CMD_RECALL_ALL) recalls all hats cleanly to 3 tray hats!
    in[xmas::World::IN_COMMAND] = static_cast<float>(xmas::World::CMD_RECALL_ALL);
    world.tick(1.0f / 60.0f, in, xmas::World::INPUT_SIZE, out, xmas::World::OUTPUT_SIZE);
    in[xmas::World::IN_COMMAND] = 0.0f;
    assert(out[xmas::World::OUT_WORN_COUNT] == 0.0f);
    assert(static_cast<int>(out[xmas::World::OUT_EVENT]) == xmas::World::EVT_RECALLED);

    // 7. A bare hand sweep cannot dress the crowd. Only the explicit
    // crowd command may launch all three in this legacy simulation path.
    const int t1 = xmas::World::IN_TARGETS_BASE + 1 * xmas::World::IN_TARGET_STRIDE;
    const int t2 = xmas::World::IN_TARGETS_BASE + 2 * xmas::World::IN_TARGET_STRIDE;
    in[t0 + 2] = -0.65f; in[t0 + 3] = 1.65f; in[t0 + 4] = -2.0f;
    in[t1 + 0] = 1.0f; in[t1 + 1] = 1.0f; in[t1 + 2] = 0.05f; in[t1 + 3] = 1.62f; in[t1 + 4] = -2.1f; in[t1 + 8] = 1.0f; in[t1 + 9] = 1.0f; in[t1 + 10] = 0.96f;
    in[t2 + 0] = 1.0f; in[t2 + 1] = 1.0f; in[t2 + 2] = 0.72f; in[t2 + 3] = 1.68f; in[t2 + 4] = -1.9f; in[t2 + 8] = 1.0f; in[t2 + 9] = 1.0f; in[t2 + 10] = 0.95f;
    bool swipeTriggered = false;
    // Open right hand sweeps briskly from bottom-left (-0.28, 1.28) -> top-right (+0.28, 1.72) in 0.28s
    for (int f = 0; f < 18; ++f) {
        const float u = static_cast<float>(f) / 17.0f;
        const float sx = -0.28f + 0.56f * u;
        const float sy = 1.28f + 0.44f * u;
        const float sz = -0.52f;
        in[rh + 0] = 1.0f;
        in[rh + 1] = sx - 0.05f; in[rh + 2] = sy; in[rh + 3] = sz; // open hand (>6.8cm gap)
        in[rh + 4] = sx + 0.05f; in[rh + 5] = sy; in[rh + 6] = sz;
        in[rh + 14] = sx; in[rh + 15] = sy - 0.03f; in[rh + 16] = sz;
        world.tick(1.0f / 60.0f, in, xmas::World::INPUT_SIZE, out, xmas::World::OUTPUT_SIZE);
        if (static_cast<int>(out[xmas::World::OUT_EVENT]) == xmas::World::EVT_SWIPE_ALL) {
            swipeTriggered = true;
            assert((static_cast<int>(out[xmas::World::OUT_GESTURE_FLAGS]) & 1) != 0);
        }
    }
    assert(!swipeTriggered);
    assert(out[xmas::World::OUT_WORN_COUNT] == 0.f);
    in[xmas::World::IN_COMMAND] = xmas::World::CMD_SWIPE_DRESS_ALL;
    world.tick(1.0f / 60.0f, in, xmas::World::INPUT_SIZE, out, xmas::World::OUTPUT_SIZE);
    in[xmas::World::IN_COMMAND] = 0.0f;
    assert(out[xmas::World::OUT_EVENT] == xmas::World::EVT_SWIPE_ALL);
    assert((static_cast<int>(out[xmas::World::OUT_GESTURE_FLAGS]) & 1) != 0);
    in[rh + 0] = 0.0f;
    for (int f = 0; f < 75; ++f) {
        world.tick(1.0f / 60.0f, in, xmas::World::INPUT_SIZE, out, xmas::World::OUTPUT_SIZE);
    }
    assert(static_cast<int>(out[xmas::World::OUT_WORN_COUNT]) == 3);
    int wearers[3]{-1, -1, -1};
    int wi = 0;
    for (int i = 0; i < xmas::World::HAT_COUNT; ++i) {
        const int hb = xmas::World::OUT_HEADER_SIZE + i * xmas::World::OUT_HAT_STRIDE;
        if (static_cast<int>(out[hb + 0]) == xmas::World::HAT_WORN && out[hb + 1] > 0.5f && wi < 3) {
            assert(out[xmas::World::OUT_HAT_COLOR_BASE + i] == 0.0f);
            wearers[wi++] = static_cast<int>(out[hb + 2]);
            assert(wearers[wi-1]>=0 && wearers[wi-1]<3);
        }
    }
    assert(wi == 3 && wearers[0] != wearers[1] && wearers[1] != wearers[2] && wearers[0] != wearers[2]);

    // 8. Snowball throw (AirHoops punchy parabola + body shatter on person 1!)
    in[xmas::World::IN_COMMAND] = static_cast<float>(xmas::World::CMD_THROW_SNOWBALL);
    in[xmas::World::IN_COMMAND_ARG] = 1.0f;
    world.tick(1.0f / 60.0f, in, xmas::World::INPUT_SIZE, out, xmas::World::OUTPUT_SIZE);
    in[xmas::World::IN_COMMAND] = 0.0f;
    assert(static_cast<int>(out[xmas::World::OUT_EVENT]) == xmas::World::EVT_SNOWBALL_THROWN);
    const int sb0 = xmas::World::OUT_SNOWBALL_BASE;
    assert(static_cast<int>(out[sb0 + 0]) == xmas::World::SNOW_FLYING);
    const float sbSpeed = std::sqrt(out[sb0 + 5] * out[sb0 + 5] + out[sb0 + 6] * out[sb0 + 6] + out[sb0 + 7] * out[sb0 + 7]);
    assert(sbSpeed >= 8.0f); // Punchy snowball throw speed!
    bool snowHit = false;
    for (int f = 0; f < 40; ++f) {
        world.tick(1.0f / 60.0f, in, xmas::World::INPUT_SIZE, out, xmas::World::OUTPUT_SIZE);
        if (static_cast<int>(out[xmas::World::OUT_EVENT]) == xmas::World::EVT_SNOWBALL_HIT) {
            snowHit = true;
            assert(static_cast<int>(out[sb0 + 0]) == xmas::World::SNOW_IMPACTED);
        }
    }
    assert(snowHit);

    // 9. Verify all 9 material-predicted Blessing Hat physics profiles (0..8) — zero NaN + distinct material signatures!
    in[t1 + 0] = 0.0f; in[t2 + 0] = 0.0f; // focus solely on target 0
    in[xmas::World::IN_GAZE_DX] = -0.65f; in[xmas::World::IN_GAZE_DY] = 0.05f; in[xmas::World::IN_GAZE_DZ] = -2.0f;
    float cowboyCrownMax = 0.0f;
    float santaCrownMax = 0.0f;
    bool caishenCoinsSymmetric = false;
    for (int st = 0; st < xmas::World::STYLE_COUNT; ++st) {
        world.resetHatsToFloat();
        in[xmas::World::IN_COMMAND] = static_cast<float>(xmas::World::CMD_SET_STYLE);
        in[xmas::World::IN_COMMAND_ARG] = static_cast<float>(st);
        world.tick(1.0f / 60.0f, in, xmas::World::INPUT_SIZE, out, xmas::World::OUTPUT_SIZE);
        in[xmas::World::IN_COMMAND] = 0.0f;
        constexpr int legacy[] = {10,2,0,1,9,5,6,8,7};
        assert(static_cast<int>(out[xmas::World::OUT_PREFERRED_STYLE]) == xmas::World::WINTER_SINGLE+legacy[st]);
        // Voice IDs select seasonal models. Exercise all nine underlying
        // material profiles separately, including those not on the front row.
        world.hats[0].styleId=st;

        // Throw first floating hat onto target 0 and simulate brisk walking + head bounce!
        in[xmas::World::IN_COMMAND] = static_cast<float>(xmas::World::CMD_THROW_HAT);
        in[xmas::World::IN_COMMAND_ARG] = -1.0f;
        world.tick(1.0f / 60.0f, in, xmas::World::INPUT_SIZE, out, xmas::World::OUTPUT_SIZE);
        in[xmas::World::IN_COMMAND] = 0.0f;

        int trackedHat = -1;
        for (int f = 0; f < 65; ++f) {
            // Simulate realistic footsteps (vertical bob + lateral stride)
            in[t0 + 2] = -0.65f + 0.08f * std::sin(f * 0.25f);
            in[t0 + 3] = 1.65f + 0.035f * std::sin(f * 0.50f);
            world.tick(1.0f / 60.0f, in, xmas::World::INPUT_SIZE, out, xmas::World::OUTPUT_SIZE);
            for (int k = 0; k < xmas::World::OUTPUT_SIZE; ++k) {
                assert(std::isfinite(out[k]));
            }
            for (int i = 0; i < xmas::World::HAT_COUNT; ++i) {
                const int hb = xmas::World::OUT_HEADER_SIZE + i * xmas::World::OUT_HAT_STRIDE;
                if (static_cast<int>(out[hb + 0]) == xmas::World::HAT_WORN &&
                    static_cast<int>(out[hb + 2]) == 0 &&
                    static_cast<int>(out[xmas::World::OUT_HAT_STYLE_BASE + i]) == st) {
                    trackedHat = i;
                }
            }
            if (trackedHat >= 0) {
                const int hb = xmas::World::OUT_HEADER_SIZE + trackedHat * xmas::World::OUT_HAT_STRIDE;
                const int bC1 = hb + xmas::World::OUT_HAT_HEADER + xmas::World::BONE_CROWN_01 * xmas::World::OUT_BONE_STRIDE;
                const int bC2 = hb + xmas::World::OUT_HAT_HEADER + xmas::World::BONE_CROWN_02 * xmas::World::OUT_BONE_STRIDE;
                const int bC3 = hb + xmas::World::OUT_HAT_HEADER + xmas::World::BONE_CROWN_03 * xmas::World::OUT_BONE_STRIDE;
                const float c1Rot = std::fabs(out[bC1 + 3]) + std::fabs(out[bC1 + 5]);
                if (st == xmas::World::STYLE_COWBOY) cowboyCrownMax = std::max(cowboyCrownMax, c1Rot);
                if (st == xmas::World::STYLE_SANTA) santaCrownMax = std::max(santaCrownMax, c1Rot);
                if (st == xmas::World::STYLE_CAISHEN) {
                    const float qLz = out[bC2 + 5];
                    const float qRz = out[bC3 + 5];
                    const float qLx = std::fabs(out[bC2 + 3]);
                    if (std::fabs(qLz) > 0.01f && (qLz * qRz) < 0.0f && qLx < 0.03f) {
                        caishenCoinsSymmetric = true;
                    }
                }
            }
        }
        assert(trackedHat >= 0);
    }
    assert(caishenCoinsSymmetric);
    assert(cowboyCrownMax < santaCrownMax * 0.5f); // Cowboy molded leather crown is far stiffer than knitted Santa wool!

    std::printf("verify_sim (9-style material physics + Caishen rigid gold-coin bob + Cowboy stiff leather + Doubao + swipe-all + snowball): ALL PASSED\n");
    return 0;
}
