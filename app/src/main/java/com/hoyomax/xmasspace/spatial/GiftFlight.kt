package com.hoyomax.xmasspace.spatial

import kotlin.math.*

/** One reusable local-to-stage transform. Data order matches the baked 30 Hz track. */
internal class GiftPose {
    var x = 0f; var y = 0f; var z = 0f
    var qx = 0f; var qy = 0f; var qz = 0f; var qw = 1f
    var scale = 1f
    var sy=1f; var sz=1f

    fun set(px: Float, py: Float, pz: Float, rx: Float=0f, ry: Float=0f, rz: Float=0f,
            rw: Float=1f, size: Float=1f) {
        x=px; y=py; z=pz; qx=rx; qy=ry; qz=rz; qw=rw; scale=size; sy=1f; sz=1f
    }
    fun rotation(ax: Float, ay: Float, az: Float, aw: Float,
                 bx: Float, by: Float, bz: Float, bw: Float, u: Float) {
        val sign = if (ax*bx+ay*by+az*bz+aw*bw < 0f) -u else u
        val a=1f-u
        val i=ax*a+bx*sign; val j=ay*a+by*sign
        val k=az*a+bz*sign; val w=aw*a+bw*sign
        val r=1f/sqrt(i*i+j*j+k*k+w*w).coerceAtLeast(.0001f)
        qx=i*r; qy=j*r; qz=k*r; qw=w*r
    }
    fun sample(frames: Array<FloatArray>, f: Float) {
        val i=f.toInt().coerceIn(0,frames.lastIndex)
        val a=frames[i]; val b=frames[min(i+1,frames.lastIndex)]
        val u=(f-i).coerceIn(0f,1f)
        x=a[0]+(b[0]-a[0])*u; y=a[1]+(b[1]-a[1])*u; z=a[2]+(b[2]-a[2])*u
        rotation(a[3],a[4],a[5],a[6],b[3],b[4],b[5],b[6],u)
        scale=1f
    }
    fun parent(p: GiftPose) {
        val tx=2f*(p.qy*z-p.qz*y); val ty=2f*(p.qz*x-p.qx*z); val tz=2f*(p.qx*y-p.qy*x)
        x=p.x+(x+p.qw*tx+p.qy*tz-p.qz*ty)*p.scale
        y=p.y+(y+p.qw*ty+p.qz*tx-p.qx*tz)*p.scale
        z=p.z+(z+p.qw*tz+p.qx*ty-p.qy*tx)*p.scale
        val i=p.qw*qx+p.qx*qw+p.qy*qz-p.qz*qy
        val j=p.qw*qy-p.qx*qz+p.qy*qw+p.qz*qx
        val k=p.qw*qz+p.qx*qy-p.qy*qx+p.qz*qw
        qw=p.qw*qw-p.qx*qx-p.qy*qy-p.qz*qz
        qx=i; qy=j; qz=k; scale*=p.scale
    }
}

internal class GiftDrop(val fps: Float, val impact: Int, val settled: Int,
    val rim: Float, val inside: Float, val body: Array<FloatArray>, val lid: Array<FloatArray>) {
    init {
        require(fps in 15f..120f && body.size==lid.size && impact in 1 until settled && settled in body.indices)
        require(rim in .45f..1.5f && inside in .45f..1.61f)
        for (frames in arrayOf(body,lid)) for (p in frames) {
            require(p.size==7 && p.all { it.isFinite() })
            require((p[3]*p[3]+p[4]*p[4]+p[5]*p[5]+p[6]*p[6]) in .98f..1.02f)
        }
    }
}

internal class GiftPile(val frames:Array<Array<FloatArray>>, val natural:FloatArray,
    private val offsets:Array<FloatArray> = emptyArray(),
    private val elevations:FloatArray = FloatArray(frames.size)) {
    // Each record is x,y,z,qx,qy,qz,qw and three absolute local scale components.
    // Keep the baked deformation separate from the uniform rack/flight transform.
    val rank=IntArray(18)
    init {
        require(elevations.size==frames.size && elevations.all { it.isFinite() && it>=-.1f && it<=.65f })
        require(frames.size>=2 && natural.size==18 && natural.all { it.isFinite() && it in .15f..4f })
        for (frame in frames) {
            require(frame.size==18)
            for (a in frame) {
                require(a.size==10 && a.all { it.isFinite() })
                require(a[7] in .1f..5f && a[8] in .1f..5f && a[9] in .1f..5f)
                require((a[3]*a[3]+a[4]*a[4]+a[5]*a[5]+a[6]*a[6]) in .98f..1.02f)
            }
        }
        // Upper layers leave before the objects they rest on. Equal heights use a stable order.
        require(offsets.all { row -> row.size==54 && row.all { it.isFinite() && abs(it)<.4f } })
        val last=frames.last()
        last.indices.sortedByDescending { last[it][1] }.forEachIndexed { k,i -> rank[i]=k }
    }
    fun trayHeight(frame:Float): Float {
        val j=frame.toInt().coerceIn(0,elevations.lastIndex)
        return elevations[j]+(elevations[min(j+1,elevations.lastIndex)]-elevations[j])*(frame-j)
    }
    /** Baked in the basket's neutral yaw. The live endpoints remain free to track the user. */
    fun separate(p:GiftPose, id:Int, frame:Float, centre:GiftPose) {
        if (frame<0f || frame>=offsets.lastIndex) return
        val j=frame.toInt()
        val a=offsets[j]; val b=offsets[j+1]; val u=frame-j
        val i=id*3
        val dx=a[i]+(b[i]-a[i])*u
        val dz=a[i+2]+(b[i+2]-a[i+2])*u
        val c=1f-2f*centre.qy*centre.qy
        val s=2f*centre.qy*centre.qw
        p.x+=c*dx+s*dz
        p.y+=a[i+1]+(b[i+1]-a[i+1])*u
        p.z+=c*dz-s*dx
    }
    fun sample(p: GiftPose, id:Int, f:Float) {
        val i=f.toInt().coerceIn(0,frames.lastIndex)
        val a=frames[i][id]; val b=frames[min(i+1,frames.lastIndex)][id]
        val u=(f-i).coerceIn(0f,1f)
        p.x=a[0]+(b[0]-a[0])*u; p.y=a[1]+(b[1]-a[1])*u; p.z=a[2]+(b[2]-a[2])*u
        p.rotation(a[3],a[4],a[5],a[6],b[3],b[4],b[5],b[6],u)
        p.scale=a[7]+(b[7]-a[7])*u
        p.sy=(a[8]+(b[8]-a[8])*u)/p.scale
        p.sz=(a[9]+(b[9]-a[9])*u)/p.scale
    }
}

/** Stage-root coordinates. Only the six visible destinations follow the live racks.
 * The drop and the opened hamper remain planted even when the viewer moves. */
internal class GiftFlight(val track: GiftDrop, private val pile: GiftPile, private val leftDeck:Boolean=false) {
    init { require(pile.frames.size==track.settled+1) }
    val body=GiftPose()
    val lid=GiftPose()
    val tray=GiftPose()
    val items=Array(18){ GiftPose() }
    val docks=Array(18){ GiftPose().apply { scale=0f } }
    private val centre=GiftPose()
    private val air=GiftPose()
    private val face=GiftPose()
    private var time=0f
    var started=false; private set
    var done=false; private set
    val sinceImpact get()=time-track.impact/track.fps
    private val startFrame=if(leftDeck)32f else CONTACT
    val launchAge get()=if (!leftDeck && time*track.fps<startFrame) -1f else time-startFrame/track.fps
    val floor get()=centre.y
    val rim=track.rim*SHELL

    private fun smooth(x: Float): Float {
        val t=x.coerceIn(0f,1f)
        return t*t*(3f-2f*t)
    }
    private fun yaw(p: GiftPose, fx:Float, fz:Float) {
        val a=.5f*atan2(-fx,-fz)
        p.qy=sin(a); p.qw=cos(a)
    }
    private fun place(p: GiftPose) {
        p.parent(air)
        p.parent(centre)
    }

    fun advance(dt:Float, ex:Float, ey:Float, ez:Float, fx:Float, fy:Float, fz:Float,
                ground:Float, recenter:Boolean=false) {
        if (done) return
        if (!ex.isFinite() || !ey.isFinite() || !ez.isFinite() || !ground.isFinite() ||
            !dt.isFinite() || !fx.isFinite() || !fy.isFinite() || !fz.isFinite()) return
        val forward=hypot(fx,fz)
        if (!started && forward<.05f) return
        if (forward>.05f) yaw(face,fx,fz)
        if (!started || (recenter && forward>.05f)) {
            centre.set(ex+DISTANCE*fx/forward,ground,ez+DISTANCE*fz/forward,0f,face.qy,0f,face.qw)
            started=true
        }
        if (time*track.fps < track.impact && ground.isFinite()) centre.y=ground
        val step=dt.coerceIn(0f,.0667f)
        time+=step
        val frame=min(track.settled.toFloat(),time*track.fps)
        val fall=(frame/track.impact).coerceIn(0f,1f)
        // Move the closed shell clear of the observer before descending past eye level.
        val drift=1f-smooth(fall/.62f)
        body.sample(track.body,frame)
        // Retain the authored release. Extend its clear airborne arc so the compressed
        // heap can spring up before the lid's first physical contact (sample 33).
        val raw=time*track.fps
        val airborne=((raw-23f)/(CONTACT-23f)).coerceIn(0f,1f)
        val lidFrame=if (raw<23f) raw else if (raw<CONTACT) 23f+10f*airborne else 33f+raw-CONTACT
        lid.sample(track.lid,min(lidFrame,track.settled.toFloat()))
        // Rescale the closed pair about the body floor pivot. Preserve the drop height,
        // time of impact and item sizes. The lid still touches the ground on its final frame.
        val attached=(1f-smooth((raw-23f)/3f))*(1f-SHELL)
        lid.x=body.x*attached+lid.x*SHELL
        lid.y=body.y*attached+lid.y*SHELL+.35f*sin(PI.toFloat()*airborne).let { it*it }
        lid.z=body.z*attached+lid.z*SHELL
        air.set(-body.x*drift,0f,(DISTANCE-body.z)*drift)
        place(body); place(lid)

        // Opening and lift-off share one clock, even when the user turns.
        val elapsed=launchAge
        for (i in items.indices) {
            val p=items[i]; val dest=docks[i]
            pile.sample(p,i,frame)
            val order=pile.rank[i]
            val age=elapsed-order*SPACING
            if(leftDeck && raw>=26f && age<.145f) {
                val wave=smooth((raw-26f-order*.21f)/4.05f)
                val drive=wave*(.13f+.87f*smooth((age+.235f)/.21f))*(1f-smooth(age/.145f))
                val s=sin(6.2831853f*time*(6f+i%4*.44f)+i*1.26f)*drive
                p.x+=.005f*s;p.y+=.0048f*drive
                p.sy*=1-.028f*s;p.scale*=1+.014f*s
                val a=.0325f*s
                val c=cos(a);val v=sin(a)
                val x=p.qx*c+p.qy*v;val z=p.qz*c+p.qw*v
                p.qy=p.qy*c-p.qx*v;p.qw=p.qw*c-p.qz*v;p.qx=x;p.qz=z
            }
            if (age<=0f) {
                p.parent(body)
                continue
            }
            // Lift out through the mouth first. The lower pieces drift inwards as they rise.
            val up=smooth(age/.55f)
            val deep=((rim-p.y)/.4f).coerceIn(0f,1f)
            val guide=1f-.22f*deep*up
            p.x*=guide; p.z*=guide
            val top=max(rim+.54f,p.y+.245f)+.052f*(order%3)
            p.y+=(top-p.y)*up
            p.parent(body)
            // Soft fabric relaxes before the separate transition to the small rack scale.
            val relax=smooth((age-.04f)/.43f)
            val natural=pile.natural[i]
            p.scale+=(natural-p.scale)*relax
            p.sy+=(1f-p.sy)*relax
            p.sz+=(1f-p.sz)*relax
            // A short compression as the piece pulls free, then a damped overshoot.
            // Contract at the narrow contact, then counter-scale as it springs back.
            val soft=when(i) {
                0,2,3,6,10 -> 1f
                1,4,7,11,12,14,16,17 -> .68f
                else -> .34f
            }
            if (age<1.24f) {
                val pulse=soft*( -.046f*sin(PI.toFloat()*(age/.15f).coerceAtMost(1f))+
                    .072f*sin(15.8f*(age-.15f).coerceAtLeast(0f))*exp(-3.65f*(age-.15f).coerceAtLeast(0f))*
                    (1f-smooth((age-.76f)/.38f)))
                val lateral=1f/sqrt(1f+pulse)
                val pull=if (age<.22f) sin(PI.toFloat()*age/.22f) else 0f
                p.scale*=lateral*(1f-(.04f+.025f*soft)*pull)
                p.sy*=(1f+pulse)/lateral
            }
            val side=if (leftDeck||i<12) -1f else 1f
            val visible=dest.scale>0f
            val t=smooth((age-.37f)/(TRIP-.37f))
            val bend=4f*t*(1f-t)
            val dirX= -2f*face.qy*face.qw; val dirZ=2f*face.qy*face.qy-1f
            val far=.50f+(order%6)*.032f
            val x=if (visible) dest.x else ex-dirZ*side*far+dirX*.53f
            val y=if (visible) dest.y else ey-.24f+(order%5)*.114f
            val z=if (visible) dest.z else ez+dirX*side*far+dirZ*.53f
            p.x+=(x-p.x)*t-dirZ*side*(.13f+.042f*(order%3))*bend
            p.z+=(z-p.z)*t+dirX*side*(.13f+.042f*(order%3))*bend
            p.y+=(y-p.y)*t+bend*(.10f+.033f*(order%4))
            if (age<TRIP) pile.separate(p,i,elapsed*track.fps,centre)
            val endSize=if (visible) dest.scale else 0f
            p.scale+=(endSize-p.scale)*smooth((age-.49f)/(TRIP-.49f))
            p.rotation(p.qx,p.qy,p.qz,p.qw, if(visible) dest.qx else 0f,
                if(visible) dest.qy else face.qy, if(visible) dest.qz else 0f,
                if(visible) dest.qw else face.qw, smooth((age-.31f)/(TRIP-.31f)))
        }
        val shrink=1f-smooth((elapsed-17*SPACING-.64f)/.56f)
        body.scale=shrink
        tray.set(0f,pile.trayHeight(frame),0f)
        tray.parent(body)
        lid.y=centre.y+(lid.y-centre.y)*shrink
        body.scale=shrink*SHELL
        lid.scale=shrink*SHELL
        done=elapsed>=17*SPACING+TRIP
    }
    companion object {
        const val CONTACT=42f
        const val DISTANCE=1.23f
        const val SHELL=1.2f/1.6f
        const val TRIP=1.37f
        const val SPACING=.094f
    }
}
