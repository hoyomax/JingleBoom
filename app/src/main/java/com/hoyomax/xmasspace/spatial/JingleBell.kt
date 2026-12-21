package com.hoyomax.xmasspace.spatial

import android.content.res.AssetManager
import android.util.Log
import com.pico.spatial.core.ecs.*
import com.pico.spatial.core.ecs.resource.*
import com.pico.spatial.core.math.Quat
import com.pico.spatial.core.math.Vector3
import com.pico.spatial.tracking.body.BodyJoint
import com.pico.spatial.tracking.body.BodyTrackingProvider
import java.io.DataInputStream
import kotlin.math.*

/** Original HOYO-BooM, glTF -X points out of the barrel, +Z is the button side.
 * Keep every glTF material. The local reflection probe only lights this model. */
internal class JingleBell(private val stage: Entity) {
    private class Track(val name:String,val width:Int,val v:FloatArray) {
        var tr:TransformComponent?=null
        var spring:BlendShapeControllerComponent?=null
        val weight=mutableListOf(0f)
        var dropRotation:FloatArray?=null
        fun sample(frame:Float,landing:Float) {
            val extra=if(landing>=0f)dropRotation else null
            val keys=extra ?: v
            val f=if(extra!=null)landing else (frame-1).coerceIn(0f,191f)
            val i=f.toInt()
            val a=i*width
            val b=min(a+width,keys.size-width)
            val u=f-i
            fun get(k:Int)=keys[a+k]+u*(keys[b+k]-keys[a+k])
            when(width){
                1 -> { weight[0]=get(0); spring?.setBlendShapeWeights(weight) }
                3 -> tr?.setPosition(Vector3(get(0),get(1),get(2)))
                4 -> {
                    val x=get(0);val y=get(1);val z=get(2);val w=get(3)
                    val n=1f/sqrt(x*x+y*y+z*z+w*w).coerceAtLeast(.0001f)
                    tr?.setQuaternion(Quat(x*n,y*n,z*n,w*n))
                }
            }
        }
    }
    private class Data(val model:Entity,val grip:Entity,val probe:TextureResource?,val tracks:List<Track>)
    private var source:Data?=null
    private var telescope:FloatArray?=null
    private val carrier=Entity()
    private val light=Entity()
    private val lamps=BarrelLights()
    private val pose=GiftPose()
    private val rest=GiftPose()
    private val arm=GiftPose()
    private val landing=Array(180){FloatArray(7)}
    val mount=MagneticMount(landing)
    private val parcelTrack=Array(192){FloatArray(3)}
    val fit=FloatArray(18)
    val parcel=GiftPose()
    private val carrierTransform:TransformComponent
    private var closed=false
    private var started=false
    private var checked=false
    private var missing=10f
    private var retry=0f
    private var bound=false
    val bob=BarrelBell()
    private var ring:TransformComponent?=null
    private var chime:TransformComponent?=null
    private var live=false
    private var frame=30f
    private var prevFrame=-1f
    private var prevLanding=-1f
    private val right=RightArm()
    val armSource get()=right.source
    private var lastStamp=Long.MIN_VALUE
    val intake=GiftPose()
    val button=GiftPose()
    val muzzle=GiftPose()
    private val aim=right.aim
    var tracked=false; private set
    init {
        carrier.enabled=false
        carrier.setName("JingleBellMount")
        light.setName("JingleBellStudio")
        carrier.components.set(TransformComponent())
        carrierTransform=carrier.components[TransformComponent::class.java]!!
    }
    fun load(assets:AssetManager,loader:StageLoad) {
        DataInputStream(assets.open("launcher/landing.bin").buffered()).use { f ->
            MagneticMount.readLanding(f,landing)
        }
        lamps.load(loader)
        DataInputStream(assets.open("launcher/parcel.bin").buffered()).use {f ->
            for(i in fit.indices)fit[i]=f.readFloat()
            for(row in parcelTrack)for(i in row.indices)row[i]=f.readFloat()
        }
        loader.prepare(create={
            runCatching {
                val tracks=DataInputStream(assets.open("launcher/controls.bin").buffered()).use { f ->
                    require(f.readInt()==1)
                    val count=f.readInt()
                    require(count==12 && f.readInt()==192)
                    List(count) {
                        val name=f.readUTF()
                        val n=f.readUnsignedByte()
                        require(n==1 || n==3 || n==4)
                        Track(name,n,FloatArray(n*192){f.readFloat()})
                    }
                }
                DataInputStream(assets.open("launcher/settle.bin").buffered()).use { f ->
                    require(f.readInt()==1)
                    repeat(f.readInt()) {
                        val name=f.readUTF()
                        val track=tracks.single { it.name==name && it.width==4 }
                        track.dropRotation=FloatArray((MagneticMount.SLEEP_FRAME+1)*4){f.readFloat()}
                    }
                }
                val model=Entity.load("asset://launcher/HOYO-BooM.glb")
                val hdr=runCatching {
                    val options=ImageBasedLightingGenerationOption().apply { desiredCubemapFaceSize=256L }
                    TextureResource.load("launcher/studio.hdr",LoadType.FROM_ASSETS,options).apply { toGlobal() }
                }.onFailure { Log.w(TAG,"Local HDR unavailable, retaining stage lighting",it) }.getOrNull()
                Data(model,Entity.load("asset://launcher/SideGrip.glb"),hdr,tracks)
            }.onFailure { Log.e(TAG,"Could not load original HOYO-BooM",it) }.getOrNull()
        },attach={ data ->
            if(data!=null) {
                if(closed) {data.model.destroy();data.grip.destroy();data.probe?.close()}
                else {
                    source=data
                    telescope=data.tracks.firstOrNull { it.name=="CTRL_Telescope" && it.width==3 }?.v
                    stage.addChild(carrier)
                    carrier.addChild(data.model)
                    carrier.addChild(data.grip)
                    if(data.probe!=null) {
                        runCatching {
                            light.components.set(ImageBasedLightComponent(ImageBasedLightSource.Single(data.probe),.40326772f))
                            stage.addChild(light)
                            applyLighting(data.model)
                            applyLighting(data.grip)
                            loader.shareLight(light)
                        }.onFailure { Log.w(TAG,"Probe attachment failed",it) }
                    }
                    bind(data)
                }
            }
        })
    }
    private fun applyLighting(e:Entity) {
        if(e.components[ModelComponent::class.java]!=null)
            e.components.set(ImageBasedLightReceiverComponent(light))
        for(c in e.getChildren()) applyLighting(c)
    }
    private fun bind(data:Data) {
        val m=data.model
        val root=if (m.getName()=="CTRL_Lift_and_kick") m else m.findEntity("CTRL_Lift_and_kick") ?: return
        val rt=root.components[TransformComponent::class.java] ?: return
        rt.setPosition(Vector3(0f,0f,0f))
        rt.setQuaternion(Quat(0f,0f,0f,1f))
        m.findEntity("SM_Parcel_placeholder")?.enabled=false
        for (c in data.tracks) {
            val child=m.findEntity(c.name) ?: continue
            if(c.width==1) {
                if(child.components[BlendShapeControllerComponent::class.java]==null)
                    child.components.set(BlendShapeControllerComponent())
                c.spring=child.components[BlendShapeControllerComponent::class.java]
            } else c.tr=child.components[TransformComponent::class.java]
        }
        ring=data.tracks.firstOrNull { it.name=="CTRL_Pendulum" }?.tr
        chime=data.tracks.firstOrNull { it.name=="CTRL_Chime" }?.tr
        val n=data.tracks.count { it.tr!=null || it.spring!=null }
        bound=n==data.tracks.size
        if(bound)lamps.bind(m)
        prevFrame=-1f
        Log.i(TAG,"HOYO-BooM motion controls=$n/12, studio=${data.probe!=null}")
    }
    private fun observeRightArm() {
        if(!checked) {
            checked=true
            started=runCatching {
                BodyTrackingProvider.start()
                true
            }.getOrDefault(false)
        }
        if(!started)return
        runCatching {
            val data=BodyTrackingProvider.latestData ?: return
            if(data.timestamp==lastStamp)return
            val pose=data.bodyPose
            val elbow=stage.convertPositionFrom(pose[BodyJoint.Index.RIGHT_ELBOW].position,null)
            val wrist=stage.convertPositionFrom(pose[BodyJoint.Index.RIGHT_WRIST].position,null)
            lastStamp=data.timestamp
            right.observe(lastStamp,elbow.x,elbow.y,elbow.z,wrist.x,wrist.y,wrist.z)
        }
    }
    fun locate(input:FloatArray,dt:Float,observer:GiftPose,baseY:Float) {
        live=false
        val d=source?:return
        if(!bound) {
            retry-=dt
            if(retry<=0f){retry=.50f;bind(d)}
        }
        tracked=false
        if(!bound)return
        val wasResting=mount.armed && !mount.drawing
        val target=if(mount.armed)armTarget(input,dt) else null
        if(!mount.step(input,observer,baseY,dt,target,pose)){
            missing+=dt;bob.reset()
            if(missing>.14f){carrier.enabled=false;right.reset()}
            return
        }
        lamps.update(stage,Vector3(input[SimFrame.IN_HEAD_X],input[SimFrame.IN_HEAD_Y],input[SimFrame.IN_HEAD_Z]),mount.time,frame)
        if(wasResting && !mount.drawing && carrier.selfEnabled)return
        carrierTransform.setPosition(Vector3(pose.x,pose.y,pose.z))
        carrierTransform.setQuaternion(Quat(pose.qx,pose.qy,pose.qz,pose.qw))
        carrierTransform.setScaleVector(Vector3(pose.scale,pose.scale,pose.scale))
        intake.set(.1446f,.1983f,.0205f);intake.parent(pose)
        button.set(-.0018f,-.0033f,.1397f);button.parent(pose)
        missing=0f;tracked=mount.mounted
        if(!carrier.selfEnabled)carrier.enabled=true
        live=mount.mounted && ring!=null && chime!=null
        if(live)bob.update(pose,dt) else bob.reset()
        if(!mount.mounted)animate(29f)
    }
    private fun armTarget(input:FloatArray,dt:Float):GiftPose? {
        observeRightArm()
        val prev=right.source
        if(!right.step(input,dt))return null
        if(prev!=right.source)Log.i(TAG,"HOYO-BooM direction=${right.source}")
        val dx=aim.dx;val dy=aim.dy;val dz=aim.dz
        // Shortest arc from -Z to forearm composed with -90 degrees around Y (GLB -X).
        val r=sqrt(2f*(1f-dz)).coerceAtLeast(.0001f)
        val a=if(dz>.999999f) 0f else dy/r
        val b=if(dz>.999999f) 1f else -dx/r
        val w=if(dz>.999999f) 0f else (1f-dz)/r
        val h=.70710678f
        val s=aim.size
        arm.set(aim.px,aim.py,aim.pz,a*h,(b-w)*h,-a*h,(b+w)*h,s)
        SideGrip.align(arm,rest)
        return arm
    }
    fun animate(t:Float) {
        frame=t.coerceIn(1f,192f)
        val f=frame.coerceIn(67f,139f)-1f
        val i=f.toInt()
        val u=f-i
        // Use the same interpolated telescope displacement as Track.sample. The lip
        // extends almost 7 cm between the loaded pose and emission at frame 139.
        val travel=telescope?.let { it[i*3]+u*(it[i*3+3]-it[i*3])-it[138*3] } ?: 0f
        LauncherAim.bore(muzzle,pose,travel)
        val a=parcelTrack[i];val b=parcelTrack[i+1]
        parcel.set(a[0]+u*(b[0]-a[0]),a[1]+u*(b[1]-a[1]),a[2]+u*(b[2]-a[2]))
        parcel.parent(pose)
    }
    fun post() {
        val d=source ?: return
        if(!bound||!carrier.selfEnabled)return
        val landing=if(mount.armed)-1f else (mount.time*90f).coerceAtMost(MagneticMount.SLEEP_FRAME.toFloat())
        // Override the two baked tracks even when the breech frame is stationary.
        if(live) {
            val u=.5f*bob.inside;val v=.5f*bob.swing
            ring?.setQuaternion(Quat(sin(u)*cos(v),sin(u)*sin(v),cos(u)*sin(v),cos(u)*cos(v)))
            val twist=.5f*bob.twist
            chime?.setQuaternion(Quat(0f,sin(twist),0f,cos(twist)))
        }
        if(frame==prevFrame && landing==prevLanding)return
        for(c in d.tracks){
            if(live && (c.tr===ring || c.tr===chime))continue
            if(frame!=prevFrame || c.dropRotation!=null)c.sample(frame,landing)
        }
        prevFrame=frame
        prevLanding=landing
    }
    fun close() {
        closed=true
        if(started)runCatching{BodyTrackingProvider.stop()}
        carrier.removeFromParent();light.removeFromParent()
        carrier.destroy();light.destroy();lamps.close()
        source?.probe?.close()
        source=null
    }
    private companion object { const val TAG="XmasSpace" }
}
