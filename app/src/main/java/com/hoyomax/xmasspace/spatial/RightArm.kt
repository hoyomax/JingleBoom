package com.hoyomax.xmasspace.spatial

import kotlin.math.sqrt

/** The grip is a right-hand anchor. Use the two ends of the forearm from ONE
 * body sample for orientation. A headset without body tracking can estimate
 * orientation from the rigid right metacarpals, never from tips or the trigger. */
internal class RightArm {
    val aim=LauncherAim()
    var source="none"; private set
    private var bodyStamp=Long.MIN_VALUE
    private var age=1f
    private var samples=0
    private var body=false
    private var ax=0f; private var ay=0f; private var az=-1f
    private var wx=0f; private var wy=0f; private var wz=0f
    private var gap=1f
    private var ready=false
    private var lastX=0f; private var lastY=0f; private var lastZ=0f
    private var lastU=0f; private var lastV=0f; private var lastW=-1f
    private var pending=0
    private var px=0f; private var py=0f; private var pz=0f
    private var pu=0f; private var pv=0f; private var pw=0f

    private fun sq(x:Float,y:Float,z:Float)=x*x+y*y+z*z

    fun observe(stamp:Long,ex:Float,ey:Float,ez:Float,x:Float,y:Float,z:Float){
        if(stamp==bodyStamp)return
        bodyStamp=stamp
        val u=x-ex;val v=y-ey;val w=z-ez
        val length=sqrt(sq(u,v,w))
        if(length !in .16f.. .425f){samples=0;return}
        if(age>.12f)samples=0
        wx=x;wy=y;wz=z
        ax=u/length;ay=v/length;az=w/length
        age=0f
        samples=(samples+1).coerceAtMost(3)
    }

    fun reset(){
        ready=false;body=false;age=1f;gap=1f;samples=0;pending=0
        source="none"
        aim.reset()
    }
    private fun hold():Boolean {
        if(ready && gap<=.16f)return true
        reset()
        return false
    }

    fun step(input:FloatArray,dt:Float):Boolean {
        val k=SimFrame.IN_RIGHT_HAND
        gap+=dt
        val fresh=age<=.12f && samples>=2
        age+=dt
        if(input[SimFrame.IN_INTERRUPTED]>.5f){reset();return false}
        if(input[k]<.5f){ pending=0;return hold() }
        val x=input[k+18];val y=input[k+19];val z=input[k+20]
        val gx=SideGrip.palm(input,0);val gy=SideGrip.palm(input,1);val gz=SideGrip.palm(input,2)
        if(sq(gx-x,gy-y,gz-z) !in .000225f.. .026f)return hold()
        val paired=fresh && sq(wx-x,wy-y,wz-z)<=.0144f
        val u:Float;val v:Float;val w:Float
        if(paired) {
            u=ax;v=ay;w=az
        } else if(body && age<=.36f){
            // No snap to a flexed wrist when the other hand crosses the barrel.
            // A mismatched wrist is also unsafe for translation.
            if(fresh)return hold()
            u=lastU;v=lastV;w=lastW
        } else {
            val a=(input[k+21]*2+input[k+24]+input[k+27])*.25f-x
            val b=(input[k+22]*2+input[k+25]+input[k+28])*.25f-y
            val c=(input[k+23]*2+input[k+26]+input[k+29])*.25f-z
            val n=sqrt(sq(a,b,c))
            if(n !in .025f.. .16f)return hold()
            u=a/n;v=b/n;w=c/n
        }
        // A discontinuous skeleton reassignment must persist coherently before
        // it can move the grip or rotate the bore. Normal motion has no delay.
        if(ready && (sq(gx-lastX,gy-lastY,gz-lastZ)>.0081f || u*lastU+v*lastV+w*lastW<.94f)){
            pending=if(pending>0 && sq(gx-px,gy-py,gz-pz)<.0064f &&
                u*pu+v*pv+w*pw>.96f)pending+1 else 1
            px=gx;py=gy;pz=gz;pu=u;pv=v;pw=w
            if(pending<3)return hold()
        }
        pending=0
        if(paired)body=true else if(age>.36f)body=false
        source=if(body)"rightForearm" else "rightWrist"
        lastX=gx;lastY=gy;lastZ=gz;lastU=u;lastV=v;lastW=w
        gap=0f;ready=true
        aim.update(dt,gx,gy,gz,u,v,w,MagneticMount.FLOOR_SCALE)
        return true
    }
}
