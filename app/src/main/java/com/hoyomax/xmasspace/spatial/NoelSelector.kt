package com.hoyomax.xmasspace.spatial

import android.util.Log
import java.io.DataInputStream
import android.content.res.AssetManager
import com.hoyomax.xmasspace.R
import com.pico.spatial.core.ecs.Entity
import com.pico.spatial.core.ecs.BlendShapeControllerComponent
import com.pico.spatial.core.ecs.TransformComponent
import com.pico.spatial.core.math.Quat
import com.pico.spatial.core.math.Vector3
import kotlin.math.*

/** Live, independent controls on the idle rig. No playback of the demonstration clip. */
internal class NoelSelector(private val stage:Entity) {
    val motion=NoelMotion()
    val wheel get()=motion.wheel
    private val items=CatalogueItem.entries.sortedBy { it.noelControl }
    val key get()=items[wheel.selected].key
    private var closed=false
    private val carrier=Entity().apply {
        setName("NoelSelector");enabled=false;components.set(TransformComponent())
    }
    private val mount=carrier.components[TransformComponent::class.java]!!
    private var model:Entity?=null
    private var drum:TransformComponent?=null
    private var crank:TransformComponent?=null
    private var gear:TransformComponent?=null
    private val outlets=arrayOfNulls<Entity>(3)
    private var bell:TransformComponent?=null
    private val buttons=arrayOfNulls<TransformComponent>(18)
    private val keyRoots=arrayOfNulls<Entity>(18)
    private val visibility=NoelVisibility()
    val hiddenKeys get()=Integer.bitCount(visibility.hidden)
    val wheelMoving get()=wheel.mode==NoelWheel.Mode.DRAG || wheel.mode==NoelWheel.Mode.WIND ||
        wheel.mode==NoelWheel.Mode.COAST || wheel.mode==NoelWheel.Mode.ALIGN || wheel.mode==NoelWheel.Mode.BRAKE
    private val fills=arrayOfNulls<TransformComponent>(18)
    private val syrup=NoelSyrup()
    private var loggedStart=false
    private val scaled=BooleanArray(18)
    private val levels=arrayOfNulls<BlendShapeControllerComponent>(18)
    private val jets=NoelJets()
    private val lights=NoelLights()
    private val signalRoot=Entity().apply {
        setName("NoelFaces")
        components.set(TransformComponent())
    }
    private val signalPose=signalRoot.components[TransformComponent::class.java]!!
    private val marquee=VolumeSurface(lights.data,true,"noel/led_lens.png","NoelMarquee")
    private lateinit var honey:NoelHoney
    private lateinit var liquid:VolumeSurface
    private lateinit var bubbles:VolumeSurface
    private val streamReady get()=liquid.ready && bubbles.ready
    private var wasReady=false
    private var lastStatus=-1
    private var lastLensKey=-1
    private var lastLensStep=-1
    private val nozzles=arrayOfNulls<Entity>(4)
    private val hang=NoelSway()
    private val sent=NoelPoseCache()
    private val blades=arrayOfNulls<TransformComponent>(108)
    private val ties=arrayOfNulls<TransformComponent>(36)
    private val cords=arrayOfNulls<TransformComponent>(36)
    private val knots=arrayOfNulls<TransformComponent>(36)
    private val chimes=arrayOfNulls<TransformComponent>(36)
    private val plumes=arrayOfNulls<TransformComponent>(4)
    private val sy=FloatArray(18){-sin((it-2)*NoelWheel.STEP)}
    private val cz=FloatArray(18){cos((it-2)*NoelWheel.STEP)}
    private var audio:StageAudio?=null
    private val progress=arrayOfNulls<Entity>(18)
    private val poolRoots=arrayOfNulls<Entity>(4)
    private val footprint=NoelFootlight()
    private val pools=arrayOfNulls<TransformComponent>(4)
    private var bound=false
    private var nextBind=0f
    private var nextSound=0f
    private var lastYaw=Float.NaN
    private var drawnPhase=Float.NaN
    private var lastTravel=-1f
    private var lastFill=-1f
    private var lastTiltX=Float.NaN
    private var lastTiltZ=Float.NaN
    private var jet=0
    private var gears=0
    private var chargingSound=0
    private var lastMode=NoelWheel.Mode.IDLE
    private var lastStep=0
    private var nextTick=0f
    private var nextBell=0f
    private var oldPhase=0f
    private var oldKey=-1
    private var previousTick=-1
    private var swing=0f
    private var swingSpeed=0f
    private var priorRate=0f

    fun attachAudio(a:StageAudio) {
        audio=a
        a.registerSfx("noel_jet",R.raw.noel_idlejet)
        a.registerSfx("noel_crank",R.raw.noel_crank)
        a.registerSfx("noel_coast",R.raw.noel_coast)
        a.registerSfx("noel_tick",R.raw.noel_detent)
        a.registerSfx("noel_hit",R.raw.noel_bellhit)
        a.registerSfx("noel_jingle",R.raw.noel_jingle)
        a.registerSfx("noel_press",R.raw.noel_press)
        a.registerSfx("noel_jelly",R.raw.noel_jelly)
        a.registerSfx("noel_win",R.raw.noel_win)
        a.registerSfx("noel_port",R.raw.noel_port)
        a.registerSfx("noel_puff",R.raw.noel_releasepuff)
    }
    fun load(assets:AssetManager,loader:StageLoad) {
        stage.addChild(carrier)
        carrier.addChild(signalRoot)
        honey=DataInputStream(assets.open("noel/honey.bin").buffered()).use { NoelHoney(it) }
        liquid=VolumeSurface(honey.body.data,false,"noel/honey.png","NoelHoney",translucent=true)
        bubbles=VolumeSurface(honey.air.data,true,"noel/honey_air.png","NoelBubbles")
        marquee.attach(signalRoot,loader)
        liquid.attach(signalRoot,loader)
        bubbles.attach(signalRoot,loader)
        loader.prepare(create={
            runCatching {
                val rig=Entity.load("asset://noel/Noel_Rig.glb")
                jets.load(assets)
                rig
            }
                .onFailure { Log.e("XmasSpace","Noel rig load failed",it) }.getOrNull()
        },attach={ entity ->
            if(entity!=null) {
                if(closed){entity.destroy();jets.close()} else {
                    model=entity
                    carrier.addChild(entity)
                    loader.lightGift(entity)
                    bind(entity)
                }
            }
        })
    }
    private fun bind(root:Entity) {
        sent.reset()
        fun node(name:String):TransformComponent? {
            val e=if(root.getName()==name)root else root.findEntity(name)
            return e?.components?.get(TransformComponent::class.java)
        }
        node("CTRL_Hover")?.setPosition(Vector3.ZERO)
        drum=node("CTRL_Drum_18")
        crank=node("CTRL_Crank")
        gear=node("CTRL_Idler")
        val output=root.findEntity("CTRL_Output")
        for(j in outlets.indices) {
            val name="SM_Stream_"+j
            outlets[j]=root.findEntity(name) ?: output?.let { parent ->
                Entity().apply {
                    setName(name)
                    components.set(TransformComponent().apply {setPosition(Vector3(-.1257606f,0f,0f))})
                    parent.addChild(this)
                }
            }
        }
        jets.bindHalo(root.findEntity("SM_Halo"))
        bell=node("CTRL_MedallionSwing")
        for(i in items.indices) {
            val num=(i+1).toString().padStart(2,'0')
            val keyRoot=root.findEntity(items[i].noelControl)
            keyRoots[i]=keyRoot
            buttons[i]=keyRoot?.components?.get(TransformComponent::class.java)
            val mask=root.findEntity(when(i){2->"CTRL_Progress";3->"CTRL_Progress_Clock";else->"CTRL_Progress_"+num})
            progress[i]=mask
            fills[i]=mask?.components?.get(TransformComponent::class.java)
            if(mask!=null){
                if(mask.components[BlendShapeControllerComponent::class.java]==null)
                    mask.components.set(BlendShapeControllerComponent())
                levels[i]=mask.components[BlendShapeControllerComponent::class.java]
            }
            mask?.enabled=false
        }
        for((i,name) in listOf("L_Front","L_Rear","R_Front","R_Rear").withIndex()) {
            val nozzle=root.findEntity("SM_Plume_"+name) ?: root.findEntity("CTRL_Jet_"+name)?.let { jet ->
                Entity().apply { setName("SM_Plume_"+name);components.set(TransformComponent());jet.addChild(this) }
            }
            nozzles[i]=nozzle
            plumes[i]=nozzle?.components?.get(TransformComponent::class.java)
            val poolName="SM_Footlight_"+name
            val pad=root.findEntity(poolName) ?: Entity().apply {
                setName(poolName);components.set(TransformComponent());root.addChild(this)
            }
            poolRoots[i]=pad
            pools[i]=pad.components[TransformComponent::class.java]
            pad.enabled=false
        }
        jets.attach(nozzles,poolRoots,outlets)
        for(i in knots.indices){
            val suffix=(if(i<18)"L" else "R")+(if(i%18<9)"F" else "B")+(i%9)
            for(k in 0..2)blades[i*3+k]=node("NoelLeaf_"+suffix+"_"+k)
            ties[i]=node("NoelTie_"+suffix)
            cords[i]=node("NoelCord_"+suffix)
            knots[i]=node("NoelBow_"+suffix)
            chimes[i]=node("NoelBell_"+suffix)
        }
        Log.i("XmasSpace","Noel bows="+knots.count{it!=null}+" bells="+chimes.count{it!=null})
        bound=drum!=null && buttons.all{it!=null}
        Log.i("XmasSpace","Noel bound buttons=${buttons.count{it!=null}} progress=${fills.count{it!=null}}")
    }
    private val jetSource=GiftPose()
    private val crankSource=GiftPose()
    private val keySource=GiftPose()
    private val portSource=GiftPose()
    private fun sound(speed:Float) {
        val a=audio ?:return
        val p=motion.pose
        val angle=(wheel.selected-2+wheel.phase)*NoelWheel.STEP
        val radius=NoelWheel.KEY_RADIUS-wheel.travel*NoelWheel.TRAVEL
        keySource.set(0f,-sin(angle)*radius,cos(angle)*radius)
        keySource.parent(p)
        jetSource.set(0f,NoelMotion.PIN_Y,0f);jetSource.parent(p)
        crankSource.set(-.4276f,0f,0f);crankSource.parent(p)
        portSource.set(.14f,0f,0f);portSource.parent(p)
        val descent=1f-(motion.time/NoelMotion.DESCENT).coerceAtMost(1f)
        val motor=if(motion.moving).45f else .16f+.76f*sqrt(descent)
        val spin=(abs(speed)/13f).coerceAtMost(1f)
        if(motion.time>=nextSound || wheel.mode!=lastMode || (spin==0f && gears!=0)) {
            nextSound=motion.time+.05f
            jet=a.followSfx("noel_jet",jet,motor*.83f,.88f+motor*.29f,jetSource)
            gears=a.followSfx("noel_crank",gears,spin*.52f,.65f+spin*.99f,crankSource)
        }
        fun play(id:String,v:Float,r:Float=1f):Int {
            val source=when(id) {
                "noel_win","noel_press","noel_jelly","noel_tick" -> keySource
                "noel_port","noel_puff" -> portSource
                else -> p
            }
            return a.playSfx(id,source,v,r)
        }
        val step=wheel.phase.roundToInt()
        if(step!=lastStep) {
            // A wound drum crosses nearly 50 detents/s. Leave the gear loop
            // audible and avoid evicting other playing sounds.
            if(motion.time>=nextTick) {
                play("noel_tick",.44f-.17f*spin,.9f+.41f*spin)
                nextTick=motion.time+.065f
            }
            if(step.mod(3)==0 && motion.time>=nextBell) {
                play("noel_hit",.16f+.13f*spin)
                nextBell=motion.time+.21f
            }
            lastStep=step
        }
        if(wheel.mode!=lastMode) {
            Log.i("XmasSpace","Noel mode="+wheel.mode+" key="+(wheel.selected+1)+" issue="+wheel.issue)
            if(chargingSound!=0){
                a.stopSfx(chargingSound)
                chargingSound=0
            }
            when(wheel.mode) {
                NoelWheel.Mode.COAST -> play("noel_coast",.25f,.88f+.24f*spin)
                NoelWheel.Mode.ALIGN -> play("noel_jingle",.46f)
                NoelWheel.Mode.CONFIRM -> if(lastMode==NoelWheel.Mode.BRAKE)play("noel_jingle",.46f)
                NoelWheel.Mode.FILL -> {play("noel_press",.94f);chargingSound=play("noel_jelly",.72f,1.04f)}
                NoelWheel.Mode.OUTPUT -> {
                    play("noel_win",.90f)
                    play("noel_port",.58f)
                    play("noel_puff",.62f)
                }
                else -> Unit
            }
            lastMode=wheel.mode
        }
    }
    private fun qx(t:Float)=Quat(sin(t*.5f),0f,0f,cos(t*.5f))
    // Local Z tilts the tether sideways. Local Y twists silk about the
    // hanging axis without stretching the line or moving the knot pivot.
    private fun tether(pitch:Float,tilt:Float):Quat {
        val s=sin(.5f*pitch);val c=cos(.5f*pitch);val u=sin(.5f*tilt);val v=cos(.5f*tilt)
        return Quat(s*v,-s*u,c*u,c*v)
    }
    private fun ribbon(pitch:Float,twist:Float):Quat {
        val s=sin(.5f*pitch);val c=cos(.5f*pitch);val u=sin(.5f*twist);val v=cos(.5f*twist)
        return Quat(s*v,c*u,s*u,c*v)
    }
    private fun keyPose(i:Int,t:Float,f:Float) {
        val radius=NoelWheel.KEY_RADIUS-NoelWheel.TRAVEL*t
        buttons[i]?.setPosition(Vector3(0f,sy[i]*radius,cz[i]*radius))
        // The GLB instance remains as a fallback for a device without
        // dynamic mesh streams. Only the active key may own the shared lens.
        val visible=f>.0002f && !streamReady
        if(progress[i]?.selfEnabled!=visible)progress[i]?.enabled=visible
        if(!visible)return
        syrup.sample(f)
        // An SDK without morph playback can still display a bottom-pinned level.
        // Reset the fallback on the first successful update after asset binding.
        if(levels[i]?.setBlendShapeWeights(syrup.weights)==true){
            if(scaled[i]){fills[i]?.setScaleVector(Vector3(1f,1f,1f));scaled[i]=false}
        } else {
            if(!scaled[i])Log.w("XmasSpace","Noel morph unavailable key=$i, scaling the solid column")
            fills[i]?.setScaleVector(Vector3(1f,f.coerceIn(.0003f,1f),1f))
            scaled[i]=true
        }
    }
    fun update(input:FloatArray,dt:Float,floor:Float) {
        if(!motion.started)return
        val p=motion.pose
        val time=motion.time
        val speed=NoelWheel.wrap(wheel.phase-oldPhase)/dt
        sound(speed)
        oldPhase=wheel.phase
        val entity=model ?:return
        if(!bound) {
            if(time<nextBind)return
            nextBind=time+.5f
            bind(entity)
            if(!bound)return
        }
        if(!carrier.selfEnabled)carrier.enabled=true
        mount.setPosition(Vector3(p.x,p.y,p.z))
        if(lastYaw!=p.qy) {
            lastYaw=p.qy
            mount.setQuaternion(Quat(0f,p.qy,0f,p.qw))
        }
        val angle=wheel.phase*NoelWheel.STEP
        if(drawnPhase!=wheel.phase) {
            val turn=qx(angle)
            drum?.setQuaternion(turn)
            signalPose.setQuaternion(turn)
            crank?.setQuaternion(qx(-4*angle))
            gear?.setQuaternion(qx(-2.0943952f+angle*8f/3f))
            drawnPhase=wheel.phase
        }
        // Transform the head centre into the rotating drum frame. Visibility
        // only affects rendering. Gesture hit tests and all 18 slots stay live.
        val dx=input[SimFrame.IN_HEAD_X]-p.x
        val dz=input[SimFrame.IN_HEAD_Z]-p.z
        val vy=input[SimFrame.IN_HEAD_Y]-p.y
        val sn=2f*p.qy*p.qw;val cs=1f-2f*p.qy*p.qy
        val vx=cs*dx-sn*dz;val vz=sn*dx+cs*dz
        val ca=cos(angle);val sa=sin(angle)
        val ey=vy*ca+vz*sa;val ez=vz*ca-vy*sa
        val protect=if(wheel.travel>0f || wheel.fill>0f)wheel.selected else -1
        var changed=visibility.sample(vx,ey,ez,protect)
        while(changed!=0) {
            val i=Integer.numberOfTrailingZeros(changed)
            changed=changed and (changed-1)
            val show=visibility.hidden and (1 shl i)==0
            keyRoots[i]?.enabled=show
        }
        val visualFill=if(wheel.mode==NoelWheel.Mode.FILL)max(.022f,wheel.fill) else wheel.fill
        if(!loggedStart && motion.ready){
            Log.i("XmasSpace","Noel interactive ageMs=${(time*1000).toInt()} lens=HoneyLens levels=${levels.count{it!=null}}")
            loggedStart=true
        }
        val readyNow=streamReady
        val status=(if(marquee.ready)1 else 0) or (if(readyNow)2 else 0)
        if(status!=lastStatus){
            Log.i("XmasSpace","Noel streams led=${marquee.ready} honey=$readyNow")
            lastStatus=status
        }
        if(oldKey!=wheel.selected || lastTravel!=wheel.travel || lastFill!=visualFill || wasReady!=readyNow) {
            wasReady=readyNow
            if(oldKey!=wheel.selected && oldKey>=0)keyPose(oldKey,0f,0f)
            oldKey=wheel.selected
            lastTravel=wheel.travel;lastFill=visualFill
            if(visualFill>0f && readyNow){
                honey.pose(oldKey,lastTravel,visualFill)
                liquid.submit()
                bubbles.submit()
            }else{
                liquid.hide()
                bubbles.hide()
            }
            val step=(visualFill*4f).toInt()
            if(step!=lastLensStep || lastLensKey!=oldKey){
                if(visualFill>0f)Log.i("XmasSpace","Noel fill key=${oldKey+1} quarter=$step stream=$streamReady")
                lastLensStep=step
                lastLensKey=oldKey
            }
            keyPose(oldKey,lastTravel,visualFill)
        }
        val flare=if(wheel.mode==NoelWheel.Mode.OUTPUT)1f-NoelWheel.ease(wheel.age/.44f) else wheel.fill
        if(priorRate!=0f || speed!=0f || swing!=0f || swingSpeed!=0f) {
            swingSpeed+=.16f*(priorRate-speed)-(swing*95f+swingSpeed*6.4f)*dt
            priorRate=speed
            swing=(swing+swingSpeed*dt).coerceIn(-.29f,.29f)
            if(abs(swing)+abs(swingSpeed)<.001f){swing=0f;swingSpeed=0f}
            bell?.setQuaternion(qx(swing))
        }
        if(hang.step(angle,speed*NoelWheel.STEP,dt,wheel.winAge)){
            sent.submit(hang,angle) {kind,j,pitch,side->
                when(kind) {
                    0 -> {
                        val blade=qx(pitch)
                        blades[j]?.setQuaternion(blade)
                        blades[j+54]?.setQuaternion(blade)
                    }
                    1 -> ties[j]?.setQuaternion(tether(pitch,side))
                    2 -> cords[j]?.setQuaternion(qx(pitch))
                    3 -> knots[j]?.setQuaternion(ribbon(pitch,side))
                    4 -> chimes[j]?.setQuaternion(qx(pitch))
                }
            }
        }
        val altitude=p.y-floor
        val fade=NoelFootlight.fade(altitude)
        val pulse=if(wheel.winAge<0f)flare else {
            val t=wheel.winAge
            .45f*(1f-NoelWheel.ease(t/.51f))+
                1.08f*NoelWheel.ease(t/.14f)*(1f-NoelWheel.ease((t-.14f)/.37f))
        }
        jets.step(time,fade,pulse)
        val tick=(time*36f).toInt()
        if(tick==previousTick)return
        previousTick=tick
        lights.step(time,flare,speed)
        val tilt=if(lastTiltX!=motion.tiltX || lastTiltZ!=motion.tiltZ) {
            lastTiltX=motion.tiltX;lastTiltZ=motion.tiltZ
            val ax=.5f*lastTiltX;val az=.5f*lastTiltZ
            Quat(sin(ax)*cos(az),sin(ax)*sin(az),cos(ax)*sin(az),cos(ax)*cos(az))
        } else null
        // Keep glow on the calibrated floor instead of the demo's moving floor plane.
        val eye=Vector3(input[SimFrame.IN_HEAD_X],input[SimFrame.IN_HEAD_Y],input[SimFrame.IN_HEAD_Z])
        for(i in plumes.indices) {
            val t=time*16f+i*2.7f
            val length=1f+.072f*sin(t)+.05f*cos(1.6f*t)+.46f*(1f-(time/NoelMotion.DESCENT).coerceAtMost(1f))
            if(tilt!=null)plumes[i]?.setQuaternion(tilt)
            val show=fade>.001f && footprint.project(i,altitude,motion.tiltX,motion.tiltZ)
            val pad=poolRoots[i]
            if(pad!=null && pad.selfEnabled!=show)pad.enabled=show
            if(show) {
                pools[i]?.setPosition(Vector3(footprint.x,footprint.y,footprint.z))
                pools[i]?.setScaleVector(Vector3(footprint.size,1f,footprint.size))
            }
            plumes[i]?.setScaleVector(Vector3(1f,length,1f))
            nozzles[i]?.let { jets.face(i,it,eye,stage) }
        }
        for(i in buttons.indices) {
            if(visibility.hidden and (1 shl i)!=0)continue
            lights.key(i,wheel.winAge,wheel.selected,if(i==wheel.selected)wheel.travel else 0f)
        }
        marquee.submit()
    }
    fun close() {
        closed=true
        audio?.stopSfx(jet)
        audio?.stopSfx(gears)
        audio?.stopSfx(chargingSound)
        audio=null
        carrier.removeFromParent();carrier.destroy()
        if(model!=null)jets.close()
        marquee.close()
        if(::liquid.isInitialized)liquid.close()
        if(::bubbles.isInitialized)bubbles.close()
    }
}
