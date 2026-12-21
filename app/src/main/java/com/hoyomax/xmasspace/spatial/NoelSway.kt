package com.hoyomax.xmasspace.spatial

import kotlin.math.*

/** Two inextensible links, knot and bell suspended from each rotating berry.
 * Keep independent velocities for the two rows. Only the leaf fans share oscillators.
 * Angles are measured from stage down. The drum is a kinematic solid cylinder.
 * Each link's contact cone bounds its inward radial projection at every substep. */
internal class NoelSway {
    val ties=FloatArray(36)
    val cords=FloatArray(36)
    val bows=FloatArray(36)
    val bells=FloatArray(36)
    private val tv=FloatArray(36)
    private val cv=FloatArray(36)
    private val av=FloatArray(36)
    private val bv=FloatArray(36)
    // Both rows have identical mount angles and gravity at each substep.
    // Cache only the forcing, never their independent spring state.
    private val rowForce=FloatArray(18*16)
    private val mount=FloatArray(36){ (if(it%18<9)1 else -1)*((it%9)+.5f)*NoelWheel.STEP+.033128f }
    // Per blade pitch in drum space. A root is shared with the two berries
    // above the tether. Left and right fans use the same three oscillators.
    private val rootPitch=FloatArray(18){mount[it]-.033128f-PI.toFloat()/2}
    val leaves=FloatArray(54){rootPitch[it/3]}
    private val flex=FloatArray(54)
    private val rate=FloatArray(54)
    private var flutter=0f
    private var filtered=0f
    private var settling=true

    private fun wrap(t:Float)=atan2(sin(t),cos(t))
    // Integrate offsets from the outward normal, never the absolute angle of
    // the last rendered frame. This also makes the phase wrap at 18 seamless.
    private val topOffset=FloatArray(36)
    private val endOffset=FloatArray(36)
    private val knotOffset=FloatArray(36)
    private val bellOffset=FloatArray(36)
    // Alternating hooks carry brass bells. Unloaded silk is lighter and settles sooner.
    // A small fixed spread in effective length breaks lockstep without frame noise.
    private val pace=FloatArray(36) { i ->
        val trim=((i*13+5)%29-14)*.006f
        (if(i%2==0) 10.4f else 14.8f)*(1f+trim)
    }
    // The cord can swing across the rim as well as along it. Air drag winds
    // the bow about its own cord. Both axes remain free at a radial contact.
    val sway=FloatArray(36)
    val twist=FloatArray(36)
    private val lateralRate=FloatArray(36)
    private val twistRate=FloatArray(36)
    private var spinMemory=0f
    private var restTime=0f
    private var initialized=false
    // The key return hits its mechanical stop. Give the nearest hangers
    // a single velocity impulse and let the constrained links dissipate it.
    private var struck=false
    fun step(angle:Float,speed:Float,dt:Float,winAge:Float=-1f):Boolean {
        if(winAge<0f)struck=false
        if(!struck && winAge in .146f.. .25f) {
            struck=true;settling=true;restTime=0f
            for(k in mount.indices) {
                val w=(cos(angle+mount[k]-PI.toFloat()/2f)-.70f).coerceAtLeast(0f)/.30f
                val side=if(k<18)-1f else 1f
                lateralRate[k]+=side*w*1.72f
                twistRate[k]-=side*w*1.05f
                bv[k]-=w*1.7f
            }
        }
        if(!settling && speed==0f)return false
        val delta=dt.coerceIn(.001f,.05f)
        val last=filtered
        filtered+=(speed.coerceIn(-18f,18f)-filtered)*(1f-exp(-20f*delta))
        val accel=((filtered-last)/delta).coerceIn(-52f,52f)
        val spin=filtered*filtered
        restTime=if(speed==0f) restTime+delta else 0f
        // A fast drum preloads the cords. Let each unwind across the last
        // fraction of a turn, including a coast with no final alignment snap.
        val wind=(filtered/5f).coerceIn(-1f,1f)
        val loading=abs(wind)>abs(spinMemory) || wind*spinMemory<0f
        spinMemory+=(wind-spinMemory)*(1f-exp(-(if(loading) 4.2f else .55f)*delta))
        val residual=if(restTime>3.0f) 5f else 0f
        // Outward tension dominates at cruise. Braking releases it so the load can
        // overshoot under gravity instead of immediately tracking a new rest pose.
        val braking=if(filtered*accel<0f) min(1f,abs(accel)*.23f) else 0f
        val tension=(spin/(spin+64f))*(1f-.61f*braking)
        val steps=max(ceil(delta*160f).toInt(),ceil(abs(speed)*delta/.14f).toInt())
        val h=delta/steps
        settling=abs(filtered)>.001f || speed!=0f
        flutter=(flutter+delta*(14f+.88f*abs(filtered)))%6.2831855f
        val lift=min(1f,abs(filtered)*.16667f)
        for(k in rootPitch.indices) {
            val radial=cos(angle+rootPitch[k])
            for(j in 0..2){
                val n=k*3+j
                val omega=21f+j*3f
                val force=.022f+.017f*radial+.089f*lift+.00071f*accel+
                    .076f*lift*sin(flutter+k*2.13f+j*1.59f)
                var x=flex[n]
                var dx=rate[n]
                repeat(steps){
                    dx+=((force-x)*omega*omega-11f*dx)*h
                    x+=dx*h
                    // Stop at the lacquered rim or the top of the leaf spring.
                    if(x<0f || x>.215f){x=x.coerceIn(0f,.215f);dx=0f}
                }
                if(abs(dx)>.00025f || abs(x-force)>.00005f)settling=true
                flex[n]=x;rate[n]=dx
                leaves[n]=rootPitch[k]+x
            }
        }
        val speedChange=(filtered-last).coerceIn(-52f*delta,52f*delta)
        val shareForce=steps<=rowForce.size/18
        for(k in bows.indices) {
            val heavy=k%2==0
            val frequency=pace[k]+33f*tension
            val spring=frequency*frequency
            val fast=min(1f,abs(speed)*.19f)
            val damping=(if(heavy)2.15f+2.15f*fast else 3.15f+2.75f*fast)+39f*tension*tension+residual
            val impulse=-speedChange*(if(heavy)1.18f else .78f)/steps
            val sideSign=if((k*11+k/3)%7<3) 1f else -1f
            val drag=(abs(filtered)-(.34f+.055f*(k%8))).coerceIn(0f,.55f)/.55f
            val preload=spinMemory*drag*(1f-tension)
            val lateralGoal=sideSign*preload*(if(heavy).225f else .26f)*(1f-tension)
            val twistGoal=preload*(if(heavy).39f else .56f)
            val sideOmega=pace[k]*.86f+14f*tension
            val twistOmega=pace[k]*.57f+10f*tension
            val dragLoss=(if(heavy)1.72f else 2.02f)+16f*tension+residual
            var lean=sway[k];var roll=twist[k]
            var dl=lateralRate[k];var dr=twistRate[k]
            var top=topOffset[k];var end=endOffset[k]
            var a=knotOffset[k];var b=bellOffset[k]
            var v=tv[k];var w=cv[k];var p=av[k];var q=bv[k]
            repeat(steps){j->
                dl+=((lateralGoal-lean)*sideOmega*sideOmega-dragLoss*dl)*h+sideSign*.26f*impulse
                lean+=dl*h
                if(abs(lean)>.29f){lean=lean.coerceIn(-.29f,.29f);dl*=-.24f}
                dr+=((twistGoal-roll)*twistOmega*twistOmega-(dragLoss+.15f)*dr+sideSign*2.9f*dl)*h+.36f*impulse
                roll+=dr*h
                if(abs(roll)>.59f){roll=roll.coerceIn(-.59f,.59f);dr*=-.22f}
                val sample=(k%18)*steps+j
                val target=if(shareForce && k>=18)rowForce[sample] else {
                    val phi=angle+mount[k]-speed*(steps-j-1)*h
                    // Effective gravity in the co-rotating plane. The drum
                    // supports the inward load across the top of its arc.
                    val radialForce=.60383f*spin-9.81f*cos(phi)
                    val tangent=9.81f*sin(phi)-.60383f*accel
                    val support=.065f+.17f*max(0f,-radialForce)
                    val aim=atan2(tangent,max(support,radialForce))
                    if(shareForce)rowForce[sample]=aim
                    aim
                }
                val topGoal=target.coerceIn(-1.22159f,1.22159f)
                val endGoal=target.coerceIn(-1.30159f,1.30159f)
                if(!initialized){top=topGoal;end=endGoal;a=target;b=target}
                // The hanging joint retains its world angular velocity when its
                // support changes speed. Contacts return only part of that energy.
                v+=impulse+((topGoal-top)*spring+.12f*(end-top)*spring-damping*v)*h
                val t=top+v*h
                top=t.coerceIn(-1.22159f,1.22159f)
                if(top!=t)v*=-.26f
                w+=impulse+((endGoal-end+.24f*(top-topGoal))*spring*.88f-damping*w)*h
                val e=end+w*h
                end=e.coerceIn(top-.46f,top+.46f).coerceIn(-1.30159f,1.30159f)
                if(end!=e)w=if(abs(end)>=1.30158f) -.28f*w else v-.19f*(w-v)
                p+=impulse+((target-a+.34f*(end-endGoal))*spring*.78f-damping*p)*h
                val m=a+p*h
                a=m.coerceIn(end-.32f,end+.32f).coerceIn(-1.59159f,1.59159f)
                if(a!=m)p=if(abs(a)>=1.59158f) -.23f*p else w-.14f*(p-w)
                q+=impulse+((target-b+.37f*(a-target))*spring*.63f-damping*q)*h
                val n=b+q*h
                b=n.coerceIn(a-.135f,a+.135f).coerceIn(-1.59159f,1.59159f)
                if(b!=n)q=if(abs(b)>=1.59158f) -.24f*q else p-.16f*(q-p)
            }
            if(speed==0f && abs(filtered)<.001f) {
                if(abs(lean)+abs(roll)<.0025f && abs(dl)+abs(dr)<.028f) {
                    lean=0f;roll=0f;dl=0f;dr=0f
                } else settling=true
                // A contact at rest has zero normal velocity. Do not keep updating
                // for tiny bounces against a fixed stop on the upper semicircle.
                val phi=angle+mount[k]
                val radial=-9.81f*cos(phi)
                val target=atan2(9.81f*sin(phi),max(.065f+.17f*max(0f,-radial),radial))
                val tg=target.coerceIn(-1.22159f,1.22159f)
                val eg=target.coerceIn(-1.30159f,1.30159f)
                val error=abs(top-tg)+abs(end-eg)+abs(a-target)+abs(b-target)
                if(error<.004f && abs(v)+abs(w)+abs(p)+abs(q)<.09f) {
                    top=tg;end=eg;a=target;b=target
                    v=0f;w=0f;p=0f;q=0f
                } else settling=true
            } else settling=true
            sway[k]=lean;twist[k]=roll;lateralRate[k]=dl;twistRate[k]=dr
            topOffset[k]=top;endOffset[k]=end;knotOffset[k]=a;bellOffset[k]=b
            val normal=wrap(angle+mount[k]+PI.toFloat())
            ties[k]=wrap(normal+top);cords[k]=wrap(normal+end)
            bows[k]=wrap(normal+a);bells[k]=wrap(normal+b)
            tv[k]=v;cv[k]=w;av[k]=p;bv[k]=q
        }
        initialized=true
        if(!settling){filtered=0f;spinMemory=0f}
        return true
    }
}
