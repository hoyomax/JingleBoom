package com.hoyomax.xmasspace.spatial

import kotlin.math.*

/** Interleaved POS3 + normalized RGBA. The unused end always consists of collapsed faces. */
internal class VolumeBuffer(triangles:Int, val atlas:Boolean=false,
                            val indices:IntArray?=null, vertices:Int=0) {
    init {
        if(indices!=null)require(atlas && indices.size==triangles*3 && vertices in 3..65535)
    }
    // The flight batch uses four XYZ/RGBA/UV vertices per indexed quad. A pair
    // of triangles still takes 24 words, so all budgets remain in triangles.
    val packed = IntArray(if(indices==null)triangles*12 else vertices*6)
    var used = 0
    var dropped = 0
    private var previous = 0
    // A frame can be generated before its asynchronous mesh is ready.
    // Include even unsubmitted data in the next tail clear.
    fun reset() { if(used>previous)previous=used; used=0; dropped=0 }
    fun seal() {
        if (used<previous) packed.fill(0,used,previous)
        previous=used
    }
    fun fits(triangles: Int): Boolean {
        if (used+triangles*12<=packed.size) return true
        dropped++
        return false
    }
    fun vertex(x: Float,y: Float,z: Float,color: Int) {
        val i=used
        packed[i]=x.toRawBits()
        packed[i+1]=y.toRawBits()
        packed[i+2]=z.toRawBits()
        packed[i+3]=color
        used=i+4
    }
}

internal const val TAU04 = 6.2831855f
internal fun ease04(t: Float): Float {
    val u=t.coerceIn(0f,1f)
    return u*u*(3f-2f*u)
}

// Input palette is sRGB as in series.py. The vertex attribute is linear RGB.
internal fun ink04(rgb: Int): Int {
    fun linear(c: Int): Int = max(1,((c/255f).pow(2.2f)*255f+.5f).toInt())
    return -0x1000000 or linear(rgb ushr 16 and 255) or
        (linear(rgb ushr 8 and 255) shl 8) or (linear(rgb and 255) shl 16)
}
internal fun dim04(c: Int,k: Float): Int {
    val f=(k*256f).toInt().coerceIn(0,256)
    return -0x1000000 or ((((c and 0xff00ff)*f) ushr 8) and 0xff00ff) or
        ((((c and 0x00ff00)*f) ushr 8) and 0x00ff00)
}

internal class VolumeGeometry {
    val solid=VolumeBuffer(5200)
    val light=VolumeBuffer(1360)
    private val yellow=ink04(0xfff0a9)
    private val white=ink04(0xfff8e9)
    private val black=ink04(0)
    private val ringX=FloatArray(9) { cos(TAU04*it/8) }
    private val ringY=FloatArray(9) { sin(TAU04*it/8) }
    private var x0=0f; private var y0=0f; private var z0=0f
    var right=1f
    var depth=0f
    fun origin(x: Float,y: Float,z: Float,c: Float,s: Float) {
        x0=x; y0=y; z0=z
        right=c; depth=s
    }

    fun local(dst:VolumeBuffer,x:Float,y:Float,z:Float,color:Int) {
        dst.vertex(x0+x*right+z*depth,y0+y,z0-x*depth+z*right,color)
    }

    /** A solid diamond whose equator and luminous tips have different colours. */
    fun gem(x: Float,y: Float,z: Float,r: Float,h: Float,color: Int,angle: Float,shine: Boolean=false) {
        if (r<.00027f || !solid.fits(8)) return
        val cx=x0+x*right+z*depth
        val cy=y0+y
        val cz=z0-x*depth+z*right
        val co=cos(angle); val si=sin(angle)
        val ux=right*co*r; val uy=si*r; val uz=-depth*co*r
        val vx=depth*r*.76f; val vz=right*r*.76f
        val ax=-right*si*h; val ay=co*h; val az=depth*si*h
        val dark=dim04(color,.35f)
        for (i in 0..3) {
            val p=if (i==0 || i==1) 1f else -1f
            val q=if (i==1 || i==2) 1f else -1f
            val a=if (i==0) white else if (i==2) dark else color
            val ex=cx+p*ux;val ey=cy+p*uy;val ez=cz+p*uz
            val fx=cx+q*vx;val fz=cz+q*vz
            solid.vertex(cx+ax,cy+ay,cz+az,if (shine) white else color)
            solid.vertex(ex,ey,ez,a)
            solid.vertex(fx,cy,fz,color)
            solid.vertex(cx-ax,cy-ay,cz-az,dark)
            solid.vertex(ex,ey,ez,a)
            solid.vertex(fx,cy,fz,color)
        }
    }

    /** Radial additive falloff through an octagonal cone, no sprites or texture sampling. */
    fun aura(x: Float,y: Float,z: Float,r: Float,col: Int,power: Float) {
        if (r<.002f || power<.015f || !light.fits(8)) return
        val color=dim04(col,power)
        val cx=x0+x*right+z*depth
        val cy=y0+y
        val cz=z0-x*depth+z*right
        val apexX=cx+r*.42f*depth;val apexZ=cz+r*.42f*right
        var x1=cx+right*ringX[0]*r;var y1=cy+ringY[0]*r;var z1=cz-depth*ringX[0]*r
        for (j in 1..8) {
            light.vertex(apexX,cy,apexZ,color)
            light.vertex(x1,y1,z1,black)
            x1=cx+right*ringX[j]*r;y1=cy+ringY[j]*r;z1=cz-depth*ringX[j]*r
            light.vertex(x1,y1,z1,black)
        }
    }

    /** Parallel segments share a triangular cross section with a lit ridge and dark underside. */
    private val edge=FloatArray(18)
    private var start=true
    private var ox=0f; private var oy=0f; private var oz=0f
    private var oldR=0f
    private var oldInk=0
    private var offset=0
    private var segment=0
    fun pen() { start=true; segment=0 }
    fun knot(x: Float,y: Float,z: Float,r: Float,c: Int) {
        join(x0+x*right+z*depth,y0+y,z0-x*depth+z*right,r,c)
    }
    private fun cross(i: Int,x: Float,y: Float,z: Float,r: Float,ax: Float,ay: Float,az: Float,bx: Float,by: Float,bz: Float) {
        edge[i]=x+ax*r; edge[i+1]=y+ay*r; edge[i+2]=z+az*r
        edge[i+3]=x-ax*r+bx*r; edge[i+4]=y-ay*r+by*r; edge[i+5]=z-az*r+bz*r
        edge[i+6]=x-ax*r-bx*r; edge[i+7]=y-ay*r-by*r; edge[i+8]=z-az*r-bz*r
    }
    private fun point(i: Int,c: Int) { solid.vertex(edge[i],edge[i+1],edge[i+2],c) }
    fun join(x: Float,y: Float,z: Float,r: Float,c: Int) {
        if (!start) {
            val dx=x-ox; val dy=y-oy; val dz=z-oz
            val l=sqrt(dx*dx+dy*dy+dz*dz)
            if (l<.00002f || !solid.fits(6)) return
            val a=dx/l; val b=dy/l; val d=dz/l
            val scale=sqrt(d*d+a*a)
            val ux=if (scale<.001f) 1f else d/scale
            val uz=if (scale<.001f) 0f else -a/scale
            val vx=b*uz; val vy=d*ux-a*uz; val vz=-b*ux
            val i=offset; val j=9-i
            if (segment==0) cross(i,ox,oy,oz,oldR,ux,0f,uz,vx,vy,vz)
            cross(j,x,y,z,r,ux,0f,uz,vx,vy,vz)
            for (k in 0..2) {
                val u=k*3; val v=if (k==2) 0 else u+3
                val ca=if (k==1) dim04(oldInk,.55f) else oldInk
                val cb=if (k==1) dim04(c,.55f) else c
                point(i+u,ca); point(j+u,cb); point(j+v,if (k==2) yellow else cb)
                point(i+u,ca); point(i+v,if (k==2) yellow else ca); point(j+v,if (k==2) yellow else cb)
            }
            offset=j
            segment++
        }
        start=false
        ox=x; oy=y; oz=z; oldInk=c; oldR=r
    }
}
