#pragma once

#include <cmath>

namespace xmas {

struct Vec3 {
    float x = 0.0f;
    float y = 0.0f;
    float z = 0.0f;

    Vec3 operator+(const Vec3& o) const { return {x + o.x, y + o.y, z + o.z}; }
    Vec3 operator-(const Vec3& o) const { return {x - o.x, y - o.y, z - o.z}; }
    Vec3 operator-() const { return {-x, -y, -z}; }
    Vec3 operator*(float s) const { return {x * s, y * s, z * s}; }

    float dot(const Vec3& o) const { return x * o.x + y * o.y + z * o.z; }
    Vec3 cross(const Vec3& o) const {
        return {
            y * o.z - z * o.y,
            z * o.x - x * o.z,
            x * o.y - y * o.x
        };
    }
    float normSq() const { return x * x + y * y + z * z; }
    float norm() const { return std::sqrt(normSq()); }

    Vec3 normalizedOr(const Vec3& fallback) const {
        const float lenSq = normSq();
        if (lenSq < 1e-8f) return fallback;
        const float inv = 1.0f / std::sqrt(lenSq);
        return {x * inv, y * inv, z * inv};
    }

    static Vec3 lerp(const Vec3& a, const Vec3& b, float t) {
        return a + (b - a) * t;
    }
};

struct Quat {
    float x = 0.0f;
    float y = 0.0f;
    float z = 0.0f;
    float w = 1.0f;

    Quat normalized() const {
        const float n = std::sqrt(x * x + y * y + z * z + w * w);
        if (n < 1e-7f) return {0.0f, 0.0f, 0.0f, 1.0f};
        const float inv = 1.0f / n;
        return {x * inv, y * inv, z * inv, w * inv};
    }

    Quat conjugate() const { return {-x, -y, -z, w}; }

    static Quat fromYaw(float radians) {
        const float half = 0.5f * radians;
        return {0.0f, std::sin(half), 0.0f, std::cos(half)};
    }

    static Quat fromAxisAngle(const Vec3& axis, float radians) {
        const Vec3 u = axis.normalizedOr({0.0f, 1.0f, 0.0f});
        const float half = 0.5f * radians;
        const float s = std::sin(half);
        return {u.x * s, u.y * s, u.z * s, std::cos(half)};
    }

    static Quat fromEulerXYZ(float rx, float ry, float rz) {
        return fromAxisAngle({0.0f, 1.0f, 0.0f}, ry) *
               fromAxisAngle({1.0f, 0.0f, 0.0f}, rx) *
               fromAxisAngle({0.0f, 0.0f, 1.0f}, rz);
    }

    Quat operator*(const Quat& r) const {
        return {
            w * r.x + x * r.w + y * r.z - z * r.y,
            w * r.y - x * r.z + y * r.w + z * r.x,
            w * r.z + x * r.y - y * r.x + z * r.w,
            w * r.w - x * r.x - y * r.y - z * r.z
        };
    }

    Vec3 rotate(const Vec3& v) const {
        const Vec3 qv{x, y, z};
        const Vec3 t = {
            2.0f * (qv.y * v.z - qv.z * v.y),
            2.0f * (qv.z * v.x - qv.x * v.z),
            2.0f * (qv.x * v.y - qv.y * v.x)
        };
        return {
            v.x + w * t.x + (qv.y * t.z - qv.z * t.y),
            v.y + w * t.y + (qv.z * t.x - qv.x * t.z),
            v.z + w * t.z + (qv.x * t.y - qv.y * t.x)
        };
    }

    static Quat nlerp(const Quat& a, const Quat& b, float t) {
        float dot = a.x * b.x + a.y * b.y + a.z * b.z + a.w * b.w;
        Quat bb = dot < 0.0f ? Quat{-b.x, -b.y, -b.z, -b.w} : b;
        return Quat{
            a.x + (bb.x - a.x) * t,
            a.y + (bb.y - a.y) * t,
            a.z + (bb.z - a.z) * t,
            a.w + (bb.w - a.w) * t
        }.normalized();
    }
};

} // namespace xmas
