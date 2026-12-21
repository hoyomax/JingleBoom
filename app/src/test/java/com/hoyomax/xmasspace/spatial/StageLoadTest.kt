package com.hoyomax.xmasspace.spatial

import kotlinx.coroutines.runBlocking
import org.junit.Assert.assertEquals
import org.junit.Test

class StageLoadTest {
    @Test
    fun uploadBatchesRunsAllJobsInOrder() = runBlocking {
        val attached = ArrayList<Int>()
        var wakes = 0
        val jobs = (1..9).map { id ->
            {
                val computed = id * 10
                val bind: () -> Unit = { attached.add(computed) }
                bind
            }
        }
        val progress=ArrayList<Float>()
        uploadBatches(jobs, awaitDisplay = { wakes++ }, batchSize = 4) {
            assertEquals(attached.size/9f,it,.0001f)
            progress.add(it)
        }
        assertEquals(listOf(4/9f,8/9f,1f),progress)
        assertEquals(listOf(10, 20, 30, 40, 50, 60, 70, 80, 90), attached)
        assertEquals(6, wakes) // 3 batches x 2 display gates
    }
}
