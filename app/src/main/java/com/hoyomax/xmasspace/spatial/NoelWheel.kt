package com.hoyomax.xmasspace.spatial

import kotlin.math.*

/** Thumb touches middle fingertip, then the finger rapidly folds towards the palm.
 * Either hand can start the scene. An index pinch on its own never starts it. */
internal class StartSnap {
    private var gap = 0f
    private var palm = 0f
    private var age = 1f
    fun step(input:FloatArray, h:Int, dt:Float):Boolean {
        if(input[h]<.5f || input[SimFrame.IN_INTERRUPTED]>.5f) {age=1f; return false}
        fun distance(a:Int,b:Int):Float {
            val x=input[h+a]-input[h+b]
            val y=input[h+a+1]-input[h+b+1]
            val z=input[h+a+2]-input[h+b+2]
            return sqrt(x*x+y*y+z*z)
        }
        val now=distance(1,7)
        val reach=distance(7,14)
        age+=dt
        if(now<.032f && reach>.042f && distance(1,4)>.029f) {
            gap=now; palm=reach; age=0f
        } else if(age<=.185f && now-gap>.024f && (palm-reach>.013f || now-gap>.049f)) {
            age=1f;return true
        }
        return false
    }
}

/** Physical keys are indexed by their sticker, zero-based. Slot 03 faces the
 * player at rest. A moving drum detects the finger against its continuous rim.
 * Individual key hit tests resume only once the drum is at rest. */
internal class NoelWheel {
    companion object {
        const val STEP=.34906585f
        const val KEY_RADIUS=.5382554f
        const val FACE=.59359f
        const val TRAVEL=.0125f
        const val CHARGE=1.5f
        const val BRAKE_HOLD=1.5f
        private const val BRAKE_TIME=.56f
        private const val REST_RADIUS=.042f
        private const val ENTRY_DEPTH=.205f
        private const val HOLD_DEPTH=.245f
        private const val DRAG_SLOP=.075f
        const val CRANK_REVS=7f
        private const val MAX_SWIPE=18f*CRANK_REVS
        private const val COAST_POWER=2.4f
        const val APPROACH=.78f
        fun wrap(a:Float)=(a+9f).mod(18f)-9f
        fun ease(t:Float):Float {val u=t.coerceIn(0f,1f);return u*u*(3f-2f*u)}
    }
    enum class Mode { IDLE, WIND, DRAG, COAST, ALIGN, CONFIRM, FILL, OUTPUT, BRAKE }
    var mode=Mode.IDLE;private set
    var phase=0f;private set
    var velocity=0f;private set
    var selected=2;private set
    var issue=0;private set
    var travel=0f;private set
    var age=0f;private set
    val front get()=(2-phase.roundToInt()).mod(18)
    val track get()=if(CatalogueItem.entries[selected].winter)NoelTracks.reindeer else NoelTracks.clock
    val launchTime get()=(track.size/8-1)/30f
    val winAge get()=if(mode==Mode.OUTPUT)age else -1f
    val offered get()=mode==Mode.OUTPUT && age>=launchTime+APPROACH
    val busy get()=mode==Mode.BRAKE || mode==Mode.FILL || (mode==Mode.OUTPUT && !offered)
    private var held=0.0
    val fill get()=when(mode) {
        Mode.FILL -> (held/CHARGE).toFloat().coerceIn(0f,1f)
        Mode.OUTPUT -> 1f-ease((age-.12f)/.34f)
        else -> 0f
    }
    private var dwell=-1.0
    private var resting=false
    private var anchorX=0f
    private var anchorY=0f
    private var anchorZ=0f
    private fun clearRest() { dwell=-1.0;resting=false }
    // The key seams must not restart this timer. A swipe, lift or lost tracking must.
    private fun senseRest(dt:Float,x:Float,y:Float,z:Float) {
        val radius2=y*y+z*z
        val outer=FACE+if(dwell>=0.0).005f else .002f
        if(abs(x)>=.087f || z<=0f || radius2<(FACE-HOLD_DEPTH)*(FACE-HOLD_DEPTH) || radius2>outer*outer) {
            clearRest()
            return
        }
        val dx=x-anchorX;val dy=y-anchorY;val dz=z-anchorZ
        if(dx*dx+dy*dy+dz*dz>REST_RADIUS*REST_RADIUS)clearRest()
        if(mode!=Mode.COAST || resting)return
        if(dwell<0.0) {
            anchorX=x;anchorY=y;anchorZ=z
            dwell=0.0
            return
        }
        dwell+=dt.toDouble()
        if(dwell<=BRAKE_HOLD+1e-7)return
        resting=true
        // Shorten the existing coast to a reachable detent. The same power curve
        // preserves signed velocity at the join and tends to zero acceleration at rest.
        val remaining=origin+coastDistance-phase
        val seconds=min(BRAKE_TIME,(duration-age)*.6f)
        val stop=round(phase+velocity*seconds/COAST_POWER)
        val distance=stop-phase
        // If already settling, never reverse or extend the remaining coast.
        if(distance*velocity<=0f || abs(distance)>=abs(remaining))return
        origin=phase
        coastDistance=distance
        duration=COAST_POWER*distance/velocity
        enter(Mode.BRAKE)
    }
    private var origin=0f
    private var destination=0f
    private var duration=0f
    private var waitingRelease=false
    private var contact=-1
    private var poseMismatch=0f
    private var scrolling=false
    private var dragTarget=0f
    private var contactStart=0f
    private var previous=0f
    private var windStart=0f
    private var coastDistance=0f
    private var dragSpeed=0f
    private fun enter(m:Mode) {mode=m;age=0f}
    fun consume() {
        clearRest()
        contact=-1;waitingRelease=true;velocity=0f;travel=0f;enter(Mode.IDLE)
    }
    private fun align(index:Int,confirm:Boolean) {
        selected=index
        origin=phase
        destination=phase+wrap(2f-index-phase)
        duration=.095f+min(.40f,abs(destination-phase)*.059f)
        if(confirm || !resting)clearRest()
        velocity=0f;contact=-1;waitingRelease=confirm
        enter(Mode.ALIGN)
    }
    // Signed travel is in detents. Solve the coast analytically so 30 and
    // 120 Hz cover the same angle, even when the final frame overruns.
    private fun coast(distance:Float) {
        clearRest()
        waitingRelease=false;contact=-1
        origin=phase
        coastDistance=distance
        duration=.35f+.49f*sqrt(abs(distance))
        velocity=COAST_POWER*distance/duration
        enter(Mode.COAST)
    }
    private fun spin(rate:Float) {
        if(abs(rate)<.4f)align(front,false)
        else coast((rate*3.6f).coerceIn(-MAX_SWIPE,MAX_SWIPE))
    }
    fun wind(angle:Float) {
        if(busy || mode==Mode.ALIGN) return
        if(mode!=Mode.WIND) {
            clearRest()
            windStart=phase;previous=angle;velocity=0f;contact=-1;enter(Mode.WIND)
        }
        phase-=atan2(sin(angle-previous),cos(angle-previous))/(4f*STEP)
        previous=angle
    }
    fun cancelCrank() {
        if(mode==Mode.WIND)align(front,true)
    }
    fun releaseCrank() {
        if(mode!=Mode.WIND)return
        val turns=phase-windStart
        if(abs(turns)<.16f) align(front,true)
        // The input shaft moves four times as fast as the drum while held.
        // One full crank turn winds up seven reverse revolutions on release.
        else coast(-turns*4f*CRANK_REVS)
    }
    fun tick(dt:Float) {
        age+=dt
        // The latch releases after the liquid hits the crown. The cap returns
        // against its stop, compresses the spring by 1.5 mm and settles.
        if(mode==Mode.OUTPUT)travel=when {
            age<.046f -> 1f
            age<.146f -> 1f-ease((age-.046f)/.10f)
            age<.201f -> .12f*ease((age-.146f)/.055f)
            age<.29f -> .12f*(1f-ease((age-.201f)/.089f))
            else -> 0f
        } else if(mode!=Mode.FILL)travel=max(0f,travel-dt*5.6f)
        when(mode){
            Mode.COAST,Mode.BRAKE -> {
                val remaining=(1f-age/duration).coerceIn(0f,1f)
                phase=origin+coastDistance*(1f-remaining.pow(COAST_POWER))
                velocity=coastDistance*COAST_POWER/duration*remaining.pow(COAST_POWER-1f)
                if(age>=duration) {
                    if(mode==Mode.COAST)align(front,false)
                    else {
                        phase=round(origin+coastDistance).mod(18f)
                        velocity=0f;selected=front
                        enter(Mode.CONFIRM)
                    }
                }
            }
            Mode.ALIGN -> {
                phase=origin+(destination-origin)*ease(age/duration)
                if(age>=duration) {
                    phase=round(destination).mod(18f)
                    enter(Mode.CONFIRM)
                }
            }
            else -> Unit
        }
    }
    fun interruptHold() {
        clearRest()
        poseMismatch=0f
        contact=-1
        if(mode==Mode.FILL) {
            held=0.0
            travel=0f
            enter(Mode.CONFIRM)
        }
    }
    // A stroke owns one interaction. An index press can never turn into a
    // swipe, even if a finger opens while the cap is already depressed.
    fun touch(dt:Float,x:Float,y:Float,z:Float,tracked:Boolean,fingers:Int=1) {
        if(mode==Mode.WIND || (mode==Mode.OUTPUT && !offered))return
        if(!tracked || !dt.isFinite() || dt<=0f || dt>.1f || !x.isFinite() || !y.isFinite() || !z.isFinite()) {
            interruptHold()
            if(mode==Mode.DRAG)align(front,true)
            return
        }
        val radius2=y*y+z*z
        if(abs(x)>.106f || radius2>(FACE+.024f)*(FACE+.024f)) {
            waitingRelease=false
            interruptHold()
            if(mode==Mode.DRAG)spin(dragSpeed)
            return
        }
        if(waitingRelease || mode==Mode.ALIGN)return
        if(fingers!=1)clearRest()
        else if(mode==Mode.COAST || resting)senseRest(dt,x,y,z)
        if(mode==Mode.COAST || mode==Mode.BRAKE)return
        val multi=fingers>=2
        if(fingers==0 || (contact>=0 && scrolling!=multi)) {
            // A masked knuckle can change the count for one hand update.
            // Freeze progress briefly, without crediting the ambiguous time.
            if(contact>=0 && !scrolling && mode==Mode.FILL) {
                poseMismatch+=dt
                if(poseMismatch<.090f)return
            }
            // Changing gesture in contact requires a lift. A closed fist
            // approaching from outside does not latch the wheel.
            if(contact>=0)waitingRelease=true
            interruptHold()
            if(mode==Mode.DRAG)align(front,true)
            return
        }
        poseMismatch=0f
        val entry=contact<0
        if(multi) {
            val depth=FACE-sqrt(radius2)
            if(abs(x)>(if(entry).087f else .104f) ||
                depth < (if(entry)-.005f else -.020f) || depth>HOLD_DEPTH) {
                interruptHold()
                if(mode==Mode.DRAG) {
                    if(depth>HOLD_DEPTH)align(front,true) else spin(dragSpeed)
                }
                return
            }
            val a=atan2(-y,z)/STEP
            if(entry) {
                contact=front;scrolling=true;contactStart=a;previous=a;dragSpeed=0f
                return
            }
            if(mode!=Mode.DRAG) {
                val offset=wrap(a-contactStart)
                if(abs(offset)<=DRAG_SLOP)return
                travel=0f;held=0.0
                dragTarget=phase+(offset-sign(offset)*DRAG_SLOP).coerceIn(-1f,1f)
                enter(Mode.DRAG)
            } else dragTarget+=wrap(a-previous).coerceIn(-1f,1f)
            previous=a
            // The skeleton may repeat for several display frames. Smooth the
            // displacement in seconds and infer momentum from rendered motion.
            val move=(dragTarget-phase)*(1f-exp(-dt*55f))
            phase+=move
            dragSpeed+=(move/dt.coerceAtLeast(.004f)-dragSpeed)*(1f-exp(-dt*24f))
            return
        }
        // Project onto the originally contacted key, not the nearest key at
        // the new fingertip depth. Clamp animation travel, not finger depth.
        val index=if(entry)(atan2(-y,z)/STEP-phase+2).roundToInt().mod(18) else contact
        val normal=(index-2+phase)*STEP
        val sn=sin(normal);val cs=cos(normal)
        val depth=FACE-(z*cs-y*sn)
        val along=y*cs+z*sn
        val inside=if(entry)abs(x)<.087f && abs(along)<.092f && depth in -.005f..ENTRY_DEPTH
            else abs(x)<.104f && abs(along)<.112f && depth in -.020f..HOLD_DEPTH
        if(!inside) {interruptHold();return}
        if(entry){contact=index;scrolling=false}
        selected=index
        if(resting && index==front && depth>=.72f*TRAVEL)clearRest()
        travel=if(resting)1f else (depth/TRAVEL).coerceIn(0f,1f)
        if(mode!=Mode.FILL) {
            if(travel>=.72f) {
                held=0.0
                enter(Mode.FILL)
            }
        } else if(!resting && depth<.0045f) interruptHold()
        else {
            held+=dt.toDouble()
            if(held>CHARGE+1e-7) {
                contact=-1;waitingRelease=true;travel=1f
                clearRest()
                issue++
                enter(Mode.OUTPUT)
            }
        }
    }
}
