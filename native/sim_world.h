#pragma once

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstring>

#include "sim_math.h"
#include "prop_ring.h"

namespace xmas {

// Matches the 36-float hand joint layout used in the spatial tracking bridge.
struct HandSnapshot {
    float valid = 0.0f;
    float thumbTip[3]{};
    float indexTip[3]{};
    float middleTip[3]{};
    float palmQuat[4]{0.0f, 0.0f, 0.0f, 1.0f};
    float palmPos[3]{};
    float confidence = 0.0f;
    float wrist[3]{};
    float middleProximal[3]{};
    float indexProximal[3]{};
    float littleProximal[3]{};
    float ringTip[3]{};
    float littleTip[3]{};
};

static_assert(sizeof(HandSnapshot) == 36 * sizeof(float), "HandSnapshot must be 36 floats");

struct TrackedPerson {
    bool valid = false;
    bool inFrame = false;
    Vec3 headPos{};
    Quat headRot{0.0f, 0.0f, 0.0f, 1.0f};
    float headScale = 1.0f;
    float confidence = 0.0f;
};

struct World {
    static constexpr int TRAY_SLOTS = 3;
    static constexpr int HAT_COUNT = 6;       // Shared pool, worn and flying hats have priority over the tray
    static constexpr int BASE_TARGETS = 3;
    static constexpr int MAX_TARGETS = 5;
    static constexpr int BONE_COUNT = 12;
    static constexpr int COLOR_COUNT = 6;     // Crimson, Emerald, Sapphire, Berry Purple, Golden Amber, Candy Rose
    static constexpr int STYLE_COUNT = 9;     // 0=Santa, 1=Fushen, 2=Goblin, 3=Tiger, 4=Cowboy, 5=Koi, 6=StarBeanie, 7=Persimmon, 8=Caishen
    static constexpr int SNOWBALL_COUNT = 4;  // Three hangers plus a detached projectile.

    // Blessing Hat style IDs (each has calibrated PBR + distinct material-predicted 12-bone physics!)
    static constexpr int STYLE_SANTA = 0;
    static constexpr int STYLE_FUSHEN = 1;
    static constexpr int STYLE_GOBLIN = 2;
    static constexpr int STYLE_TIGER = 3;
    static constexpr int STYLE_COWBOY = 4;
    static constexpr int STYLE_KOI = 5;
    static constexpr int STYLE_STAR_BEANIE = 6;
    static constexpr int STYLE_PERSIMMON = 7;
    static constexpr int STYLE_CAISHEN = 8;

    struct HatMaterialProfile {
        float bodyRigidity;    // 0.25 (soft knit wool) .. 0.92 (stiff molded saddle leather)
        float squashScale;     // landing vertical compression / Q-bounce multiplier
        float pinchSagScale;   // two-finger pinch brim droop & pucker scale
        float brimFlexScale;   // directional brim spring amplitude
        float pendDamp;        // two-finger hang pendulum damping
        float pendStaticRoll;  // static side-hang roll bias from asymmetric tail/pom-pom
        float sitBounceStiff;  // crown vertical bounce stiffness
        float sitBounceDamp;   // crown vertical bounce damping
    };

    static constexpr HatMaterialProfile MATERIAL_PROFILES[STYLE_COUNT] = {
        // 0: Santa — soft knitted wool + plush white fur brim + drooping -X tail
        {0.25f, 1.00f, 1.00f, 1.00f, 3.4f,  0.14f,  68.0f,  6.8f},
        // 1: Fushen — semi-stiff imperial silk brocade + sweeping wing ribbons + pearl tassels
        {0.72f, 0.48f, 0.34f, 0.38f, 4.3f,  0.00f, 118.0f, 10.5f},
        // 2: Goblin — patched mossy velvet + leather band + curled +X tail + rigid pom-pom
        {0.38f, 0.92f, 0.85f, 0.80f, 3.0f, -0.13f,  76.0f,  6.4f},
        // 3: Tiger — plump cotton-stuffed embroidered cap (extra Q-bounce!) + perky ears + weighted gold bells
        {0.42f, 1.26f, 0.76f, 0.65f, 3.5f,  0.00f,  72.0f,  5.6f},
        // 4: Cowboy — ULTRA-STIFF molded waxed saddle leather + weightless fluttering side feather
        {0.92f, 0.22f, 0.12f, 0.20f, 5.6f,  0.00f, 210.0f, 19.0f},
        // 5: Koi — plump glossy silk fish body + twin swimming organza fins + upright crest tail
        {0.45f, 1.18f, 0.72f, 0.56f, 3.3f,  0.00f,  78.0f,  5.8f},
        // 6: Star Beanie — calm skull-hugging thick cable-knit wool (ZERO frequent jiggle when worn!) + dreamy floating 3D Star Halo
        {0.90f, 0.28f, 0.78f, 0.16f, 4.4f,  0.00f, 195.0f, 22.0f},
        // 7: Persimmon — plump cohesive plush velvet dome (zero front crease!) + perky springy green calyx stem
        {0.68f, 0.72f, 0.36f, 0.22f, 4.0f,  0.00f, 115.0f, 12.0f},
        // 8: Caishen — semi-stiff crimson brocade + RIGID twin 24K gold coins on elastic spring wires + silky tassels
        {0.78f, 0.40f, 0.26f, 0.32f, 4.6f,  0.00f, 132.0f, 11.4f},
    };

    // Canonical 12-bone ordering (matches SantaHatRig.kt and santa_hat.glb joint names)
    static constexpr int BONE_HAT_ROOT = 0;
    static constexpr int BONE_BRIM_FRONT = 1;
    static constexpr int BONE_BRIM_BACK = 2;
    static constexpr int BONE_BRIM_LEFT = 3;
    static constexpr int BONE_BRIM_RIGHT = 4;
    static constexpr int BONE_CROWN_01 = 5;
    static constexpr int BONE_CROWN_02 = 6;
    static constexpr int BONE_CROWN_03 = 7;
    static constexpr int BONE_TAIL_01 = 8;
    static constexpr int BONE_TAIL_02 = 9;
    static constexpr int BONE_TAIL_03 = 10;
    static constexpr int BONE_POM_POM = 11;

    static constexpr float FIXED_DT = 1.0f / 480.0f;
    // Precomputed exact 480 Hz exponential smoothing alphas (1 - exp(-k / 480)):
    // eliminates ~500+ runtime expf() calls per frame on PICO Space Pro ARM64!
    static constexpr float ALPHA_7  = 0.01447775f;
    static constexpr float ALPHA_75 = 0.01550385f;
    static constexpr float ALPHA_10 = 0.02061795f;
    static constexpr float ALPHA_11 = 0.02265645f;
    static constexpr float ALPHA_12 = 0.02469009f;
    static constexpr float ALPHA_16 = 0.03278390f;
    static constexpr float ALPHA_18 = 0.03680550f;
    static constexpr float ALPHA_22 = 0.04479893f;
    static constexpr float ALPHA_24 = 0.04877058f;
    static constexpr float ALPHA_28 = 0.05666435f;
    static constexpr float ALPHA_30 = 0.06058694f;
    static constexpr float ALPHA_38 = 0.07611484f;
    static constexpr float ALPHA_44 = 0.08759467f;
    static constexpr float ALPHA_45 = 0.08948964f;
    static constexpr float DEFAULT_EYE_TO_FLOOR = 1.55f;
    static constexpr float PINCH_ENTER_DIST = 0.046f;
    static constexpr float PINCH_EXIT_DIST = 0.072f;
    static constexpr float HAT_GRAB_RADIUS = 0.16f;      // Right thumb+index must pinch directly on the hat!
    static constexpr float SNOWBALL_GRAB_RADIUS = 0.13f; // Right thumb+index must pinch directly on the snowball!
    static constexpr float GRAB_RADIUS = 0.16f;
    static constexpr int ACTIVE_TRAY_HATS = TRAY_SLOTS;
    static constexpr float GAZE_LOCK_COS = 0.920f;      // ~23.0 deg acquisition cone (forgiving for live VST parallax!)
    static constexpr float GAZE_HOLD_COS = 0.895f;      // ~26.5 deg hysteresis hold cone
    static constexpr float HAT_GAZE_LOCK_COS = 0.965f;  // ~15.2 deg acquisition cone (gazed hat for Doubao recolor)
    static constexpr float HAT_GAZE_HOLD_COS = 0.942f;  // ~19.6 deg hysteresis hold cone
    static constexpr float SNOWBALL_RADIUS = 0.049f;    // 9.8 cm diameter matching SnowMotion::Radius
    static constexpr float SNOWBALL_GRAVITY = 9.81f;

    // Input layout (128 floats, keep synchronized with SimFrame.kt)
    static constexpr int INPUT_SIZE = 128;
    static constexpr int IN_LEFT_HAND = 0;
    static constexpr int IN_RIGHT_HAND = 36;
    static constexpr int IN_HEAD_X = 72;
    static constexpr int IN_HEAD_Y = 73;
    static constexpr int IN_HEAD_Z = 74;
    static constexpr int IN_FWD_X = 75;
    static constexpr int IN_FWD_Z = 76;
    static constexpr int IN_COMMAND = 77;
    static constexpr int IN_IMMERSION = 78;
    static constexpr int IN_INTERRUPTED = 79;
    static constexpr int IN_FLOOR_Y = 80;
    static constexpr int IN_GAZE_OX = 81;
    static constexpr int IN_GAZE_OY = 82;
    static constexpr int IN_GAZE_OZ = 83;
    static constexpr int IN_GAZE_DX = 84;
    static constexpr int IN_GAZE_DY = 85;
    static constexpr int IN_GAZE_DZ = 86;
    static constexpr int IN_GAZE_VALID = 87;
    // 3 tracked real/demo person head slots: 11 floats each [88..120]
    // slot layout: [valid, inFrame, x, y, z, qx, qy, qz, qw, scale, confidence]
    static constexpr int IN_TARGETS_BASE = 88;
    static constexpr int IN_TARGET_STRIDE = 11;
    // Optional tail for the fourth and fifth people. Original 128/664 ABI remains valid.
    static constexpr int IN_EPOCHS = INPUT_SIZE + (MAX_TARGETS - BASE_TARGETS) * IN_TARGET_STRIDE;
    static constexpr int CROWD_INPUT_SIZE = IN_EPOCHS + MAX_TARGETS;
    static constexpr int targetBase(int i) {
        return i < BASE_TARGETS ? IN_TARGETS_BASE + i * IN_TARGET_STRIDE :
               INPUT_SIZE + (i - BASE_TARGETS) * IN_TARGET_STRIDE;
    }
    static constexpr int IN_COMMAND_ARG = 121;
    static constexpr int IN_GAZE_HIT_DIST = 122; // Optional real-world room plane/mesh raycast distance along gaze ray (NaN if none)

    // Rendered surface test, from the SAME hand sample, in previously spare slots.
    // 0 = standalone simulation, -1 = miss, slot+1 = closest visible mesh.
    static constexpr int IN_CONTACT_SLOT = 123;
    static constexpr int IN_CONTACT_METERS = 124;
    static constexpr int IN_PROP_READY = 125; // bit 6 marks the presence of a model readiness mask

    // Command codes
    static constexpr int CMD_NONE = 0;
    static constexpr int CMD_RECALL_ALL = 1;      // Doubao "帽子收回" / "收!"
    static constexpr int CMD_RECENTER = 2;
    static constexpr int CMD_THROW_HAT = 3;       // arg = hat index (0..5) or -1
    static constexpr int CMD_RECOLOR_HAT = 4;     // Doubao "帮我改个颜色": arg = hat index or -1 (auto eye-gazed hat!)
    static constexpr int CMD_SWIPE_DRESS_ALL = 5; // Right-hand bottom-left -> top-right wand swipe dresses all people in FOV
    static constexpr int CMD_THROW_SNOWBALL = 6;  // arg = target index (0..2) or -1 (gazed / visible person / forward)
    static constexpr int CMD_SET_STYLE = 7;       // arg = -1 (random blessing mix), -2 (8 new Tripo hats only), or 0..8 (lock specific hat style!)

    // Physical launcher. Only on these commands, the inactive right-hand tip vectors
    // carry stage-space origin and direction. The gaze ray stays independent.
    static constexpr int CMD_FIRE_HAT = 8;
    static constexpr int CMD_FIRE_PROP = 9;
    // LeftDeck remaps the two hangers independently of the native ring.
    // Its shot carries the actual catalogue key (0..17) and the grasp slot.
    static constexpr int CMD_FIRE_LOAD = 10; // arg = 10 * catalogue key + slot
    static constexpr int IN_LAUNCH_RAY = IN_RIGHT_HAND + 1;
    static constexpr int IN_LAUNCH_RANGE = IN_LAUNCH_RAY + 6;
    static constexpr int IN_LAUNCH_TARGET = 126; // 0 legacy, -1 miss, -2 awaiting first camera result, slot+1 locked
    static constexpr int IN_LAUNCH_EPOCH = 127;
    static constexpr float AWAIT_HEAD = -2.f;

    // Hat states
    static constexpr int HAT_HIDDEN = -1;
    static constexpr int HAT_FLOATING = 0;
    static constexpr int HAT_HELD = 1;
    static constexpr int HAT_FLYING = 2;
    static constexpr int HAT_WORN = 3;
    static constexpr int HAT_BURST = 4; // Effect-only, never a wearer or a permanent anchor.

    // Snowball states
    static constexpr int SNOW_INACTIVE = 0;
    static constexpr int SNOW_FLYING = 1;
    static constexpr int SNOW_IMPACTED = 2;
    static constexpr int SNOW_HELD = 3;     // Packed in player's hand, ready for AirHoops-style whip throw!
    static constexpr int SNOW_FLOATING = 4; // Attached to the right ring.

    // Event codes
    static constexpr int EVT_NONE = 0;
    static constexpr int EVT_ANCHORED = 1;
    static constexpr int EVT_GRABBED = 2;
    static constexpr int EVT_LAUNCHED = 3;
    static constexpr int EVT_LANDED = 4;
    static constexpr int EVT_RECALLED = 5;
    static constexpr int EVT_RECENTERED = 6;
    static constexpr int EVT_REPLENISHED = 7;
    static constexpr int EVT_RECOLORED = 8;
    static constexpr int EVT_SWIPE_ALL = 9;
    static constexpr int EVT_SNOWBALL_THROWN = 10;
    static constexpr int EVT_SNOWBALL_HIT = 11;
    static constexpr int EVT_STYLE_CHANGED = 12;

    // Output layout (keep synchronized with SimFrame.kt)
    static constexpr int OUT_HEADER_SIZE = 32;
    static constexpr int OUT_HAT_HEADER = 12; // state, visible, targetIdx, px, py, pz, qx, qy, qz, qw, scale, pinchAmount
    static constexpr int OUT_BONE_STRIDE = 7; // dpx, dpy, dpz, dqx, dqy, dqz, dqw
    static constexpr int OUT_HAT_STRIDE = OUT_HAT_HEADER + BONE_COUNT * OUT_BONE_STRIDE; // 12 + 84 = 96
    static constexpr int OUT_SNOWBALL_BASE = OUT_HEADER_SIZE + HAT_COUNT * OUT_HAT_STRIDE; // 608
    static constexpr int OUT_SNOWBALL_STRIDE = 12; // state, targetIdx, px, py, pz, vx, vy, vz, radius, spin, impactAge, seed
    static constexpr int OUT_HAT_STYLE_BASE = OUT_SNOWBALL_BASE + SNOWBALL_COUNT * OUT_SNOWBALL_STRIDE; // 656..661: low nibble material, high nibble worn prop
    static constexpr int OUT_PREFERRED_STYLE = OUT_HAT_STYLE_BASE + HAT_COUNT; // 662 (-1=random mix, -2=8 blessing hats, 0..8=specific style)
    static constexpr int OUTPUT_SIZE = OUT_PREFERRED_STYLE + 2; // 664 floats (8-float aligned)

    // Header output indices
    static constexpr int OUT_CALIBRATED = 0;
    static constexpr int OUT_ANCHOR_X = 1;
    static constexpr int OUT_ANCHOR_Y = 2;
    static constexpr int OUT_ANCHOR_Z = 3;
    static constexpr int OUT_ANCHOR_QX = 4;
    static constexpr int OUT_ANCHOR_QY = 5;
    static constexpr int OUT_ANCHOR_QZ = 6;
    static constexpr int OUT_ANCHOR_QW = 7;
    static constexpr int OUT_CLOCK = 8;
    static constexpr int OUT_SUBSTEPS = 9;
    static constexpr int OUT_FOCUSED_TARGET = 10; // -1 if none, else 0..2
    static constexpr int OUT_HELD_HAT = 11;       // -1 if none, else 0..5
    static constexpr int OUT_HAND_MASK = 12;
    static constexpr int OUT_FLOOR_Y = 13;
    static constexpr int OUT_WORN_COUNT = 14;
    static constexpr int OUT_EVENT = 15;
    static constexpr int OUT_EVENT_HAT = 16;
    static constexpr int OUT_REPLENISH_HAT = 17;  // -1 or hat index that just auto-replenished
    static constexpr int OUT_HAT_COLOR_BASE = 18; // [18..23]: randomized holiday color index (0..5) per hat
    static constexpr int OUT_HAT_MAGIC_BASE = 24; // [24..29]: Disney magic intensity (0..1) per hat
    static constexpr int OUT_FOCUSED_HAT = 30;    // -1 if none, else 0..5 (eye-gazed hat for Doubao recolor!)
    static constexpr int OUT_GESTURE_FLAGS = 31; // bits 0..1 gesture events, 8..19 four 3-bit prop IDs

    struct HatSim {
        int state = HAT_HIDDEN;
        bool visible = false;
        int traySlot = -1;       // 0..2 when occupying a foreground hand-tray slot
        int colorId = 0;         // 0..5 randomized holiday wool color (Santa style)
        int styleId = 0;         // 0..8 native material profiles
        int winterId = 0;        // 0 legacy, 1..12 seasonal mesh. Retained across release/landing.
        int hoodProp = 0;        // 1..5: promoted payload. Snow (0) is never promoted.
        bool fullHead() const {
            return hoodProp!=0 || winterId==3 || winterId==4 || winterId==9 || winterId==10;
        }
        int heldHand = -1;       // 0 = left, 1 = right
        int targetIndex = -1;    // tracked slot when flying or worn
        uint32_t wornOrder = 0;  // chronological order of successful landings

        Vec3 pos{};
        Vec3 prevPos{};
        Vec3 vel{};
        Vec3 exitVel{};
        Quat rot{0.0f, 0.0f, 0.0f, 1.0f};
        Quat prevRot{0.0f, 0.0f, 0.0f, 1.0f};
        Vec3 angVel{};
        Vec3 smoothAccel{};
        float scale = 1.0f;

        // Auto-replenish elastic pop-in & Disney magic trail/burst telemetry
        float spawnPop = 1.0f;
        float magicBurst = 0.0f; // decays 1->0 after landing starburst or replenish pop

        // Pinned local contact shared with the articulated brim.
        Vec3 pinchLocal{0.0f, 0.17f, 0.02f};
        float missedPinchSeconds = 0.0f;
        float pinchAmount = 0.0f;
        InspectionGrip grip{};
        bool returning=false;

        // Guided ballistic launch parameters
        Vec3 launchStart{};
        Vec3 boreDir{};
        bool sighted = false;
        bool awaitHead = false;
        Quat launchStartRot{0.0f, 0.0f, 0.0f, 1.0f};
        float flightTime = 0.0f;
        float flightDuration = 0.55f;
        bool useFreeTarget = false;
        Vec3 freeTargetPos{};
        Quat freeTargetRot{0.0f, 0.0f, 0.0f, 1.0f};

        // Physical wearing seat-in spring (vertical squash, brow nod, lateral roll, vertical fabric bob)
        float settleSquash = 0.0f;
        float settleSquashVel = 0.0f;
        float wearNod = 0.0f;
        float wearNodVel = 0.0f;
        float wearRoll = 0.0f;
        float wearRollVel = 0.0f;
        float crownBounceY = 0.0f;
        float crownBounceVelY = 0.0f;

        // 7-segment crown->tail->pom_pom 3-axis angular spring state (pitch X, yaw lag Y, roll/droop Z)
        float segAngleX[7]{};
        float segVelX[7]{};
        float segAngleY[7]{};
        float segVelY[7]{};
        float segAngleZ[7]{};
        float segVelZ[7]{};

        // 4 directional brim flex springs (radial/vertical deformation)
        float brimFlex[4]{};
        float brimVel[4]{};

        // Smoothed worn head pose for rock-solid head tracking
        Vec3 smoothHeadPos{};
        Quat smoothHeadRot{0.0f, 0.0f, 0.0f, 1.0f};
        float smoothHeadScale = 1.0f;
        bool hasSmoothHead = false;
        float outOfFrameTimer = 0.0f;
    };

    struct SnowballSim {
        int traySlot = -1;
        int propId = 0;
        Quat rot{};
        InspectionGrip grip{};
        float missedPinchSeconds = 0;
        bool returning = false;
        int state = SNOW_INACTIVE;
        int heldHand = -1;
        int targetIndex = -1;
        Vec3 pos{};
        Vec3 vel{};
        Vec3 targetOffset{};  // chest/shoulder offset relative to target headPos
        Vec3 impactLocalOff{};
        float radius = SNOWBALL_RADIUS;
        float flightTime = 0.0f;
        float flightDuration = 0.38f;
        float impactAge = 0.0f;
        float seed = 0.17f;
        float spawnPop = 1.0f;
        bool straightLine = false;
        Vec3 straightTarget{};
    };

    // AirHoops-inspired palm throw velocity fitter (flight.h: 16-sample 0.090s sliding window,
    // centered linear regression + quadratic acceleration residual, immune to finger-opening jitter!)
    struct PalmHistory {
        struct Sample { float t; Vec3 p; };
        Sample buf[16]{};
        int count = 0;
        float now = 0.0f;

        void clear() { count = 0; now = 0.0f; }

        void add(float dt, const Vec3& p) {
            if (dt > 0.075f || !std::isfinite(dt) || dt < 0.0f) clear();
            now += dt;
            if (count > 0) {
                const Sample& last = buf[count - 1];
                const float age = now - last.t;
                const float jump = (p - last.p).norm();
                if (jump < 0.00004f && age < 0.060f) return; // ignore duplicate HMD callbacks
                if (age > 0.078f || jump > 0.045f + age * 9.0f) clear();
            }
            int skip = 0;
            while (skip < count && (now - buf[skip].t > 0.145f || count - skip >= 16)) ++skip;
            if (skip > 0) {
                count -= skip;
                std::memmove(buf, buf + skip, static_cast<size_t>(count) * sizeof(Sample));
            }
            buf[count++] = {now, p};
        }

        Vec3 releaseVelocity() const {
            int first = 0;
            while (count - first > 6 && now - buf[first].t > 0.090f) ++first;
            const Sample* s = buf + first;
            const int n = count - first;
            if (n < 3 || now - s[n - 1].t > 0.045f || s[n - 1].t - s[0].t < 0.020f) return {};
            float mean = 0.0f, den = 0.0f;
            for (int i = 0; i < n; ++i) mean += s[i].t / static_cast<float>(n);
            Vec3 v{};
            for (int i = 0; i < n; ++i) {
                const float t = s[i].t - mean;
                den += t * t;
                v = v + (s[i].p - s[0].p) * t;
            }
            v = v * (1.0f / std::max(0.00001f, den));
            // Quadratic acceleration residual extrapolation (captures brisk whip-snap peak!)
            if (n >= 4 && s[n - 1].t - s[0].t > 0.048f) {
                float m3 = 0.0f, ss = 0.0f;
                for (int i = 0; i < n; ++i) { const float t = s[i].t - mean; m3 += t * t * t; }
                Vec3 num{};
                for (int i = 0; i < n; ++i) {
                    const float t = s[i].t - mean;
                    const float q = t * t - den / static_cast<float>(n) - t * m3 / den;
                    num = num + (s[i].p - s[0].p) * q;
                    ss += q * q;
                }
                if (ss > 1e-9f) {
                    Vec3 quad = num * (1.0f / ss);
                    Vec3 extra = quad * (2.0f * (s[n - 1].t - mean) - m3 / den);
                    const float elen = extra.norm();
                    if (elen > 1.65f) extra = extra * (1.65f / elen);
                    const float blend = std::clamp((v.norm() - 0.35f) / 0.80f, 0.0f, 1.0f);
                    v = v + extra * blend;
                }
            }
            const float spd = v.norm();
            if (spd < 0.22f) return {};
            if (spd > 8.5f) v = v * (8.5f / spd);
            return v;
        }

        // Captures brisk short-window forward flick peak along `dir` (so quick wrist tosses never get smoothed away!)
        float peakForwardSpeed(const Vec3& dir) const {
            if (count < 2) return 0.0f;
            float best = 0.0f;
            for (int i = count - 1; i >= 1; --i) {
                if (now - buf[i].t > 0.095f) break;
                for (int j = i - 1; j >= 0; --j) {
                    const float span = buf[i].t - buf[j].t;
                    if (span < 0.014f) continue;
                    if (span > 0.080f) break;
                    const float vFwd = (buf[i].p - buf[j].p).dot(dir) / span;
                    if (vFwd > best) best = vFwd;
                }
            }
            return std::min(best, 8.5f);
        }
    };

    struct SwipeSample {
        float t = -10.0f;
        float rx = 0.0f;
        float ry = 0.0f;
        bool valid = false;
    };
    static constexpr int SWIPE_HISTORY = 32;

    bool calibrated = false;
    bool hasMeasuredFloor = false;
    float floorY = 0.0f;

    Vec3 anchorPos{0.0f, 0.0f, 0.0f};
    Quat anchorRot{0.0f, 0.0f, 0.0f, 1.0f};
    float anchorYaw = 0.0f;

    Vec3 playerEye{0.0f, DEFAULT_EYE_TO_FLOOR, 0.0f};
    Vec3 playerFwd{0.0f, 0.0f, -1.0f};
    bool hasLiveHead = false;

    float clock = 0.0f;
    float accumulator = 0.0f;
    uint32_t totalSubsteps = 0;

    bool handPinching[2]{false, false};
    bool prevHandPinching[2]{false, false};
    bool handNeedUnpinch[2]{false, false};
    bool handGrasping[2]{false, false};      // 5-finger whole-hand grasp (for snowball!)
    bool handNeedOpenGrasp[2]{false, false};
    Vec3 handGraspPos[2]{};
    Vec3 handPinchPos[2]{};
    Vec3 prevHandPinchPos[2]{};
    Vec3 handPinchVel[2]{};
    Vec3 prevHandPinchVel[2]{};
    Vec3 handPinchAccel[2]{};
    Quat handPalmRot[2]{};
    bool handValid[2]{false, false};

    Vec3 lastGazeOrigin{0.0f, DEFAULT_EYE_TO_FLOOR, 0.0f};
    Vec3 lastGazeDir{0.0f, 0.0f, -1.0f};
    float lastGazeHitDist = NAN;

    TrackedPerson targets[MAX_TARGETS]{};
    float trackEpoch[MAX_TARGETS]{};
    int focusedTarget = -1;
    int focusedHat = -1;

    HatSim hats[HAT_COUNT]{};
    SnowballSim snowballs[SNOWBALL_COUNT]{};
    static constexpr int WINTER_SINGLE = 200;
    static constexpr int WINTER_PAIR = 220;
    static constexpr int WINTER_COUNT = 12;
    static constexpr int OUT_WINTER_IDS = OUT_PREFERRED_STYLE + 1;
    static_assert(HAT_COUNT * 4 <= 24 && OUT_WINTER_IDS < OUTPUT_SIZE, "Exact 24-bit integer in reserved float");
    int preferredStyle = WINTER_PAIR;
    static constexpr int PROP_COUNT = 6;
    PropRing hatRing{WINTER_COUNT}, propRing{PROP_COUNT};
    RingSwipe swipe{};
    int readyProps = 0;
    float trayReplenishTimer[TRAY_SLOTS]{-1.0f, -1.0f, -1.0f};

    uint32_t rngState = 0x2026C4A5u;
    uint32_t wornCounter = 0;
    int pendingEvent = EVT_NONE;
    int pendingEventHat = -1;
    int pendingReplenishHat = -1;
    int pendingGestureFlags = 0;

    // Right-hand bottom-left -> top-right wand-swipe gesture tracker
    SwipeSample swipeRing[SWIPE_HISTORY]{};
    int swipeHead = 0;
    float lastSwipeSampleClock = -10.0f;
    float swipeCooldown = 0.0f;
    // AirHoops-style palm motion histories for punchy snowball whip throws
    PalmHistory palmHistory[2]{};
    Vec3 handPalmPos[2]{};
    float snowballThrowCooldown = 0.0f;

    uint32_t nextRand() {
        uint32_t x = rngState ^ (totalSubsteps * 2654435761u + 0x9E3779B9u);
        x ^= x << 13;
        x ^= x >> 17;
        x ^= x << 5;
        rngState = x ? x : 0xA511E9B3u;
        return rngState;
    }

    int pickDistinctTrayColor(int excludeSlot) {
        bool used[COLOR_COUNT]{};
        for (int i = 0; i < HAT_COUNT; ++i) {
            if (hats[i].state == HAT_FLOATING || hats[i].state == HAT_HELD) {
                if (hats[i].traySlot != excludeSlot && hats[i].colorId >= 0 && hats[i].colorId < COLOR_COUNT) {
                    used[hats[i].colorId] = true;
                }
            }
        }
        int candidates[COLOR_COUNT]{};
        int n = 0;
        for (int c = 0; c < COLOR_COUNT; ++c) {
            if (!used[c]) candidates[n++] = c;
        }
        if (n == 0) return static_cast<int>(nextRand() % COLOR_COUNT);
        return candidates[nextRand() % static_cast<uint32_t>(n)];
    }

    int acquireFreeHatSlot() {
        for (int i = 0; i < HAT_COUNT; ++i) {
            if (hats[i].state == HAT_HIDDEN) return i;
        }
        // A scarce tray slot must never evict somebody's hat.
        return -1;
    }

    static bool winterPreference(int pref) {
        return (pref >= WINTER_SINGLE && pref < WINTER_SINGLE + WINTER_COUNT) ||
               (pref >= WINTER_PAIR && pref < WINTER_PAIR + WINTER_COUNT/2);
    }

    int winterFor(int slot) const {
        return 1 + hatRing.index(slot);
    }

    int pickDistinctTrayStyle(int slot) const {
        constexpr int profiles[WINTER_COUNT] = {2,3,1,3,7,6,8,1,7,4,0,8};
        const int id = winterFor(slot);
        if (id > 0) return profiles[id - 1];
        if (preferredStyle >= 0 && preferredStyle < STYLE_COUNT) return preferredStyle;
        return (slot % 2 == 1) ? STYLE_GOBLIN : STYLE_SANTA;
    }

    static void applyStyleImpulse(HatSim& h, float scale) {
        const int st = std::clamp(h.styleId, 0, STYLE_COUNT - 1);
        const HatMaterialProfile& mp = MATERIAL_PROFILES[st];
        h.settleSquashVel += 7.5f * mp.squashScale * scale;
        h.wearNodVel += (2.6f * (1.15f - 0.55f * mp.bodyRigidity)) * scale;
        h.wearRollVel += (-1.4f * (1.0f - 0.45f * mp.bodyRigidity)) * scale;
        h.crownBounceVelY += (-0.28f * mp.squashScale) * scale;
        for (int b = 0; b < 4; ++b) {
            h.brimVel[b] += 0.10f * mp.brimFlexScale * scale;
        }
        switch (st) {
            case STYLE_CAISHEN:
                // Iconic symmetric downward spring-wire bounce on rigid twin 24K gold coins + silky tassels!
                h.segVelZ[1] -= 5.6f * scale; // left +X coin dips (-Z)
                h.segVelZ[2] += 5.6f * scale; // right -X coin dips (+Z)
                h.segVelZ[3] -= 2.6f * scale; h.segVelZ[4] -= 3.8f * scale;
                h.segVelZ[5] += 2.6f * scale; h.segVelZ[6] += 3.8f * scale;
                break;
            case STYLE_FUSHEN:
                // Sweeping silk ribbons billow downward & outward; twin pearl tassels kick lightly
                h.segVelZ[1] -= 3.6f * scale; h.segVelZ[2] -= 5.2f * scale;
                h.segVelZ[3] += 3.6f * scale; h.segVelZ[4] += 5.2f * scale;
                h.segVelX[5] += 2.8f * scale; h.segVelX[6] += 2.8f * scale;
                break;
            case STYLE_GOBLIN:
                // Curled +X tail & pom-pom drape downward (-Z) on landing!
                for (int seg = 0; seg < 7; ++seg) {
                    h.segVelZ[seg] -= (3.2f + seg * 1.15f) * scale;
                    h.segVelX[seg] += (2.0f + seg * 0.60f) * scale;
                }
                break;
            case STYLE_TIGER:
                // Perky tiger ears spring bounce + weighted gold bell braids swing outward!
                h.segVelZ[1] -= 4.2f * scale;
                h.segVelZ[2] += 4.2f * scale;
                h.segVelZ[3] -= 3.2f * scale; h.segVelZ[4] -= 4.4f * scale;
                h.segVelZ[5] += 3.2f * scale; h.segVelZ[6] += 4.4f * scale;
                break;
            case STYLE_COWBOY:
                // Stiff leather crown barely budges; 5-bone lightweight side feather whips joyfully!
                for (int seg = 2; seg < 7; ++seg) {
                    h.segVelZ[seg] -= (3.8f + (seg - 2) * 1.45f) * scale;
                    h.segVelX[seg] += (2.2f + (seg - 2) * 0.85f) * scale;
                }
                break;
            case STYLE_KOI:
                // Twin organza fins flap symmetrically + upright koi crest flicks!
                h.segVelZ[1] -= 4.0f * scale; h.segVelZ[2] -= 5.4f * scale;
                h.segVelZ[3] += 4.0f * scale; h.segVelZ[4] += 5.4f * scale;
                h.segVelX[5] -= 3.5f * scale; h.segVelX[6] -= 4.8f * scale;
                break;
            case STYLE_STAR_BEANIE:
                // Cozy knit compresses; floating 3D Star Halo anchor dips and springs upward!
                for (int seg = 3; seg < 7; ++seg) {
                    h.segVelX[seg] += (2.0f + (seg - 3) * 0.7f) * scale;
                    h.segVelZ[seg] += (1.6f + (seg - 3) * 0.5f) * scale;
                }
                break;
            case STYLE_PERSIMMON:
                // Perky green stem boings + heavy solid jade bead starts slow pendulum swing!
                h.segVelX[1] += 4.2f * scale; h.segVelX[2] += 5.6f * scale;
                h.segVelX[3] += 2.2f * scale; h.segVelX[4] += 3.0f * scale;
                h.segVelZ[5] += 2.6f * scale; h.segVelZ[6] += 3.2f * scale;
                break;
            default: // STYLE_SANTA (-X tail)
                for (int seg = 0; seg < 7; ++seg) {
                    h.segVelZ[seg] += (3.2f + seg * 1.25f) * scale;
                    h.segVelX[seg] += (2.2f + seg * 0.65f) * scale;
                    h.segVelY[seg] += (-0.8f - seg * 0.35f) * scale;
                }
                break;
        }
    }

    void spawnTrayHat(int hatIdx, int slot, int colorId, int styleId, bool popAnim) {
        if (hatIdx < 0 || hatIdx >= HAT_COUNT || slot < 0 || slot >= TRAY_SLOTS) return;
        HatSim& h = hats[hatIdx];
        h = HatSim{};
        h.state = HAT_FLOATING;
        h.visible = true;
        h.traySlot = slot;
        h.colorId = ((colorId % COLOR_COUNT) + COLOR_COUNT) % COLOR_COUNT;
        h.styleId = std::clamp(styleId, 0, STYLE_COUNT - 1);
        h.winterId = winterFor(slot);
        h.pos = floatSlotWorldPos(slot);
        h.prevPos = h.pos;
        h.rot = floatSlotWorldRot(slot);
        h.prevRot = h.rot;
        h.spawnPop = popAnim ? 0.0f : 1.0f;
        h.scale = popAnim ? 0.01f : .48f*hatRing.size(slot);
        h.magicBurst = popAnim ? 0.90f : 0.0f;
        if (popAnim) {
            applyStyleImpulse(h, -0.55f);
            pendingReplenishHat = hatIdx;
        }
    }

    void reset() {
        *this = World{};
        resetHatsToFloat();
    }

    void setFloor(float y) {
        if (!std::isfinite(y)) return;
        floorY = y;
        hasMeasuredFloor = true;
        if (calibrated) {
            anchorPos.y = floorY;
        }
    }

    Vec3 floatSlotWorldPos(int slot) const {
        return hatRing.position(playerEye,playerFwd,slot,true);
    }

    Vec3 floatSnowballWorldPos(int slot=0) const {
        return propRing.position(playerEye,playerFwd,slot,false);
    }

    Quat propDisplayRot(int slot) const {
        const Vec3 towards=playerEye-floatSnowballWorldPos(slot);
        const float pitch=std::atan2(towards.y,std::hypot(towards.x,towards.z));
        return Quat::fromYaw(std::atan2(towards.x,towards.z)) *
            Quat::fromAxisAngle({1,0,0},-pitch);
    }

    bool propInUse(int id) const {
        for(const auto& b:snowballs)
            if ((b.state==SNOW_HELD || b.state==SNOW_FLYING) && b.propId==id) return true;
        return false;
    }

    int acquireFreeSnowballSlot() {
        for (int i = 0; i < SNOWBALL_COUNT; ++i) {
            if (snowballs[i].state == SNOW_INACTIVE) return i;
        }
        // Prefer recycling an impacted snowball over an active flying one
        int best = -1;
        float maxAge = -1.0f;
        for (int i = 0; i < SNOWBALL_COUNT; ++i) {
            if (snowballs[i].state == SNOW_IMPACTED && snowballs[i].impactAge > maxAge) {
                maxAge = snowballs[i].impactAge;
                best = i;
            }
        }
        return best; // Never evict an in-flight or held object.
    }

    void spawnTraySnowball(bool popAnim, int traySlot=0) {
        const int id=propRing.index(traySlot);
        if (propInUse(id)) return;
        for (const auto& b:snowballs) {
            if ((b.state==SNOW_FLOATING || b.state==SNOW_HELD) && b.traySlot==traySlot) return;
        }
        const int slot = acquireFreeSnowballSlot();
        if (slot<0) return;
        SnowballSim& sb = snowballs[slot];
        sb = SnowballSim{};
        sb.state = SNOW_FLOATING;
        sb.propId = id;
        sb.traySlot = traySlot;
        sb.rot = propDisplayRot(traySlot);
        sb.pos = floatSnowballWorldPos(traySlot);
        sb.spawnPop = popAnim ? 0.0f : 1.0f;
        sb.radius = popAnim ? 0.004f : .056f*propRing.size(traySlot);
        sb.seed = static_cast<float>(nextRand() % 10000u) / 10000.0f;
    }

    Quat floatSlotWorldRot(int slot) const {
        const int s = std::clamp(slot, 0, TRAY_SLOTS - 1);
        const Vec3 fwd = playerFwd.normalizedOr({0.0f, 0.0f, -1.0f});
        const float faceUserYaw = std::atan2(-fwd.x, -fwd.z);
        const Vec3 view=playerEye-floatSlotWorldPos(slot);
        const float idleYaw = std::atan2(view.x,view.z) - faceUserYaw +
            .048f * std::sin(clock * 0.85f + s * 1.7f);
        const float idleTilt = 0.06f * std::sin(clock * 1.3f + s * 2.1f);
        const float pitch = std::atan2(view.y-.065f,std::hypot(view.x,view.z));
        return Quat::fromYaw(faceUserYaw + idleYaw) * Quat::fromAxisAngle({1,0,0},-.48f*pitch)
            * Quat::fromAxisAngle({0.0f, 0.0f, 1.0f}, idleTilt);
    }

    void resetHatsToFloat(bool popSparkle = false) {
        for (int i = 0; i < HAT_COUNT; ++i) {
            hats[i] = HatSim{};
            hats[i].state = HAT_HIDDEN;
            hats[i].visible = false;
        }
        // Recreate only the three front hangers on each side.
        swipe=RingSwipe{};
        for (int s = 0; s < TRAY_SLOTS; ++s) {
            trayReplenishTimer[s] = -1.0f;
            if (s >= ACTIVE_TRAY_HATS) continue;
            const int style = pickDistinctTrayStyle(s);
            const int color = 0; // Keep Santa Hat classic Christmas Red!
            spawnTrayHat(s, s, color, style, popSparkle);
        }
        if (popSparkle) {
            pendingReplenishHat = -1; // keep recall event crisp while hats burst with magicBurst=0.90!
        }
        for (auto& b:snowballs) b=SnowballSim{};
        for (int s=0;s<TRAY_SLOTS;++s) spawnTraySnowball(popSparkle,s);
    }

    void setPreferredStyle(int styleArg) {
        // Nine old voice/style IDs remain valid material profiles. Their retired
        // meshes are never requested. Route each command to a current winter item.
        constexpr int legacy[STYLE_COUNT]={10,2,0,1,9,5,6,8,7};
        const int profile=styleArg>=100 ? styleArg-100 : styleArg;
        const int nextPref=winterPreference(styleArg) ? styleArg :
            (profile>=0 && profile<STYLE_COUNT ? WINTER_SINGLE+legacy[profile] : WINTER_PAIR);
        preferredStyle=nextPref;
        hatRing.reset(nextPref>=WINTER_PAIR ? 2*(nextPref-WINTER_PAIR) : nextPref-WINTER_SINGLE);
        // Preserve held and worn hats on an explicit style command.
        for (int s = 0; s < ACTIVE_TRAY_HATS; ++s) {
            int found = -1;
            for (int i = 0; i < HAT_COUNT; ++i) {
                if (hats[i].state == HAT_FLOATING && hats[i].traySlot == s) { found = i; break; }
            }
            if (found >= 0) {
                const int st = pickDistinctTrayStyle(s);
                spawnTrayHat(found, s, 0, st, true);
            }
        }
        pendingReplenishHat = -1;
        pendingEvent = EVT_STYLE_CHANGED;
        pendingEventHat = nextPref;
    }

    // Doubao voice command: "帮我改个颜色" -> randomly recolors the eye-gazed hat (or fallback) with sparkle pop!
    bool recolorHat(int requestedIdx) {
        int chosen = (requestedIdx >= 0 && requestedIdx < HAT_COUNT && hats[requestedIdx].visible)
            ? requestedIdx
            : -1;
        if (chosen < 0 && focusedHat >= 0 && focusedHat < HAT_COUNT && hats[focusedHat].visible) {
            chosen = focusedHat;
        }
        if (chosen < 0) {
            for (int i = 0; i < HAT_COUNT; ++i) {
                if (hats[i].state == HAT_HELD && hats[i].visible) { chosen = i; break; }
            }
        }
        if (chosen < 0 && focusedTarget >= 0) {
            for (int i = 0; i < HAT_COUNT; ++i) {
                if (hats[i].state == HAT_WORN && hats[i].visible && hats[i].targetIndex == focusedTarget) {
                    chosen = i;
                    break;
                }
            }
        }
        if (chosen < 0) {
            for (int i = 0; i < HAT_COUNT; ++i) {
                if (hats[i].state == HAT_WORN && hats[i].visible) { chosen = i; break; }
            }
        }
        if (chosen < 0) {
            for (int i = 0; i < HAT_COUNT; ++i) {
                if (hats[i].state == HAT_FLOATING && hats[i].visible) { chosen = i; break; }
            }
        }
        if (chosen < 0) return false;

        HatSim& h = hats[chosen];
        const int oldCol = ((h.colorId % COLOR_COUNT) + COLOR_COUNT) % COLOR_COUNT;
        const int step = 1 + static_cast<int>(nextRand() % static_cast<uint32_t>(COLOR_COUNT - 1));
        h.colorId = (oldCol + step) % COLOR_COUNT;
        h.magicBurst = 1.0f;
        // Lively magical color-swap bounce on crown & pom-pom!
        h.settleSquashVel = -6.8f;
        h.wearRollVel += 2.2f;
        for (int s = 0; s < 7; ++s) {
            h.segVelZ[s] -= 1.8f + 0.55f * s;
            h.segVelY[s] += 1.4f + 0.35f * s;
        }
        pendingEvent = EVT_RECOLORED;
        pendingEventHat = chosen;
        return true;
    }

    // A reservation begins on launch. Short occlusions keep the same owner.
    bool reserved(int target, int except = -1) const {
        for (int i = 0; i < HAT_COUNT; ++i) {
            const auto& h = hats[i];
            if (i == except || (h.state != HAT_WORN && h.state != HAT_FLYING)) continue;
            if (!h.useFreeTarget && h.targetIndex == target) return true;
            if (h.useFreeTarget && (h.freeTargetPos - targets[target].headPos).normSq() < .20f*.20f) return true;
        }
        return false;
    }

    // Only undressed people participate in a sweep.
    int dressAllTargetsInView() {
        const Vec3 fwd = playerFwd.normalizedOr({0.0f, 0.0f, -1.0f});
        const Vec3 right = Vec3{0.0f, 1.0f, 0.0f}.cross(Vec3{-fwd.x, 0.0f, -fwd.z}).normalizedOr({1.0f, 0.0f, 0.0f});

        int visibleTargets[MAX_TARGETS]{};
        float targetX[MAX_TARGETS]{};
        int nTargets = 0;
        for (int t = 0; t < MAX_TARGETS; ++t) {
            if (targets[t].valid && targets[t].inFrame && !reserved(t)) {
                visibleTargets[nTargets] = t;
                targetX[nTargets] = (targets[t].headPos - playerEye).dot(right);
                nTargets++;
            }
        }
        if (nTargets == 0) return 0;

        // Sort targets left-to-right across player's view so hats sweep out in a gorgeous Disney wave!
        for (int a = 0; a < nTargets; ++a) {
            for (int b = a + 1; b < nTargets; ++b) {
                if (targetX[b] < targetX[a]) {
                    std::swap(targetX[a], targetX[b]);
                    std::swap(visibleTargets[a], visibleTargets[b]);
                }
            }
        }

        int launched = 0;
        for (int k = 0; k < nTargets; ++k) {
            const int ti = visibleTargets[k];
            // Pick a free hat from pool first (keeping tray full), or fallback to a floating tray hat
            int hatIdx = -1;
            for (int i = 0; i < HAT_COUNT; ++i) {
                if (hats[i].state == HAT_HIDDEN) { hatIdx = i; break; }
            }
            if (hatIdx < 0) {
                for (int i = 0; i < HAT_COUNT; ++i) {
                    if (hats[i].state == HAT_FLOATING) { hatIdx = i; break; }
                }
            }
            if (hatIdx < 0) break;

            const int chosenColor = 0;
            const int chosenStyle = pickDistinctTrayStyle(k);


            HatSim& h = hats[hatIdx];
            const int oldSlot = h.traySlot;
            if (oldSlot >= 0 && oldSlot < TRAY_SLOTS) {
                trayReplenishTimer[oldSlot] = 0.36f;
            }
            h = HatSim{};
            h.colorId = chosenColor;
            h.styleId = chosenStyle;
            h.winterId = winterFor(k);
            h.traySlot = -1;
            // Launch from a sweeping bottom-left -> top-right wand arc near the player's right hand!
            const float sweepFrac = (nTargets == 1) ? 0.5f : (static_cast<float>(k) / static_cast<float>(nTargets - 1));
            const Vec3 wandOrigin = handValid[1]
                ? (handPinchPos[1] + right * ((sweepFrac - 0.5f) * 0.24f) + Vec3{0.0f, (sweepFrac - 0.5f) * 0.14f, 0.0f})
                : (playerEye + fwd * 0.55f + right * (-0.28f + sweepFrac * 0.56f) + Vec3{0.0f, -0.22f + sweepFrac * 0.28f, 0.0f});
            h.pos = wandOrigin;
            h.prevPos = wandOrigin;
            h.rot = floatSlotWorldRot(k % TRAY_SLOTS);
            h.prevRot = h.rot;
            h.scale = 0.72f;
            h.state = HAT_FLYING;
            h.visible = true;
            h.targetIndex = ti;
            h.boreDir = {};
            h.launchStart = wandOrigin;
            h.launchStartRot = h.rot;
            h.flightTime = 0.0f;
            h.magicBurst = 1.0f;
            const float dist = (targets[ti].headPos - wandOrigin).norm();
            // Stagger flight duration slightly left-to-right for a lush cascading magic wave!
            h.flightDuration = std::clamp(0.44f + dist * 0.14f + k * 0.10f, 0.44f, 0.92f);
            launched++;
        }

        if (launched > 0) {
            pendingEvent = EVT_SWIPE_ALL;
            pendingEventHat = -1;
            pendingGestureFlags |= 1;
            swipeCooldown = 1.15f;
        }
        return launched;
    }

    static float smoothRamp(float t) {
        const float x = std::clamp(t, 0.0f, 1.0f);
        return x * x * (3.0f - 2.0f * x);
    }

    // AirHoops-inspired snowball punch boost (shotIntent.h ramp + tanh, tuned for crisp high-impact snowball arc!)
    Vec3 solveSnowballVelocity(const Vec3& startPos, const Vec3& rawHandVel, int targetIdx, float& outDuration) const {
        const Vec3 fwd = playerFwd.normalizedOr({0.0f, 0.0f, -1.0f});
        const float rawSpd = rawHandVel.norm();
        // Snowball punch speed curve: brisk arm toss whips out at 8.4..13.6 m/s with unmistakable athletic arc!
        float punchSpeed = 8.4f;
        if (rawSpd > 0.35f) {
            const float gain = 2.25f + 0.75f * smoothRamp((rawSpd - 1.10f) / 2.60f);
            float driven = rawSpd * gain;
            if (driven > 10.6f) {
                driven = 10.6f + 3.2f * std::tanh((driven - 10.6f) * 0.55f / 3.2f);
            }
            punchSpeed = std::clamp(driven, 8.2f, 13.8f);
        }

        if (targetIdx >= 0 && targetIdx < MAX_TARGETS && targets[targetIdx].valid && targets[targetIdx].inFrame) {
            const TrackedPerson& tp = targets[targetIdx];
            const Vec3 toAim = (tp.headPos + Vec3{0.0f, -0.34f * tp.headScale, 0.09f * tp.headScale}) - startPos;
            const float dist = std::max(0.35f, toAim.norm());
            // Crisp athletic snowball parabola: consistent ~8.4+ m/s speed across close (0.14s) and distant 5.5m (0.66s)!
            outDuration = std::clamp(dist / punchSpeed, 0.14f, 0.82f);
            const float T = outDuration;
            Vec3 exactBallistic{
                toAim.x / T,
                (toAim.y + 0.5f * SNOWBALL_GRAVITY * T * T) / T,
                toAim.z / T
            };
            // Preserve subtle lateral hand-whip flavor (like AirHoops align()) without missing the torso!
            if (rawSpd > 0.65f) {
                const Vec3 handDir = rawHandVel * (1.0f / rawSpd);
                const Vec3 exactDir = exactBallistic.normalizedOr(fwd);
                if (handDir.dot(exactDir) > 0.55f) {
                    const Vec3 blended = Vec3::lerp(exactBallistic, handDir * exactBallistic.norm(), 0.14f);
                    return blended;
                }
            }
            return exactBallistic;
        }

        // Free-throw snowball along player's whip direction (or forward gaze) with crisp punchy arc
        Vec3 dir = (rawSpd > 0.65f) ? (rawHandVel * (1.0f / rawSpd)) : fwd;
        if (dir.y < 0.06f && rawSpd <= 0.65f) dir = (dir + Vec3{0.0f, 0.14f, 0.0f}).normalizedOr(fwd);
        outDuration = 0.56f;
        return dir * punchSpeed;
    }

    void returnProp(SnowballSim& b) {
        b.state = SNOW_FLOATING;
        b.heldHand = -1;
        b.targetIndex = -1;
        b.returning = true;
        b.missedPinchSeconds = 0;
    }

    void releaseHeldSnowball(int slot, int handSide, float flickFwdSpeed = 0.0f) {
        if (slot < 0 || slot >= SNOWBALL_COUNT) return;
        SnowballSim& sb = snowballs[slot];
        if (sb.propId>0) {
            int index=launchHood(sb.propId,focusedTarget,sb.pos,sb.rot,sb.radius/.059f,nullptr);
            if(index>=0) sb=SnowballSim{};
            else returnProp(sb);
            return;
        }
        sb.heldHand = -1;
        sb.traySlot=-1;
        const Vec3 rawHandVel = (handSide >= 0 && handSide <= 1) ? palmHistory[handSide].releaseVelocity() : Vec3{};
        const Vec3 gazeDir = lastGazeDir.normalizedOr(playerFwd);
        const float fwdBoost = std::max(flickFwdSpeed, std::max(0.0f, rawHandVel.dot(gazeDir)));
        const float straightSpeed = std::clamp(10.2f + fwdBoost * 1.45f, 10.2f, 15.5f);

        int ti = focusedTarget;
        sb.targetIndex = ti;
        sb.straightLine = true;

        Vec3 aimPoint{};
        if (ti >= 0 && ti < MAX_TARGETS && targets[ti].valid && targets[ti].inFrame) {
            const TrackedPerson& tp = targets[ti];
            const float ox = (static_cast<float>(nextRand() % 1000u) / 1000.0f - 0.5f) * 0.10f * tp.headScale;
            const float oy = -(0.22f + (static_cast<float>(nextRand() % 1000u) / 1000.0f) * 0.08f) * tp.headScale;
            sb.targetOffset = {ox, oy, 0.08f * tp.headScale};
            aimPoint = tp.headPos + sb.targetOffset;
        } else {
            sb.targetOffset = {};
            const float hitDist = (std::isfinite(lastGazeHitDist) && lastGazeHitDist >= 0.45f && lastGazeHitDist <= 7.50f)
                ? lastGazeHitDist
                : 2.35f;
            aimPoint = lastGazeOrigin + gazeDir * hitDist;
        }

        sb.straightTarget = aimPoint;
        const Vec3 toAim = aimPoint - sb.pos;
        const float dist = std::max(0.25f, toAim.norm());
        sb.vel = toAim * (straightSpeed / dist);
        sb.flightDuration = std::clamp(dist / straightSpeed, 0.08f, 0.85f);
        sb.flightTime = 0.0f;
        sb.state = SNOW_FLYING;
        pendingEvent = EVT_SNOWBALL_THROWN;
        pendingEventHat = slot;
        snowballThrowCooldown = 0.24f;
    }

    // Procedural Snowball Throw: straight-line shot directly along eye-gaze ray to hit & shatter real MR target!
    int throwSnowball(int requestedTarget, int handSide = 1) {
        int ti = (requestedTarget >= 0 && requestedTarget < MAX_TARGETS &&
                  targets[requestedTarget].valid && targets[requestedTarget].inFrame)
            ? requestedTarget
            : -1;
        if (ti < 0 && focusedTarget >= 0 && focusedTarget < MAX_TARGETS &&
            targets[focusedTarget].valid && targets[focusedTarget].inFrame) {
            ti = focusedTarget;
        }

        // Prefer launching the visible floating tray snowball so the throw visibly originates from the tray!
        int slot = -1;
        for (int i = 0; i < SNOWBALL_COUNT; ++i) {
            if (snowballs[i].state == SNOW_FLOATING && snowballs[i].propId==0) { slot = i; break; }
        }
        const bool fromTray = (slot >= 0);
        const Vec3 startPos = fromTray
            ? snowballs[slot].pos
            : ((handSide >= 0 && handSide <= 1 && handValid[handSide])
                ? handGraspPos[handSide]
                : floatSnowballWorldPos());
        if (slot < 0) {
            if (propInUse(0)) return -1;
            slot = acquireFreeSnowballSlot();
            if (slot<0) return -1;
        }
        SnowballSim& sb = snowballs[slot];
        sb = SnowballSim{};
        sb.state = SNOW_FLYING;
        sb.heldHand = -1;
        sb.targetIndex = ti;
        sb.pos = startPos;
        sb.radius = SNOWBALL_RADIUS;
        sb.seed = static_cast<float>(nextRand() % 10000u) / 10000.0f;
        sb.straightLine = true;


        const Vec3 gazeDir = lastGazeDir.normalizedOr(playerFwd);
        const float straightSpeed = 11.8f;
        Vec3 aimPoint{};
        if (ti >= 0) {
            const TrackedPerson& tp = targets[ti];
            const float ox = (static_cast<float>(nextRand() % 1000u) / 1000.0f - 0.5f) * 0.10f * tp.headScale;
            const float oy = -(0.22f + (static_cast<float>(nextRand() % 1000u) / 1000.0f) * 0.08f) * tp.headScale;
            sb.targetOffset = {ox, oy, 0.08f * tp.headScale};
            aimPoint = tp.headPos + sb.targetOffset;
        } else {
            sb.targetOffset = {};
            const float hitDist = (std::isfinite(lastGazeHitDist) && lastGazeHitDist >= 0.45f && lastGazeHitDist <= 7.50f)
                ? lastGazeHitDist
                : 2.35f;
            aimPoint = lastGazeOrigin + gazeDir * hitDist;
        }

        sb.straightTarget = aimPoint;
        const Vec3 toAim = aimPoint - startPos;
        const float dist = std::max(0.25f, toAim.norm());
        sb.vel = toAim * (straightSpeed / dist);
        sb.flightDuration = std::clamp(dist / straightSpeed, 0.08f, 0.85f);
        pendingEvent = EVT_SNOWBALL_THROWN;
        pendingEventHat = slot;
        snowballThrowCooldown = 0.24f;
        return slot;
    }

    void stepSnowballs(float dt) {
        for (int i = 0; i < SNOWBALL_COUNT; ++i) {
            SnowballSim& sb = snowballs[i];
            if (sb.state == SNOW_INACTIVE) continue;
            if (sb.state == SNOW_FLOATING) {
                const int slot = sb.traySlot;
                const Vec3 goalPos = floatSnowballWorldPos(slot);
                const float follow = sb.returning ? ALPHA_16 : 1.f;
                sb.pos = Vec3::lerp(sb.pos, goalPos, follow);
                sb.rot = Quat::nlerp(sb.rot,propDisplayRot(slot),follow);
                if ((sb.pos-goalPos).normSq() < .00001f) sb.returning=false;
                sb.spawnPop = std::min(1.f, sb.spawnPop + dt*3.8f);
                const float pop = sb.spawnPop*sb.spawnPop*(3.f-2.f*sb.spawnPop);
                sb.radius += (.056f*propRing.size(slot)*pop - sb.radius)*follow;
                continue;
            }
            if (sb.state == SNOW_HELD) {
                const int side = sb.heldHand;
                if (side >= 0 && side <= 1 && handValid[side]) {
                    sb.radius += (.072f-sb.radius)*ALPHA_12;
                    sb.rot = sb.grip.orientation(handPalmRot[side]);
                    sb.pos = sb.grip.origin(handPinchPos[side],sb.rot,sb.radius);
                }
                continue;
            }
            if (sb.state == SNOW_FLYING) {
                sb.flightTime += dt;
                sb.rot = (Quat::fromAxisAngle({.6f,.8f,0},dt*12.f)*sb.rot).normalized();
                if (!sb.straightLine) {
                    sb.vel.y -= SNOWBALL_GRAVITY * dt;
                }
                sb.pos = sb.pos + sb.vel * dt;

                bool hit = false;
                if (sb.targetIndex >= 0 && sb.targetIndex < MAX_TARGETS &&
                    targets[sb.targetIndex].valid && targets[sb.targetIndex].inFrame) {
                    const Vec3 goal = targets[sb.targetIndex].headPos + sb.targetOffset;
                    const float rem = std::max(0.015f, sb.flightDuration - sb.flightTime);
                    const Vec3 neededV = sb.straightLine
                        ? Vec3{(goal.x - sb.pos.x) / rem, (goal.y - sb.pos.y) / rem, (goal.z - sb.pos.z) / rem}
                        : Vec3{(goal.x - sb.pos.x) / rem, (goal.y - sb.pos.y + 0.5f * SNOWBALL_GRAVITY * rem * rem) / rem, (goal.z - sb.pos.z) / rem};
                    sb.vel = Vec3::lerp(sb.vel, neededV, ALPHA_16);
                    if (sb.flightTime >= sb.flightDuration || (sb.pos - goal).norm() < 0.11f) {
                        sb.pos = goal;
                        sb.impactLocalOff = sb.targetOffset;
                        hit = true;
                    }
                } else if (sb.straightLine) {
                    // Straight-line eye-gaze flight onto real MR surface/target!
                    if (sb.flightTime >= sb.flightDuration || (sb.pos - sb.straightTarget).norm() < 0.10f || sb.pos.y <= floorY + 0.06f) {
                        if (sb.pos.y > floorY + 0.06f) sb.pos = sb.straightTarget;
                        hit = true;
                    }
                } else if (sb.flightTime >= sb.flightDuration || sb.pos.y <= floorY + 0.08f) {
                    hit = true;
                }

                if (hit) {
                    sb.state = SNOW_IMPACTED;
                    sb.impactAge = 0.0f;
                    pendingEvent = EVT_SNOWBALL_HIT;
                    pendingEventHat = i;
                    pendingGestureFlags |= 2;
                }
            } else if (sb.state == SNOW_IMPACTED) {
                sb.impactAge += dt;
                // Brief wet-snow adhesion creep on the person's coat (SnowMotion.h Creep + Drop!)
                if (sb.impactAge < 0.34f && sb.targetIndex >= 0 && sb.targetIndex < MAX_TARGETS &&
                    targets[sb.targetIndex].valid && targets[sb.targetIndex].inFrame) {
                    const Vec3 bodyPt = targets[sb.targetIndex].headPos + sb.impactLocalOff;
                    sb.pos = Vec3::lerp(sb.pos, bodyPt, ALPHA_22);
                }
                if (sb.impactAge >= 2.5f) {
                    sb.state = SNOW_INACTIVE;
                }
            }
        }
    }

    // Optional render extension. Leave the simulation's legacy 664-float
    // prefix intact for predictors, replays and lower-level grip tests.
    static constexpr int DISPLAY_SIZE = OUTPUT_SIZE + (WINTER_COUNT+PROP_COUNT)*8;
    void writeDisplay(float* out) const {
        for(int i=0;i<WINTER_COUNT+PROP_COUNT;++i) {
            bool left=i<WINTER_COUNT;
            const auto& ring=left?hatRing:propRing;
            const int id=left?i:i-WINTER_COUNT;
            const int slot=((id-ring.first)%TRAY_SLOTS+TRAY_SLOTS)%TRAY_SLOTS;
            const auto entry=ring.sample(float(id-ring.first)-ring.phase());
            const Vec3 p=PropRing::at(playerEye,playerFwd,entry,left);
            const Vec3 v=playerEye-p;
            const float yaw=std::atan2(v.x,v.z);
            const float pitch=std::atan2(v.y-(left?.065f:0.f),std::hypot(v.x,v.z));
            const Quat rot=left? (Quat::fromYaw(yaw+.048f*std::sin(clock*.85f+slot*1.7f))*
                Quat::fromAxisAngle({1,0,0},-.48f*pitch)*
                Quat::fromAxisAngle({0,0,1},.06f*std::sin(clock*1.3f+slot*2.1f))) :
                (Quat::fromYaw(yaw)*Quat::fromAxisAngle({1,0,0},-pitch));
            float* q=out+OUTPUT_SIZE+i*8;
            q[0]=p.x; q[1]=p.y; q[2]=p.z;
            q[3]=rot.x; q[4]=rot.y; q[5]=rot.z; q[6]=rot.w;
            q[7]=entry.size*(left?.48f:.056f/(id==0?.0504f:.059f));
        }
    }

    void updateRings(float dt) {
        const int stroke=swipe.update(dt,handValid[0],handGraspPos[0],playerEye,playerFwd);
        if (stroke<0) hatRing.nudge(stroke==-1 ? -1 : 1);
        const bool wasMoving=hatRing.direction!=0;
        if (stroke>0) propRing.nudge(stroke==1 ? -1 : 1);
        hatRing.step(dt);
        if (wasMoving && !hatRing.direction) preferredStyle=WINTER_SINGLE+hatRing.index(hatRing.detent%3);
        propRing.step(dt);
        for (int i=0;i<HAT_COUNT;++i) {
            auto& h=hats[i];
            const int slot=h.traySlot;
            if (h.state!=HAT_FLOATING || slot<0) continue;
            if (h.winterId!=winterFor(slot))
                spawnTrayHat(i,slot,0,pickDistinctTrayStyle(slot),false);
        }
        for (auto& b:snowballs) {
            if (b.state!=SNOW_FLOATING) continue;
            const int id=propRing.index(b.traySlot);
            if (propInUse(id)) { b.state=SNOW_INACTIVE; continue; }
            if (b.propId!=id) {
                b.propId=id;
                b.returning=false;
                b.spawnPop=1;
                b.pos=floatSnowballWorldPos(b.traySlot);
                b.rot=propDisplayRot(b.traySlot);
                b.radius=.056f*propRing.size(b.traySlot);
            }
        }
    }

    void updateTrayReplenish(float dt) {
        for (int s = 0; s < ACTIVE_TRAY_HATS; ++s) {
            bool occupied = false;
            for (int i = 0; i < HAT_COUNT; ++i) {
                if ((hats[i].state == HAT_FLOATING || hats[i].state == HAT_HELD) && hats[i].traySlot == s) {
                    occupied = true;
                    break;
                }
            }
            if (occupied) {
                trayReplenishTimer[s] = -1.0f;
            } else {
                if (trayReplenishTimer[s] < 0.0f) {
                    trayReplenishTimer[s] = 0.36f; // brief beat after launch, then magic replenish!
                } else {
                    trayReplenishTimer[s] -= dt;
                    if (trayReplenishTimer[s] <= 0.0f) {
                        const int freeIdx = acquireFreeHatSlot();
                        if (freeIdx >= 0) {
                            const int st = pickDistinctTrayStyle(s);
                            spawnTrayHat(freeIdx, s, 0, st, true);
                        }
                        trayReplenishTimer[s] = -1.0f;
                    }
                }
            }
        }

        for(int s=0;s<TRAY_SLOTS;++s) spawnTraySnowball(true,s);
    }

    void placeAnchor(const Vec3& headPos, const Vec3& forwardXZ, int eventCode) {
        Vec3 dir{forwardXZ.x, 0.0f, forwardXZ.z};
        dir = dir.normalizedOr({0.0f, 0.0f, -1.0f});
        playerEye = headPos;
        playerFwd = dir;

        if (!hasMeasuredFloor) {
            floorY = headPos.y - DEFAULT_EYE_TO_FLOOR;
        }
        anchorPos = {headPos.x, floorY, headPos.z};
        anchorYaw = std::atan2(-dir.x, -dir.z);
        anchorRot = Quat::fromYaw(anchorYaw);
        calibrated = true;
        // PICO can recenter while the headset is sitting still. Only initial
        // seeding and explicit recall may rebuild the inventory. Recenter the
        // hangers and reseed follow dynamics without changing any ownership.
        if (eventCode == EVT_RECENTERED) {
            swipe = RingSwipe{};
            for (auto& h : hats) {
                if (h.state == HAT_FLOATING && h.traySlot >= 0 && h.traySlot < TRAY_SLOTS) {
                    h.pos = h.prevPos = floatSlotWorldPos(h.traySlot);
                    h.rot = h.prevRot = floatSlotWorldRot(h.traySlot);
                } else if (h.state == HAT_WORN && !h.useFreeTarget) {
                    h.hasSmoothHead = false;
                    h.exitVel = {};
                }
            }
        } else {
            resetHatsToFloat();
        }
        pendingEvent = eventCode;
        pendingEventHat = -1;
    }

    void seed(float hx, float hy, float hz, float fx, float fy, float fz) {
        (void)fy;
        if (calibrated) return;
        placeAnchor({hx, hy, hz}, {fx, 0.0f, fz}, EVT_ANCHORED);
    }

    void recenter(float hx, float hy, float hz, float fx, float fz) {
        placeAnchor({hx, hy, hz}, {fx, 0.0f, fz}, EVT_RECENTERED);
    }

    void launchHatToTarget(int hatIdx, int tgtIdx, bool allowGazeFreeThrow = false, const Vec3* bore = nullptr) {
        if (hatIdx < 0 || hatIdx >= HAT_COUNT) return;
        HatSim& h = hats[hatIdx];
        if (h.state != HAT_HELD && h.state != HAT_FLOATING) return;
        h.boreDir = {};
        h.sighted = false;
        h.awaitHead = false;
        h.outOfFrameTimer = 0.f;
        h.heldHand = -1;
        h.pinchAmount = 0.0f;

        if (tgtIdx >= 0 && tgtIdx < MAX_TARGETS && targets[tgtIdx].valid && targets[tgtIdx].inFrame) {
            if (!bore && reserved(tgtIdx,hatIdx)) {
                launchHatToTarget(hatIdx,-1,false);
                return;
            }
            // Detach from tray slot so updateTrayReplenish() spawns a replacement hat!
            const int oldSlot = h.traySlot;
            h.traySlot = -1;
            if (oldSlot >= 0 && oldSlot < ACTIVE_TRAY_HATS) {
                trayReplenishTimer[oldSlot] = 0.36f;
            }
            h.useFreeTarget = false;
            h.state = HAT_FLYING;
            h.visible = true;
            h.targetIndex = tgtIdx;
            h.launchStart = h.pos;
            h.launchStartRot = h.rot;
            h.flightTime = 0.0f;
            h.magicBurst = 1.0f;
            const float dist = (targets[tgtIdx].headPos - h.pos).norm();
            h.flightDuration = std::clamp(0.42f + dist * 0.16f, 0.46f, 0.80f);
            pendingEvent = EVT_LAUNCHED;
            pendingEventHat = hatIdx;
        } else if (allowGazeFreeThrow) {
            // Real-world MR gaze head throw: fly along eye gaze to the looked-at person's head in passthrough space!
            const Vec3 rayOrigin = bore ? bore[0] : lastGazeOrigin;
            const Vec3 gazeDir = bore ? bore[1] : lastGazeDir.normalizedOr(playerFwd);
            const float gazeDist = bore ? 2.35f : (std::isfinite(lastGazeHitDist) && lastGazeHitDist >= 0.85f && lastGazeHitDist <= 3.60f)
                ? lastGazeHitDist
                : 1.85f;
            Vec3 landPos = rayOrigin + gazeDir * gazeDist;
            landPos.y = std::max(floorY + 0.55f, landPos.y);
            const Vec3 toPlayer{playerEye.x - landPos.x, 0.0f, playerEye.z - landPos.z};
            const float yaw = (toPlayer.normSq() > 1e-4f) ? std::atan2(toPlayer.x, toPlayer.z) : anchorYaw;

            // A missed ray may pass close to the current wearer. Never delete that hat.
            for (int other = 0; other < HAT_COUNT; ++other) {
                const auto& existing = hats[other];
                if (existing.state != HAT_WORN && existing.state != HAT_FLYING) continue;
                const int t = existing.targetIndex;
                const auto& p = existing.useFreeTarget ? existing.freeTargetPos :
                    (t >= 0 && t < MAX_TARGETS ? targets[t].headPos : existing.pos);
                const Vec3 delta = p - rayOrigin;
                const float along = delta.dot(gazeDir);
                if (bore) continue;
                if ((p-landPos).normSq() < .22f*.22f ||
                    (along > .25f && (delta-gazeDir*along).normSq() < .16f*.16f)) {
                    launchHatToTarget(hatIdx,-1,false);
                    return;
                }
            }
            const int oldSlot = h.traySlot;
            h.traySlot = -1;
            if (oldSlot >= 0 && oldSlot < ACTIVE_TRAY_HATS) {
                trayReplenishTimer[oldSlot] = 0.36f;
            }
            h.useFreeTarget = true;
            h.freeTargetPos = landPos;
            h.freeTargetRot = Quat::fromYaw(yaw);
            h.state = HAT_FLYING;
            h.visible = true;
            h.targetIndex = -1;
            h.launchStart = h.pos;
            h.launchStartRot = h.rot;
            h.flightTime = 0.0f;
            h.magicBurst = 1.0f;
            const float dist = (landPos - h.pos).norm();
            h.flightDuration = std::clamp(0.40f + dist * 0.15f, 0.44f, 0.78f);
            pendingEvent = EVT_LAUNCHED;
            pendingEventHat = hatIdx;
        } else {
            h.returning=true;
            h.useFreeTarget = false;
            h.state = HAT_FLOATING;
            h.targetIndex = -1;
            h.visible = true;
        }
    }

    int boreTarget(bool hat, const Vec3& origin, const Vec3& dir) const {
        int target=-1;
        float best=1e6f;
        for(int j=0;j<MAX_TARGETS;++j){
            const auto& tp=targets[j];
            if(!tp.valid || !tp.inFrame)continue;
            const Vec3 delta=tp.headPos+Vec3{0.f,hat?-.095f:-.20f,0.f}*tp.headScale-origin;
            const float depth=delta.dot(dir);
            if(depth<.09f || depth>7.5f)continue;
            const float miss=(delta-dir*depth).norm();
            const float limit=(hat ? .18f : .245f)*tp.headScale + std::min(.68f,(hat ? .39f : .13f)*depth);
            const float score=miss/(depth+.28f)+.035f*depth;
            if(miss<=limit && score<best){best=score;target=j;}
        }
        return target;
    }

    // A late first exposure may resolve a shot only on the original beam,
    // ahead of the projectile and no farther than the unobstructed endpoint.
    // Explicit misses, occluded locks and previously selected identities never enter here.
    int lateReceiver(const HatSim& h) const {
        const float front=(h.pos-h.launchStart).dot(h.boreDir);
        const float limit=(h.freeTargetPos-h.launchStart).dot(h.boreDir);
        float best=1e6f;
        int found=-1;
        for(int i=0;i<MAX_TARGETS;++i) {
            const auto& p=targets[i];
            if(!p.valid || !p.inFrame || incoming(i))continue;
            const Vec3 delta=p.headPos-Vec3{0.f,.09f*p.headScale,0.f}-h.launchStart;
            const float depth=delta.dot(h.boreDir);
            if(!(depth>=std::max(.14f,front+.04f) && depth<=limit))continue;
            const float off=(delta-h.boreDir*depth).norm();
            const float width=std::min(.38f*depth,.139f*p.headScale+.042f*depth);
            if(off<=width && depth+off<best) {
                best=depth+off;
                found=i;
            }
        }
        return found;
    }

    static void burstHat(HatSim& h) {
        // Short dismiss only. Never award a wish or replace a wearer on loss.
        h.state=HAT_BURST;
        h.visible=true;
        h.flightTime=0;
        h.useFreeTarget=false;
        h.targetIndex=-1;
        h.traySlot=-1;
        h.scale=1;
        h.vel={};
    }

    bool incoming(int target) const {
        for (const auto& h : hats)
            if (h.state == HAT_FLYING && !h.useFreeTarget && h.targetIndex == target) return true;
        return false;
    }

    // Transfer the model into the wearer pool at release, leaving the four
    // projectile channels available for the rack. Never evict a held or worn hat.
    int launchHood(int id, int target, Vec3 origin, Quat rotation, float scale, const Vec3* ray) {
        if(id<1 || id>=PROP_COUNT || (target>=0 &&
           (target>=MAX_TARGETS || (ray ? incoming(target) : reserved(target))))) return -1;
        int idx=acquireFreeHatSlot();
        if(idx<0) for(int j=HAT_COUNT-1;j>=0;--j) {
            if(hats[j].state==HAT_FLOATING) { idx=j; break; }
        }
        if(idx<0)return -1;
        const HatSim previous=hats[idx];
        auto& h=hats[idx];
        h=HatSim{};
        h.state=HAT_HELD;
        h.hoodProp=id;
        h.traySlot=previous.traySlot;
        h.pos=h.prevPos=origin;
        h.rot=h.prevRot=rotation;
        h.scale=scale;
        launchHatToTarget(idx,target,true,ray);
        if(h.state!=HAT_FLYING){ h=previous;return -1; }
        return idx;
    }

    // The player may look down at the button. Only the metal lip and barrel axis
    // select a receiver. Small lateral tolerance, nearest face wins occlusion.
    void fireBore(bool hat, int slot, const float* ray, int key=-1, float selection=0,
                  float epoch=0, float range=0) {
        for (int k=0;k<6;++k) if (!std::isfinite(ray[k])) return;
        const Vec3 origin{ray[0],ray[1],ray[2]};
        const Vec3 raw{ray[3],ray[4],ray[5]};
        if (raw.normSq()<.5f || raw.normSq()>1.5f) return;
        const Vec3 dir=raw.normalizedOr({0.f,0.f,-1.f});
        if (!hat && (slot<0 || slot>=SNOWBALL_COUNT || snowballs[slot].state!=SNOW_FLOATING)) return;
        if (hat && (slot<0 || slot>=HAT_COUNT || hats[slot].state!=HAT_FLOATING)) return;
        const int prop=hat ? 0 : (key<0 ? snowballs[slot].propId : key-WINTER_COUNT);
        // The displayed beam already solved this shot. Never silently re-pick an
        // adjacent wearer or turn an explicit miss into a hit after emission.
        const bool sighted=selection!=0.f;
        int target=-1;
        if (!sighted) target=boreTarget(hat || prop>0,origin,dir);
        else {
            if (!std::isfinite(selection) || !(range>=.05f && range<=7.5f)) return;
            if (selection==AWAIT_HEAD) {
                if (!hat && prop<=0) return; // snow never homes
            } else if (selection!=-1.f) {
                if (selection<1.f || selection>MAX_TARGETS || selection!=std::floor(selection)) return;
                target=static_cast<int>(selection)-1;
                const auto& tp=targets[target];
                if (!tp.valid || !tp.inFrame || trackEpoch[target]!=epoch) return;
                Vec3 contact=tp.headPos;
                if (!hat && prop==0) contact.y-=.11f*tp.headScale;
                // Reject stale or malformed commands instead of bending away from the dot.
                if (!((contact-(origin+dir*range)).normSq() <= .002f*.002f)) return;
            }
        }
        if(hat || prop>0){
            // An explicit miss flies to the beam endpoint and dissipates.
            // Keep it sighted so flight cannot latch onto an unrelated head.
            const Vec3 line[]{origin,dir};
            if (prop>0) {
                slot=launchHood(prop,target,origin,Quat::fromYaw(std::atan2(-dir.x,-dir.z)),1.f,line);
                if(slot<0)return;
            } else {
                auto& source=hats[slot];
                const int winter=key<0 ? source.winterId : key+1;
                if(target>=0 && incoming(target))return;
                source.hoodProp=0;
                source.winterId=winter;
                launchHatToTarget(slot,target,true,line);
            }
            auto& h=hats[slot];
            if(h.state!=HAT_FLYING)return;
            h.pos=h.launchStart=origin;
            h.boreDir=dir;
            h.sighted=sighted;
            h.awaitHead=selection==AWAIT_HEAD;
            if(sighted && target<0) h.freeTargetPos=origin+dir*range;
            const auto goal=target>=0 ? targets[target].headPos : h.freeTargetPos;
            h.flightDuration=std::clamp(.31f+(goal-origin).norm()*.155f,.38f,.80f);
        }else{
            auto& sb=snowballs[slot];
            sb=SnowballSim{};
            sb.state=SNOW_FLYING;
            sb.heldHand=-1;sb.propId=prop;
            sb.targetIndex=target;
            sb.pos=origin;
            sb.radius=SNOWBALL_RADIUS;
            sb.straightLine=true;
            float depth=sighted ? range : 2.8f;
            if(target>=0){
                const auto& head=targets[target].headPos;
                if(!sighted) depth=std::max(.18f,(head-origin).dot(dir));
                sb.targetOffset=origin+dir*depth-head;
            }
            sb.straightTarget=origin+dir*depth;
            sb.flightDuration=std::clamp(depth/8.4f,.16f,.82f);
            sb.vel=dir*(depth/sb.flightDuration);
            sb.seed=static_cast<float>(nextRand()%10000u)/10000.f;
            pendingEvent=EVT_SNOWBALL_THROWN;
            pendingEventHat=slot;
        }
    }

    void updateGazeTarget(const Vec3& gazeOrigin, const Vec3& gazeDir) {
        const Vec3 dir = gazeDir.normalizedOr(playerFwd);
        int bestIdx = -1;
        float bestCos = GAZE_LOCK_COS;

        for (int i = 0; i < MAX_TARGETS; ++i) {
            if (!targets[i].valid || !targets[i].inFrame) continue;
            const Vec3 toTarget = targets[i].headPos - gazeOrigin;
            const float dist = toTarget.norm();
            if (dist < 0.35f || dist > 15.0f) continue;
            const float c = toTarget.dot(dir) / dist;
            const float threshold = (i == focusedTarget) ? GAZE_HOLD_COS : GAZE_LOCK_COS;
            if (c >= threshold && c > bestCos) {
                bestCos = c;
                bestIdx = i;
            }
        }
        focusedTarget = bestIdx;
    }

    // Track which visible Santa hat (floating tray OR worn on someone's head!) the player's eyes are gazing at!
    void updateGazeHat(const Vec3& gazeOrigin, const Vec3& gazeDir) {
        const Vec3 dir = gazeDir.normalizedOr(playerFwd);
        int bestIdx = -1;
        float bestCos = HAT_GAZE_LOCK_COS;

        for (int i = 0; i < HAT_COUNT; ++i) {
            if (!hats[i].visible || hats[i].state == HAT_HIDDEN) continue;
            const Vec3 hatCenter = hats[i].pos + hats[i].rot.rotate({0.0f, 0.11f * hats[i].scale, 0.0f});
            const Vec3 toHat = hatCenter - gazeOrigin;
            const float dist = toHat.norm();
            if (dist < 0.18f || dist > 15.0f) continue;
            const float c = toHat.dot(dir) / dist;
            const float threshold = (i == focusedHat) ? HAT_GAZE_HOLD_COS : HAT_GAZE_LOCK_COS;
            if (c >= threshold && c > bestCos) {
                bestCos = c;
                bestIdx = i;
            }
        }
        focusedHat = bestIdx;
    }

    // Detect right hand sweeping briskly from bottom-left to top-right across player's view!
    void updateRightHandWandSwipe(bool interrupted, float dt) {
        if (swipeCooldown > 0.0f) {
            swipeCooldown = std::max(0.0f, swipeCooldown - dt);
        }
        if (snowballThrowCooldown > 0.0f) {
            snowballThrowCooldown = std::max(0.0f, snowballThrowCooldown - dt);
        }

        // Check if right hand is holding a hat/snowball, pinching, or grasping; if so, clear swipe history
        bool rightHolding = false;
        for (int i = 0; i < HAT_COUNT; ++i) {
            if (hats[i].state == HAT_HELD && hats[i].heldHand == 1) { rightHolding = true; break; }
        }
        for (int i = 0; i < SNOWBALL_COUNT; ++i) {
            if (snowballs[i].state == SNOW_HELD && snowballs[i].heldHand == 1) { rightHolding = true; break; }
        }
        if (interrupted || !handValid[1] || rightHolding || handPinching[1] || handGrasping[1]) {
            for (int i = 0; i < SWIPE_HISTORY; ++i) swipeRing[i].valid = false;
            return;
        }

        const Vec3 fwd = playerFwd.normalizedOr({0.0f, 0.0f, -1.0f});
        const Vec3 right = Vec3{0.0f, 1.0f, 0.0f}.cross(Vec3{-fwd.x, 0.0f, -fwd.z}).normalizedOr({1.0f, 0.0f, 0.0f});
        const Vec3 rel = handPinchPos[1] - playerEye;
        const float rx = rel.dot(right);
        const float ry = rel.y;

        if (clock - lastSwipeSampleClock >= 0.012f) {
            swipeRing[swipeHead] = {clock, rx, ry, true};
            swipeHead = (swipeHead + 1) % SWIPE_HISTORY;
            lastSwipeSampleClock = clock;
        }

        if (swipeCooldown > 0.0f) return;

        // Scan recent [0.08s .. 0.50s] samples for a decisive bottom-left -> top-right diagonal sweep!
        for (int i = 0; i < SWIPE_HISTORY; ++i) {
            const SwipeSample& s = swipeRing[i];
            if (!s.valid) continue;
            const float span = clock - s.t;
            if (span < 0.08f || span > 0.50f) continue;
            const float dx = rx - s.rx;
            const float dy = ry - s.ry;
            if (dx >= 0.24f && dy >= 0.16f) {
                const float ratio = dy / std::max(dx, 1e-4f);
                const float speed = std::hypot(dx, dy) / span;
                if (ratio >= 0.35f && ratio <= 2.30f && speed >= 0.68f) {
                    if (dressAllTargetsInView() > 0) {
                        for (int k = 0; k < SWIPE_HISTORY; ++k) swipeRing[k].valid = false;
                        break;
                    }
                }
            }
        }
    }

    void stepHatPhysics(int idx, float dt) {
        HatSim& h = hats[idx];
        if(h.state==HAT_BURST) {
            h.flightTime+=dt;
            if(h.flightTime>.49f) {h=HatSim{}; h.visible=false;}
            return;
        }
        if (h.state == HAT_HIDDEN) {
            h.visible = false;
            h.magicBurst = 0.0f;
            return;
        }
        const Vec3 prevPos = h.pos;
        const Vec3 prevVel = h.vel;
        const Quat prevRot = h.rot;
        h.prevPos = prevPos;
        h.prevRot = prevRot;

        if (h.magicBurst > 0.0f && h.state != HAT_FLYING) {
            h.magicBurst = std::max(0.0f, h.magicBurst - dt * 1.25f);
        }

        if (h.state == HAT_FLOATING) {
            h.visible = true;
            const int slot = (h.traySlot >= 0 && h.traySlot < TRAY_SLOTS) ? h.traySlot : (idx % TRAY_SLOTS);
            const Vec3 goalPos = floatSlotWorldPos(slot);
            const Quat goalRot = floatSlotWorldRot(slot);
            const float follow = h.returning ? ALPHA_16 : 1.f;
            h.pos = Vec3::lerp(h.pos,goalPos,follow);
            h.rot = Quat::nlerp(h.rot,goalRot,follow);
            if ((h.pos-goalPos).normSq()<.00001f) h.returning=false;
            h.spawnPop=std::min(1.f,h.spawnPop+dt*3.8f);
            const float pop=h.spawnPop*h.spawnPop*(3.f-2.f*h.spawnPop);
            h.scale += (.48f*hatRing.size(slot)*pop - h.scale)*follow;
            h.pinchAmount += (0.0f - h.pinchAmount) * ALPHA_12;
        } else if (h.state == HAT_HELD) {
            h.visible = true;
            const int side = h.heldHand;
            if (side >= 0 && side <= 1 && handValid[side]) {
                h.scale += (0.94f - h.scale) * ALPHA_12;
                h.rot = h.grip.orientation(handPalmRot[side]);
                h.pos = h.grip.origin(handPinchPos[side],h.rot,h.scale);
                h.pinchAmount += (1.0f - h.pinchAmount) * ALPHA_22;
            }
        } else if (h.state == HAT_FLYING) {
            h.visible = true;
            if(h.awaitHead && h.useFreeTarget && h.flightTime < .55f*h.flightDuration){
                const int found=lateReceiver(h);
                if(found>=0){
                    h.awaitHead=false;
                    h.targetIndex=found;
                    h.useFreeTarget=false;
                    // Restart from the actual projectile position, never teleport
                    // back to the lip or claim an impact before reaching the head.
                    h.launchStart=h.pos;
                    h.launchStartRot=h.rot;
                    h.flightDuration=std::clamp(h.flightDuration-h.flightTime,.18f,
                        .26f+.16f*(targets[found].headPos-h.pos).norm());
                    h.flightTime=0.f;
                }
            }
            // Missing camera exposure is not a miss. Coast towards the last
            // confirmed pose but never land, replace or play a wish on memory.
            // tick() cancels this shot on a changed identity before any substep.
            bool coast=false;
            if(h.sighted && !h.useFreeTarget && h.targetIndex>=0 && h.targetIndex<MAX_TARGETS) {
                const auto& lock=targets[h.targetIndex];
                coast=!lock.valid || !lock.inFrame;
                if(coast) {
                    h.outOfFrameTimer+=dt;
                    if(h.outOfFrameTimer>.70f){burstHat(h);return;}
                } else h.outOfFrameTimer=0.f;
            }
            if(coast){
                const float remaining=std::max(0.f,h.flightDuration-h.flightTime);
                h.flightTime+=std::min(dt*.68f,remaining*dt*4.f);
            } else h.flightTime+=dt;
            const float u = std::clamp(h.flightTime / h.flightDuration, 0.0f, 1.0f);
            const bool launcher=h.boreDir.normSq()>.5f;
            if(!h.sighted && (launcher || h.fullHead()) && h.useFreeTarget && u<.60f){
                const int newTarget=launcher ? boreTarget(true,h.launchStart,h.boreDir) : focusedTarget;
                if(newTarget>=0 && !reserved(newTarget,idx)){
                    h.targetIndex=newTarget;
                    h.useFreeTarget=false;
                }
            }
            const int ti = h.targetIndex;
            if(!coast && (launcher || h.fullHead()) && !h.useFreeTarget && (ti<0 || ti>=MAX_TARGETS || !targets[ti].valid || !targets[ti].inFrame)){
                burstHat(h);
                return;
            }
            const bool hasTracked = (!h.useFreeTarget && ti >= 0 && ti < MAX_TARGETS && (coast || targets[ti].valid));
            if (!hasTracked && !h.useFreeTarget) {
                // Launch already released the hanger. Let the replenisher own it,
                // otherwise target loss creates a fourth, unselectable floating hat.
                h.state = HAT_HIDDEN;
                h.visible = false;
                h.targetIndex = -1;
                h.traySlot = -1;
            } else {
                const Vec3 destPos = hasTracked ? targets[ti].headPos : h.freeTargetPos;
                const Quat destRot = hasTracked ? targets[ti].headRot : h.freeTargetRot;
                const float destScale = hasTracked ? targets[ti].headScale : 1.0f;
                const Vec3 headUp = destRot.rotate({0.0f, 1.0f, 0.0f});
                const float dist = (destPos - h.launchStart).norm();
                const float arcHeight = std::clamp(0.24f + dist * 0.14f, 0.24f, 0.58f);

                // Cubic Bezier overhead drop-on trajectory: rises over the wearer, hovers +17cm
                // directly above the skull at u~0.72, then drops straight down along -headUp to seat!
                const Vec3 p0 = h.launchStart;
                const bool fired = h.boreDir.normSq() > .5f;
                const Vec3 p1 = fired ? p0 + h.boreDir * (.46f * dist)
                        : Vec3::lerp(h.launchStart, destPos, 0.36f) + Vec3{0.0f, arcHeight, 0.0f};
                const Vec3 p2 = fired && (h.sighted || !hasTracked) ? Vec3::lerp(p0,destPos,.80f)
                        : destPos + headUp * (fired ? .24f : .17f);
                const Vec3 p3 = destPos;
                const float mu = 1.0f - u;
                const float b0 = mu * mu * mu;
                const float b1 = 3.0f * mu * mu * u;
                const float b2 = 3.0f * mu * u * u;
                const float b3 = u * u * u;
                h.pos = p0 * b0 + p1 * b1 + p2 * b2 + p3 * b3;

                // Smooth orientation blend: tilts slightly forward mid-flight, squares onto head during final descent
                const float sRot = u * u * (3.0f - 2.0f * u);
                const Quat midTilt = Quat::fromAxisAngle({1.0f, 0.0f, 0.0f}, -0.32f * std::sin(u * 3.14159f) * (1.0f - 0.5f * u));
                h.rot = Quat::nlerp(h.launchStartRot, destRot, sRot) * midTilt;
                h.scale += (destScale - h.scale) * ALPHA_11;
                h.pinchAmount += (0.0f - h.pinchAmount) * ALPHA_16;

                if (!coast && u >= 1.0f) {
                    if((fired || h.fullHead()) && !hasTracked) {
                        h.pos=destPos;
                        burstHat(h);
                        return;
                    }
                    // Atomic handover only after the new hat actually arrives.
                    // A lost track, a miss or a changed epoch leaves other wearers alone.
                    if(fired && hasTracked) for(auto& previous:hats) {
                        if(previous.state==HAT_WORN && !previous.useFreeTarget && previous.targetIndex==ti){
                            previous.state=HAT_HIDDEN;
                            previous.visible=false;
                            previous.traySlot=-1;
                            previous.targetIndex=-1;
                        }
                    }
                    h.state = HAT_WORN;
                    h.pos = destPos;
                    h.rot = destRot;
                    h.scale = destScale;
                    h.smoothHeadPos = destPos;
                    h.smoothHeadRot = destRot;
                    h.smoothHeadScale = destScale;
                    h.hasSmoothHead = true;
                    h.outOfFrameTimer = 0.0f;
                    h.exitVel = {};
                    h.wornOrder = ++wornCounter;
                    h.magicBurst = 1.0f; // Trigger Disney magical landing starburst poof!

                    // Material-predicted physical wearing impact feedback
                    applyStyleImpulse(h, 1.0f);
                    pendingEvent = EVT_LANDED;
                    pendingEventHat = idx;
                }
            }
        } else if (h.state == HAT_WORN) {
            if (h.useFreeTarget) {
                // If live VST face tracking acquires a real person's head near this landed hat, bind onto it so it follows them!
                int snapTgt = -1;
                float snapDist = 0.62f;
                for (int t = 0; t < MAX_TARGETS; ++t) {
                    if (!targets[t].valid || !targets[t].inFrame) continue;
                    if (reserved(t,idx)) continue;
                    const float d = (targets[t].headPos - h.freeTargetPos).norm();
                    if (d < snapDist) {
                        snapDist = d;
                        snapTgt = t;
                    }
                }
                if (snapTgt >= 0) {
                    h.useFreeTarget = false;
                    h.targetIndex = snapTgt;
                    h.smoothHeadPos = h.pos;
                    h.smoothHeadRot = h.rot;
                    h.smoothHeadScale = h.scale;
                    h.hasSmoothHead = true;
                } else {
                    // Anchored on gazed spot in passthrough space with subtle alive breathing
                    h.visible = true;
                    h.outOfFrameTimer = 0.0f;
                    const float breathY = 0.006f * std::sin(clock * 2.1f + idx * 1.5f);
                    const float swayRoll = 0.035f * std::sin(clock * 1.6f + idx * 2.0f);
                    h.pos = {h.freeTargetPos.x, h.freeTargetPos.y + breathY, h.freeTargetPos.z};
                    h.rot = h.freeTargetRot * Quat::fromAxisAngle({0.0f, 0.0f, 1.0f}, swayRoll);
                    h.scale = 1.0f;
                }
            } else {
            const int ti = h.targetIndex;
            if (ti < 0 || ti >= MAX_TARGETS || !targets[ti].valid || !targets[ti].inFrame) {
                // Visibility and ownership have independent lifetimes. No extrapolation
                // into the room. Reacquire the same logical slot without a second landing.
                h.outOfFrameTimer = std::min(2.f,h.outOfFrameTimer+dt);
                const bool outside=ti>=0 && ti<MAX_TARGETS && targets[ti].valid && !targets[ti].inFrame;
                h.visible=!outside && h.outOfFrameTimer<1.35f;
                h.exitVel={};
                h.pos=h.smoothHeadPos;
            } else {
                const TrackedPerson& tp = targets[ti];
                h.outOfFrameTimer = 0.0f;
                h.visible = true;
                if (!h.hasSmoothHead) {
                    h.smoothHeadPos = tp.headPos;
                    h.smoothHeadRot = tp.headRot;
                    h.smoothHeadScale = tp.headScale;
                    h.hasSmoothHead = true;
                } else {
                    const Vec3 prevSmooth = h.smoothHeadPos;
                    // Adaptive speed-sensitive filter: steady when still, snappy when person walks/turns head!
                    const float posErr = (tp.headPos - h.smoothHeadPos).norm();
                    const float posCutoff = std::clamp(20.0f + posErr * 240.0f, 20.0f, 56.0f);
                    const float posAlpha = 1.0f - std::exp(-posCutoff * dt);
                    h.smoothHeadPos = Vec3::lerp(h.smoothHeadPos, tp.headPos, posAlpha);
                    h.smoothHeadRot = Quat::nlerp(h.smoothHeadRot, tp.headRot, ALPHA_30);
                    h.smoothHeadScale += (tp.headScale - h.smoothHeadScale) * ALPHA_16;
                    if (dt > 1e-6f) {
                        const Vec3 v = (h.smoothHeadPos - prevSmooth) * (1.0f / dt);
                        const Vec3 clampedV{
                            std::clamp(v.x, -4.0f, 4.0f),
                            std::clamp(v.y, -4.0f, 4.0f),
                            std::clamp(v.z, -4.0f, 4.0f)
                        };
                        h.exitVel = Vec3::lerp(h.exitVel, clampedV, ALPHA_18);
                    }
                }
                h.pos = h.smoothHeadPos;
                h.rot = h.smoothHeadRot;
                h.scale = h.smoothHeadScale;
            }
            }
        }

        // Compute world linear velocity, smoothed linear acceleration, and 3D angular velocity
        if (dt > 1e-6f) {
            const Vec3 instVel = (h.pos - prevPos) * (1.0f / dt);
            h.vel = Vec3::lerp(prevVel, instVel, ALPHA_38);

            const Vec3 instAccel = (h.vel - prevVel) * (1.0f / dt);
            const Vec3 clampedInst{
                std::clamp(instAccel.x, -36.0f, 36.0f),
                std::clamp(instAccel.y, -36.0f, 36.0f),
                std::clamp(instAccel.z, -36.0f, 36.0f)
            };
            // Smooth acceleration (~24 Hz) so footsteps & stops stay crisp without camera-tracking buzz
            h.smoothAccel = Vec3::lerp(h.smoothAccel, clampedInst, ALPHA_24);

            // Relative rotation delta in hat local space -> local angular velocity (rad/s)
            Quat dq = prevRot.conjugate() * h.rot;
            if (dq.w < 0.0f) { dq.x = -dq.x; dq.y = -dq.y; dq.z = -dq.z; dq.w = -dq.w; }
            const float invDt = 2.0f / dt;
            const Vec3 instAngVel{
                std::clamp(dq.x * invDt, -14.0f, 14.0f),
                std::clamp(dq.y * invDt, -14.0f, 14.0f),
                std::clamp(dq.z * invDt, -14.0f, 14.0f)
            };
            h.angVel = Vec3::lerp(h.angVel, instAngVel, ALPHA_22);
        }

        const Quat invRot = h.rot.conjugate();
        // Local inertial force + gravity direction + walking velocity in hat local space
        const Vec3 localAccel = invRot.rotate(h.smoothAccel);
        const Vec3 localGravity = invRot.rotate({0.0f, -9.81f, 0.0f});
        const Vec3 localVel = invRot.rotate(h.vel);
        const Vec3 localAngVel = h.angVel;

        const int st = std::clamp(h.styleId, 0, STYLE_COUNT - 1);
        const HatMaterialProfile& mp = MATERIAL_PROFILES[st];

        // 1. Update material-tuned physical wearing seat-in springs (calm skull-hugging caps with micro-jitter deadzone!)
        auto calmDeadzone = [](float v, float dz) {
            if (std::fabs(v) <= dz) return 0.0f;
            return (v > 0.0f) ? (v - dz) : (v + dz);
        };
        const float accDz = (st == STYLE_STAR_BEANIE) ? 2.6f : 1.0f;
        const Vec3 wornAccel{
            calmDeadzone(localAccel.x, accDz),
            calmDeadzone(localAccel.y, accDz),
            calmDeadzone(localAccel.z, accDz)
        };
        {
            const float sqStiff = 92.0f + 95.0f * mp.bodyRigidity;
            const float sqDamp = 10.5f + 12.0f * mp.bodyRigidity;
            const float acc = -sqStiff * h.settleSquash - sqDamp * h.settleSquashVel;
            h.settleSquashVel += acc * dt;
            h.settleSquash = std::clamp(h.settleSquash + h.settleSquashVel * dt, -0.35f, 1.4f);

            const float nodGain = (st == STYLE_STAR_BEANIE) ? 0.0f : (0.011f * (1.12f - 0.75f * mp.bodyRigidity));
            const float nodTarget = (h.state == HAT_WORN) ? std::clamp(-wornAccel.z * nodGain, -0.07f, 0.07f) : 0.0f;
            const float accNod = (85.0f + 85.0f * mp.bodyRigidity) * (nodTarget - h.wearNod) - (10.0f + 10.0f * mp.bodyRigidity) * h.wearNodVel;
            h.wearNodVel += accNod * dt;
            h.wearNod = std::clamp(h.wearNod + h.wearNodVel * dt, -0.18f, 0.20f);

            const float rollGain = (st == STYLE_STAR_BEANIE) ? 0.0f : (0.009f * (1.12f - 0.75f * mp.bodyRigidity));
            const float rollTarget = (h.state == HAT_WORN) ? std::clamp(wornAccel.x * rollGain, -0.06f, 0.06f) : 0.0f;
            const float accRoll = (82.0f + 85.0f * mp.bodyRigidity) * (rollTarget - h.wearRoll) - (9.5f + 10.0f * mp.bodyRigidity) * h.wearRollVel;
            h.wearRollVel += accRoll * dt;
            h.wearRoll = std::clamp(h.wearRoll + h.wearRollVel * dt, -0.15f, 0.15f);

            // Vertical footstep inertia on the crown (Star Beanie wool cap hugs skull calmly with ZERO bounce jiggle!)
            const float bounceTarget = (h.state == HAT_WORN && st != STYLE_STAR_BEANIE)
                ? std::clamp(-wornAccel.y * 0.0040f * mp.squashScale, -0.018f, 0.018f)
                : 0.0f;
            const float accBounce = mp.sitBounceStiff * (bounceTarget - h.crownBounceY) - mp.sitBounceDamp * h.crownBounceVelY;
            h.crownBounceVelY += accBounce * dt;
            h.crownBounceY = std::clamp(h.crownBounceY + h.crownBounceVelY * dt, -0.026f, 0.022f);
        }

        // 2. Update 4 directional brim flex bones (material-scaled: soft wool puckers, stiff saddle leather holds crisp!)
        const float wornGrip = (h.state == HAT_WORN) ? (0.002f * mp.brimFlexScale) : 0.0f;
        const float holdPucker = -0.020f * h.pinchAmount * mp.pinchSagScale;
        const float brimSquash = h.settleSquash * 0.008f * mp.brimFlexScale;
        const float brimTarget[4] = {
            wornGrip + brimSquash + holdPucker + (h.pinchAmount * mp.pinchSagScale * (h.pinchLocal.z > 0.04f ? 0.014f : 0.0f)),
            wornGrip + brimSquash + holdPucker + (h.pinchAmount * mp.pinchSagScale * (h.pinchLocal.z < -0.04f ? 0.014f : 0.0f)),
            wornGrip + brimSquash + holdPucker + (h.pinchAmount * mp.pinchSagScale * (h.pinchLocal.x > 0.04f ? 0.014f : 0.0f)),
            wornGrip + brimSquash + holdPucker + (h.pinchAmount * mp.pinchSagScale * (h.pinchLocal.x < -0.04f ? 0.014f : 0.0f))
        };
        const float brimStiff = 96.0f + 90.0f * mp.bodyRigidity;
        const float brimDamp = 12.5f + 8.5f * mp.bodyRigidity;
        for (int b = 0; b < 4; ++b) {
            const float f = brimStiff * (brimTarget[b] - h.brimFlex[b]) - brimDamp * h.brimVel[b];
            h.brimVel[b] += f * dt;
            h.brimFlex[b] = std::clamp(h.brimFlex[b] + h.brimVel[b] * dt, -0.028f, 0.022f);
        }

        // 3. Material-Predicted 7-Bone Appendage Soft-Body Solver (all 9 hat styles!)
        float prevX[7], prevY[7], prevZ[7];
        for (int s = 0; s < 7; ++s) {
            prevX[s] = h.segAngleX[s];
            prevY[s] = h.segAngleY[s];
            prevZ[s] = h.segAngleZ[s];
        }
        const Vec3 dGrav{localGravity.x, localGravity.y + 9.81f, localGravity.z};
        const float dragScale = (h.state == HAT_FLYING) ? 0.075f : (h.state == HAT_WORN ? 0.036f : 0.018f);
        const float gravBoost = (h.state == HAT_HELD) ? 2.4f : 1.0f;

        auto stepSeg = [&](int s, float stiffS, float dampS, float tX, float tY, float tZ,
                           float loX, float hiX, float loY, float hiY, float loZ, float hiZ) {
            const float ax = stiffS * (tX - h.segAngleX[s]) - dampS * h.segVelX[s];
            const float ay = stiffS * (tY - h.segAngleY[s]) - dampS * h.segVelY[s];
            const float az = stiffS * (tZ - h.segAngleZ[s]) - dampS * h.segVelZ[s];
            h.segVelX[s] += ax * dt;
            h.segVelY[s] += ay * dt;
            h.segVelZ[s] += az * dt;
            h.segAngleX[s] = std::clamp(h.segAngleX[s] + h.segVelX[s] * dt, loX, hiX);
            h.segAngleY[s] = std::clamp(h.segAngleY[s] + h.segVelY[s] * dt, loY, hiY);
            h.segAngleZ[s] = std::clamp(h.segAngleZ[s] + h.segVelZ[s] * dt, loZ, hiZ);
        };

        if (st == STYLE_SANTA || st == STYLE_GOBLIN) {
            // 7-bone continuous drooping cloth chain: Santa curls to -X (sign = -1), Goblin curls to +X (sign = +1)!
            const float xSign = (st == STYLE_GOBLIN) ? -1.0f : 1.0f; // +1 for Santa (-X tail), -1 for Goblin (+X tail)
            const float stiffMul = (st == STYLE_GOBLIN) ? 1.14f : 1.0f;
            const float dampMul = (st == STYLE_GOBLIN) ? 0.90f : 1.0f;
            const Vec3 restDir[7] = {
                {-0.090f * xSign,  0.992f,  0.087f},
                {-0.189f * xSign,  0.920f,  0.343f},
                {-0.361f * xSign,  0.805f,  0.470f},
                {-0.917f * xSign,  0.395f,  0.054f},
                {-0.836f * xSign, -0.032f, -0.548f},
                {-0.787f * xSign, -0.209f, -0.580f},
                {-0.787f * xSign, -0.209f, -0.580f},
            };
            static constexpr float stiff[7]    = {62.0f, 52.0f, 42.0f, 32.0f, 25.0f, 20.0f, 16.0f};
            static constexpr float damp[7]     = { 8.6f,  7.4f,  6.2f,  5.0f,  4.1f,  3.4f,  2.8f};
            static constexpr float linGain[7]  = {0.016f, 0.024f, 0.034f, 0.044f, 0.054f, 0.062f, 0.068f};
            static constexpr float vertGain[7] = {0.014f, 0.022f, 0.032f, 0.044f, 0.056f, 0.066f, 0.074f};
            static constexpr float yawGain[7]  = {0.020f, 0.032f, 0.044f, 0.056f, 0.066f, 0.074f, 0.080f};
            static constexpr float maxPitch[7] = {0.16f, 0.19f, 0.22f, 0.24f, 0.24f, 0.21f, 0.16f};
            static constexpr float maxYaw[7]   = {0.15f, 0.18f, 0.21f, 0.22f, 0.22f, 0.20f, 0.15f};
            static constexpr float maxDrape[7] = {0.20f, 0.22f, 0.25f, 0.28f, 0.28f, 0.24f, 0.18f};
            static constexpr float maxLift[7]  = {0.18f, 0.18f, 0.16f, 0.10f, 0.09f, 0.08f, 0.06f};

            for (int s = 0; s < 7; ++s) {
                const float breeze = (h.state == HAT_FLOATING)
                    ? 0.036f * (0.35f + 0.14f * s) * std::sin(clock * 2.2f + idx * 1.9f - s * 0.60f)
                    : 0.0f;
                const float pinchSag = h.pinchAmount * (0.048f + 0.020f * s) * mp.pinchSagScale;
                const float centrifugal = -xSign * std::min(std::abs(localAngVel.y) * 0.024f * (0.3f + 0.12f * s), 0.14f);

                const Vec3 tauG = restDir[s].cross(dGrav);
                // xSign = +1 (Santa -X): +Z drapes down; xSign = -1 (Goblin +X): -Z drapes down!
                const float tailDownDrape = (s >= 3)
                    ? xSign * (std::max(0.0f, localGravity.x * xSign) * (0.014f + 0.004f * (s - 3))
                               + std::max(0.0f, -localGravity.x * xSign) * (0.006f + 0.002f * (s - 3)))
                    : 0.0f;
                const float gravRoll = (s < 3)
                    ? (tauG.z * gravBoost * (0.014f + 0.005f * s))
                    : (tailDownDrape * gravBoost);
                const float gravPitch = (tauG.x * 0.012f + localGravity.z * (0.007f + 0.003f * s)) * gravBoost;

                const float targetX = std::clamp(
                    -localAccel.z * linGain[s]
                    - localVel.z * dragScale * (0.45f + 0.12f * s)
                    - localAngVel.x * yawGain[s] * 0.65f
                    + gravPitch + pinchSag * 0.45f + breeze,
                    -maxPitch[s], maxPitch[s]
                );
                const float targetY = std::clamp(
                    -localAngVel.y * yawGain[s] + localAccel.z * (0.008f * s) + breeze * 0.45f,
                    -maxYaw[s], maxYaw[s]
                );
                const float loZ = (xSign > 0.0f) ? -maxLift[s] : -maxDrape[s];
                const float hiZ = (xSign > 0.0f) ?  maxDrape[s] :  maxLift[s];
                const float targetZ = std::clamp(
                    localAccel.x * linGain[s]
                    + xSign * localAccel.y * vertGain[s]
                    + localVel.x * dragScale * (0.45f + 0.12f * s)
                    - localAngVel.z * yawGain[s] * 0.65f
                    + centrifugal + gravRoll + xSign * pinchSag + breeze * 0.65f,
                    loZ, hiZ
                );

                const float nbX = ((s > 0) ? prevX[s - 1] * 0.30f : 0.0f) + ((s < 6) ? prevX[s + 1] * 0.14f : 0.0f);
                const float nbY = ((s > 0) ? prevY[s - 1] * 0.28f : 0.0f) + ((s < 6) ? prevY[s + 1] * 0.12f : 0.0f);
                const float nbZ = ((s > 0) ? prevZ[s - 1] * 0.30f : 0.0f) + ((s < 6) ? prevZ[s + 1] * 0.14f : 0.0f);
                stepSeg(s, stiff[s] * stiffMul, damp[s] * dampMul,
                        targetX + nbX, targetY + nbY, targetZ + nbZ,
                        -maxPitch[s], maxPitch[s], -maxYaw[s], maxYaw[s], loZ, hiZ);
            }
        } else if (st == STYLE_CAISHEN) {
            // 8: CAISHEN — Semi-stiff brocade crown (0) + RIGID twin 24K gold coin wings on elastic spring wires (1, 2)
            //              + ultra-soft crimson silk hanging tassels (3->4 left, 5->6 right)!
            stepSeg(0, 155.0f, 14.0f,
                    std::clamp(-localAccel.z * 0.005f, -0.05f, 0.05f),
                    std::clamp(-localAngVel.y * 0.008f, -0.05f, 0.05f),
                    std::clamp(localAccel.x * 0.005f, -0.05f, 0.05f),
                    -0.06f, 0.06f, -0.06f, 0.06f, -0.06f, 0.06f);
            // Twin rigid 24K gold square-hole coins (elastic vertical Z spring wire bob — joyful classic Caishen bounce!)
            const float idleCoin = (h.state == HAT_FLOATING) ? 0.032f * std::sin(clock * 3.8f + idx * 1.3f) : 0.0f;
            for (int c = 0; c < 2; ++c) {
                const int s = 1 + c;
                const float sideSign = (c == 0) ? 1.0f : -1.0f; // left=+1 (+X), right=-1 (-X)
                // Head accelerates UP (+Y) -> coin lags DOWN (left: -Z, right: +Z)!
                const float coinBobZ = std::clamp(
                    -sideSign * localAccel.y * 0.052f
                    + localAccel.x * 0.014f
                    - sideSign * localVel.y * 0.028f
                    + sideSign * idleCoin,
                    -0.28f, 0.28f
                );
                // Fore-aft turning/walking bends the metal wire slightly around Y (zero X twist so gold coin stays upright!)
                const float coinYawY = std::clamp(
                    -localAngVel.y * 0.032f + sideSign * localAccel.z * 0.018f + sideSign * localVel.z * dragScale * 0.35f,
                    -0.18f, 0.18f
                );
                stepSeg(s, 122.0f, 3.0f, 0.0f, coinYawY, coinBobZ, -0.04f, 0.04f, -0.20f, 0.20f, -0.30f, 0.30f);
            }
            // Twin ultra-soft crimson silk tassels hanging straight down (-Y) beneath the gold coins!
            for (int side = 0; side < 2; ++side) {
                const int sTop = (side == 0) ? 3 : 5;
                const int sBot = sTop + 1;
                const float sw = (h.state == HAT_FLOATING) ? 0.045f * std::sin(clock * 2.4f + side * 1.7f + idx) : 0.0f;
                const float gravX = (localGravity.z * 0.032f) * gravBoost;
                const float gravZ = (-localGravity.x * 0.032f) * gravBoost;
                // Hanging pendulum along -Y: +X accel -> tassel swings -X (+Z rot); +Z accel -> swings -Z (-X rot)
                const float tX0 = std::clamp(localAccel.z * 0.048f + localVel.z * dragScale * 1.15f + gravX + sw * 0.6f, -0.38f, 0.38f);
                const float tZ0 = std::clamp(-localAccel.x * 0.048f - localVel.x * dragScale * 1.15f + gravZ + sw, -0.38f, 0.38f);
                stepSeg(sTop, 20.0f, 2.3f, tX0, -localAngVel.y * 0.025f, tZ0, -0.40f, 0.40f, -0.20f, 0.20f, -0.40f, 0.40f);
                const float tX1 = std::clamp(tX0 * 1.18f + prevX[sTop] * 0.32f, -0.44f, 0.44f);
                const float tZ1 = std::clamp(tZ0 * 1.18f + prevZ[sTop] * 0.32f, -0.44f, 0.44f);
                stepSeg(sBot, 15.0f, 1.9f, tX1, -localAngVel.y * 0.035f, tZ1, -0.46f, 0.46f, -0.22f, 0.22f, -0.46f, 0.46f);
            }
        } else if (st == STYLE_FUSHEN) {
            // 1: FUSHEN — Semi-stiff brocade crown (0) + twin sweeping silk wing ribbons (1->2 left, 3->4 right)
            //             + twin hanging red pearl tassels (5 left, 6 right)!
            stepSeg(0, 140.0f, 12.8f,
                    std::clamp(-localAccel.z * 0.007f, -0.07f, 0.07f),
                    std::clamp(-localAngVel.y * 0.010f, -0.07f, 0.07f),
                    std::clamp(localAccel.x * 0.007f, -0.07f, 0.07f),
                    -0.08f, 0.08f, -0.08f, 0.08f, -0.08f, 0.08f);
            // Twin long airy silk ribbons: high air-drag billow + downward gravity flow!
            for (int side = 0; side < 2; ++side) {
                const int s0 = (side == 0) ? 1 : 3;
                const int s1 = s0 + 1;
                const float sgn = (side == 0) ? 1.0f : -1.0f;
                const float wave0 = 0.050f * std::sin(clock * 2.8f + side * 1.4f + idx);
                const float wave1 = 0.068f * std::sin(clock * 2.8f - 0.85f + side * 1.4f + idx);
                const float airX0 = std::clamp(localAccel.z * 0.042f + localVel.z * dragScale * 1.95f + localGravity.z * 0.022f * gravBoost + wave0 * 0.5f, -0.34f, 0.34f);
                const float airZ0 = std::clamp(-sgn * localAccel.y * 0.038f - localAccel.x * 0.030f - sgn * localVel.y * 0.045f - sgn * h.pinchAmount * 0.14f + sgn * wave0, -0.34f, 0.34f);
                stepSeg(s0, 32.0f, 3.4f, airX0, -localAngVel.y * 0.045f, airZ0, -0.36f, 0.36f, -0.26f, 0.26f, -0.36f, 0.36f);
                const float airX1 = std::clamp(airX0 * 1.15f + prevX[s0] * 0.34f + wave1 * 0.5f, -0.42f, 0.42f);
                const float airZ1 = std::clamp(airZ0 * 1.15f + prevZ[s0] * 0.34f + sgn * wave1, -0.42f, 0.42f);
                stepSeg(s1, 21.0f, 2.5f, airX1, -localAngVel.y * 0.062f + prevY[s0] * 0.28f, airZ1, -0.44f, 0.44f, -0.32f, 0.32f, -0.44f, 0.44f);
            }
            // Twin hanging pearl tassels (5 left, 6 right)
            for (int side = 0; side < 2; ++side) {
                const int s = 5 + side;
                const float sw = 0.040f * std::sin(clock * 2.6f + side * 2.1f + idx);
                const float tX = std::clamp(localAccel.z * 0.052f + localVel.z * dragScale * 1.25f + localGravity.z * 0.030f * gravBoost + sw * 0.5f, -0.40f, 0.40f);
                const float tZ = std::clamp(-localAccel.x * 0.052f - localVel.x * dragScale * 1.25f - localGravity.x * 0.030f * gravBoost + sw, -0.40f, 0.40f);
                stepSeg(s, 23.0f, 2.4f, tX, -localAngVel.y * 0.028f, tZ, -0.42f, 0.42f, -0.20f, 0.20f, -0.42f, 0.42f);
            }
        } else if (st == STYLE_TIGER) {
            // 3: TIGER — Plush Q-bounce stuffed cap (0) + twin perky springy tiger ears (1, 2)
            //            + twin braided gold-bell pendulums (3->4 left, 5->6 right)!
            stepSeg(0, 78.0f, 6.4f,
                    std::clamp(-localAccel.z * 0.015f, -0.12f, 0.12f),
                    std::clamp(-localAngVel.y * 0.018f, -0.10f, 0.10f),
                    std::clamp(localAccel.x * 0.015f, -0.12f, 0.12f),
                    -0.14f, 0.14f, -0.12f, 0.12f, -0.14f, 0.14f);
            // Perky stuffed tiger ears: crisp playful spring wiggle on footsteps & head turns!
            for (int e = 0; e < 2; ++e) {
                const int s = 1 + e;
                const float sgn = (e == 0) ? 1.0f : -1.0f;
                const float earZ = std::clamp(-sgn * localAccel.y * 0.042f + localAccel.x * 0.024f + sgn * 0.025f * std::sin(clock * 3.6f + e), -0.24f, 0.24f);
                const float earX = std::clamp(-localAccel.z * 0.028f - localAngVel.x * 0.030f, -0.20f, 0.20f);
                stepSeg(s, 128.0f, 4.6f, earX, -localAngVel.y * 0.028f, earZ, -0.22f, 0.22f, -0.18f, 0.18f, -0.26f, 0.26f);
            }
            // Weighted braided gold-bell pendulums swinging crisply beside the cheeks!
            for (int side = 0; side < 2; ++side) {
                const int sTop = (side == 0) ? 3 : 5;
                const int sBot = sTop + 1;
                const float sw = (h.state == HAT_FLOATING) ? 0.036f * std::sin(clock * 2.5f + side * 1.9f + idx) : 0.0f;
                const float tX0 = std::clamp(localAccel.z * 0.058f + localVel.z * dragScale * 0.90f + localGravity.z * 0.034f * gravBoost + sw * 0.5f, -0.40f, 0.40f);
                const float tZ0 = std::clamp(-localAccel.x * 0.058f - localVel.x * dragScale * 0.90f - localGravity.x * 0.034f * gravBoost + sw, -0.40f, 0.40f);
                stepSeg(sTop, 24.0f, 2.2f, tX0, -localAngVel.y * 0.030f, tZ0, -0.42f, 0.42f, -0.22f, 0.22f, -0.42f, 0.42f);
                stepSeg(sBot, 18.0f, 1.8f, std::clamp(tX0 * 1.22f + prevX[sTop] * 0.30f, -0.46f, 0.46f),
                        -localAngVel.y * 0.042f, std::clamp(tZ0 * 1.22f + prevZ[sTop] * 0.30f, -0.46f, 0.46f),
                        -0.48f, 0.48f, -0.24f, 0.24f, -0.48f, 0.48f);
            }
        } else if (st == STYLE_COWBOY) {
            // 4: COWBOY — Rock-solid molded waxed saddle leather crown (0, 1)
            //             + ultra-light weightless 5-bone wind-fluttering side feather (2..6)!
            for (int s = 0; s < 2; ++s) {
                stepSeg(s, 240.0f, 21.0f,
                        std::clamp(-localAccel.z * 0.002f, -0.025f, 0.025f),
                        0.0f,
                        std::clamp(localAccel.x * 0.002f, -0.025f, 0.025f),
                        -0.03f, 0.03f, -0.02f, 0.02f, -0.03f, 0.03f);
            }
            const float spd = localVel.norm();
            const float flutterAmp = 0.022f + std::min(spd * 0.038f, 0.095f);
            for (int k = 0; k < 5; ++k) {
                const int s = 2 + k;
                const float fStiff = 64.0f - k * 9.0f;
                const float fDamp = 3.2f - k * 0.32f;
                const float flutter = flutterAmp * (0.45f + 0.22f * k) * std::sin(clock * 11.5f - k * 0.72f + idx);
                const float tX = std::clamp(-localAccel.z * (0.028f + 0.012f * k) - localVel.z * dragScale * (1.5f + 0.45f * k) + flutter * 0.55f + (k > 0 ? prevX[s - 1] * 0.34f : 0.0f), -0.34f, 0.34f);
                const float tY = std::clamp(-localAngVel.y * (0.045f + 0.018f * k) + flutter * 0.35f + (k > 0 ? prevY[s - 1] * 0.28f : 0.0f), -0.30f, 0.30f);
                const float tZ = std::clamp(-localAccel.y * (0.026f + 0.010f * k) + localAccel.x * (0.024f + 0.009f * k) + localVel.x * dragScale * (1.2f + 0.35f * k) + flutter + (k > 0 ? prevZ[s - 1] * 0.34f : 0.0f), -0.34f, 0.34f);
                stepSeg(s, fStiff, fDamp, tX, tY, tZ, -0.36f, 0.36f, -0.32f, 0.32f, -0.36f, 0.36f);
            }
        } else if (st == STYLE_KOI) {
            // 5: KOI — Plump silky fish head (0) + twin swimming organza side fins (1->2 left, 3->4 right)
            //          + lively upright curved dorsal/tail crest (5->6)!
            stepSeg(0, 82.0f, 6.2f,
                    std::clamp(-localAccel.z * 0.014f, -0.10f, 0.10f),
                    std::clamp(-localAngVel.y * 0.018f, -0.10f, 0.10f),
                    std::clamp(localAccel.x * 0.014f, -0.10f, 0.10f),
                    -0.12f, 0.12f, -0.12f, 0.12f, -0.12f, 0.12f);
            // Swimming organza pectoral fins with graceful phase-delayed aquatic wave!
            for (int side = 0; side < 2; ++side) {
                const int s0 = (side == 0) ? 1 : 3;
                const int s1 = s0 + 1;
                const float sgn = (side == 0) ? 1.0f : -1.0f;
                const float swim0 = 0.095f * std::sin(clock * 4.4f + side * 0.45f + idx);
                const float swim1 = 0.135f * std::sin(clock * 4.4f - 1.05f + side * 0.45f + idx);
                const float fX0 = std::clamp(-localAccel.z * 0.032f - localVel.z * dragScale * 1.45f + swim0 * 0.45f, -0.32f, 0.32f);
                const float fZ0 = std::clamp(-sgn * localAccel.y * 0.038f + localAccel.x * 0.025f + sgn * swim0, -0.34f, 0.34f);
                stepSeg(s0, 42.0f, 3.6f, fX0, -localAngVel.y * 0.042f, fZ0, -0.34f, 0.34f, -0.28f, 0.28f, -0.36f, 0.36f);
                stepSeg(s1, 28.0f, 2.6f, std::clamp(fX0 * 1.15f + prevX[s0] * 0.32f + swim1 * 0.55f, -0.40f, 0.40f),
                        -localAngVel.y * 0.058f + prevY[s0] * 0.30f, std::clamp(fZ0 * 1.10f + prevZ[s0] * 0.32f + sgn * swim1, -0.42f, 0.42f),
                        -0.42f, 0.42f, -0.34f, 0.34f, -0.44f, 0.44f);
            }
            // Upright curved dorsal/tail crest (tail_03 -> pom_pom): graceful S-curve tail swish!
            const float swish0 = 0.085f * std::sin(clock * 3.8f + idx * 1.1f);
            const float swish1 = 0.120f * std::sin(clock * 3.8f - 0.95f + idx * 1.1f);
            const float cX0 = std::clamp(-localAccel.z * 0.040f - localVel.z * dragScale * 1.35f + localGravity.z * 0.020f * gravBoost, -0.32f, 0.32f);
            const float cZ0 = std::clamp(localAccel.x * 0.042f + localVel.x * dragScale * 1.20f + swish0, -0.32f, 0.32f);
            stepSeg(5, 38.0f, 3.2f, cX0, -localAngVel.y * 0.055f + swish0 * 0.6f, cZ0, -0.34f, 0.34f, -0.32f, 0.32f, -0.34f, 0.34f);
            stepSeg(6, 24.0f, 2.4f, std::clamp(cX0 * 1.15f + prevX[5] * 0.34f, -0.40f, 0.40f),
                    -localAngVel.y * 0.072f + prevY[5] * 0.32f + swish1 * 0.7f,
                    std::clamp(cZ0 * 1.15f + prevZ[5] * 0.34f + swish1, -0.40f, 0.40f),
                    -0.42f, 0.42f, -0.38f, 0.38f, -0.42f, 0.42f);
        } else if (st == STYLE_STAR_BEANIE) {
            // 6: STAR BEANIE — Calm skull-hugging chunky wool beanie (ZERO frequent jiggle when worn!)
            //                  + critically damped, silky floating 3D Golden Starlight Halo anchor (3..6)!
            const float woolGain = (h.state == HAT_WORN) ? 0.0f : 1.0f;
            for (int s = 0; s < 3; ++s) {
                const float tX = std::clamp(-wornAccel.z * (0.008f * woolGain), -0.04f, 0.04f);
                const float tZ = std::clamp(wornAccel.x * (0.008f * woolGain), -0.04f, 0.04f);
                stepSeg(s, 220.0f, 26.0f, tX, 0.0f, tZ, -0.05f, 0.05f, -0.04f, 0.04f, -0.05f, 0.05f);
            }
            // Critically damped floating 3D Star Halo anchor: smooth gentle celestial lag, zero nervous vibration!
            for (int k = 0; k < 4; ++k) {
                const int s = 3 + k;
                const float hoverX = 0.018f * std::sin(clock * 1.6f + k * 0.35f + idx);
                const float hoverZ = 0.018f * std::cos(clock * 1.3f + k * 0.35f + idx);
                const float tX = std::clamp(-wornAccel.z * (0.012f + 0.004f * k) + hoverX + (k > 0 ? prevX[s - 1] * 0.22f : 0.0f), -0.14f, 0.14f);
                const float tY = std::clamp(-localAngVel.y * (0.024f + 0.006f * k) + (k > 0 ? prevY[s - 1] * 0.20f : 0.0f), -0.18f, 0.18f);
                const float tZ = std::clamp(wornAccel.x * (0.012f + 0.004f * k) + hoverZ + (k > 0 ? prevZ[s - 1] * 0.22f : 0.0f), -0.14f, 0.14f);
                stepSeg(s, 20.0f - k * 1.5f, 7.2f - k * 0.35f, tX, tY, tZ, -0.16f, 0.16f, -0.20f, 0.20f, -0.16f, 0.16f);
            }
        } else {
            // 7: PERSIMMON — Cohesive plump velvet dome (seg 0: ultra-gentle cushion sway, zero lobe crease!)
            //                + perky springy green calyx & curved stem on top (seg 1..2)
            //                + flush-mounted front medallion rides cohesively with dome (seg 3..6 = 0)!
            stepSeg(0, 118.0f, 12.5f,
                    std::clamp(-localAccel.z * 0.008f, -0.05f, 0.05f),
                    std::clamp(-localAngVel.y * 0.008f, -0.05f, 0.05f),
                    std::clamp(localAccel.x * 0.008f, -0.05f, 0.05f),
                    -0.06f, 0.06f, -0.05f, 0.05f, -0.06f, 0.06f);
            // Crisp bouncy green calyx & curved stem on top (crown_02 -> crown_03)
            for (int k = 0; k < 2; ++k) {
                const int s = 1 + k;
                const float stX = std::clamp(-localAccel.z * (0.032f + 0.016f * k) - localAngVel.x * 0.034f + (k > 0 ? prevX[s - 1] * 0.30f : 0.0f), -0.20f, 0.20f);
                const float stZ = std::clamp(localAccel.x * (0.032f + 0.016f * k) - localAngVel.z * 0.034f + (k > 0 ? prevZ[s - 1] * 0.30f : 0.0f), -0.20f, 0.20f);
                stepSeg(s, 122.0f - k * 24.0f, 5.2f - k * 0.9f, stX, -localAngVel.y * (0.022f + 0.012f * k), stZ, -0.22f, 0.22f, -0.18f, 0.18f, -0.22f, 0.22f);
            }
            // Front jade bead & gilded knot sit flush on the velvet belly -> zero pendulum shear!
            for (int s = 3; s < 7; ++s) {
                h.segAngleX[s] = 0.0f; h.segVelX[s] = 0.0f;
                h.segAngleY[s] = 0.0f; h.segVelY[s] = 0.0f;
                h.segAngleZ[s] = 0.0f; h.segVelZ[s] = 0.0f;
            }
        }
    }

    void processHandInteractions(bool interrupted, float dt, float contact = 0, float gap = 0) {
        if (interrupted) {
            for (int side = 0; side < 2; ++side) {
                handPinching[side] = false;
                handGrasping[side] = false;
            }
            for (int i = 0; i < HAT_COUNT; ++i) {
                if (hats[i].state == HAT_HELD) {
                    if ((hats[i].missedPinchSeconds += dt) >= .075f) {
                        launchHatToTarget(i,-1,false);
                    }
                }
            }
            for (int i = 0; i < SNOWBALL_COUNT; ++i) {
                auto& b=snowballs[i];
                if (b.state == SNOW_HELD && (b.missedPinchSeconds+=dt)>=.075f) returnProp(b);
            }
            return;
        }

        const Vec3 gazeDir = lastGazeDir.normalizedOr(playerFwd);

        // STRICT RIGHT-HAND (side == 1) THUMB + INDEX PINCH ONLY FOR BOTH HATS AND SNOWBALLS!
        // Objects NEVER react unless right thumb + index freshly pinch directly on that object!
        const int side = 1;
        int heldIdx = -1;
        for (int i = 0; i < HAT_COUNT; ++i) {
            if (hats[i].state == HAT_HELD && hats[i].heldHand == side) {
                heldIdx = i;
                break;
            }
        }
        int heldSnow = -1;
        for (int i = 0; i < SNOWBALL_COUNT; ++i) {
            if (snowballs[i].state == SNOW_HELD && snowballs[i].heldHand == side) {
                heldSnow = i;
                break;
            }
        }

        if (!handValid[side]) {
            // Brief loss behind the brim is not an intentional toss.
            if (heldIdx >= 0 && (hats[heldIdx].missedPinchSeconds += dt) >= .075f) {
                launchHatToTarget(heldIdx,-1,false);
            }
            if (heldSnow>=0 && (snowballs[heldSnow].missedPinchSeconds+=dt)>=.075f)
                returnProp(snowballs[heldSnow]);
            handPinching[side] = false;
            prevHandPinching[side] = false;
            handGrasping[side] = false;
            return;
        }

        const Vec3 regVel = palmHistory[side].releaseVelocity();
        const float peakFwd = palmHistory[side].peakForwardSpeed(gazeDir);
        const float fwdSpeed = std::max(regVel.dot(gazeDir), peakFwd);
        const bool justPinched = handPinching[side] && !prevHandPinching[side];

        if (heldIdx >= 0) {
            HatSim& current = hats[heldIdx];
            if (current.missedPinchSeconds > 0.f) {
                const Vec3 before = current.pos + current.rot.rotate(current.pinchLocal * current.scale);
                current.missedPinchSeconds = 0.f;
                handPinchVel[side] = {};
                handPinchAccel[side] = {};
                if (!handPinching[side] || (handPinchPos[side] - before).normSq() > .14f*.14f) {
                    launchHatToTarget(heldIdx,-1,false);
                    return;
                }
            }
            // A closed pinch remains a hold even during a vigorous shake.
            if (!handPinching[side]) {
                HatSim& held = hats[heldIdx];
                const Vec3 last = handPinchPos[side] - held.rot.rotate(held.pinchLocal * held.scale);
                // Ignore a tracking discontinuity on the very frame the fingers separate.
                if ((last - held.pos).normSq() <= .13f * .13f) held.pos = last;
                const bool toss = regVel.dot(gazeDir) > 0.24f ||
                    (peakFwd > 0.75f && handPinchVel[side].dot(gazeDir) > 0.15f);
                launchHatToTarget(heldIdx, toss ? focusedTarget : -1, toss);
            }
        } else if (heldSnow >= 0) {
            auto& b=snowballs[heldSnow];
            if (b.missedPinchSeconds>0.f) {
                const Vec3 prev=b.pos+b.rot.rotate(b.grip.local*b.radius);
                b.missedPinchSeconds=0.f;
                if (!handPinching[side] || (handPinchPos[side]-prev).normSq()>.14f*.14f) {
                    returnProp(b);
                    return;
                }
            }
            if (!handPinching[side]) {
                const bool toss = regVel.dot(gazeDir) > .24f ||
                    (peakFwd > .75f && handPinchVel[side].dot(gazeDir) > .15f);
                if (toss) releaseHeldSnowball(heldSnow,side,fwdSpeed);
                else returnProp(b);
            }
        } else if (justPinched && !handNeedUnpinch[side]) {
            // STRICT EDGE-TRIGGERED PINCH ON OBJECT: only grabs if right thumb+index freshly pinch ON the object!
            int bestHat = -1;
            float bestHatDist = HAT_GRAB_RADIUS;
            for (int i = 0; i < HAT_COUNT; ++i) {
                if (hats[i].state != HAT_FLOATING || !hats[i].visible || hats[i].scale < .08f) continue;
                if (contact != 0 && hats[i].winterId > 0) {
                    if (contact == static_cast<float>(i+1) && gap >= 0 && gap < .029f) {
                        bestHat = i;
                        bestHatDist = gap;
                    }
                    continue;
                }
                const Vec3 hatCenter = hats[i].pos + hats[i].rot.rotate({0.0f, 0.09f, 0.0f});
                const float d = (handPinchPos[side] - hatCenter).norm();
                if (d < bestHatDist) {
                    bestHatDist = d;
                    bestHat = i;
                }
            }
            int bestSnow = -1;
            float bestSnowDist = SNOWBALL_GRAB_RADIUS;
            for (int i = 0; i < SNOWBALL_COUNT; ++i) {
                const auto& b=snowballs[i];
                if (b.state!=SNOW_FLOATING || b.radius<.018f ||
                    ((readyProps&64) && !(readyProps & (1<<b.propId)))) continue;
                const float d = (handPinchPos[side] - snowballs[i].pos).norm();
                if (d < bestSnowDist && d<=b.radius+.019f) {
                    bestSnowDist = d;
                    bestSnow = i;
                }
            }

            if (bestSnow >= 0 && (bestHat < 0 || bestSnowDist < bestHatDist)) {
                SnowballSim& sb = snowballs[bestSnow];
                sb.state = SNOW_HELD;
                sb.heldHand = side;
                sb.targetIndex = focusedTarget;
                sb.grip.begin(handPalmRot[side],handPinchPos[side],sb.pos,sb.rot,sb.radius);
                sb.missedPinchSeconds=0;
                palmHistory[side].clear();
            } else if (bestHat >= 0) {
                HatSim& h = hats[bestHat];
                h.state = HAT_HELD;
                h.heldHand = side;
                h.missedPinchSeconds = 0.f;
                h.targetIndex = -1;
                h.useFreeTarget = false;
                // Invert the displayed TRS once. Never clamp an off-centre grip toward the crown.
                h.grip.begin(handPalmRot[side],handPinchPos[side],h.pos,h.rot,h.scale);
                h.pinchLocal=h.grip.local;
                for (int s = 0; s < 7; ++s) {
                    h.segVelZ[s] += -2.6f * (0.45f + 0.20f * s);
                }
                palmHistory[side].clear();
                pendingEvent = EVT_GRABBED;
                pendingEventHat = bestHat;
            }
        }
        (void)dt;
    }

    void tick(float rawDt, const float* in, int inLen, float* out, int outLen) {
        if (!in || !out || inLen < INPUT_SIZE || outLen < OUTPUT_SIZE) return;

        int eventCode = pendingEvent;
        int eventHat = pendingEventHat;
        pendingEvent = EVT_NONE;
        pendingEventHat = -1;

        HandSnapshot rawHands[2]{};
        std::memcpy(&rawHands[0], in + IN_LEFT_HAND, sizeof(HandSnapshot));
        std::memcpy(&rawHands[1], in + IN_RIGHT_HAND, sizeof(HandSnapshot));

        if (std::isfinite(in[IN_FLOOR_Y])) {
            setFloor(in[IN_FLOOR_Y]);
        }

        const bool headValid = std::isfinite(in[IN_HEAD_X]) &&
                               std::isfinite(in[IN_HEAD_Y]) &&
                               std::isfinite(in[IN_HEAD_Z]);
        if (headValid) {
            hasLiveHead = true;
            playerEye = {in[IN_HEAD_X], in[IN_HEAD_Y], in[IN_HEAD_Z]};
        }
        if (std::isfinite(in[IN_FWD_X]) && std::isfinite(in[IN_FWD_Z])) {
            Vec3 f{in[IN_FWD_X], 0.0f, in[IN_FWD_Z]};
            if (f.normSq() > 0.01f) playerFwd = f.normalizedOr({0.0f, 0.0f, -1.0f});
        }

        // Read tracked people/head targets from Kotlin perception/demo layer
        for (int i = 0; i < MAX_TARGETS; ++i) {
            const int base = targetBase(i);
            TrackedPerson& tp = targets[i];
            if (i >= BASE_TARGETS && inLen < CROWD_INPUT_SIZE) {
                tp = TrackedPerson{};
                continue;
            }
            // A recycled detector slot is not the previous wearer.
            if (inLen >= CROWD_INPUT_SIZE && in[base] > .5f && trackEpoch[i] != in[IN_EPOCHS+i]) {
                trackEpoch[i] = in[IN_EPOCHS+i];
                for(auto& sb:snowballs) if(sb.targetIndex==i) sb.targetIndex=-1;
                for (auto& h : hats) {
                    if (h.useFreeTarget || h.targetIndex != i ||
                        (h.state != HAT_WORN && h.state != HAT_FLYING)) continue;
                    h.state = HAT_HIDDEN;
                    h.visible = false;
                    h.targetIndex = -1;
                }
            }
            tp.valid = in[base + 0] > 0.5f;
            tp.inFrame = tp.valid && (in[base + 1] > 0.5f);
            if (tp.valid) {
                tp.headPos = {in[base + 2], in[base + 3], in[base + 4]};
                tp.headRot = Quat{in[base + 5], in[base + 6], in[base + 7], in[base + 8]}.normalized();
                tp.headScale = std::clamp(in[base + 9], 0.65f, 1.45f);
                tp.confidence = in[base + 10];
            }
        }

        // Update eye-gaze / head-gaze target selection & persist live 3D gaze ray for straight-line throwing
        Vec3 gazeOrigin = playerEye;
        Vec3 gazeDir = playerFwd;
        if (in[IN_GAZE_VALID] > 0.5f &&
            std::isfinite(in[IN_GAZE_OX]) && std::isfinite(in[IN_GAZE_DX])) {
            gazeOrigin = {in[IN_GAZE_OX], in[IN_GAZE_OY], in[IN_GAZE_OZ]};
            gazeDir = Vec3{in[IN_GAZE_DX], in[IN_GAZE_DY], in[IN_GAZE_DZ]}.normalizedOr(playerFwd);
        }
        lastGazeOrigin = gazeOrigin;
        lastGazeDir = gazeDir;
        lastGazeHitDist = in[IN_GAZE_HIT_DIST];
        updateGazeTarget(gazeOrigin, gazeDir);
        updateGazeHat(gazeOrigin, gazeDir);

        // Parse 2-finger pinch (hat) AND 5-finger whole-hand grasp (snowball) with hysteresis
        const float dt = std::clamp(std::isfinite(rawDt) ? rawDt : 0.0f, 0.0f, 0.05f);
        const bool interrupted = in[IN_INTERRUPTED] > 0.5f;
        int handMask = 0;
        for (int side = 0; side < 2; ++side) {
            handValid[side] = (!interrupted) && (rawHands[side].valid > 0.5f);
            if (handValid[side]) {
                handMask |= (1 << side);
                const Vec3 thumb{rawHands[side].thumbTip[0], rawHands[side].thumbTip[1], rawHands[side].thumbTip[2]};
                const Vec3 index{rawHands[side].indexTip[0], rawHands[side].indexTip[1], rawHands[side].indexTip[2]};
                const Vec3 middle{rawHands[side].middleTip[0], rawHands[side].middleTip[1], rawHands[side].middleTip[2]};
                const Vec3 ring{rawHands[side].ringTip[0], rawHands[side].ringTip[1], rawHands[side].ringTip[2]};
                const Vec3 little{rawHands[side].littleTip[0], rawHands[side].littleTip[1], rawHands[side].littleTip[2]};
                const Vec3 palm{rawHands[side].palmPos[0], rawHands[side].palmPos[1], rawHands[side].palmPos[2]};

                // (b) 2-finger thumb + index pinch (strict edge-triggered pickup for BOTH Hats & Snowballs!)
                prevHandPinching[side] = handPinching[side];
                const float pinchDist = (thumb - index).norm();
                handPinching[side] = handPinching[side]
                    ? (pinchDist < PINCH_EXIT_DIST)
                    : (pinchDist < PINCH_ENTER_DIST);
                if (!handPinching[side]) handNeedUnpinch[side] = false;

                // (a) 5-finger whole-hand grasp around palm (for Snowball!)
                const Vec3 cupRef = (palm.normSq() > 1e-6f) ? palm : ((thumb + index + middle) * (1.0f / 3.0f));
                const float dThumb = (thumb - cupRef).norm();
                const float dIndex = (index - cupRef).norm();
                const float dMiddle = (middle - cupRef).norm();
                const float dRing = (ring - cupRef).norm();
                const float dLittle = (little - cupRef).norm();
                const float avg3 = (dMiddle + dRing + dLittle) * (1.0f / 3.0f);
                const float avg4 = (dIndex + dMiddle + dRing + dLittle) * 0.25f;
                if (handGrasping[side]) {
                    handGrasping[side] = (avg3 < 0.095f && avg4 < 0.096f);
                } else {
                    handGrasping[side] = (avg3 < 0.080f && avg4 < 0.082f && dIndex < 0.088f && dThumb < 0.088f);
                }
                if (!handGrasping[side]) handNeedOpenGrasp[side] = false;

                prevHandPinchPos[side] = handPinchPos[side];
                prevHandPinchVel[side] = handPinchVel[side];
                handPinchPos[side] = (thumb + index) * 0.5f;
                handPalmPos[side] = palm;
                handGraspPos[side] = (palm.normSq() > 1e-6f)
                    ? (palm * 0.65f + (thumb + index + middle) * (0.35f / 3.0f))
                    : handPinchPos[side];
                // A wrist turn about a fixed pinch is not a forward throw.
                if (handPinching[side] || !prevHandPinching[side])
                    palmHistory[side].add(dt, handPinchPos[side]);
                if (dt > 1e-5f) {
                    const Vec3 instV = (handPinchPos[side] - prevHandPinchPos[side]) * (1.0f / dt);
                    handPinchVel[side] = Vec3::lerp(handPinchVel[side], instV, 1.0f - std::exp(-30.0f * dt));
                    const Vec3 instA = (handPinchVel[side] - prevHandPinchVel[side]) * (1.0f / dt);
                    const Vec3 clampedA{
                        std::clamp(instA.x, -26.0f, 26.0f),
                        std::clamp(instA.y, -26.0f, 26.0f),
                        std::clamp(instA.z, -26.0f, 26.0f)
                    };
                    handPinchAccel[side] = Vec3::lerp(handPinchAccel[side], clampedA, 1.0f - std::exp(-20.0f * dt));
                }
                handPalmRot[side] = Quat{
                    rawHands[side].palmQuat[0],
                    rawHands[side].palmQuat[1],
                    rawHands[side].palmQuat[2],
                    rawHands[side].palmQuat[3]
                }.normalized();
            } else {
                handPinching[side] = false;
                prevHandPinching[side] = false;
                handNeedUnpinch[side] = false;
                handGrasping[side] = false;
                handNeedOpenGrasp[side] = false;
                palmHistory[side].clear();
            }
        }

        // Process explicit UI / Doubao voice / gesture commands
        const int cmd = static_cast<int>(in[IN_COMMAND]);
        const int cmdArg = static_cast<int>(in[IN_COMMAND_ARG]);
        if (cmd == CMD_RECENTER && headValid) {
            recenter(playerEye.x, playerEye.y, playerEye.z, playerFwd.x, playerFwd.z);
            eventCode = EVT_RECENTERED;
        } else if (cmd == CMD_RECALL_ALL) {
            resetHatsToFloat(true);
            eventCode = EVT_RECALLED;
        } else if (cmd==CMD_FIRE_LOAD) {
            if(in[IN_RIGHT_HAND]<.5f && cmdArg>=0 && cmdArg<(WINTER_COUNT+PROP_COUNT)*10) {
                int key=cmdArg/10;
                fireBore(key<WINTER_COUNT,cmdArg%10,in+IN_LAUNCH_RAY,key,
                         in[IN_LAUNCH_TARGET],in[IN_LAUNCH_EPOCH],in[IN_LAUNCH_RANGE]);
            }
        } else if (cmd==CMD_FIRE_HAT || cmd==CMD_FIRE_PROP) {
            if(in[IN_RIGHT_HAND]<.5f) fireBore(cmd==CMD_FIRE_HAT,cmdArg,in+IN_LAUNCH_RAY);
        } else if (cmd == CMD_THROW_HAT) {
            int chosen = (cmdArg >= 0 && cmdArg < HAT_COUNT) ? cmdArg : -1;
            if (chosen < 0) {
                for (int i = 0; i < HAT_COUNT; ++i) {
                    if (hats[i].state == HAT_FLOATING) { chosen = i; break; }
                }
            }
            if (chosen >= 0) {
                // Pick focused target, or fly directly along eye-gaze to real MR person's head!
                launchHatToTarget(chosen, focusedTarget, true);
            }
        } else if (cmd == CMD_RECOLOR_HAT) {
            recolorHat(cmdArg);
        } else if (cmd == CMD_SWIPE_DRESS_ALL) {
            dressAllTargetsInView();
        } else if (cmd == CMD_THROW_SNOWBALL) {
            throwSnowball(cmdArg, handValid[1] ? 1 : 0);
        } else if (cmd == CMD_SET_STYLE) {
            setPreferredStyle(cmdArg);
        }

        // Step strict right-hand thumb+index pinch pickup/release & auto-replenish tray
        // (Disabled automatic wand-swipe so waving right hand never accidentally shoots hats!)
        if (calibrated) {
            // Grab against the previously rendered frame before advancing the racks.
            readyProps=static_cast<int>(in[IN_PROP_READY]);
            processHandInteractions(interrupted, dt, in[IN_CONTACT_SLOT], in[IN_CONTACT_METERS]);
            updateRings(dt);
            if (swipeCooldown > 0.0f) swipeCooldown = std::max(0.0f, swipeCooldown - dt);
            if (snowballThrowCooldown > 0.0f) snowballThrowCooldown = std::max(0.0f, snowballThrowCooldown - dt);
            updateTrayReplenish(dt);
        }

        // Fixed 480 Hz physics integration (capped at 16 substeps to prevent catch-up frame-time spikes)
        accumulator += dt;
        int stepsThisFrame = 0;
        while (accumulator >= FIXED_DT && stepsThisFrame < 16) {
            clock += FIXED_DT;
            totalSubsteps++;
            for (int i = 0; i < HAT_COUNT; ++i) {
                stepHatPhysics(i, FIXED_DT);
            }
            stepSnowballs(FIXED_DT);
            accumulator -= FIXED_DT;
            stepsThisFrame++;
        }

        if (pendingEvent != EVT_NONE) {
            eventCode = pendingEvent;
            eventHat = pendingEventHat;
            pendingEvent = EVT_NONE;
            pendingEventHat = -1;
        }

        // Pack outputs into flat buffer
        std::memset(out, 0, sizeof(float) * OUTPUT_SIZE);

        int heldHat = -1;
        int wornCount = 0;
        for (int i = 0; i < HAT_COUNT; ++i) {
            if (hats[i].state == HAT_HELD) heldHat = i;
            if (hats[i].state == HAT_WORN && hats[i].visible) wornCount++;
        }

        out[OUT_CALIBRATED] = calibrated ? 1.0f : 0.0f;
        out[OUT_ANCHOR_X] = anchorPos.x;
        out[OUT_ANCHOR_Y] = anchorPos.y;
        out[OUT_ANCHOR_Z] = anchorPos.z;
        out[OUT_ANCHOR_QX] = anchorRot.x;
        out[OUT_ANCHOR_QY] = anchorRot.y;
        out[OUT_ANCHOR_QZ] = anchorRot.z;
        out[OUT_ANCHOR_QW] = anchorRot.w;
        out[OUT_CLOCK] = clock;
        out[OUT_SUBSTEPS] = static_cast<float>(stepsThisFrame);
        out[OUT_FOCUSED_TARGET] = static_cast<float>(focusedTarget);
        out[OUT_HELD_HAT] = static_cast<float>(heldHat);
        out[OUT_HAND_MASK] = static_cast<float>(handMask);
        out[OUT_FLOOR_Y] = floorY;
        out[OUT_WORN_COUNT] = static_cast<float>(wornCount);
        out[OUT_EVENT] = static_cast<float>(eventCode);
        out[OUT_EVENT_HAT] = static_cast<float>(eventHat);
        out[OUT_REPLENISH_HAT] = static_cast<float>(pendingReplenishHat);
        pendingReplenishHat = -1;

        for (int i = 0; i < HAT_COUNT; ++i) {
            out[OUT_HAT_COLOR_BASE + i] = static_cast<float>(hats[i].colorId);
            out[OUT_HAT_MAGIC_BASE + i] = (hats[i].state == HAT_FLYING) ? 1.0f : hats[i].magicBurst;
        }
        out[OUT_FOCUSED_HAT] = static_cast<float>(focusedHat);
        out[OUT_GESTURE_FLAGS] = static_cast<float>(pendingGestureFlags);
        pendingGestureFlags = 0;

        for (int i = 0; i < HAT_COUNT; ++i) {
            const HatSim& h = hats[i];
            const int base = OUT_HEADER_SIZE + i * OUT_HAT_STRIDE;
            out[base + 0] = static_cast<float>(h.state);
            out[base + 1] = h.visible ? 1.0f : 0.0f;
            out[base + 2] = static_cast<float>(h.targetIndex);
            out[base + 3] = h.pos.x;
            out[base + 4] = h.pos.y;
            out[base + 5] = h.pos.z;
            out[base + 6] = h.rot.x;
            out[base + 7] = h.rot.y;
            out[base + 8] = h.rot.z;
            out[base + 9] = h.rot.w;
            out[base + 10] = h.scale;
            out[base + 11] = h.pinchAmount;

            const int bBase = base + OUT_HAT_HEADER;
            auto writeBone = [&](int boneIdx, const Vec3& dp, const Quat& dq) {
                const int o = bBase + boneIdx * OUT_BONE_STRIDE;
                out[o + 0] = dp.x;
                out[o + 1] = dp.y;
                out[o + 2] = dp.z;
                out[o + 3] = dq.x;
                out[o + 4] = dq.y;
                out[o + 5] = dq.z;
                out[o + 6] = dq.w;
            };

            // Fast path: hidden hats skip all 12 bone quaternion/trig evaluations (identity quat w=1)!
            if (!h.visible || h.state == HAT_HIDDEN) {
                for (int b = 0; b < BONE_COUNT; ++b) {
                    out[bBase + b * OUT_BONE_STRIDE + 6] = 1.0f;
                }
                continue;
            }

            const HatMaterialProfile& mpOut = MATERIAL_PROFILES[std::clamp(h.styleId, 0, STYLE_COUNT - 1)];

            // Bone 0: hat_root (material-scaled downward seat-in on landing + pinch stretch + brow nod)
            const float pinchStretchY = -0.016f * h.pinchAmount * mpOut.pinchSagScale;
            writeBone(
                BONE_HAT_ROOT,
                {0.0f, -h.settleSquash * 0.014f * mpOut.squashScale + h.crownBounceY * 0.30f + pinchStretchY, 0.0f},
                Quat::fromEulerXYZ(h.wearNod, 0.0f, h.wearRoll)
            );

            // Bones 1..4: directional brim flex bones (material-scaled: soft knit droops, stiff leather holds crisp!)
            const float brimDroopY = -0.026f * h.pinchAmount * mpOut.pinchSagScale;
            const float brimDroopAng = 0.24f * h.pinchAmount * mpOut.pinchSagScale;
            writeBone(BONE_BRIM_FRONT, {0.0f, h.brimFlex[0] * 0.45f + brimDroopY,  h.brimFlex[0]}, Quat::fromAxisAngle({1.0f, 0.0f, 0.0f}, -h.brimFlex[0] * 7.5f + brimDroopAng));
            writeBone(BONE_BRIM_BACK,  {0.0f, h.brimFlex[1] * 0.45f + brimDroopY, -h.brimFlex[1]}, Quat::fromAxisAngle({1.0f, 0.0f, 0.0f},  h.brimFlex[1] * 7.5f - brimDroopAng));
            writeBone(BONE_BRIM_LEFT,  { h.brimFlex[2], h.brimFlex[2] * 0.45f + brimDroopY, 0.0f}, Quat::fromAxisAngle({0.0f, 0.0f, 1.0f},  h.brimFlex[2] * 7.5f - brimDroopAng));
            writeBone(BONE_BRIM_RIGHT, {-h.brimFlex[3], h.brimFlex[3] * 0.45f + brimDroopY, 0.0f}, Quat::fromAxisAngle({0.0f, 0.0f, 1.0f}, -h.brimFlex[3] * 7.5f + brimDroopAng));

            // Bones 5..11: 7-bone material-specific soft-body / rigid-spring / tassel chain
            for (int s = 0; s < 7; ++s) {
                const Quat dq = Quat::fromEulerXYZ(h.segAngleX[s], h.segAngleY[s], h.segAngleZ[s]);
                const bool isRigidCoin = (h.styleId == STYLE_CAISHEN && (s == 1 || s == 2));
                const float haloHoverY = (h.styleId == STYLE_STAR_BEANIE && s == 6)
                    ? (0.008f * std::sin(clock * 2.4f + i * 1.7f) + h.crownBounceY * 0.85f)
                    : 0.0f;
                const float stretchY = isRigidCoin
                    ? 0.0f
                    : ((h.pinchAmount * mpOut.pinchSagScale * (s < 3 ? 0.009f : -0.004f))
                       + h.crownBounceY * (s < 3 ? 0.75f : 0.42f) + haloHoverY);
                writeBone(BONE_CROWN_01 + s, {0.0f, stretchY, 0.0f}, dq);
            }
        }

        // Pack 4 procedural snowball states [608..655]
        for (int i = 0; i < SNOWBALL_COUNT; ++i) {
            const SnowballSim& sb = snowballs[i];
            const int sBase = OUT_SNOWBALL_BASE + i * OUT_SNOWBALL_STRIDE;
            out[sBase + 0] = static_cast<float>(sb.state);
            out[sBase + 1] = static_cast<float>(sb.targetIndex);
            out[sBase + 2] = sb.pos.x;
            out[sBase + 3] = sb.pos.y;
            out[sBase + 4] = sb.pos.z;
            out[sBase + 5] = sb.vel.x;
            out[sBase + 6] = sb.vel.y;
            out[sBase + 7] = sb.vel.z;
            out[sBase + 8] = sb.radius;
            // Canonical unit quaternion, non-negative w reconstructed by SimFrame.
            const float sign=sb.rot.w<0 ? -1.f : 1.f;
            out[sBase+9] = sb.rot.x*sign;
            out[sBase+10] = sb.rot.y*sign;
            out[sBase+11] = sb.rot.z*sign;
            out[OUT_GESTURE_FLAGS] += static_cast<float>(sb.propId << (8+3*i));
        }

        // Pack 6 hat blessing styles [656..661] + preferred style mode [662]
        for (int i = 0; i < HAT_COUNT; ++i) {
            out[OUT_HAT_STYLE_BASE + i] = static_cast<float>(hats[i].styleId | (hats[i].hoodProp<<4));
        }
        out[OUT_PREFERRED_STYLE] = static_cast<float>(preferredStyle);
        uint32_t variants = 0;
        for (int i = 0; i < HAT_COUNT; ++i)
            variants |= static_cast<uint32_t>(hats[i].winterId) << (4 * i);
        out[OUT_WINTER_IDS] = static_cast<float>(variants);
    }
};

} // namespace xmas
