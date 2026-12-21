package com.hoyomax.xmasspace.spatial

import kotlin.math.*

/** Intersect each jet axis with the measured floor in the upright carrier frame. */
internal class NoelFootlight {
    var x=0f; private set
    var y=0f; private set
    var z=0f; private set
    var size=0f; private set
    fun project(i:Int,altitude:Float,tiltX:Float,tiltZ:Float):Boolean {
        size=0f
        val gap=altitude-.6383698f
        if(!gap.isFinite() || gap<=.004f || gap>=1.12f)return false
        val side=if(i<2)-1f else 1f
        val fore=if(i%2==0)1f else -1f
        // Local thrust is Rz(tiltZ) Rx(tiltX) (0,-1,0), then CTRL_Jet_*.
        val vx=sin(tiltZ)*cos(tiltX)
        val vy=-cos(tiltZ)*cos(tiltX)
        val vz=-sin(tiltX)
        val qx=-.052205194f*fore
        val qz=.0318203f*side
        val qw=.9981293f
        val tx=-2f*qz*vy
        val ty=2f*(qz*vx-qx*vz)
        val tz=2f*qx*vy
        val down=-(vy+qw*ty+qz*tx-qx*tz)
        if(down<.1f)return false
        val distance=(gap-.004f)/down
        x=side*.35716426f+distance*(vx+qw*tx-qz*ty)
        z=fore*.2852039f+distance*(vz+qw*tz+qx*ty)
        y=.004f-altitude
        size=1f+.125f*(1f-down)+.12f*(gap-.475f)
        return true
    }
    companion object {
        fun fade(altitude:Float):Float {
            if(!altitude.isFinite())return 0f
            val gap=altitude-.6383698f
            return NoelWheel.ease((gap-.004f)/.15f)*NoelWheel.ease((1.12f-gap)/.49f)
        }
    }
}
