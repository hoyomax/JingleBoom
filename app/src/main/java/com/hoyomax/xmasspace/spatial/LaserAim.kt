package com.hoyomax.xmasspace.spatial

import kotlin.math.*

/** One stage-space ray, shared by the rendered sight and the native shot. */
internal class LaserAim {
    private val ray = FloatArray(6)
    val x get() = ray[0]
    val y get() = ray[1]
    val z get() = ray[2]
    val dx get() = ray[3]
    val dy get() = ray[4]
    val dz get() = ray[5]
    var range = 0f; private set
    var target = -1; private set
    var epoch = 0f; private set
    val active get() = range > 0f
    var candidates=0;private set
    var nearestMiss=Float.POSITIVE_INFINITY;private set
    var blocked=false;private set
    private var missOnly=false
    private var sawCandidates=false
    var awaitingFirst=false; private set
    // A near shot may pass the head before the next detector result. Wait only
    // while evidence is missing. A resolved hit, deliberate miss or snowball
    // retains the normal timing.
    val recoveryDelay:Float get()=when {
        recovering -> .34f
        awaitingFirst -> .14f
        else -> 0f
    }
    private var retry=-1
    private var retryEpoch=0f
    val recovering get()=retry>=0
    // Capture the indicated wearer on contact. A missing camera frame may
    // recover the SAME live wearer during the press, never a recycled ID.
    fun solve(input:FloatArray,lip:GiftPose,item:CatalogueItem,pressed:Boolean,room:RoomPlanes?=null):Boolean {
        if(!pressed){missOnly=false;retry=-1;sawCandidates=false}
        if(retry>=0){
            val b=SimFrame.targetBase(retry)
            if(input[b]<=.5f || input[b+1]<=.5f)
                return update(input,lip,item,false,room,true)
            if(epochAt(input,retry)!=retryEpoch)missOnly=true
            else {target=retry;epoch=retryEpoch}
            retry=-1
        }
        if(!missOnly){
            val before=target
            val identity=epoch
            val pinned=pressed && (before>=0 || item==CatalogueItem.SNOWBALL)
            if(update(input,lip,item,pinned,room)){
                if(pressed && item!=CatalogueItem.SNOWBALL){
                    sawCandidates=sawCandidates || candidates>0 || target>=0 || blocked
                    awaitingFirst=!sawCandidates && target<0
                }
                return true
            }
            if(!pressed)return false
            if(before>=0 && item!=CatalogueItem.SNOWBALL){
                val b=SimFrame.targetBase(before)
                // Button contact can temporarily deflect the wrist, or a room
                // mesh may mask the beam. Retry only the original identity.
                if(input[b]<=.5f || input[b+1]<=.5f || epochAt(input,before)==identity){
                    retry=before;retryEpoch=identity
                }
            }
            missOnly=retry<0
        }
        return update(input,lip,item,false,room,true)
    }

    internal fun obstructed(wall:Float,distance:Float,scale:Float,snow:Boolean):Boolean{
        // The ray terminates at the cranial pivot. A scanned forehead is
        // closer than that point. Reject surfaces in front of the head envelope.
        val shell=if(snow).045f else .145f*scale.coerceIn(.65f,1.45f)+.022f
        return wall.isFinite() && wall+shell<distance
    }

    fun clear(): Boolean {
        missOnly=false;retry=-1;sawCandidates=false;awaitingFirst=false
        range = 0f
        target = -1
        epoch = 0f
        return false
    }

    private fun epochAt(input: FloatArray, i: Int) =
        if (input.size >= SimFrame.CROWD_INPUT_SIZE) input[SimFrame.IN_EPOCHS + i] else 0f

    /** Test the filtered barrel axis against face-sized volumes, prioritising a
     * foreground head over a distant one. No gaze input or worn-hat exclusion. */
    // At close range the extended barrel can be much closer to the head
    // than the headset. Include the physical hood envelope without widening
    // the distant cone or changing the snowball.
    private fun alignment(distance:Float,snow:Boolean):Float =
        if(snow).94f else .845f+.095f*((distance-.65f)/.55f).coerceIn(0f,1f)

    private fun pick(input: FloatArray,snow:Boolean): Int {
        nearestMiss=Float.POSITIVE_INFINITY
        candidates=0
        var best = -1
        var bestScore = Float.MAX_VALUE
        val n = if (input.size >= SimFrame.CROWD_INPUT_SIZE) SimFrame.MAX_TARGETS else SimFrame.BASE_TARGETS
        for (i in 0 until n) {
            val b = SimFrame.targetBase(i)
            if (input[b] <= .5f || input[b+1] <= .5f) continue
            val scale = input[b+9].coerceIn(.65f,1.45f)
            val a = input[b+2]-x
            val h = input[b+3]-y-.075f*scale
            val c = input[b+4]-z
            val depth = a*dx+h*dy+c*dz
            if (depth !in .12f..7.5f) continue
            val miss = sqrt(max(0f,a*a+h*h+c*c-depth*depth))
            val same = i == target && epochAt(input,i) == epoch
            candidates++
            nearestMiss=min(nearestMiss,miss)
            // A narrow physical head volume has priority over assisted candidates.
            // The side grip offsets the lip from the wrist. Allow bounded angular
            // error for wearable items, always applied to the visible laser too.
            val direct=.123f*scale+min(.024f,.007f*depth)
            val radius=if(snow)direct+(if(same).012f else 0f)
                else min(.64f*depth,max(.26f*scale,.17f*scale+min(.28f,.134f*depth)))+(if(same).030f else 0f)
            // Project the line against the face down to the collar, not just
            // a sphere centred close to the crown. Never extend above the head.
            val drop=if(snow)0f else ((h-depth*dy)/max(.05f,1f-dy*dy)).coerceIn(0f,.19f*scale)
            val along=depth-drop*dy
            val offset=if(drop==0f)miss else sqrt(max(0f,a*a+(h-drop)*(h-drop)+c*c-along*along))
            if(offset>radius)continue
            val crownY=input[b+3]-y
            val norm=sqrt(a*a+crownY*crownY+c*c)
            if(!snow && (norm !in .12f..7.5f || a*dx+crownY*dy+c*dz<alignment(norm,false)*norm))continue
            val score=if(snow)depth+miss*1.4f-(if(same).027f else 0f)
                else if(miss<=direct)depth+miss*1.4f-(if(same).068f else 0f)
                else 10f+(offset+.25f*drop)/(depth+.28f)+.025f*depth-(if(same).035f else 0f)
            if (score < bestScore) { best = i; bestScore = score }
        }
        return best
    }

    /** During the mechanical delay follow the person shown at the press, including
     * their epoch. Cancel on lost identity, obstruction or a large swing away. */
    fun update(input: FloatArray, lip: GiftPose, item: CatalogueItem, pinned: Boolean,
               room: RoomPlanes? = null, freeOnly:Boolean=false): Boolean {
        awaitingFirst=false
        LauncherAim.axis(lip,ray,0)
        if (!ray.all { it.isFinite() }) return clear()
        val n = sqrt(dx*dx+dy*dy+dz*dz)
        if (n !in .95f..1.05f) return clear()
        for (i in 3..5) ray[i] /= n
        val ax=dx; val ay=dy; val az=dz
        val snow = item == CatalogueItem.SNOWBALL
        val hold = pinned && active
        blocked=false
        if(freeOnly){candidates=0;nearestMiss=Float.POSITIVE_INFINITY}
        val chosen = if (freeOnly) -1 else if (hold) target else pick(input,snow)
        if (chosen >= 0) {
            val b = SimFrame.targetBase(chosen)
            val stamp = epochAt(input,chosen)
            if (input[b] <= .5f || input[b+1] <= .5f || !stamp.isFinite() ||
                (hold && epoch != stamp)) return clear()
            val a = input[b+2]-x
            val h = input[b+3]-y - if (snow) .11f*input[b+9].coerceIn(.65f,1.45f) else 0f
            val c = input[b+4]-z
            val distance = sqrt(a*a+h*h+c*c)
            val minDot=alignment(distance,snow)-if(hold && !snow).025f else 0f
            if (distance !in .12f..7.5f || a*dx+h*dy+c*dz < minDot*distance) return clear()
            // Apply assist to the visible line itself, never a second invisible shot.
            ray[3] = a/distance; ray[4] = h/distance; ray[5] = c/distance
            range = distance
            target = chosen
            epoch = stamp
        } else {
            target = -1
            epoch = 0f
            range = if (snow) 2.8f else 2.35f
        }
        val wall = room?.raycast(x,y,z,dx,dy,dz,.05f,7.5f) ?: Float.NaN
        if (wall.isFinite()) {
            if (target < 0) range = wall
            else if (obstructed(wall,range,input[SimFrame.targetBase(target)+9],snow)) {
                blocked=true
                if (hold) return clear()
                // A wall in front of the selected person blocks the shot.
                target = -1; epoch = 0f
                // A blocked head must not pull the free aiming line sideways.
                ray[3]=ax; ray[4]=ay; ray[5]=az
                val direct=room?.raycast(x,y,z,ax,ay,az,.05f,7.5f) ?: Float.NaN
                range=if (direct.isFinite()) direct else if(snow) 2.8f else 2.35f
            }
        }
        return true
    }

    fun write(input: FloatArray) {
        check(active)
        ray.copyInto(input, SimFrame.IN_LAUNCH_RAY)
        input[SimFrame.IN_LAUNCH_RANGE] = range
        input[SimFrame.IN_LAUNCH_TARGET] = when {
            target>=0 -> (target+1).toFloat()
            awaitingFirst -> SimFrame.AWAIT_HEAD
            else -> -1f
        }
        input[SimFrame.IN_LAUNCH_EPOCH] = epoch
    }
}
