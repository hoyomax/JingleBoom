package com.hoyomax.xmasspace.content
// Ported from AirHoops AeroPanels, CrystalPane, GameCard, KeyTravel and MenuFocus.
import android.content.Context
import android.graphics.*
import com.hoyomax.xmasspace.spatial.StageLoad
import com.hoyomax.xmasspace.spatial.SimFrame
import com.pico.spatial.core.ecs.*
import com.pico.spatial.core.ecs.resource.*
import com.pico.spatial.core.math.*
import kotlin.math.*

/** Positive offsets keep the ink on top for both eyes, including oblique views.
 * The physical offsets are still needed for stereo depth and the rolled lip. */
internal fun Entity.uiOrder(metres:Float){
    components.set(SortAsUIElementComponent(metres))
}

/** Two static indexed surfaces. Sky tint is carried by vertices. The highlights
 * come from the PBR normals, never from a screen-space pass or a sweeping sprite. */
internal class CrystalPane(load:StageLoad,parent:Entity,w:Float,h:Float,selected:Boolean=false) {
    private val capsule=(w/h>2.45f||w==h)&&h<=.18f
    private val radius=if(capsule)h*.488f else min(h*.315f,w*.115f)
    private val lip=min(.014f,h*.082f)
    private val lens=PhysicallyBasedMaterial.create(BlendingMode.TRANSPARENT).apply {
        setDepthTest(true);setDepthWrite(false);setMetallic(.035f);setRoughness(.29f)
    }
    private val bevel=PhysicallyBasedMaterial.create(BlendingMode.TRANSPARENT).apply{
        setDepthTest(true);setDepthWrite(false);setRoughness(.145f);setMetallic(.16f)
        setBaseColor(Color4(.69f,.88f,1f,1f))
        setEmissiveColor(Color4(.018f,.035f,.055f,1f));setOpacity(.78f)
    }
    private var body:Entity?=null
    private var optical=false
    fun optics(active:Boolean){
        if(optical==active)return
        optical=active
        body?.enabled=!active
        bevel.setOpacity(if(active).16f else .78f)
    }
    private var baseAlpha=.735f
    fun opacity(amount:Float){
        lens.setOpacity(baseAlpha*amount)
        bevel.setOpacity((.78f)*amount)
    }
    fun select(active:Boolean){
        lens.setBaseColor(if(active)Color4(.036f,.255f,.50f,1f) else Color4(.025f,.072f,.156f,1f))
        lens.setEmissiveColor(if(active)Color4(.006f,.049f,.112f,1f) else Color4(.003f,.015f,.042f,1f))
        baseAlpha=if(active).785f else .735f
        lens.setOpacity(baseAlpha*1f)
    }
    init{
        select(selected)
        val steps=12
        val count=4*(steps+1)
        val positions=ArrayList<Vector3>()
        val normals=ArrayList<Vector3>()
        val colors=ArrayList<Color4>()
        val indices=ArrayList<Int>()
        // Offset contours share the same corner centres, so even the ends of
        // narrow pills retain a constant glass thickness.
        fun band(inset:Float,z:Float,angle:Float,light:Float,alpha:Float,face:Boolean=false){
            val first=positions.size
            for(c in 0..3)for(j in 0..steps){
                val u=(c+j.toFloat()/steps)*1.57079633f
                val x=cos(u);val y=sin(u)
                val ox=if(c==0||c==3)w*.5f-radius else radius-w*.5f
                val oy=if(c<2)h*.5f-radius else radius-h*.5f
                val px=ox+x*(radius-inset);val py=oy+y*(radius-inset)
                positions.add(Vector3(px,py,z))
                normals.add(Vector3(x*sin(angle),y*sin(angle),cos(angle)))
                val sky=(.50f+py/h-.14f*px/w).coerceIn(0f,1f)
                val k=light*(if(face).34f+.66f*sky else .65f+.35f*sky)
                colors.add(Color4(k*(.58f+.42f*sky),k*(.85f+.15f*sky),k,alpha))
            }
            if(first>=count)for(j in 0 until count){
                val a=first+j;val b=first+(j+1)%count
                indices.add(a-count);indices.add(a);indices.add(b)
                indices.add(a-count);indices.add(b);indices.add(b-count)
            }
        }
        fun build(label:String,mat:PhysicallyBasedMaterial,order:Float){
            val name="Glass_${label}_${w}_$h"
            val model=MeshModel(positions.toList(),indices.toList(),normals.toList(),
                uv0=positions.map{Vector2(.5f+it.x/w,.5f+it.y/h)},colors=colors.toList())
            load.mesh(name,{
                MeshResource.createWithMeshModel(model,BoundingBox(Vector3.ZERO,Vector3(w*.51f,h*.51f,.035f)),name)
            }){mesh->
                val body=ModelEntity(mesh,mat)
                parent.addChild(body)
                body.uiOrder(order)
                if(mat===lens){this@CrystalPane.body=body;body.enabled=!optical}
            }
            positions.clear();normals.clear();colors.clear();indices.clear()
        }
        // Dark centre behind the glyphs, softer transmission near the outline.
        positions.add(Vector3(0f,0f,-.0035f));normals.add(Vector3(0f,0f,1f))
        colors.add(Color4(.33f,.45f,.59f,1f))
        band(2.1f*lip,-.005f,.065f,.79f,.99f,true)
        for(j in 0 until count){indices.add(0);indices.add(j+1);indices.add((j+1)%count+1)}
        band(1.28f*lip,-.0058f,.13f,1f,.86f,true)
        band(lip,-.006f,.18f,.60f,.96f,true)
        build("lens",lens,-.012f)
        // A narrow internal reflection, a clear shoulder and a polished crest.
        val brightness=floatArrayOf(.13f,.85f,.31f,.19f,.67f,1f,.78f)
        val opacity=floatArrayOf(.72f,.61f,.47f,.44f,.65f,1f,.86f)
        for(j in brightness.indices){
            val a=j*1.57079633f/6
            band(lip*(1-sin(a)),-.006f-lip*(1-cos(a)),a+.18f*(1-j/6f),brightness[j],opacity[j])
        }
        band(.0006f,-.012f-lip,1.72f,.17f,.74f)
        build("edge",bevel,-.006f)
    }
}
private fun Entity.xf():TransformComponent{
    val old=components[TransformComponent::class.java]
    if(old!=null)return old
    val tr=TransformComponent()
    components.set(tr)
    return tr
}
private fun Entity.pos(x:Float,y:Float,z:Float){xf().setPosition(Vector3(x,y,z))}
private fun Entity.scale(x:Float,y:Float=x,z:Float=x){xf().setScaleVector(Vector3(x,y,z))}
private class KeyTravel(val anchor:Entity,val face:Entity,val w:Float,val h:Float){
    var held=false
    var confirmedUntil=0L
    private var lastHit=0L
    private var downAt=0L
    private var lastTime=0L
    private var x=0f
    private var v=0f
    fun press(now:Long){held=true;downAt=now}
    fun confirm(now:Long){
        held=false
        confirmedUntil=now+if(now-downAt in 1..100000000L)42000000L else 72000000L
    }
    fun reset(){
        held=false;confirmedUntil=0;lastHit=0;lastTime=0;downAt=0
        if(x!=0f){x=0f;v=0f;applyPose()}
    }
    fun intersects(origin:Vector3,q:Quat):Boolean{
        val p=anchor.convertPositionFrom(origin,null)
        val r=anchor.convertRotationFrom(q,null)
        val z=2f*(r.x*r.x+r.y*r.y)-1f
        if(z>=-.02f||p.z<=0f)return false
        val t=p.z/z
        val dx=p.x+2f*(r.x*r.z+r.w*r.y)*t
        val dy=p.y+2f*(r.y*r.z-r.w*r.x)*t
        return abs(dx)<w*.5f&&abs(dy)<h*.5f
    }
    fun frame(now:Long,focus:Boolean){
        if(focus)lastHit=now
        if(now-downAt>1500000000L)held=false
        val target=when{
            held||now<confirmedUntil->-1f
            lastHit>0&&now-lastHit<74000000L->1f
            else->0f
        }
        var dt=if(lastTime==0L).012f else ((now-lastTime)*1e-9f).coerceIn(0f,.05f)
        lastTime=now
        if(x==target&&v==0f)return
        // Substep so that 60, 72, 90 and 120 Hz share one response curve.
        val speed=if(target<0f)80f else if(x<0f)46f else 34f
        val damping=if(target<0f)1f else .68f
        while(dt>0f){
            val step=min(dt,.003f)
            v+=((target-x)*speed*speed-2*damping*speed*v)*step
            x+=v*step;dt-=step
        }
        if(abs(x-target)<.001f&&abs(v)<.035f){x=target;v=0f}
        applyPose()
    }
    private fun applyPose(){
        val lift=max(x,0f)
        val depth=min(x,0f)
        face.pos(0f,h*(.028f*lift+.027f*depth),.028f*lift+.014f*depth)
        face.scale(1f+.046f*lift+.053f*depth,1f+.053f*lift+.094f*depth,1f)
    }
}
private class GameCard(private val load:StageLoad,parent:Entity,w:Float,h:Float,y:Float,z:Float,button:Boolean,source:String?=null){
    private var optics:LobbyLens?=null
    fun updateGlass(stage:Entity,eye:Vector3,q:Quat){
        pane?.optics(optics?.update(stage,eye,q)==true)
    }
    fun retire(){optics?.close();optics=null}
    private val mat=UnlitMaterial.create(BlendingMode.TRANSPARENT).apply{
        setBaseColor(Color4.WHITE);setApplyToneMapping(false)
        setCullingMode(MaterialCullingMode.NONE);setDepthWrite(false);setDepthTest(true)
    }
    private val history=java.util.ArrayDeque<TextureResource>()
    private var update:kotlinx.coroutines.Job?=null
    private var alpha=1f
    private var key=""
    val entity:Entity
    val keyTravel:KeyTravel?
    val pane:CrystalPane?
    init{
        val x=w*.5f;val a=h*.5f
        val glass=source!=null
        val face=Entity()
        face.xf()
        val name="Challenge_${w}_${h}"
        load.mesh(name,{
            MeshResource.createWithMeshModel(MeshModel(listOf(Vector3(-x,a,0f),Vector3(-x,-a,0f),
            Vector3(x,-a,0f),Vector3(x,a,0f)),listOf(0,1,2,2,3,0),
            uv0=listOf(Vector2(0f,1f),Vector2(0f,0f),Vector2(1f,0f),Vector2(1f,1f))),
            BoundingBox(Vector3.ZERO,Vector3(x,a,.012f)),name)
        }){mesh->
            face.components.set(ModelComponent(mesh,mat))
            if(source!=null)optics=LobbyLens.create(face,mesh,w,h,button,source)
        }
        face.uiOrder(if(glass).012f else .047f)
        entity=if(button)Entity() else face
        parent.addChild(entity);entity.pos(0f,y,z)
        keyTravel=if(button){
            entity.addChild(face);face.xf()
            KeyTravel(entity,face,w,h)
        }else null
        pane=if(glass)CrystalPane(load,face,w,h) else null
        if(button){
            entity.components.set(CollisionComponent(collisionShape=listOf(ShapeResource.createBox(Vector3(w,h,.014f))),physicsMaterial=PhysicsMaterialResource()))
            entity.components.set(InteractableComponent())
        }
    }
    fun upload(image:android.graphics.Bitmap){
        update?.cancel()
        if(history.isEmpty())mat.setOpacity(0f)
        update=load.prepare({TextureResource.create(image)}){texture->
            texture.toGlobal()
            history.addLast(texture);mat.setBaseColorTexture(texture);mat.setOpacity(alpha)
            if(history.size>3)history.removeFirst().close()
        }
    }
    fun close(){retire();update?.cancel();while(history.isNotEmpty())history.removeFirst().close()}
}

// This only stabilizes the hover animation. A native tap can always be
// delivered immediately, even before the first animation frame.
internal class MenuFocus{
    var current=0
        private set
    private var next=0
    private var since=0L
    private var lastHit=0L
    fun reset(){current=0;next=0;since=0;lastHit=0}
    fun update(now:Long,hit:Int):Int{
        if(hit!=next){next=hit;since=now}
        if(hit!=0&&now-since>=if(current==0)50_000_000L else 115_000_000L)current=hit
        if(hit==current&&hit!=0)lastHit=now
        if(hit==0&&now-lastHit>110_000_000L)current=0
        return current
    }
}

private class LobbyArt(context:Context){
    private val zh=context.resources.configuration.locales[0].language=="zh"
    private val font=Typeface.createFromAsset(context.assets,"stratus/AirStratus.ttf")
    private val white=Color.WHITE
    private val ice=0xff95ebff.toInt()
    private inner class Surface(w:Int,h:Int){
        val b=Bitmap.createBitmap(w,h,Bitmap.Config.ARGB_8888)
        val c=Canvas(b)
        val p=Paint(Paint.ANTI_ALIAS_FLAG or Paint.SUBPIXEL_TEXT_FLAG).apply{
            typeface=font;textAlign=Paint.Align.CENTER
            setShadowLayer(2.8f,0f,2f,0x66051631)
        }
        fun line(text:String,x:Int,y:Int,size:Int,color:Int=white,max:Int=b.width*84/100){
            p.color=color;p.textSize=size.toFloat()
            val length=p.measureText(text)
            if(length>max)p.textSize*=max/length
            val bounds=Rect()
            p.getTextBounds(text,0,text.length,bounds)
            c.drawText(text,x.toFloat(),y-bounds.exactCenterY(),p)
        }
    }
    fun action()=Surface(720,184).apply{
        val label=if(zh)"开始游戏" else "Start Game"
        p.color=ice;p.pathEffect=CornerPathEffect(9f)
        p.textSize=80f;p.letterSpacing=.042f
        val x=360f-(minOf(p.measureText(label),475f)+94f)*.5f
        c.drawPath(Path().apply{moveTo(x,57f);lineTo(x+55f,92f);lineTo(x,127f);close()},p)
        p.pathEffect=null;p.letterSpacing=.042f
        line(label,407,92,80,max=475)
    }.b

    fun loading()=Surface(960,184).apply {
        if(zh)p.typeface=Typeface.create("sans-serif",Typeface.BOLD)
        line(if(zh)"加载中" else "Loading",480,65,54)
        p.color=0x550b1a38
        c.drawRoundRect(111f,116f,849f,139f,12f,12f,p)
    }.b
    fun fill()=Surface(738,24).apply {
        p.clearShadowLayer()
        p.shader=LinearGradient(0f,0f,0f,24f,0xffedffff.toInt(),0xff3bcafa.toInt(),Shader.TileMode.CLAMP)
        c.drawRoundRect(0f,0f,738f,24f,12f,12f,p)
    }.b
}

internal class StartPanel(context:Context,private val parent:Entity,load:StageLoad){
    private val glass=context.assets.open("stratus/LiquidLens.frag").bufferedReader().use{it.readText()}
    private val root=Entity().apply{setName("NoelLobby");xf();enabled=false;parent.addChild(this)}
    private val art=LobbyArt(context)
    private val loading=GameCard(load,root,.647f,.124f,0f,0f,false,glass).also{it.upload(art.loading())}
    private val bar=GameCard(load,root,.497f,.016f,-.024f,.002f,false).also{it.upload(art.fill())}
    private val play=GameCard(load,root,.486f,.124f,0f,0f,true,glass).also{
        it.entity.enabled=false;it.pane?.select(true);it.upload(art.action())
    }
    private val key=checkNotNull(play.keyTravel)
    private val focus=MenuFocus()
    private var confirmed=0L
    private var placed=false
    private var finished=false
    private var presented=false
    fun place(position:Vector3,rotation:Quat){
        if(finished)return
        val x=SimFrame.forwardX(rotation);val z=SimFrame.forwardZ(rotation)
        if(!x.isFinite() || !z.isFinite() || x*x+z*z<.03f)return
        val yaw=atan2(-x,-z)
        root.pos(position.x-1.12f*sin(yaw),position.y-.11f,position.z-1.12f*cos(yaw))
        root.xf().setQuaternion(Quat(0f,sin(.5f*yaw),0f,cos(.5f*yaw)))
        placed=true;root.enabled=true
        if(!presented)loading.updateGlass(parent,position,rotation)
    }
    fun progress(value:Float){
        val f=value.coerceIn(.001f,1f)
        bar.entity.scale(f,1f,1f)
        bar.entity.pos(.2485f*(f-1f),-.024f,.002f)
    }
    fun tap(entity:Entity?){
        if(finished||!presented||(entity?.id!=key.anchor.id && entity?.id!=key.face.id)||!key.anchor.enabledInHierarchy||confirmed!=0L)return
        val now=java.lang.System.nanoTime()
        key.confirm(now)
        confirmed=now+36_000_000L
    }
    fun cancel(){confirmed=0L;focus.reset();key.reset()}
    fun frame(position:Vector3,rotation:Quat,origin:Vector3,ray:Quat,ready:Boolean,recenter:Boolean):Boolean {
        if(finished)return false
        if(!placed || recenter)place(position,rotation)
        if(!ready || !placed) {
            if(presented) {
                cancel();play.entity.enabled=false;presented=false
                loading.entity.enabled=true;bar.entity.enabled=true
            }
            if(placed)loading.updateGlass(parent,position,rotation)
            return false
        }
        if(!presented) {
            place(position,rotation)
            loading.entity.enabled=false;bar.entity.enabled=false
            play.entity.enabled=true;presented=true
        }
        val now=java.lang.System.nanoTime()
        key.frame(now,focus.update(now,if(key.intersects(origin,ray))1 else 0)==1)
        play.updateGlass(parent,position,rotation)
        return confirmed!=0L && now>=confirmed
    }
    fun hide(){
        if(!finished){finished=true;root.enabled=false;cancel();loading.retire();play.retire()}
    }
    fun close(){
        hide();root.removeFromParent();root.destroy()
        play.close();bar.close();loading.close()
    }
}
