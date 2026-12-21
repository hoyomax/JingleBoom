package com.hoyomax.xmasspace.spatial

import kotlin.math.*

/** Mobile adaptation of FXVolume/series.py and featherweight.py.
 * One indexed additive batch. Ribbon cross sections, stardust clusters and
 * individual motifs occupy separate cells of the same 4 x 4 texture atlas.
 * No emitter entities, billboard stacks at the muzzle, or per-frame arrays. */
internal class FlightTrails {
    // All angles are visual. A 16 KiB periodic lookup bounds the phase
    // error below 0.09 degrees and avoids per-vertex transcendental calls.
    private val wave=FloatArray(4096) { sin(it*(TAU04/4096f)) }
    private fun fastSin(a:Float)=wave[(a*(4096f/TAU04)).toInt() and 4095]
    private fun fastCos(a:Float)=wave[((a*(4096f/TAU04)).toInt()+1024) and 4095]
    val batch=VolumeBuffer(768,atlas=true)
    private val motif=intArrayOf(3,4,5,6,7,8,9,10,11,12,13,14)
    private val strands=intArrayOf(6,6,5,3,4,5,5,6,5,3,6,3)
    private val rate=floatArrayOf(11f,7f,15f,15f,14f,8f,7f,11f,10f,7f,14f,10f)
    private val width=floatArrayOf(.103f,.135f,.074f,.096f,.062f,.064f,.091f,.116f,.077f,.139f,.075f,.078f)
    private val colors=intArrayOf(
        0xff1835,0x23e57e,0xffcc46,0xfff498, 0x32bbff,0xb8f8ff,0x8b76ff,0x347dff,
        0xff460c,0xffba28,0xff7b1c,0xffed8b, 0xffb359,0xffeedc,0xff7926,0xffce98,
        0xff0a30,0xfff6e9,0xff0a30,0xf9ffff, 0xff3909,0x73ddff,0x208dff,0xf8feff,
        0xffc235,0xffe779,0xffb62e,0xfff7af, 0xff21ae,0x6634ff,0xffc123,0x37ceff,
        0xff1b05,0xffa024,0xff4511,0xffce51, 0x3dceff,0xff8ccf,0x8f57ff,0xffda69,
        0xff132d,0x0be682,0x059a76,0xffdf81, 0xff5508,0xffac13,0xdd3aff,0xff3114
    ).apply { for(i in indices)this[i]=ink04(this[i]) }
    private val white=ink04(0xffffff)
    private val x=FloatArray(25);private val y=FloatArray(25);private val z=FloatArray(25)
    private val px=FloatArray(25);private val py=FloatArray(25);private val pz=FloatArray(25)
    // The longitudinal samples are identical on all strands of one trail.
    private val fraction=FloatArray(25)
    private val ramps=FloatArray(25)
    private val phases=FloatArray(25)
    private val spreads=FloatArray(25)
    private val tapers=FloatArray(25)
    private val strengths=FloatArray(25)
    private var c=1f
    private var s=0f
    private fun put(x:Float,y:Float,z:Float,col:Int,u:Float,v:Float) {
        batch.vertex(x,y,z,col)
        val i=batch.used
        batch.packed[i]=u.toRawBits();batch.packed[i+1]=v.toRawBits()
        batch.used=i+2
    }
    private fun sprite(tile:Int,x:Float,y:Float,z:Float,r:Float,angle:Float,ink:Int) {
        if(r<.001f || !batch.fits(2))return
        val u=(tile%4)*.25f+.012f;val v=(tile/4)*.25f+.012f
        val a=r*fastCos(angle);val b=r*fastSin(angle)
        val l=a+b;val h=a-b
        put(x-c*l,y+h,z+s*l,ink,u,v)
        put(x+c*h,y+l,z-s*h,ink,u+.226f,v)
        put(x-c*h,y-l,z+s*h,ink,u,v+.226f)
        put(x+c*l,y-h,z-s*l,ink,u+.226f,v+.226f)
    }
    private fun noise(i:Int):Float {
        var q=i*0x45d9f3b
        q=(q xor (q ushr 16))*0x45d9f3b
        return (q ushr 8)*(1f/16777216f)
    }
    fun draw(a:VolumeWorld.Lane,now:Float,life:Float,crowd:Int) {
        val k=a.key
        c=a.c;s=a.s
        val track=a.path
        val first=4*((a.head-a.count+1) and 31)
        val recent=track[4*a.head]
        val span=recent-track[first]
        if(span<=.0001f)return
        val delay=now-recent
        val level=when {crowd==1->0;crowd==2->1;crowd<=4->2;else->3}
        val maxSteps=when(level){0->24;1->16;2->11;else->8}
        val lines=min(strands[k],if(level==3)4 else if(level==2)5 else 6)
        val count=min(maxSteps,a.count-1)
        // Resample by time, so different display rates share the same trail length.
        var back=0
        for(j in 0..count) {
            val t=recent-span*j/count
            while(back<a.count-2 && track[4*((a.head-back-1) and 31)]>t)back++
            val i=4*((a.head-back) and 31)
            val b=4*((a.head-back-1) and 31)
            val f=((track[i]-t)/(track[i]-track[b])).coerceIn(0f,1f)
            px[j]=track[i+1]+f*(track[b+1]-track[i+1])
            py[j]=track[i+2]+f*(track[b+2]-track[i+2])
            pz[j]=track[i+3]+f*(track[b+3]-track[i+3])
        }
        // Widen the transverse spiral for an axial shot seen from behind.
        val dx=px[count]-px[0];val dy=py[count]-py[0];val dz=pz[count]-pz[0]
        val axial=abs(dx*s+dz*c)/max(.001f,sqrt(dx*dx+dy*dy+dz*dz))
        val size=(1f+.28f*axial*axial)*a.size.coerceIn(.84f,1.15f)
        // When the flight goes away from the player, the older wake peels
        // off to the lower right. Keep the newest sample on the actual hat.
        val peel=ease04((axial-.55f)/.44f)
        val exposure=1f-.38f*peel
        val time=now*2.5f
        for(j in 0..count) {
            val age=delay+span*j/count
            val f=age/life
            val ramp=ease04(age/.122f)
            val taper=1f-ease04((f-.43f)/.57f)
            fraction[j]=f
            ramps[j]=ramp
            phases[j]=(now-2.55f*age)*rate[k]-time
            spreads[j]=width[k]*ramp*size*(.86f+.14f*fastCos(5f*f+time))
            tapers[j]=taper
            strengths[j]=taper*exposure*(1f-peel*(1f-ease04(f*3.3f))*.86f)
            val drift=peel*ease04(f)*.51f
            px[j]+=c*drift; pz[j]-=s*drift; py[j]-=.72f*drift
        }
        val base=4*k
        val transverse=.10f+.77f*axial*axial
        val stepAngle=TAU04/lines
        val scale=sqrt(size)
        for(l in 0 until lines) {
            var color=colors[base+l%4]
            var radius=when(k) {
                0->if(l<2).057f else .022f
                1->.052f
                2->.029f
                3->if(l==0).033f else .019f
                4->.056f
                5->if(l==0).034f else .018f
                6->.022f
                7->.047f
                8->.041f
                9->.024f
                10->.031f
                else->.066f
            }
            if(k==0 && l>1)color=colors[base+2+l%2]
            if(k==6)color=colors[base+(l%2)]
            if(k==10)color=colors[base+l%3]
            val thin=when(k){0->l>=2;1->l%2==0;2,6,9->true;5->l>0;8->l>1;else->false}
            val u=if(thin).27f else .02f
            radius*=scale
            for(j in 0..count) {
                val f=fraction[j];val ramp=ramps[j]
                val phase=phases[j]
                val theta=phase+l*stepAngle
                val r=spreads[j]
                var h=fastCos(theta)*r;var v=fastSin(theta)*r;var d=r*.6f*fastCos(theta+.82f)
                when(k) {
                    0 -> v+=r*.55f*fastSin(6*f+time)
                    1 -> { h+=r*.80f*fastSin(f*6f);v+=r*(1.6f*f*f+.46f*fastCos(7*f)) }
                    2 -> { h+=r*(noise(j+57*l)-.5f)*.88f;v+=r*abs(fastCos(phase))*.65f }
                    3 -> v+=r*.31f*fastCos(phase)
                    4 -> { v*=.8f;h*=.8f }
                    5 -> if(l==0){h=0f;v=0f;d=0f}
                    6 -> { val band=(l-2)*.028f*ramp*size
                        h=.58f*r*fastCos(phase)-band*.62f; v=r*fastSin(phase)+band; d=band*fastSin(phase) }
                    7 -> {v+=r*.32f*fastSin(phase*1.7f); d+=r*.68f*fastCos(phase)}
                    8 -> {h+=.14f*ramp*f*f; v+=.092f*f*fastSin(phase*.63f)}
                    9 -> v+=.32f*r*fastSin(phase)
                    10 -> {v+=.051f*fastSin(phase)*ramp;d+=.045f*ramp*fastCos(phase)}
                    11 -> { h+=r*1.42f*fastSin(phase*.64f);v+=r*(1.9f*f*f+fastCos(phase*.64f)) }
                }
                // A coil seen in profile stays transverse to its trajectory.
                // This avoids tight folds doubling back over their own centre line.
                h*=transverse
                d*=.55f
                x[j]=px[j]+c*h+s*d
                y[j]=py[j]+v-.071f*f*f
                z[j]=pz[j]-s*h+c*d
            }
            // Reuse each edge for its neighbour. Flip the edge at a projected
            // reversal, so loops and near head-on views never invert the strip.
            var ox=0f;var oy=0f;var prev=color
            for(j in 0..count) {
                val lo=max(0,j-1);val hi=min(count,j+1)
                var hh=y[lo]-y[hi]
                var vv=c*(x[hi]-x[lo])-s*(z[hi]-z[lo])
                if(hh*ox+vv*oy<0f){hh=-hh;vv=-vv}
                val f=fraction[j]
                val taper=tapers[j]
                val w=radius*(.66f+.34f*taper)*(.84f+.16f*fastCos(19f*f+time+l))
                val len=sqrt(hh*hh+vv*vv)
                if(len<.00001f){hh=w;vv=0f}else{hh*=w/len;vv*=w/len}
                val col=dim04(color,strengths[j])
                if(j>0 && batch.fits(2)) {
                    put(x[lo]-ox*c,y[lo]-oy,z[lo]+ox*s,prev,u,.012f)
                    put(x[lo]+ox*c,y[lo]+oy,z[lo]-ox*s,prev,u,.238f)
                    put(x[j]-hh*c,y[j]-vv,z[j]+hh*s,col,u+.20f,.012f)
                    put(x[j]+hh*c,y[j]+vv,z[j]-hh*s,col,u+.20f,.238f)
                }
                ox=hh;oy=vv;prev=col
            }
        }
        // Stable emission timestamps keep the constellation attached to the
        // sampled flight path. Every dust tile contains many uneven micro glints.
        val slots=when(level){0->68;1->39;2->18;else->14}
        val fire=k==2 || k==11
        val step=life/slots
        val tick=floor(recent/step).toInt()
        for(i in 0 until slots) {
            val id=tick-i
            val age=now-id*step
            val t=(age-delay)/span*count
            if(t<0f || t>count)continue
            val j=min(t.toInt(),count-1);val m=t-j
            val f=age/life
            val a0=noise(id*5+7);val a1=noise(id*5+8);val a2=noise(id*5+9)
            val fade=ease04(age/(.048f+.078f*peel))*(1f-ease04((f-.5f)/.5f))
            val dist=(.018f+.148f*a0)*size*ease04(age/.126f)
            val angle=a1*TAU04+f*2+k*.75f
            val h=fastCos(angle)*dist;val v=fastSin(angle)*dist
            val sx=px[j]+m*(px[j+1]-px[j])+h*c
            val sy=py[j]+m*(py[j+1]-py[j])+v+(if(fire).13f else -.07f)*f*f
            val sz=pz[j]+m*(pz[j+1]-pz[j])-s*h
            val idx=if(k==0 || k==6)2 else ((id/2) and 3)
            val ink=dim04(colors[base+idx],fade)
            val power=if(fire).72f else if(k==4 || k==3).16f else .40f
            val glint=if(level==0) 12 else 7
            if(id%glint==0) {
                val tint=when(k){0,6->colors[base+3];1->colors[base+1];2->colors[base+1];9->colors[base+idx];else->white}
                val r=when(k){0->.055f;2->.084f;5,11->.041f;1,6->.075f;else->.062f}
                val shift=if((id/glint)%2==0) 1f else -1f
                val altitude=sy-v+shift*(.108f+.060f*a2)*size
                sprite(motif[k],sx+s*.016f,altitude,sz+c*.016f,r*(.88f+.25f*a2)*scale,.75f*(a2-.5f)+.43f*fastSin(f*5f),dim04(tint,fade))
            } else if(id%2==0 || fire) {
                sprite(2,sx,sy,sz,(.075f+.077f*a2)*size,angle,dim04(ink,power*exposure))
            }
            if(id%5==1) sprite(3,sx-s*.009f,sy,sz-c*.009f,.016f+.047f*a0,time+a2,dim04(if(id%2==0)white else colors[base+1],fade*exposure))
            if(fire || id%4==0) {
                val hot=if(fire && id%4!=0)colors[base] else colors[base+idx]
                sprite(15,sx-h*c*.35f,sy-v*.35f,sz+h*s*.35f,(.076f+.057f*a2)*size,0f,dim04(hot,exposure*fade*(if(fire).32f else .18f)))
            }
        }
    }
}
