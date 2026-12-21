package com.hoyomax.xmasspace.spatial

import com.pico.spatial.core.math.Quat
import com.pico.spatial.core.math.Vector3
import kotlin.math.*

/**
 * Desktop JVM + the actual JNI simulation. No demo head or mocked landing.
 * Each shot has to enter the correct Volume04 lane from the native output alone.
 * Run with Tools/Noel/WearReplay.gradle and a host build of sim_bridge.cpp.
 */
object WearReplay {
    private val s=SimFrame
    private val world=VolumeWorld()
    private val eye=Vector3(0f,1.60f,0f)
    private val view=Quat(0f,0f,0f,1f)
    private enum class Case { FACE, CLOSE, LOW, PRESS_GAP, TURN, LATE, EMPTY, MISS, LOST, REUSED, SNOW }

    private fun shot(item:CatalogueItem,hz:Int,mode:Case) {
        val dt=1f/hz
        val target=if(mode==Case.CLOSE) .42f else 1.72f
        val lip=GiftPose().apply { set(0f,1.44f,-.42f,0f,-.70710678f,0f,.70710678f) }
        val i=s.createInputBuffer(true)
        val o=s.createDisplayBuffer()
        i[s.IN_HEAD_X]=0f;i[s.IN_HEAD_Y]=eye.y;i[s.IN_HEAD_Z]=0f;i[s.IN_FWD_Z]=-1f
        val aim=LaserAim()
        val links=WearLinks()
        val raw=arrayOfNulls<TrackedHead>(s.MAX_TARGETS)
        var slot=-1
        var wishes=0
        var starts=0
        var landed=0
        var impact=false
        var visible=false
        var launched=false
        NativeBridge.reset()
        NativeBridge.seed(0f,eye.y,0f,0f,0f,-1f)
        world.clear()
        val before=(hz*.55f).toInt()
        val press=ceil(hz*BreechClock.PRESS).toInt()
        for(f in -before..(hz*1.85f).toInt()){
            val time=f*dt
            val now=3_000_000_000L+(time*1e9).toLong()
            raw.fill(null)
            val missing=when(mode) {
                Case.PRESS_GAP -> time in -.24f..-.025f
                Case.TURN -> time in .08f.. .60f
                Case.LATE -> time<.29f
                Case.LOST -> time>.08f
                Case.EMPTY -> true
                else -> false
            }
            if(!missing){
                val x=when(mode){
                    Case.CLOSE -> .223f
                    Case.MISS -> .88f
                    Case.SNOW -> 0f
                    else -> .10f+.07f*sin(time*4f)
                }
                val y=if(mode==Case.LOW).43f else .075f
                val rear=mode==Case.TURN && time>.6f
                val head=TrackedHead(0,true,true,Vector3(x,lip.y+y,lip.z-target),view,1f,.93f,now,42,outline=rear)
                if(!rear)raw[0]=head
                links.route(now,eye,view,raw,if(rear)listOf(head) else emptyList(),o)
            }else links.route(now,eye,view,raw,emptyList(),o)
            s.clearTargets(i)
            for(j in raw.indices)s.writeTarget(j,raw[j],i)
            if(mode==Case.REUSED && time>.10f)i[s.IN_EPOCHS]=9f
            i[s.IN_COMMAND]=0f
            if(!launched){
                check(aim.solve(i,lip,item,f>=-press))
                if(time>=aim.recoveryDelay){
                    LauncherAim.fireLoad(i,aim,item,0)
                    launched=true
                }
            }
            NativeBridge.tick(dt,i,o)
            if(!launched)continue
            if(slot<0){
                val evt=if(mode==Case.SNOW)s.EVT_SNOWBALL_THROWN else s.EVT_LAUNCHED
                check(o[s.OUT_EVENT].toInt()==evt){"launch rejected $item $hz $mode"}
                slot=o[s.OUT_EVENT_HAT].toInt()
            }
            if(mode==Case.SNOW){
                impact=impact || o[s.snowballBase(slot)].toInt()==s.SNOW_IMPACTED
                check(o[s.OUT_WORN_COUNT]==0f)
                continue
            }
            val b=s.hatBase(slot)
            val state=o[b].toInt()
            if(o[s.OUT_EVENT].toInt()==s.EVT_LANDED)landed++
            val worn=world.isWorn(state)
            visible=worn && o[b+1]>.5f && o[b+10]>.001f
            if(worn)check(o[b+2]==0f)
            val fit=HeadCover.read(o,slot)
            val clip=fit?.key ?: (s.winterId(o,slot)-1)
            if(state==s.HAT_FLYING || worn)check(clip==item.key)
            world.begin(o[s.OUT_CLOCK],eye.x,eye.y,eye.z,0f)
            world.advance(slot,fit?.effect ?: clip,state==s.HAT_FLYING,worn,false,
                o[b+1]>.5f && o[b+10]>.001f,o[b+3],o[b+4],o[b+5],o[b+10],false)
            val lane=world.lanes[slot]
            if(lane.fresh)starts++
            if(lane.openWish(clip))wishes++
        }
        check(launched && slot>=0)
        if(mode==Case.SNOW){check(impact);return}
        val count=if(mode in listOf(Case.EMPTY,Case.MISS,Case.LOST,Case.REUSED))0 else 1
        check(landed==count && starts==count && wishes==count && visible==(count==1)){
            "$item $hz $mode expected=$count landed=$landed title=$starts wishes=$wishes visible=$visible"
        }
    }

    private fun longSession(hz:Int) {
        NativeBridge.reset()
        NativeBridge.seed(0f,eye.y,0f,0f,0f,-1f)
        world.clear()
        val i=s.createInputBuffer(true)
        val o=s.createDisplayBuffer()
        val dt=1f/hz
        val lip=GiftPose()
        val aim=LaserAim()
        i[s.IN_HEAD_X]=0f;i[s.IN_HEAD_Y]=eye.y;i[s.IN_HEAD_Z]=0f;i[s.IN_FWD_Z]=-1f
        var frames=0
        var total=0
        val worn=IntArray(5){-1}
        val items=CatalogueItem.entries.filter { it!=CatalogueItem.SNOWBALL }
        repeat(51){shot->
            val item=items[shot%items.size]
            val owner=shot%5
            aim.clear()
            var starts=0
            var wishes=0
            var impacts=0
            var src=-1
            for(f in -hz/2..hz*2) {
                val now=1_000_000_000L+(frames++*1e9/hz).toLong()
                i[s.IN_COMMAND]=0f
                s.clearTargets(i)
                for(k in 0..4){
                    val x=(k-2)*.54f+.052f*sin(.6f*k+frames*dt*2f)
                    if(k==owner)lip.set(x+.02f,1.47f,-.47f,0f,-.70710678f,0f,.70710678f)
                    // Slow sampling and a turn while an existing hat is being replaced.
                    val gap=k==owner && shot%2==0 && f*dt in .12f.. .47f
                    if(!gap)s.writeTarget(k,TrackedHead(k,true,true,Vector3(x,1.56f,-2.1f),view,
                        1f,.94f,now,k+11),i)
                }
                if(f<=0){
                    check(aim.solve(i,lip,item,f*dt>=-.295f))
                    check(aim.target==owner)
                    if(f==0){
                        src=(0 until item.slotCount).firstOrNull{ j ->
                            if(item.winter)o[s.hatBase(j)].toInt()==s.HAT_FLOATING
                            else o[s.snowballBase(j)].toInt()==s.SNOW_FLOATING
                        } ?: error("No free holder for $item on shot $shot at $hz Hz")
                        LauncherAim.fireLoad(i,aim,item,src)
                    }
                }
                NativeBridge.tick(dt,i,o)
                if(f==0)check(o[s.OUT_EVENT].toInt()==s.EVT_LAUNCHED){"rejected: $hz Hz #$shot $item src=$src"}
                if(o[s.OUT_EVENT].toInt()==s.EVT_LANDED) {
                    impacts++
                    worn[owner]=item.key
                }
                world.begin(o[s.OUT_CLOCK],0f,eye.y,0f,0f)
                var mask=0
                for(j in 0 until s.HAT_COUNT){
                    val b=s.hatBase(j)
                    val state=o[b].toInt()
                    val hit=world.isWorn(state)
                    val fit=HeadCover.read(o,j)
                    val key=fit?.key ?: (s.winterId(o,j)-1)
                    val showing=o[b+1]>.5f && o[b+10]>.001f
                    world.advance(j,fit?.effect ?: key,state==s.HAT_FLYING,hit,false,
                        showing,o[b+3],o[b+4],o[b+5],o[b+10],false)
                    val lane=world.lanes[j]
                    if(lane.fresh)starts++
                    if(lane.openWish(key))wishes++
                    if(hit){
                        val person=o[b+2].toInt()
                        check(showing && person in 0..4 && worn[person]==key && mask and (1 shl person)==0){
                            "lost or duplicate wearer $person at $hz Hz #$shot frame=$f key=$key"
                        }
                        mask=mask or (1 shl person)
                    }
                }
                check(mask.countOneBits()==worn.count{it>=0}){"lost previous hat #$shot $f"}
            }
            check(impacts==1 && wishes==1 && starts==1){"# $shot $hz Hz impacts=$impacts starts=$starts wishes=$wishes"}
            total++
        }
        println("PASS $hz Hz: $total consecutive shots, 5 wearers, 46 replacements, 51 single wishes")
    }

    @JvmStatic fun main(args:Array<String>){
        for(hz in listOf(60,72,90,120)){
            longSession(hz)
            for(item in CatalogueItem.entries) {
                if(item==CatalogueItem.SNOWBALL)shot(item,hz,Case.SNOW)
                else for(mode in Case.entries)if(mode!=Case.SNOW)shot(item,hz,mode)
            }
            println("PASS $hz Hz: 102 worn with one title and wish, 68 rejected without award, 1 snow impact")
        }
    }
}
