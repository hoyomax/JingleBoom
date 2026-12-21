package com.hoyomax.xmasspace.spatial

/**
 * One physical press owns one operation. A short press is committed on the
 * rising edge, so a deliberate unload can never launch the chambered gift.
 * Sample monotonic time rather than simulation dt (clamped for animation).
 */
internal class BreechButton {
    enum class Action { NONE, DOWN, FIRE, RESET }
    private var last=0L
    private var lostAt=-1L
    private var duration=0L
    private var waitForLift=false
    var held=false; private set
    val seconds get()=duration*1e-9f
    // After interruption require a lift for THIS button only. Do not
    // reserve the wheel/port while the other hand is out of view.
    private var contact=false
    val captured get()=held || (waitForLift && contact)

    fun interrupt() {
        if(held)waitForLift=true
        held=false
        contact=false
        lostAt=-1L
        duration=0L
    }

    fun step(now:Long,tracked:Boolean,distance:Float,canBegin:Boolean):Action {
        if(held && (now<last || now-last>150_000_000L))interrupt()
        contact=tracked && distance.isFinite() && distance<=.052f
        if(!tracked || !distance.isFinite()){
            if(held){
                if(lostAt<0L)lostAt=last
                if(now-lostAt>=100_000_000L)interrupt()
            }
            return Action.NONE
        }
        if(waitForLift){
            if(distance>.052f)waitForLift=false
            return Action.NONE
        }
        if(!held){
            if(!canBegin || distance>.032f)return Action.NONE
            last=now
            duration=0L
            held=true
            return Action.DOWN
        }
        // A hand reappearing off the button is not evidence of a release.
        if(lostAt>=0L){
            if(now-lostAt>=100_000_000L || distance>.052f){
                interrupt()
                if(distance>.052f)waitForLift=false
                return Action.NONE
            }
            lostAt=-1L
        }else duration+=now-last
        last=now
        if(duration>=3_000_000_000L){
            held=false
            waitForLift=distance<=.052f
            return Action.RESET
        }
        if(distance>.052f){
            held=false
            return Action.FIRE
        }
        return Action.NONE
    }

    fun wheelEnabled(carrying:Boolean,triggering:Boolean)=!carrying && !triggering && !captured
}
