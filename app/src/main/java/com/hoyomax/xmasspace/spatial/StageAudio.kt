package com.hoyomax.xmasspace.spatial

import android.content.Context
import android.media.AudioAttributes
import android.media.SoundPool
import android.net.Uri
import android.util.Log
import androidx.annotation.RawRes
import com.hoyomax.xmasspace.R
import com.pico.spatial.core.ecs.Entity
import com.pico.spatial.core.ecs.ObjectAudioComponent
import com.pico.spatial.core.ecs.TransformComponent
import com.pico.spatial.core.ecs.audio.AudioPlayerController
import com.pico.spatial.core.ecs.audio.DistanceAttenuationMode
import com.pico.spatial.core.ecs.resource.AudioResource
import com.pico.spatial.core.math.Quat
import com.pico.spatial.core.math.Vector3
import java.util.concurrent.ConcurrentHashMap
import kotlin.math.abs
import kotlin.math.sqrt

/** Reuse a bounded set of scene emitters. Each playing sound follows its own
 * anchor, including tails. The stage applies the HMD transform exactly once.
 * SoundPool is a positional stereo fallback if native playback is unavailable. */
internal class StageAudio(private val context:Context,stage:Entity,private val loader:StageLoad) {
    private val mix=ListenerMix()
    private val pool=SoundPool.Builder().setMaxStreams(VOICES).setAudioAttributes(
        AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_GAME)
            .setContentType(AudioAttributes.CONTENT_TYPE_SONIFICATION).build()).build()
    private val ready=ConcurrentHashMap.newKeySet<Int>()
    private class Clip(val fallback:Int) {
        var asset:AudioResource?=null
        var ms=1000L
    }
    private val clips=HashMap<String,Clip>()
    private var running=true
    private var closed=false
    private var serial=0
    private var clock=0L
    private var nextCheck=0L
    private val hands=Array(18){"gift_${it+1}_take"}
    private val seats=Array(18){"gift_${it+1}_seat"}

    private class Voice(stage:Entity,index:Int) {
        val node=Entity().apply {
            setName("NoelAudio_$index")
            components.set(TransformComponent())
            stage.addChild(this)
        }
        val tr=checkNotNull(node.components[TransformComponent::class.java])
        val spatial=runCatching {
            node.components.set(ObjectAudioComponent(distanceAttenuationMode=DistanceAttenuationMode.FIXED,
                reverbVolume=.14f,soundRadiusLevel=.08f))
        }.onFailure { Log.w(TAG,"Object audio unavailable",it) }.isSuccess
        var id=0
        var source:GiftPose?=null
        var player:AudioPlayerController?=null
        var stream=0
        var gain=0f
        var speed=1f
        var loop=false
        var lastVolume=-1f
        var lastPan=2f
        var px=Float.NaN;var py=0f;var pz=0f
        var expires=0L
        fun place(p:GiftPose) {
            if (!px.isFinite() || abs(p.x-px)+abs(p.y-py)+abs(p.z-pz)>.002f) {
                px=p.x;py=p.y;pz=p.z
                tr.setPosition(Vector3(px,py,pz))
            }
        }
    }
    private val voices=Array(VOICES){Voice(stage,it)}
    init {
        pool.setOnLoadCompleteListener { _,id,status ->
            if(status==0) ready.add(id) else Log.w(TAG,"SoundPool load failed $id")
        }
    }
    fun registerGifts(){
        val take=intArrayOf(
            R.raw.gift_01_take,R.raw.gift_02_take,R.raw.gift_03_take,
            R.raw.gift_04_take,R.raw.gift_05_take,R.raw.gift_06_take,
            R.raw.gift_07_take,R.raw.gift_08_take,R.raw.gift_09_take,
            R.raw.gift_10_take,R.raw.gift_11_take,R.raw.gift_12_take,
            R.raw.gift_13_take,R.raw.gift_14_take,R.raw.gift_15_take,
            R.raw.gift_16_take,R.raw.gift_17_take,R.raw.gift_18_take)
        val seat=intArrayOf(
            R.raw.gift_01_seat,R.raw.gift_02_seat,R.raw.gift_03_seat,
            R.raw.gift_04_seat,R.raw.gift_05_seat,R.raw.gift_06_seat,
            R.raw.gift_07_seat,R.raw.gift_08_seat,R.raw.gift_09_seat,
            R.raw.gift_10_seat,R.raw.gift_11_seat,R.raw.gift_12_seat,
            R.raw.gift_13_seat,R.raw.gift_14_seat,R.raw.gift_15_seat,
            R.raw.gift_16_seat,R.raw.gift_17_seat,R.raw.gift_18_seat)
        for(i in hands.indices){
            registerSfx(hands[i],take[i])
            registerSfx(seats[i],seat[i])
        }
        registerSfx("gift_wish",R.raw.gift_wish)
    }
    fun pickup(key:Int,p:GiftPose) { if(key in hands.indices)playSfx(hands[key],p,.96f) }
    fun seat(key:Int,p:GiftPose) { if(key in seats.indices)playSfx(seats[key],p,1f) }

    fun registerSfx(key:String,@RawRes resId:Int) {
        if(closed || key in clips)return
        val clip=Clip(pool.load(context,resId,1))
        clips[key]=clip
        val uri=Uri.parse("android.resource://${context.packageName}/$resId")
        loader.prepare(create={
            // All Noel masters are mono PCM16 at 48 kHz, with a 44-byte RIFF header.
            clip.ms=runCatching { context.resources.openRawResource(resId).use {
                (it.available()-44).coerceAtLeast(4800)/96L+15L
            }}.getOrDefault(1000L)
            runCatching { AudioResource.load(key,uri,context) }
                .onFailure { Log.w(TAG,"Spatial sound load $key",it) }.getOrNull()
        },attach={ resource ->
            if (closed) resource?.close() else clip.asset=resource
        })
    }

    fun listen(p:Vector3,q:Quat,dt:Float) {
        mix.pose(p.x,p.y,p.z,q.x,q.y,q.z,q.w)
        if(!running || closed)return
        clock+=(1000f*dt.coerceIn(0f,.1f)+.5f).toLong()
        val check=clock>=nextCheck
        if(check)nextCheck=clock+90
        for(v in voices) {
            if(v.id==0 || v.loop)continue
            if(clock>=v.expires || (check && v.player?.isCompleted()==true))stop(v)
        }
    }

    fun refresh() {
        if(!running || closed)return
        val master=headroom()
        for(v in voices) {
            val p=v.source ?: continue
            val d=mix.distance(p)
            if(!d.isFinite())continue
            val vol=v.gain*master*mix.gain(d)
            val player=v.player
            if(player!=null) {
                v.place(p)
                if(abs(vol-v.lastVolume)>.004f) {
                    player.setVolume(vol)
                    v.lastVolume=vol
                }
            } else if(v.stream!=0) {
                val pan=mix.pan(p,d)
                if(abs(vol-v.lastVolume)>.004f || abs(pan-v.lastPan)>.008f) {
                    pool.setVolume(v.stream,vol*left(pan),vol*right(pan))
                    v.lastVolume=vol;v.lastPan=pan
                }
            }
        }
    }

    private fun left(pan:Float)=sqrt(.5f-.46f*pan)
    private fun right(pan:Float)=sqrt(.5f+.46f*pan)
    private fun headroom():Float {
        var sum=0f
        for(v in voices)if(v.id!=0)sum+=v.gain
        return mix.headroom(sum)
    }
    fun playSfx(key:String,anchor:GiftPose,gain:Float=1f,rate:Float=1f,loop:Boolean=false):Int {
        if(!running || closed || gain<=.001f)return 0
        val clip=clips[key] ?:return 0
        val d=mix.distance(anchor)
        if(!d.isFinite())return 0
        val v=voices.firstOrNull{it.id==0}
            ?: voices.minByOrNull{if(it.loop)Float.MAX_VALUE else it.gain} ?:return 0
        if(v.id!=0 && v.loop)return 0
        if(v.id!=0){
            if(!loop && v.gain>gain)return 0
            stop(v)
        }
        v.id=++serial
        v.source=anchor;v.gain=gain.coerceIn(0f,1f);v.speed=rate.coerceIn(.5f,2f);v.loop=loop
        v.lastVolume=v.gain*headroom()*mix.gain(d)
        v.expires=clock+(clip.ms/v.speed).toLong()+350
        val asset=clip.asset
        // The short ratchet and impact transients may fire every 65 ms.
        // Use the predecoded stereo pool with live position and attenuation.
        // Long loops, victory, launch and delivery keep their object emitters.
        val short=(key=="noel_tick" || key=="noel_hit" || key=="jb_bell") && clip.fallback in ready
        if(v.spatial && asset!=null && !short){
            v.place(anchor)
            val ok=runCatching {
                val player=v.node.prepareAudio(asset)
                v.player=player
                check(player.setVolume(v.lastVolume))
                if(loop)check(player.setLoop(true))
                if(v.speed!=1f)player.setPlaybackSpeed(v.speed)
                check(player.play())
            }.onFailure {Log.w(TAG,"Spatial playback $key",it)}.isSuccess
            if(ok)return v.id
            v.player?.close();v.player=null
        }
        if(clip.fallback in ready) {
            val pan=mix.pan(anchor,d)
            v.lastPan=pan
            v.stream=pool.play(clip.fallback,v.lastVolume*left(pan),v.lastVolume*right(pan),
                if(loop)2 else 1,if(loop)-1 else 0,v.speed)
            v.expires=clock+(clip.ms/v.speed).toLong()
            if(v.stream!=0)return v.id
        }
        stop(v)
        return 0
    }

    fun followSfx(key:String,stream:Int,gain:Float,rate:Float,anchor:GiftPose):Int {
        if(!running || closed)return stream
        if(gain<=.001f){stopSfx(stream);return 0}
        val v=voices.firstOrNull {stream!=0 && it.id==stream} ?:return playSfx(key,anchor,gain,rate,true)
        v.gain=gain.coerceIn(0f,1f);v.source=anchor
        if(abs(rate-v.speed)>.008f){
            v.speed=rate
            v.player?.setPlaybackSpeed(rate)
            if(v.stream!=0)pool.setRate(v.stream,rate)
        }
        return stream
    }
    fun stopSfx(stream:Int) {
        if(stream!=0 && !closed)voices.firstOrNull{it.id==stream}?.let(::stop)
    }
    private fun stop(v:Voice) {
        v.player?.let { it.stop();it.close() }
        if(v.stream!=0)pool.stop(v.stream)
        v.player=null;v.stream=0;v.id=0;v.source=null
    }
    fun setActive(active:Boolean) {
        if(closed || active==running)return
        running=active
        if(active)pool.autoResume() else pool.autoPause()
        for(v in voices)v.player?.let{ if(active)it.resume() else it.pause() }
    }
    fun close() {
        if(closed)return
        closed=true
        for(v in voices) {
            stop(v)
            v.node.removeFromParent()
            v.node.destroy()
        }
        for(c in clips.values)c.asset?.close()
        clips.clear()
        pool.release()
    }
    private companion object { const val VOICES=14;const val TAG="NoelAudio" }
}
