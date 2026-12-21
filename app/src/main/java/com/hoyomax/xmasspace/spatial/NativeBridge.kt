package com.hoyomax.xmasspace.spatial

/**
 * JNI bridge to the ARM64 C++17 simulation core (`libxmas_sim.so`).
 */
object NativeBridge {
    init {
        System.loadLibrary("xmas_sim")
    }

    external fun version(): Int
    external fun reset()
    external fun seed(hx: Float, hy: Float, hz: Float, fx: Float, fy: Float, fz: Float)
    external fun recenter(hx: Float, hy: Float, hz: Float, fx: Float, fz: Float)
    external fun setFloor(floorY: Float)
    external fun tick(dt: Float, input: FloatArray, output: FloatArray)
}
