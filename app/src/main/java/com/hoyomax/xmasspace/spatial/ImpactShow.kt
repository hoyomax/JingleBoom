package com.hoyomax.xmasspace.spatial

import kotlin.math.*

/** Snow only. The other five lower-rack items now use existing winter flight lanes.
 * Computed once into the shared dynamic meshes, without per-fragment entities. */
internal class ImpactShow(private val g:VolumeGeometry,private val seed:FloatArray) {
    private val white=ink04(0xfffef4)
    private val frost=ink04(0xf0faff)
    private val inkSnow=ink04(0xa9c8df)
    private val opaque=g.solid
    private val rx=FloatArray(7){cos(it*TAU04/6f)*(if(it%2==1).86f else 1f)}
    private val ry=FloatArray(7){sin(it*TAU04/6f)*(if(it%2==1).86f else 1f)}
    private val drag=FloatArray(256){2.8f+2.3f*seed[(it+164) and 255]}
    private fun rnd(j:Int)=seed[j and 255]
    private fun fade(t:Float,stop:Float,end:Float)=1f-ease04((t-stop)/(end-stop))
    private fun arc(t:Float)=1f-exp(-t)
    private fun v(x:Float,y:Float,z:Float,c:Int)=g.local(opaque,x,y,z,c)
    private var tier=0
    private var floor=-1f
    private fun n(a:Int,b:Int,c:Int)=if(tier==0)a else if(tier==1)b else c

    fun trail(a:VolumeWorld.Lane,now:Float,life:Float,crowd:Int) {
        if(a.key!=12)return
        var j=0
        while(j<a.count){
            val i=4*((a.head-j) and 31)
            val u=((now-a.path[i])/life).coerceIn(0f,1f)
            val x=a.path[i+1]-a.x;val y=a.path[i+2]-a.y;val z=a.path[i+3]-a.z
            val h=x*a.c-z*a.s;val d=x*a.s+z*a.c
            val index=(a.path[i]*240f).toInt()*13
            for(m in 0..1){
                val r=.006f*(.4f+rnd(index+m))*(1f-u)
                g.gem(h+(rnd(index+5*m)-.5f)*.123f,y-.042f*u+(rnd(index+m+19)-.5f)*.071f,
                    d+.04f*rnd(index+m+23),r,.89f*r,frost,rnd(index+m+9)*6f)
            }
            j+=if(crowd>3)2 else 1
        }
    }

    fun hit(a:VolumeWorld.Lane,crowd:Int,ground:Float) {
        if(a.key!=12 || a.age>=1.34f)return
        floor=ground
        tier=if(crowd>3)2 else if(crowd>1)1 else 0
        snow(a.age,(a.start*389f).toInt() and 255)
    }

    // Irregular rounded clumps. Light from above, ambient bounce at the lower rim.
    private fun chunk(x:Float,y:Float,z:Float,r:Float,b:Float,top:Int,side:Int,shadow:Int){
        if(r<.0008f || !opaque.fits(24))return
        val co=cos(b);val si=sin(b)
        var u=r*co;var h=r*si
        var m=r*.86f*co;var k=r*.86f*si
        for(j in 1..6){
            val x1=r*(co*rx[j]-si*ry[j])
            val y1=r*(co*ry[j]+si*rx[j])
            val x2=x1*.86f;val y2=y1*.86f
            val c=if(h>.16f*r)top else if(h<-.43f*r)shadow else side
            val d=if(y1>.16f*r)top else if(y1<-.43f*r)shadow else side
            v(x,y+r*.21f,z+r*.83f,top);v(x+u,y+h,z,c);v(x+x1,y+y1,z,d)
            v(x+u,y+h,z,c);v(x+x1,y+y1,z,d);v(x+m,y+k,z-r*.56f,shadow)
            v(x+x2,y+y2,z-r*.56f,side);v(x+x1,y+y1,z,d);v(x+m,y+k,z-r*.56f,shadow)
            v(x,y,z-r*.86f,shadow);v(x+m,y+k,z-r*.56f,shadow);v(x+x2,y+y2,z-r*.56f,side)
            u=x1;h=y1;m=x2;k=y2
        }
    }
    private fun snow(t:Float,salt:Int){
        // Early LiveMRPlayer A/B/C: delayed clusters, 42 ballistic fragments, 16 cold wisps.
        val big=n(42,30,10)
        val small=n(170,57,22)
        for(j in 0 until big+small){
            val index=(j+salt) and 255
            val a=rnd(index+4);val u=rnd(index+97);val w=rnd(index+42)
            val sticky=j<big/4
            val age=max(0f,t-(if(sticky).10f+.26f*w else 0f))
            val b=2.399963f*j+1.08f*rnd(index+133)
            val speed=if(sticky).095f+.11f*u else .48f+1.09f*u
            val damping=if(j<big)1.35f else drag[index]
            val coast=arc(age*damping)/damping
            val r=(if(sticky).054f else .024f)+speed*coast
            val x=cos(b)*r+age*.14f*(rnd(index+26)-.5f)
            val dy=sin(b)*r*.65f+coast*(if(sticky)0f else .12f+.4f*a)
            val y=dy-(if(j<big)4.905f else 1.03f+1.69f*rnd(index+67))*age*age
            val z=.024f+(.15f+.40f*w)*coast
            val size=if(j<big).007f+.016f*w*w else .0012f+.0041f*w*w
            val f=fade(t,.52f+.22f*a,1.09f+.24f*a)*ease04((y-floor)/.067f)
            if(f<.01f)continue
            if(j<big){
                chunk(x,y,z,size*f,b+age*7f,white,frost,inkSnow)
                if(tier==0 && w>.24f){
                    val a1=b+age*12f
                    chunk(x+cos(a1)*size*.72f,y+sin(a1)*size*.66f,z+.004f,size*f*.64f,a1,frost,white,inkSnow)
                }
            }
            else {
                // Four tiny faces instead of shiny diamonds. Irregular snow grains
                // tumble in their own local frame, with a soft blue undersurface.
                val h=size*f
                if(h<.00032f || !opaque.fits(4))continue
                val p=cos(b+age*7f)*h;val q=sin(b+age*7f)*h
                val cx=x-p*.85f;val cy=y-q*.85f
                val ax=x+p-q*.92f;val ay=y+q+p*.92f
                val bx=x+p*.27f+q;val by=y+q*.27f-p
                v(cx,cy,z,white);v(ax,ay,z,frost);v(x,y,z+h,white)
                v(ax,ay,z,frost);v(bx,by,z,inkSnow);v(x,y,z+h,white)
                v(bx,by,z,inkSnow);v(cx,cy,z,white);v(x,y,z+h,white)
                v(cx,cy,z,inkSnow);v(ax,ay,z,frost);v(bx,by,z,frost)
            }
        }
        for(j in 0 until n(16,10,5)){
            val b=2.399963f*j+rnd(salt+11)
            val age=t/(.36f+.32f*rnd(j+78))
            if(age>=1f)continue
            val dist=(.055f+.16f*rnd(j+45))*arc(t*6f)
            g.aura(cos(b)*dist,sin(b)*dist*.76f+.068f*t-.17f*t*t,.04f,
                (.064f+.089f*rnd(j))*(.63f+age),frost,.105f*(1f-age))
        }
    }
}
