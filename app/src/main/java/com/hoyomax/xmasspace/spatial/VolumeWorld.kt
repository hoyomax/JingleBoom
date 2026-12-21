package com.hoyomax.xmasspace.spatial

import kotlin.math.*

/** Deterministic, SDK-free simulation. Coordinates in metres, time from OUT_CLOCK. */
internal class VolumeWorld {
    fun isWorn(state:Int)=state==SimFrame.HAT_WORN
    class Lane(val hat: Boolean) {
        var key=-1
        var crest=0f
        var age=100f
        var start=-100f
        var x=0f;var y=0f;var z=0f;var size=1f
        var c=1f;var s=0f
        var active=false;var fresh=false
        private var attempts=0
        private var retryAt=0f
        val mayPlay get()=attempts<5 && age>=retryAt
        fun retryPlayback() {
            ++attempts
            retryAt=age+.06f*attempts
        }
        fun resetPlayback(){attempts=0;retryAt=0f}
        var landed=false
        var wishPlayed=false
        // A temporary tracking loss can restart the visible actor. Keep
        // the audible onset attached to this landing, even if GLB loading lags.
        fun openWish(clip:Int):Boolean {
            if(!active || !hat || clip !in 0..17 || clip==12 || wishPlayed)return false
            wishPlayed=true
            return true
        }
        var hiddenSince=-1f
        var flying=false
        var count=0;var head=0
        val path=FloatArray(32*4)
        fun reset() {
            key=-1; wishPlayed=false; crest=0f; count=0; active=false; landed=false; flying=false; start=-100f
            resetPlayback(); fresh=false; hiddenSince=-1f
        }
        fun trace(t: Float,px: Float,py: Float,pz: Float) {
            val last=head*4
            if (count>0 && t-path[last]<.012f) return
            head=(head+1) and 31
            path[4*head]=t
            path[4*head+1]=px;path[4*head+2]=py;path[4*head+3]=pz
            count=min(32,count+1)
        }
    }
    val heights=FloatArray(12) { .29f }
    // Six attached hats, four live projectiles, four independent world-space impacts.
    // A replenished tray can reclaim an impacted projectile on the very next tick.
    val lanes=Array(14){ Lane(it<6) }
    private var nextImpact=10
    private val g=VolumeGeometry()
    private val sparkles=GiftSparkles()
    // Lowest visible stroke below the missing Puppet pivot (metres). Measured
    // from the four skinned letters of each clip, including the pendulum swing.
    private val descents=floatArrayOf(.113f,.108f,.098f,.081f,.092f,.098f,
        .113f,.103f,.098f,.106f,.102f,.102f)
    val solid get()=g.solid
    val light get()=g.light
    private val trails=FlightTrails()
    val flight get()=trails.batch
    var atlasReady=true
    private val gold=ink04(0xffc043)
    private val white=ink04(0xfff8d8)
    private val red=ink04(0xff122e)
    private val ink=intArrayOf(
        0xffba27,0xffe899,0xdb071a,0x09a951, 0x5acbff,0xe5fcff,0x8f8aff,0x3a62ec,
        0xff6c18,0xffd469,0xff1b0b,0xa51312, 0xff9b30,0xfff6d1,0xc54509,0xff3551,
        0xff1734,0xfffff0,0x04e4a8,0xb70d19, 0x0c95ff,0xb3edff,0xff370e,0xff8e34,
        0xffc531,0xfff0a4,0xe06e07,0x03b979, 0xef13c7,0xffc24b,0x6126ff,0x19bfff,
        0xfa210e,0xffa12a,0x9be435,0x9a0310, 0x30c7fd,0xfbbd64,0xfd40ad,0x643de8,
        0x0de287,0xffef9e,0xed0d26,0x068879, 0xff4406,0xffc13a,0xa51116,0x462887,
        0x98d9fe,0xf2ffff,0x658bfb,0xbcdffa, 0xffb811,0xffef91,0xff2851,0xef7808,
        0x2c88ff,0xd8ffff,0x6adeff,0xffb836, 0x28ee86,0xffb933,0xff5a07,0x3e2039,
        0xffe6ba,0xfffaf2,0xff1546,0x09e5d5, 0xff4906,0xffdc34,0xff8a11,0xba1522
    ).apply { for (i in indices) this[i]=ink04(this[i]) }
    private val rate=floatArrayOf(16f,5f,14f,28f,23f,9f,7f,12f,15f,8f,31f,11f,11f,19f,7f,8f,16f,23f)
    private val width=floatArrayOf(.094f,.122f,.052f,.072f,.045f,.046f,.076f,.098f,.061f,.131f,.053f,.119f)
    private var now=0f; private var ex=0f; private var ey=0f; private var ez=0f; private var floor=0f
    private var crowd=0
    private val random=FloatArray(256).also {
        var x=0x04b14e
        for (j in it.indices) {
            x=x xor (x shl 13);x=x xor (x ushr 17);x=x xor (x shl 5)
            it[j]=(x ushr 8)/16777216f
        }
    }
    private val show=ImpactShow(g,random)
    // The landing ring has two authored resolutions. The smaller one
    // samples every second entry with exactly the same binary angles.
    private val ringAngles=FloatArray(29){TAU04*it/28}
    private val ringCos=FloatArray(29){cos(ringAngles[it])}
    private val ringSin=FloatArray(29){sin(ringAngles[it])}
    fun clear() {
        for (lane in lanes) lane.reset()
        nextImpact=10
        solid.reset()
        light.reset(); flight.reset()
    }
    fun begin(t: Float,x: Float,y: Float,z: Float,floorY: Float) {
        now=t;ex=x;ey=y;ez=z;floor=floorY
        solid.reset(); light.reset(); flight.reset()
        crowd=0
        for (i in 10..13) {
            val b=lanes[i]
            b.fresh=false
            if (b.active) {
                b.age=now-b.start
                b.active=b.age<1.66f && b.age>=0f
            }
        }
    }

    fun advance(i: Int,key: Int,fly: Boolean,hit: Boolean,held: Boolean,visible: Boolean,
                x: Float,y: Float,z: Float,size: Float,first: Boolean) {
        val a=lanes[i]
        a.fresh=false
        val valid=visible && x.isFinite() && y.isFinite() && z.isFinite() && size.isFinite()
        if (a.key!=key) {
            a.reset()
            a.key=key
        }
        if (a.hat && hit && a.hiddenSince>=0f && now-a.hiddenSince>.65f) {
            // A long absence is not a new impact. Never transfer an old wish
            // to a newly visible wearer, even if no intermediate frames ran.
            a.start=-100f
            a.landed=true
        }
        if (!valid) {
            a.active=false
            a.count=0
            a.flying=false
            if (a.hat && hit && !first) {
                // A one-frame visibility loss is common when detection and
                // display clocks diverge. Keep both the clock and the latch:
                // unshown landings are pending, started ones resume in place.
                if (a.hiddenSince<0f) a.hiddenSince=now
            } else {
                a.hiddenSince=-1f
                a.start=-100f
                a.landed=hit
            }
            return
        }
        a.hiddenSince=-1f
        if (!hit || a.hat || !a.landed) {
            a.x=x;a.y=y;a.z=z;a.size=size.coerceIn(.45f,1.65f)
            val dx=ex-x; val dz=ez-z
            val len=sqrt(dx*dx+dz*dz)
            if (len>.003f) { a.c=dz/len; a.s=dx/len }
        }
        if (fly) {
            if (!a.flying) a.count=0
            a.trace(now,x,y+(if (a.hat) .092f*a.size else 0f),z)
        }
        if (!hit) {
            a.start=-100f
            if (!fly) a.count=0
        } else if (!a.landed && !first) {
            a.start=now
            a.wishPlayed=false
            a.resetPlayback()
            a.fresh=true
            if (a.flying) a.trace(now,x,y+(if (a.hat) .12f*a.size else 0f),z)
        }
        a.landed=hit; a.flying=fly
        a.age=now-a.start
        a.active=a.hat && hit && a.age>=0f && a.age<4.31f
        if (!a.hat && a.fresh) {
            val b=lanes[nextImpact]
            nextImpact=if (nextImpact==13) 10 else nextImpact+1
            b.reset()
            b.key=key
            b.x=x; b.y=y; b.z=z; b.size=1f
            b.c=a.c; b.s=a.s
            b.start=now; b.age=0f; b.active=true; b.fresh=true
        }
        if (held && a.hat) charge(a)
        if (a.active || fly || (a.hat && a.count>0)) crowd++
    }

    private fun charge(a: Lane) {
        g.origin(a.x,a.y,a.z,a.c,a.s)
        val k=a.key
        for (l in 0..1) {
            g.pen()
            for (j in 0..12) {
                val u=j/12f
                val angle=now*(3.1f+k*.31f)+l*3.142f-2.9f*u
                val r=.156f*a.size
                val x=r*cos(angle); val z=r*sin(angle)
                val y=(.123f+.07f*sin(2*angle)+.034f*l)*a.size
                val color=ink[4*k+2*l]
                g.knot(x,y,z,.0025f*(1f-u),color)
                if (j==0) {
                    g.gem(x,y,z,.007f,.019f,color,angle,true)
                    g.aura(x,y,z,.039f,color,.44f)
                }
            }
        }
    }

    fun finish() {
        for (i in 10..13) if (lanes[i].active) crowd++
        if (crowd==0) return
        // Budget the peaks together so slot 5 never loses its landing to slot 0's tail.
        for (i in lanes.indices) {
            val a=lanes[i]
            if (!a.active && a.count==0) continue
            g.origin(a.x,a.y,a.z,a.c,a.s)
            if (a.count>0) tail(a)
            if (a.active) {
                if (a.hat) {
                    if (a.age<1.42f) burst(a,i)
                    glint(a)
                } else show.hit(a,crowd,floor-a.y)
            }
        }
    }

    private fun tail(a: Lane) {
        val k=a.key
        val keep=if (a.hat) .408f else .207f
        val src=a.path
        while (a.count>0 && now-src[((a.head-a.count+1) and 31)*4]>keep) a.count--
        if (a.count<2) return
        if (!a.hat) {
            show.trail(a,now,keep,crowd)
            return
        }
        if (atlasReady) {
            trails.draw(a,now,keep,crowd)
            return
        }
        // Retain the old tubes as a fallback if a device rejects the UV stream.
        val step=if (crowd>=5) 2 else 1
        val lines=if (crowd>=5) 2 else if (k==6 || k==7) 5 else 3
        for (l in 0 until lines) {
            g.pen()
            var j=0
            while (j<a.count) {
                val index=4*((a.head-j) and 31)
                val age=now-src[index]
                val u=age/keep
                val f=ease04(age/.103f)
                val r=(width[k])*f
                val phi=rate[k]*src[index]-now*(2f+k%3)+l*TAU04/lines
                var dx=r*cos(phi);var dy=r*sin(phi);var dz=r*cos(phi+.911f)*.71f
                var band=l
                var rad=.0063f
                when (k) {
                    0 -> { band=if (l==0) 2 else if (l==1) 3 else 0; rad=if (l==0) .011f else .005f }
                    1 -> { dy+=.119f*f*u; dz+=.073f*sin(10f*age); rad=.008f }
                    2 -> { dy+=.036f*abs(sin(3*phi)); dx+=.029f*(random[j]-.5f); rad=.0034f }
                    3 -> { band=if (l==0) 1 else l+1; rad=.009f }
                    4 -> { band=l%2; rad=.012f }
                    5 -> if (l==0) { dx=0f;dy=0f;dz=0f;band=2;rad=.01f }
                    6 -> { dy=r*sin(phi-l*TAU04/lines)+.024f*(l-2)*f;dx*=.27f;rad=.003f }
                    7 -> { rad=.009f;dz+=.053f*sin(1.9f*phi)*f }
                    8 -> { dy+=.103f*u*sin(6f*now);dx+=.13f*u*u }
                    9 -> { dy*=.64f;rad=.004f }
                    10 -> { rad=.009f;dz+=.053f*sin(phi)*f }
                    11 -> { dy+=.109f*u*u;rad=.008f }
                }
                val x=src[index+1]+a.c*dx+a.s*dz
                val y=src[index+2]+dy-.074f*u*u
                val z=src[index+3]+a.c*dz-a.s*dx
                val color=ink[k*4+(band and 3)]
                g.join(x,y,z,rad*(1f-u),color)
                if (j%6==2 && l==0) {
                    val sx=(x-a.x)*a.c-(z-a.z)*a.s
                    val sz=(x-a.x)*a.s+(z-a.z)*a.c
                    val w=1f-u
                    g.gem(sx,y-a.y,sz,.006f*w,.024f*w,white,phi,true)
                    g.aura(sx,y-a.y,sz,.034f*w,color,.42f*w)
                }
                j+=step
            }
        }
    }

    /** Persistent deterministic seeds are evaluated analytically in 3D. Each particle has its
     * own birth, release direction, drag, gravity, corkscrew drift, spin and extinction. */
    private fun burst(a: Lane,slot: Int) {
        val t=a.age
        val k=a.key
        val density=when { crowd>6 -> 17; crowd>3 -> 27; crowd>1 -> 44; else -> 86 }
        val base=.157f*a.size
        val envelope=1f-ease04(t/.32f)
        if (envelope>0f) g.aura(0f,base,0f,.27f*(1.2f-envelope*.7f),ink[4*k+1],.5f*envelope)
        val seed=k*19+slot*13
        for (j in 0 until density) {
            val q=(j+seed) and 255
            val u=random[q]; val v=random[(q+97) and 255]; val w=random[(q+53) and 255]
            val age=t-.114f*w*w
            val life=.44f+v*.84f
            if (age<=0f || age>=life) continue
            val f=ease04(age/.051f)*(1f-ease04((age/life-.55f)/.45f))
            val angle=j*2.399963f+seed+w*.37f+age*(if (k==9 || k==7) 3.2f else .42f)
            val drag=1f-exp(-4.8f*age)
            val r=(.167f+.47f*u)*drag
            val x=cos(angle)*r
            val z=sin(angle)*r*(.53f+.62f*w)
            val y=base+(.062f+.264f*v)*drag+.33f*w*age-.49f*age*age
            if (a.y+y<floor+.013f || (a.hat && y<.04f && abs(x)<.142f)) continue
            val col=ink[k*4+(j and 3)]
            val rad=f*(.0029f+.0067f*w*w)
            val length=if (k==2 || k==5) 3.96f else 2.21f
            g.gem(x,y,z,rad,rad*length,col,angle+age*(3f+u*11f),j%4==0)
            if (j%3==0) g.aura(x,y,z,rad*5.48f,col,.53f*f)
        }
        if (t<.61f) {
            val count=if (crowd>3) 14 else 28
            val r=(.15f+.342f*ease04(t/.61f))
            val thickness=.0065f*sin(3.14f*t/.61f)
            val stride=28/count
            g.pen()
            for (j in 0..count) {
                val n=j*stride
                val y=base+.043f*sin(ringAngles[n]*3f+4f*t)
                g.knot(r*ringCos[n],y,r*ringSin[n],thickness,ink[4*k+if (j%4==0) 1 else 0])
            }
        }
    }

    /** Stage height relative to the wearer's anchor. The PICO importer omits the
     * Puppet parent. The old additional 166 mm of lift put the tree's text
     * 83 px above the marked box at 1.7 m. Keep the per-style crest, reserve
     * the near/far silhouette on a sloped view and trim only half the measured
     * descent difference, at most 12 mm, for the shorter type designs.
     */
    fun titleLift(a: Lane): Float {
        if (!a.hat) return 0f
        val distance=hypot(ex-a.x,ez-a.z).coerceAtLeast(.35f)
        val slope=((a.y-ey)/distance).coerceIn(-1f,1f)
        val edge=if (slope>=0f) .125f*slope else -.084f*slope
        val trim=((descents[0]-descents[a.key])*.5f).coerceIn(0f,.012f)
        val height=if(a.crest>0f)a.crest+.018f else heights[a.key]
        return (height-trim+edge)*a.size
    }

    /** Appended after finish(), even on frames without a hat or projectile. */
    fun drawOpening(elapsed: Float,x: Float,y: Float,z: Float,rim: Float) {
        if (elapsed !in 0f..1.8f) return
        val dx=ex-x
        val dz=ez-z
        val length=hypot(dx,dz)
        if (length>.001f && length.isFinite()) g.origin(x,y,z,dz/length,dx/length)
        else g.origin(x,y,z,1f,0f)
        sparkles.draw(g,elapsed,x,y,z,rim)
    }

    private fun glint(a: Lane) {
        val t=a.age-.28f
        if (t<.34f || t>3.85f) return
        val y=titleLift(a)+.008f*a.size
        val count=if (crowd>3) 7 else 18
        for (j in 0 until count) {
            val u=(t+random[j]*4f)%1f
            val f=sin(u*3.14159f)*ease04((t-.37f-random[j+21]*.57f)/.16f)*ease04((3.85f-t)/.34f)
            if(.0029f*f<.00027f)continue // Same visibility threshold as gem().
            val x=((random[j+21]-.5f)*.47f+.018f*sin(5f*t+j))*a.size
            val h=y+(.11f-(.108f+descents[a.key])*u)*a.size
            val z=(random[j+94]-.43f)*.103f*a.size
            g.gem(x,h,z,.0029f*f,.009f*f,gold,t*2+j,true)
        }
        val q=(t-.48f)/1.12f
        if (q in 0f..2.99f) {
            val u=q%1f
            val x=(u-.5f)*.47f*a.size
            val f=sin(3.14f*u)
            val h=y+.041f*a.size*sin(q*13)
            g.aura(x,h,.034f*a.size,.055f*a.size,gold,.36f*f)
            g.gem(x,h,.035f*a.size,.004f*f,.028f*f,white,.23f,true)
        }
    }

}
