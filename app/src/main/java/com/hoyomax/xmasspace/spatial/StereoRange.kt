package com.hoyomax.xmasspace.spatial

import android.os.SharedMemory
import android.util.Log
import com.pico.spatial.ml.readback.readbackContentSuspend
import com.pico.spatial.ml.securemr.GlobalTensor
import com.pico.spatial.ml.securemr.Pipeline
import com.pico.spatial.ml.securemr.SpatialMLSession
import com.pico.spatial.ml.securemr.Tensor
import java.nio.ByteOrder
import kotlin.math.abs
import kotlin.math.roundToInt

/** Probe the face region of the *same* exposure as the detector. Never queue camera frames. */
internal class StereoRange(
    session: SpatialMLSession, left: GlobalTensor, right: GlobalTensor,
    stamp: GlobalTensor, intrinsics: GlobalTensor
) {
    private val uv = session.newGlobalTensor(Tensor.Point2ArrayInitInfo(Tensor.DataType.INT32, 9))
    private val xyz = session.newGlobalTensor(Tensor.Point3ArrayInitInfo(Tensor.DataType.FLOAT32, 9))
    private val graph = session.newPipeline()
    private val points = graph.newPlaceholderLike(uv)
    private val l = graph.newPlaceholderLike(left)
    private val r = graph.newPlaceholderLike(right)
    private val time = graph.newPlaceholderLike(stamp)
    private val k = graph.newPlaceholderLike(intrinsics)
    private val result = graph.newPlaceholderLike(xyz)
    private val bindings = mapOf(points to uv, l to left, r to right, time to stamp, k to intrinsics, result to xyz)
    private val values = FloatArray(9)
    private var count = 0

    init { graph.uvTo3DInCameraSpace(points, time, k, l, r, result) }

    suspend fun measure(x: Float, y: Float, width: Float, after: Pipeline.RunTask): Float {
        val stride = (width * 0.31f).coerceIn(3f, 24f)
        SharedMemory.create("hat_uv", 9 * 2 * Int.SIZE_BYTES).use { mem ->
            val buf = mem.mapReadWrite().order(ByteOrder.nativeOrder())
            try {
                for (row in -1..1) for (col in -1..1) {
                    buf.putInt((x + col * stride).roundToInt().coerceIn(1, 638))
                    buf.putInt((y + row * stride).roundToInt().coerceIn(1, 478))
                }
            } finally { SharedMemory.unmap(buf) }
            uv.tensorResource = mem
        }
        graph.submit(bindings, null, after)
        var n = 0
        xyz.readbackContentSuspend().use { read ->
            val data = read.buffer.duplicate().order(ByteOrder.nativeOrder())
            data.rewind()
            while (data.remaining() >= 12 && n < 9) {
                data.float
                data.float
                val z = abs(data.float)
                if (count == 0 && n == 0) Log.i("XmasSpace", "stereo first Z=$z")
                val distance = if (z > 100f) z * .001f else z
                if (distance in .32f..5.8f) values[n++] = distance
            }
        }
        count++
        if (n < 5) return 0f
        values.sort(0, n)
        val median = values[n / 2]
        if (values[n * 3 / 4] - values[n / 4] > .10f * median) return 0f
        return median
    }
}
