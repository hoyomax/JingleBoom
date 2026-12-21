package com.hoyomax.xmasspace.spatial

import android.content.res.AssetManager
import android.util.Log
import com.hoyomax.xmasspace.R
import com.pico.spatial.core.ecs.Entity
import com.pico.spatial.core.ecs.TransformComponent
import java.io.DataInputStream
import kotlin.math.*

internal object ChamberSize {
    fun scale(held:Float,span:Float,gunScale:Float,bore:Float,age:Float):Float {
        fun ease(t:Float):Float {val u=t.coerceIn(0f,1f);return u*u*(3f-2f*u)}
        val seat=min(held,.168f*gunScale/span)
        val entering=held+(seat-held)*ease(age/.175f)
        return entering+(min(seat,bore*gunScale)-entering)*ease((age-.643f)/.18f)
    }
}

internal object BreechClock {
    const val PRESS=.293f
    const val RECOIL=1.16f
    const val WAIT=2f
    const val OPEN=RECOIL+WAIT
    const val READY=OPEN+.50f
    fun frame(age:Float):Float {
        if(age<RECOIL)return 139f+(192f-139f)*(age/RECOIL).coerceIn(0f,1f)
        if(age<OPEN)return 192f
        val t=((age-OPEN)/.5f).coerceIn(0f,1f)
        return 30f+27f*t*t*(3f-2f*t)
    }
}
internal object PayloadLayout {
    private val rise=floatArrayOf(0f,-.076f,.056f,-.012f,-.022f,0f)
    private fun smooth(x:Float):Float {val f=x.coerceIn(0f,1f);return f*f*(3f-2f*f)}
    fun front(k:Float)=1f-smooth(min(k,6f-k))
    fun size(k:Float)=.081f*(3.50f+(1.48f-3.50f)*front(k))
    fun dx(k:Float)=-.017f-.051f*front(k)+.137f*(1f-smooth(abs(k-4f)))
    fun dy(k:Float):Float {
        val j=k.toInt()
        val t=smooth(k-j)
        return rise[j%6]*(1f-t)+rise[(j+1)%6]*t
    }
}
internal class RackSpin {
    var phase=0f
    var speed=0f
    var drive=0f
    var frozen=false
    fun stop() { frozen=true;speed=0f;drive=0f }
    fun slide(dx:Float,dt:Float) {
        if(!frozen && dt>0f)drive=(dx/dt*5.2f).coerceIn(-6.2f,6.2f)
    }
    fun step(dt:Float) {
        if(frozen)return
        if(abs(drive)>.05f)speed+=(drive-speed)*(1f-exp(-10f*dt))
        else speed*=exp(-2.55f*dt)
        drive*=exp(-16f*dt)
        if(abs(speed)<.43f && abs(drive)<.15f) {
            val offset=round(phase)-phase
            speed+=dt*(offset*73f-11f*speed)
            if(abs(offset)<.00045f && abs(speed)<.01f){phase=round(phase);speed=0f}
        }
        phase+=dt*speed
    }
}

/** One Noel output feeds the existing grip, chamber and native projectile pools.
 * An object keeps its catalogue ID when the simulation reuses one of the pooled projectile slots. */
internal class LeftDeck(private val stage:Entity) {
    private val gun=JingleBell(stage)
    private val sight=LaserSight(stage)
    private var audio:StageAudio?=null
    private var lifted=false
    private var stopAt=-1f
    private var openAt=-1f
    private val giftSounds=GiftSounds()
    private var closeAt=-1f
    private var lockAt=-1f
    private var snapAt=-1f
    fun attachAudio(a:StageAudio) {
        audio=a
        noel.attachAudio(a)
        a.registerGifts()
        val sounds=mapOf("lift" to R.raw.jb_lift,"open" to R.raw.jb_open,"stop" to R.raw.jb_stop,
            "draw" to R.raw.jb_draw,"seat" to R.raw.jb_seat,"close" to R.raw.jb_close,
            "lock" to R.raw.jb_lock,"press" to R.raw.jb_press,"snap" to R.raw.jb_snap,
            "boom" to R.raw.jb_boom,"bell" to R.raw.jb_bell)
        for((key,resource) in sounds)a.registerSfx("jb_$key",resource)
    }
    private fun sound(cue:String,gain:Float=1f) {
        val source=when(cue) {
            "boom" -> gun.muzzle
            "draw","open","stop","close","lock" -> gun.intake
            else -> gun.button
        }
        // Keep the chamber mechanics underneath the new material impacts.
        val trim=when(cue) {
            "close","lock" -> .58f
            "draw" -> .49f
            "snap","stop" -> .73f
            else -> .91f
        }
        audio?.playSfx("jb_$cue",source,gain*trim)
    }
    private var lastDrop=-1f
    private var winding=false
    private fun soundStep(){
        val t=gun.mount.time
        if(lastDrop<MagneticMount.FIRST && t>=MagneticMount.FIRST)sound("seat",.98f)
        if(lastDrop<MagneticMount.ROCK && t>=MagneticMount.ROCK)sound("snap",.46f)
        if(lastDrop<MagneticMount.LAST && t>=MagneticMount.LAST)sound("snap",.22f)
        lastDrop=t
        if(gun.mount.drawing && !winding){sound("press",.7f);sound("lift");winding=true}
        if(!gun.mount.drawing)winding=false
        if(gun.tracked && !lifted){
            sound("lock")
            lifted=true;started=time;openAt=time+.32f
        }
        if(gun.tracked && gun.bob.strike>0f)
            audio?.playSfx("jb_bell",gun.bob.anchor,gun.bob.strike)
        if(openAt>=0 && time>=openAt){sound("open");openAt=-1f;stopAt=time+.392f}
        if(stopAt>=0 && time>=stopAt){sound("stop");stopAt=-1f}
        val seat=giftSounds.seat(time)
        if(seat>=0)audio?.seat(seat,gun.parcel)
        if(closeAt>=0 && time>=closeAt){sound("close");closeAt=-1f}
        if(lockAt>=0 && time>=lockAt){sound("lock");lockAt=-1f}
        if(snapAt>=0 && time>=snapAt){sound("snap");snapAt=-1f}
    }
    private val noel=NoelSelector(stage)
    val hiddenKeys get()=noel.hiddenKeys
    val wheelMoving get()=noel.wheelMoving
    private val dust=GoldDust()
    private val gold=VolumeSurface(dust.batch,true,"noel/aurum.png","NoelGoldDust")
    private val dustRoot=Entity().apply {setName("NoelGrains");components.set(TransformComponent())}
    val openingActive get()=!noel.motion.ready
    val hasStarted get()=noel.motion.started
    fun startGame()=noel.motion.start()
    fun interruptHold(){
        noel.wheel.interruptHold()
        red.interrupt()
        trigger=-1f;snapAt=-1f
    }
    fun skipIntro()=noel.motion.skip()
    private val raw=Array(18){GiftPose()}
    private val centre=Array(18){GiftPose()}
    private val dimensions=Array(18){FloatArray(5)}
    private val rack=RackAnchor()
    private val eye=GiftPose()
    private val attractStart=GiftPose()
    private var routing=false
    private var remote=false
    private var clicked=false
    private val observer get()=rack.pose
    private val finger=GiftPose()
    private val grip=GiftPose()
    private val item=GiftPose()
    private val home=GiftPose()
    private val aux=GiftPose()
    private val sample=FloatArray(SimFrame.CROWD_INPUT_SIZE)
    private var assetsLoader:StageLoad?=null
    private var preparedStyle=-1
    private var loaded=false
    private var time=0f
    private var dt=.011f
    private val pickup=GiftPickup()
    private val pinch get()=pickup.pinched
    private val red=BreechButton()
    private var id=-1
    private var slot=-1
    private var heldSince=0f
    private var snap=0f
    private var release=-1f
    private var lock=-1f
    private var mouthScale=0f
    private var trigger=-1f
    private var shot=-1f
    private var emit=false
    private var valid=false
    private val retained=IntArray(10){-1}
    private val depart=FloatArray(10)
    private val owned=BooleanArray(18)
    private val hatMap=IntArray(6){-1}
    private val propMap=IntArray(4){-1}
    private var previousMask=0
    private var active=false
    private var started=-1f
    private val s=SimFrame
    fun load(assets:AssetManager,loader:StageLoad) {
        assetsLoader=loader
        gun.load(assets,loader)
        sight.load(loader)
        noel.load(assets,loader)
        stage.addChild(dustRoot)
        gold.attach(dustRoot,loader)
        DataInputStream(assets.open("launcher/docks.bin").buffered()).use { stream ->
            for(row in dimensions) for(i in row.indices)row[i]=stream.readFloat()
        }
        loaded=true
    }
    private fun smooth(n:Float):Float { val a=n.coerceIn(0f,1f);return a*a*(3f-2f*a) }
    private fun GiftPose.copyFrom(p:GiftPose)=set(p.x,p.y,p.z,p.qx,p.qy,p.qz,p.qw,p.scale)
    private fun GiftPose.distance(p:GiftPose):Float {
        val a=x-p.x;val b=y-p.y;val c=z-p.z
        return sqrt(a*a+b*b+c*c)
    }
    private fun GiftPose.toward(p:GiftPose,a:Float) {
        x+=(p.x-x)*a;y+=(p.y-y)*a;z+=(p.z-z)*a;scale+=(p.scale-scale)*a
        rotation(qx,qy,qz,qw,p.qx,p.qy,p.qz,p.qw,a)
    }
    private fun anchorGift() {
        for(p in raw)p.scale=0f
        if(noel.wheel.mode!=NoelWheel.Mode.OUTPUT)return
        val i=noel.key
        val width=if(i==12).125f else .239f
        noel.motion.delivery(centre[i],eye,width*dimensions[i][3]/dimensions[i][4])
        model(i,centre[i],raw[i])
    }
    private fun model(i:Int,c:GiftPose,to:GiftPose) {
        val d=dimensions[i]
        to.set(-d[0],-d[1],-d[2]);to.parent(c)
    }
    /** An existing hand-contact sampler expects the active hand at IN_RIGHT_HAND. Reuse a
     * private copy so the actual right hand never triggers a grab. */
    fun before(input:FloatArray,out:FloatArray,delta:Float,hats:Array<SantaHatRig>,room:RoomPlanes?):Boolean {
        active=false
        if(!loaded||out.size<s.OUTPUT_SIZE)return false
        dt=delta.coerceIn(.0001f,.05f);time+=dt
        // A snap or the native start button starts both drops in the same anchored coordinate frame.
        val fx=input[s.IN_FWD_X];val fz=input[s.IN_FWD_Z]
        if(!input[s.IN_HEAD_X].isFinite() || !input[s.IN_HEAD_Y].isFinite() || !input[s.IN_HEAD_Z].isFinite() ||
            !fx.isFinite() || !fz.isFinite()) { interruptHold();cancelAim();dust.reset();gold.hide();input[s.IN_INTERRUPTED]=1f; return false }
        val yaw=.5f*atan2(-fx,-fz)
        rack.sample(input[s.IN_HEAD_X],input[s.IN_HEAD_Y],input[s.IN_HEAD_Z],yaw,
            out[s.OUT_CALIBRATED]>.5f,input[s.IN_COMMAND].toInt()==s.CMD_RECENTER || out[s.OUT_EVENT].toInt()==s.EVT_RECENTERED)
        eye.set(input[s.IN_HEAD_X],input[s.IN_HEAD_Y],input[s.IN_HEAD_Z])
        val reset=input[s.IN_COMMAND].toInt()==s.CMD_RECENTER || out[s.OUT_EVENT].toInt()==s.EVT_RECENTERED
        if(reset || input[s.IN_INTERRUPTED]>.5f){interruptHold();dust.reset();gold.hide()}
        if(out[s.OUT_CALIBRATED]>.5f)noel.motion.begin(input,dt,observer,reset)
        active=true
        previousMask=(if(input[0]>.5f)1 else 0) or (if(input[36]>.5f)2 else 0)
        if(reset || input[s.IN_COMMAND].toInt()==s.CMD_RECALL_ALL) {
            giftSounds.clear()
            closeAt=-1f;lockAt=-1f;snapAt=-1f
        }
        if(noel.motion.started) {
            gun.locate(input,dt,observer,out[s.OUT_FLOOR_Y])
            soundStep()
        }
        for(hat in hats)hat.hand.clearSample()
        if(openingActive) {
            noel.update(input,dt,out[s.OUT_FLOOR_Y])
            cancelAim()
            if(gun.mount.mounted)gun.animate(30f+27f*smooth((time-started-.32f)/.58f))
            input[s.IN_RIGHT_HAND]=0f;input[s.IN_LEFT_HAND]=0f
            return true
        }
        valid=input[0]>.5f && input[s.IN_INTERRUPTED]<.5f
        val dx=input[4]-input[1];val dy=input[5]-input[2];val dz=input[6]-input[3]
        val gap=sqrt(dx*dx+dy*dy+dz*dz)
        pickup.step(dt,valid,gap,id>=0 && release<0f && lock<0f,input[s.IN_INTERRUPTED]>.5f)
        if(valid)finger.set((input[1]+input[4])*.5f,(input[2]+input[5])*.5f,(input[3]+input[6])*.5f,
            input[10],input[11],input[12],input[13])
        // The wheel owns only a gift in transit to the chamber. A seated
        // round, even one without a visible target, cannot lock the wheel.
        aux.set(input[4],input[5],input[6])
        val carrying=id>=0 && lock<0f
        val previousCharge=red.seconds.toInt()
        val button=red.step(System.nanoTime(),valid && gun.tracked,aux.distance(gun.button),
            !pinch && !carrying && trigger<0f && !routing && !reset)
        if(red.held && red.seconds.toInt()>previousCharge)sound("snap",if(previousCharge==0).32f else .52f)
        routing=noel.motion.drive(input,dt,red.wheelEnabled(carrying,trigger>=0f) && button==BreechButton.Action.NONE)
        noel.update(input,dt,out[s.OUT_FLOOR_Y])
        val w=noel.wheel
        // Request the exact first floating delivery slot while the lens fills.
        // Do not decode all 12 high-resolution skins for all six slots.
        if(w.mode!=NoelWheel.Mode.FILL)preparedStyle=-1
        else if(w.fill>.15f && noel.key<SimFrame.WINTER_COUNT && preparedStyle!=noel.key){
            val slotIndex=hats.indices.firstOrNull {
                !(id in 0..11 && slot==it) && out[s.hatBase(it)].toInt()==s.HAT_FLOATING
            }
            if(slotIndex!=null)assetsLoader?.let {
                hats[slotIndex].requestStyleLoadIfNeeded(SimFrame.STYLE_COUNT+noel.key,it)
                preparedStyle=noel.key
            }
        }
        dust.press(time,w.mode==NoelWheel.Mode.FILL,noel.motion.pose,
            (w.selected-2+w.phase)*NoelWheel.STEP,NoelWheel.KEY_RADIUS-w.travel*NoelWheel.TRAVEL,w.winAge)
        dust.draw(time,yaw)
        gold.submit()
        anchorGift()
        val eligible=noel.wheel.offered && !routing && trigger<0 && valid && pinch && !red.captured && button==BreechButton.Action.NONE
        // Do not eat a second pinch during the 360 ms return tween.
        if(eligible && id>=0 && release>=0f) {
            val radius=.5f*item.scale*dimensions[id][4]/dimensions[id][3]
            if(pickup.touches(id,finger,item,radius)){
                centre[id].copyFrom(item)
                release=-1f
                take(id,slot)
            }
        }
        val canTake=eligible && id<0
        // Keep live grip deformation on the one output/held hat, including on
        // frames following the initial pinch. Worn and unused slots need no nearest-point scan.
        val pending=if(id in 0..11)slot else hatMap.indexOf(noel.key)
        if(pending>=0 && valid && (id>=0 || noel.wheel.offered)) {
            input.copyInto(sample,s.IN_RIGHT_HAND,s.IN_LEFT_HAND,s.IN_LEFT_HAND+36)
            sample[s.IN_INTERRUPTED]=0f
            sample[s.IN_CONTACT_METERS]=Float.MAX_VALUE
            sample[s.IN_CONTACT_SLOT]=-1f
            val rig=hats[pending]
            rig.hand.sample(sample,out,rig.motion,rig.renderedMesh)
        }
        if(canTake && (shot<0f || time-shot>BreechClock.RECOIL)) {
            val hat=if(pending<0)-1 else sample[s.IN_CONTACT_SLOT].toInt()-1
            if(hat in hatMap.indices && hatMap[hat]>=0 && sample[s.IN_CONTACT_METERS]<.024f)
                take(hatMap[hat],hat)
            if(id<0)for(i in propMap.indices) {
                val key=propMap[i]
                if(key!=noel.key || key<12 || (input[s.IN_PROP_READY].toInt() and (1 shl (key-12)))==0)continue
                val c=centre[key];val radius=.50f*c.scale*dimensions[key][4]/dimensions[key][3]
                if(pickup.touches(key,finger,c,radius)){take(key,i);break}
            }
        }
        if(canTake && id<0 && pickup.canPull && (shot<0f || time-shot>BreechClock.RECOIL)) airGrab(input)
        if(input[s.IN_COMMAND].toInt()==s.CMD_RECALL_ALL || input[s.IN_COMMAND].toInt()==s.CMD_RECENTER) {
            noel.wheel.consume();finishGrip();red.interrupt();cancelAim();retained.fill(-1)
        }
        interact(input,room,button)
        // Use the native immersive target and projectile solver only for firing.
        // No latent right-hand throw or legacy palm swipe may leak into it.
        input[s.IN_RIGHT_HAND]=0f;input[s.IN_LEFT_HAND]=0f
        return true
    }
    private fun airGrab(input:FloatArray) {
        var best=Float.MAX_VALUE;var key=-1;var handle=-1
        for(k in 0..1){
            val map=if(k==0)hatMap else propMap
            for(j in map.indices){
                val i=map[j]
                if(i<0 || (i>=12 && input[s.IN_PROP_READY].toInt() and (1 shl (i-12))==0))continue
                val p=centre[i]
                val score=AirPick.score(eye,finger,p,.5f*p.scale*dimensions[i][4]/dimensions[i][3])
                if(score<best){best=score;key=i;handle=j}
            }
        }
        if(key>=0)take(key,handle,true)
    }
    private fun take(which:Int,handle:Int,pull:Boolean=false) {
        id=which;slot=handle;heldSince=time
        item.copyFrom(centre[id])
        remote=pull;clicked=false
        val direct=giftSounds.grab(which,pull)
        if(direct>=0)audio?.pickup(direct,item)
        if(pull){
            attractStart.copyFrom(item)
            val u=.26f*item.scale*dimensions[id][4]/dimensions[id][3]/max(.1f,item.distance(eye))
            item.x=finger.x+(item.x-eye.x)*u
            item.y=finger.y+(item.y-eye.y)*u
            item.z=finger.z+(item.z-eye.z)*u
            audio?.playSfx("jb_draw",item,.38f)
        }
        aux.set(0f,0f,0f,-finger.qx,-finger.qy,-finger.qz,finger.qw)
        grip.copyFrom(item);grip.x-=finger.x;grip.y-=finger.y;grip.z-=finger.z;grip.parent(aux)
    }
    private fun finishGrip(){
        giftSounds.clear()
        remote=false
        id=-1;slot=-1;release=-1f;lock=-1f;snap=0f;emit=false
    }
    private fun cancelAim() {
        sight.hide()
        if(trigger>=0f){trigger=-1f;snapAt=-1f}
    }
    // A local unload must never recall live projectiles, remove worn hats,
    // or discard the next gift that may already be waiting at the port.
    private fun unload(reason:String) {
        Log.i("XmasSpace","Breech unload reason=$reason key=$id slot=$slot")
        val alreadyOpen=lock<0f && (if(shot<0f)started>=0f && time-started>=.90f else time-shot>=BreechClock.READY)
        cancelAim()
        finishGrip()
        mouthScale=0f
        closeAt=-1f;lockAt=-1f;snapAt=-1f;stopAt=-1f
        // Play only the hatch opening, skipping recoil and the post-shot pause.
        shot=-1f
        if(alreadyOpen){
            started=time-1f;openAt=-1f;sound("stop",.6f)
        }else{
            started=time-.32f;openAt=time
        }
    }
    private fun interact(input:FloatArray, room:RoomPlanes?, button:BreechButton.Action) {
        if(id>=0 && release<0f && lock<0f) {
            if(valid && pinch) {
                item.copyFrom(grip)
                val size=1f+.14f*smooth((time-heldSince)/.31f)
                item.scale*=size;item.x*=size;item.y*=size;item.z*=size
                item.parent(finger)
                mouthScale=item.scale
                if(remote){
                    val t=time-heldSince
                    val u=AirPick.travel(t)
                    item.toward(attractStart,1f-u)
                    val kick=.0065f*(1f-u)
                    item.x+=sin(t*145f)*kick
                    item.y+=sin(t*97f)*kick+.031f*sin(3.141593f*u)
                    if(t>=.242f && !clicked){
                        clicked=true
                        audio?.pickup(giftSounds.arrived(),item)
                    }
                }
            }
            val open=if(shot<0) started>=0f && time-started>=.90f else time-shot>=BreechClock.READY
            val radius=if(id>=0) item.scale/dimensions[id][3]*dimensions[id][4]*.5f else 0f
            val dist=item.distance(gun.intake)
            val near=open && (!remote || time-heldSince>.26f) && gun.tracked && dist<.082f+radius
            if(near && snap==0f && pinch)sound("draw")
            snap=(snap+dt*(if(near)12f else -12f)).coerceIn(0f,1f)
            if(gun.tracked && snap>0) {
                aux.copyFrom(gun.intake);aux.scale=mouthScale
                item.toward(aux,smooth(snap))
            }
            if(!pinch){
                home.copyFrom(item)
                if(valid && near && snap>.02f){
                    lock=time;giftSounds.drop(id,time);closeAt=time+.445f;lockAt=time+.708f
                    noel.wheel.consume()
                    raw[id].scale=0f
                    Log.i("XmasSpace","Breech seated key=$id slot=$slot")
                } else release=time
            }
        }
        if(release>=0f){
            item.copyFrom(home);item.toward(centre[id],smooth((time-release)/.36f))
            if(time-release>=.36f)finishGrip()
        }
        if(button==BreechButton.Action.RESET)unload("hold")
        val ready=id>=0 && lock>=0f && time-lock>.845f && gun.tracked && input[s.IN_INTERRUPTED]<.5f
        if(button==BreechButton.Action.DOWN)sound("press")
        if(button==BreechButton.Action.FIRE && ready && trigger<0f) {
            trigger=time-min(red.seconds,BreechClock.PRESS)
            if(red.seconds>=.195f)sound("snap") else snapAt=trigger+.195f
        }
        if(!ready)cancelAim()
        val press=when{
            trigger>=0f -> ((time-trigger)/BreechClock.PRESS).coerceIn(0f,1f)
            ready && red.held -> min(.75f,red.seconds/BreechClock.PRESS)+.21f*(red.seconds/3f)
            else -> 0f
        }
        val frame=when{
            !gun.mount.mounted -> 29f
            trigger>=0f || (ready && red.held) -> 114f+25f*smooth(press)
            lock>=0f && time-lock<.415f -> 67f+21f*smooth((time-lock)/.415f)
            lock>=0f -> 88f+25f*smooth((time-lock-.445f)/.40f)
            shot>=0 -> BreechClock.frame(time-shot)
            else -> 30f+27f*smooth((time-started-.32f)/.58f)
        }
        gun.animate(frame)
        if(ready) {
            val payload=CatalogueItem.forKey(id)
            sight.track(input,gun.muzzle,payload,trigger>=0f || (red.held && payload!=CatalogueItem.SNOWBALL),room)
            val solution=sight.aim
            if(!solution.active) {
                if(trigger>=0f)unload("invalidRay") else cancelAim()
            } else if(trigger>=0f && time-trigger>BreechClock.PRESS+.52f) {
                unload("commandTimeout")
            } else if(trigger>=0f && press>=1f && !emit && input[s.IN_COMMAND]==0f &&
                time-trigger>=BreechClock.PRESS+solution.recoveryDelay) {
                val miss=if(solution.nearestMiss.isFinite())(1000*solution.nearestMiss).toInt() else -1
                Log.i("XmasSpace","Aim emit=true key=$id head=${solution.target} candidates=${solution.candidates} offsetMm=$miss blocked=${solution.blocked} recovering=${solution.recovering} awaiting=${solution.awaitingFirst} range=${solution.range} arm=${gun.armSource}")
                LauncherAim.fireLoad(input,solution,payload,slot)
                emit=true
                sight.hide()
            } else sight.draw()
        }
        if(lock>=0f && id>=0){
            // Keep the actual animated mesh. At the intake it remains in the player's scale.
            // Use the narrow bore only once the hatch masks the chamber.
            val d=dimensions[id]
            val width=d[4]/d[3]
            item.copyFrom(gun.parcel)
            item.scale=ChamberSize.scale(mouthScale,width,gun.parcel.scale,gun.fit[id]*d[3],time-lock)
            if(time-lock<.09f) item.toward(home,1f-smooth((time-lock)/.09f))
        }
    }

    private fun nextKey(hat:Boolean):Int {
        val k=noel.key
        return if((k<12)==hat && !owned[k] && raw[k].scale>.001f) k else -1
    }
    private fun publish(out:FloatArray,b:Int,p:GiftPose) {
        out[b]=p.x;out[b+1]=p.y;out[b+2]=p.z
        out[b+3]=p.qx;out[b+4]=p.qy;out[b+5]=p.qz;out[b+6]=p.qw;out[b+7]=p.scale
    }
    private fun projectile(out:FloatArray,i:Int,j:Int,hat:Boolean,flight:Boolean){
        val at=if(hat)s.hatBase(j)+3 else s.snowballBase(j)+2
        val prop=if(hat)s.hoodProp(out,j) else 0
        // A promoted payload arrives in a different (hat) slot. Match the
        // native identity, not the next occupant of its old rack position.
        if(emit && flight && when {
                id in 13..17 -> hat && prop==id-12 && out[s.OUT_EVENT_HAT].toInt()==j && out[s.OUT_EVENT].toInt()==s.EVT_LAUNCHED
                id==12 -> !hat && slot==j && out[s.OUT_EVENT].toInt()==s.EVT_SNOWBALL_THROWN
                else -> hat && prop==0 && slot==j
            }) {
            retained[i]=id
            depart[i]=time
            dust.fire(time,gun.muzzle)
            trigger=-1f;shot=time;sound("boom");openAt=time+BreechClock.OPEN;finishGrip()
        }
        val key=retained[i]
        if(key<0)return
        if(prop==0)CatalogueItem.forKey(key).bind(out,j)
        if(flight) {
            // Clear the actual muzzle at fitted size, then relax to the simulator's size.
            val from=gun.fit[key]*dimensions[key][3]*gun.muzzle.scale
            val u=smooth((time-depart[i])/.105f)
            val k=at+(if(hat)7 else 6)
            val size=if(hat)from else from*(if(key==12).0504f else .059f)
            out[k]=size+(out[k]-size)*u
            owned[key]=true

        }
    }
    fun after(out:FloatArray) {
        if(!active||out.size<s.OUTPUT_SIZE)return
        out[s.OUT_HAND_MASK]=previousMask.toFloat()
        owned.fill(false)
        for(i in 0..9) {
            val hat=i<6
            val j=if(hat)i else i-6
            val state=out[if(hat)s.hatBase(j) else s.snowballBase(j)].toInt()
            val flight=if(hat)state==s.HAT_FLYING else state==s.SNOW_FLYING
            if(flight || (hat && (state==s.HAT_WORN || state==s.HAT_BURST)) || (!hat && state==s.SNOW_IMPACTED))
                projectile(out,i,j,hat,flight)
            else retained[i]=-1
        }
        // The native simulation processes CMD_FIRE_LOAD synchronously.
        // A rejected slot/epoch must not leave a sealed, unshootable round.
        if(emit)unload("nativeRejected")
        // Only one instance of each prop is resident in the port pool.
        // Never move a chambered prop back to a second copy at the port.
        if(id>=0 && (lock<0f || id>=12))owned[id]=true
        hatMap.fill(-1);propMap.fill(-1)
        for(i in 0..9) {
            val hat=i<6
            val j=if(hat)i else i-6
            val b=if(hat)s.hatBase(j) else s.snowballBase(j)
            if(out[b].toInt()!=(if(hat)s.HAT_FLOATING else s.SNOW_FLOATING))continue
            val inHand=id>=0 && (id<12)==hat && j==slot
            val key=if(inHand)id else nextKey(hat)
            if(key<0){
                if(hat)out[b+1]=0f else out[b+8]=0f
                continue
            }
            if(!inHand || lock<0f || id>=12)owned[key]=true
            val p=if(inHand){model(key,item,aux);aux}else raw[key]
            CatalogueItem.forKey(key).bind(out,j)
            if(hat){
                out[b+1]=1f
                hatMap[j]=key
                publish(out,b+3,p)
                if(inHand){
                    out[b]=if(lock>=0f)s.HAT_FLOATING.toFloat() else s.HAT_HELD.toFloat()
                    out[b+11]=if(lock<0 && release<0)1f else 0f
                    out[s.OUT_HELD_HAT]=j.toFloat()
                }
            }else{
                propMap[j]=key
                if(inHand)out[b]=s.SNOW_HELD.toFloat()
                out[b+2]=p.x;out[b+3]=p.y;out[b+4]=p.z
                out[b+8]=p.scale*(if(key==12).0504f else .059f)
                val sign=if(p.qw<0)-1f else 1f
                out[b+9]=p.qx*sign;out[b+10]=p.qy*sign;out[b+11]=p.qz*sign
            }
        }
    }
    fun post()=gun.post()
    fun close(){
        audio=null
        dustRoot.removeFromParent();dustRoot.destroy();gold.close()
        sight.close()
        noel.close()
        gun.close()
    }
}
