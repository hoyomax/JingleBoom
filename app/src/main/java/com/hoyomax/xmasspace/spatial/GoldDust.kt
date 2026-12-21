package com.hoyomax.xmasspace.spatial

import kotlin.math.*

/** Press, prize and shot, in stage coordinates. Only the tiny glints turn towards the eye.
 * Moving the cannon or spinning the wheel cannot drag the grains through the air. */
internal class GoldDust {
    companion object {
        const val SEAM=32
        const val BORE=56
    }
    val batch=VolumeBuffer(2*(SEAM+BORE),atlas=true)
    private val key=GiftPose()
    private val lip=GiftPose()
    private var cap=0f
    private val point=GiftPose()
    private var keyAt=-1f
    private var lipAt=-1f
    private var down=false
    private var winAge=-1f
    private val colors=intArrayOf(ink04(0xffd463),ink04(0xffb22a),ink04(0xffeb9e))

    fun reset() { keyAt=-1f;lipAt=-1f;winAge=-1f;down=false;batch.reset() }

    fun press(now:Float,charging:Boolean,pose:GiftPose,angle:Float,radius:Float,outputAge:Float=-1f) {
        // Reflections follow the machine. The two airborne grain bursts do not.
        if(outputAge in 0f.. .86f) {
            cap=radius
            keyAt=-1f
            key.set(0f,0f,0f,sin(.5f*angle),0f,0f,cos(.5f*angle))
            key.parent(pose)
        } else if(charging && !down) {
            keyAt=now
            key.set(0f,-radius*sin(angle),radius*cos(angle),sin(.5f*angle),0f,0f,cos(.5f*angle))
            key.parent(pose)
        }
        winAge=outputAge
        down=charging
    }
    fun fire(now:Float,m:GiftPose) {
        lipAt=now
        lip.set(m.x,m.y,m.z,m.qx,m.qy,m.qz,m.qw,m.scale)
    }
    fun draw(now:Float,yaw:Float) {
        batch.reset()
        // The two timed impulses cannot overlap. Decorative reflections also
        // borrow the idle barrel slots, but always give them up for a shot.
        val prize=winAge in 0f.. .86f
        if(!prize && keyAt<0f && lipAt<0f)return
        val c=cos(yaw);val s=sin(yaw)
        if(prize)release(winAge,lipAt<0f)
        else if(keyAt>=0f) {
            if(now-keyAt>.52f)keyAt=-1f else burst(key,now-keyAt,false,c,s)
        }
        if(lipAt>=0f) {
            if(now-lipAt>.60f)lipAt=-1f else burst(lip,now-lipAt,true,c,s)
        }
    }
    private fun burst(origin:GiftPose,age:Float,bore:Boolean,c:Float,s:Float) {
        for(j in 0 until if(bore)BORE else SEAM){
            val seed=((j*37+11)%101)/101f
            val bias=((j*71+19)%103)/103f
            val delay=((j*43+7)%89)/89f
            val t=age-.086f*delay*delay
            val u=t/((if(bore).345f else .27f)+.16f*seed)
            if(u<=0f || u>=1f)continue
            val drift=t*(1f-.84f*t)
            if(bore) {
                // Eject along the current telescoping barrel's local -X.
                val theta=j*2.3999632f+.21f
                val r=.029f+.026f*seed+drift*(.27f+.36f*bias)
                point.set(-.009f-drift*(.52f+1.28f*seed),r*sin(theta),r*cos(theta))
            } else {
                // Start in the 81.6 mm socket just outside the 80 mm flange.
                val edge=.0811f+drift*(.11f+.21f*seed)
                val along=((j*j*23+17*j+61)%149/149f-.5f)*.127f+(.5f-seed)*.09f*drift
                val z=.031f+drift*(.19f+.33f*bias)
                when(j%4) {
                    0->point.set(along,edge,z)
                    1->point.set(edge,along,z)
                    2->point.set(-along,-edge,z)
                    else->point.set(-edge,-along,z)
                }
            }
            point.parent(origin)
            point.y+=t*(if(bore).084f else .123f)-.56f*t*t
            val fade=ease04(u/.085f)*ease04((1f-u)/.57f)
            val shine=fade*(.68f+.32f*cos(22f*u+8f*seed+j))
            val r=(if(bore).0055f else .00305f)*(.48f+.86f*((j*5+2)%13)/12f)*sqrt(fade)
            val col=dim04(colors[j%3],shine)
            glint(r,col,c,s)
        }
    }

    private fun vertex(u:Float,v:Float,col:Int) {
        batch.vertex(point.x,point.y,point.z,col)
        val ix=batch.used
        batch.packed[ix]=u.toRawBits()
        batch.packed[ix+1]=v.toRawBits()
        batch.used=ix+2
    }
    private fun glint(r:Float,col:Int,c:Float,s:Float) {
        val px=point.x;val py=point.y;val pz=point.z
        for(k in 0..3){
            val dx=if(k%2==0)-r else r
            point.x=px+c*dx;point.y=py+if(k<2)r else -r;point.z=pz-s*dx
            vertex(if(k%2==0)0f else 1f,if(k<2)1f else 0f,col)
        }
    }


    private val brass=ink04(0xff8b22)
    private val hot=ink04(0xffec9d)
    private val pearl=ink04(0xfff6db)
    private val ice=ink04(0x87dfff)
    private fun mounted(x:Float,y:Float,z:Float,u:Float,v:Float,tint:Int) {
        point.set(x,y,z)
        point.parent(key)
        vertex(u,v,tint)
    }

    // Bounded reflection on the glass face. Crosswise UVs use the soft
    // shoulder of the light texture. No corner of the wipe leaves the cap.
    private fun strip(x:Float,y:Float,z:Float,dx:Float,dy:Float,wx:Float,wy:Float,tint:Int) {
        for(i in 0..3) {
            val a=if(i%2==0)-1f else 1f
            val b=if(i<2)-1f else 1f
            mounted(x+dx*a+wx*b,y+dy*a+wy*b,z,if(a<0f)0f else 1f,if(b<0f)0f else 1f,tint)
        }
    }

    // Light travels in both directions along the two brass rings. Radius
    // accounts for the chord sagitta of each four-segment moving highlight.
    // Vertices 0 and 2 are exactly the previous quad's 1 and 3,
    // including colour, atlas coordinates and the stage transform.
    private fun sharedEdge() {
        val d=batch.used
        batch.packed.copyInto(batch.packed,d,d-18,d-12)
        batch.used=d+6
    }

    private fun rail(x:Float,sign:Float,head:Float,span:Float,width:Float,gain:Float) {
        for(i in 0..3)for(k in 0..3) {
            if(i!=0 && k%2==0){sharedEdge();continue}
            val u=(i+k%2)*.25f
            val a=sign*(head-span*(1f-u))
            val tint=dim04(if(u>.76f)hot else brass,gain*u*u)
            mounted(x+if(k<2)-width else width,.571f*sin(a),.571f*cos(a),
                .47f,if(k<2).035f else .965f,tint)
        }
    }

    // A rotating highlight on the real 186–212 mm inner port bezel.
    private fun port(sign:Float,head:Float,width:Float,gain:Float,tint:Int) {
        for(i in 0..9)for(k in 0..3) {
            if(i!=0 && k%2==0){sharedEdge();continue}
            val u=(i+k%2)*.1f
            val angle=head+sign*(1f-u)*2.66f
            val radius=if(k<2).198f-width else .198f+width
            mounted(.253f,radius*cos(angle),radius*sin(angle),.475f,if(k<2)0f else 1f,
                dim04(tint,gain*u*ease04((1f-u)*9f)))
        }
    }

    private fun release(t:Float,extra:Boolean) {
        val attack=ease04(t/.045f)
        val rim=attack*(1f-ease04((t-.13f)/.31f))
        val glass=cap+.0562f
        if(rim>0f) {
            // Four broad, warm reflections hugging the rounded LED border.
            for(i in 0..1) {
                val sign=if(i==0)1f else -1f
                val glow=dim04(brass,rim*.78f)
                strip(.064f*sign,0f,glass,0f,.090f,.022f,0f,glow)
                strip(0f,.064f*sign,glass,.09f,0f,0f,.022f,glow)
            }
            val v=ease04((t-.013f)/.295f)
            val x=(v-.5f)*.13f
            val span=(.060f-abs(x)).coerceIn(0f,.018f)
            val glint=ease04(span/.018f)*rim
            if(glint>0f) {
                strip(x,0f,glass,span*.78f,.069f,.009f,-.002f,dim04(pearl,.42f*glint))
                strip(x-.007f,0f,glass,span*.78f,.067f,.025f,-.006f,dim04(hot,.18f*glint))
            }
        }
        val travel=ease04((t-.034f)/.556f)
        val strength=ease04((t-.032f)/.074f)*(1f-ease04((t-.31f)/.29f))
        if(strength>0f) {
            val head=.03f+1.56f*travel
            val span=min(head,.69f)
            for(i in 0..3) {
                val x=if(i<2)-.1076f else .1076f
                val sign=if(i%2==0)1f else -1f
                rail(x,sign,head,span,.008f,strength)
                if(extra)rail(x,sign,head,span,.033f,strength*.41f)
                val a=sign*head
                val sn=sin(a);val cs=cos(a)
                val y=.575f*sn;val z=.575f*cs
                val flash=dim04(pearl,strength)
                for(k in 0..3) {
                    val u=if(k%2==0)-1f else 1f
                    val v=if(k<2)-1f else 1f
                    mounted(x+.022f*u,y+cs*.041f*v,z-sn*.041f*v,
                        .5f+.5f*u,.5f+.5f*v,flash)
                }
            }
        }
        if(extra && t>.085f && t<.81f) {
            val glow=ease04((t-.085f)/.113f)*(1f-ease04((t-.31f)/.50f))
            val turn=1.85f+5.6f*ease04((t-.06f)/.78f)
            port(-1f,turn,.012f,glow,hot)
            port(-1f,turn+TAU04*.5f,.012f,glow,ice)
        }
    }
}
