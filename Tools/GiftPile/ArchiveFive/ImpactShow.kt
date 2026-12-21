package com.hoyomax.xmasspace.spatial

import kotlin.math.*

/**
 * Lower rack. Time and world origin belong to the independent hit slot. All
 * six simulations use the stage's existing two streams, no per-particle ECS,
 * animation controllers, texture fetches or allocations in the frame loop.
 */
internal class ImpactShow(private val g:VolumeGeometry,private val seed:FloatArray) {
    private val white=ink04(0xfffef4)
    private val ice=ink04(0x99deff)
    private val frost=ink04(0xf0faff)
    private val honey=ink04(0xffb231)
    private val gilt=ink04(0xffed93)
    private val bronze=ink04(0xab450b)
    private val scarlet=ink04(0xe70827)
    private val mint=ink04(0x30ffa7)
    private val jade=ink04(0x00875b)
    private val neon=ink04(0xc5ff93)
    private val black=ink04(0x15111d)
    private val rock=ink04(0x443345)
    private val fire=ink04(0xff540b)
    private val ember=ink04(0xfb1d08)
    private val crumb=ink04(0xd36320)
    private val dough=ink04(0xffb562)
    private val pale=ink04(0xffecc5)
    private val pink=ink04(0xff609d)
    private val azure=ink04(0x31baff)
    private val trailColor=intArrayOf(frost,honey,azure,mint,pink,fire)
    private val accent=intArrayOf(ice,gilt,frost,honey,pale,honey)
    private val dx=FloatArray(33){cos(it*TAU04/32f)}
    private val dy=FloatArray(33){sin(it*TAU04/32f)}
    private val opaque=g.solid
    private val light=g.light
    private fun rnd(j:Int)=seed[j and 255]
    private fun fade(t:Float,stop:Float,end:Float)=1f-ease04((t-stop)/(end-stop))
    private fun arc(t:Float)=1f-exp(-t)
    private fun v(x:Float,y:Float,z:Float,c:Int)=g.local(opaque,x,y,z,c)
    private fun l(x:Float,y:Float,z:Float,c:Int)=g.local(light,x,y,z,c)
    private var tier=0
    private var floor=-1f
    private fun n(a:Int,b:Int,c:Int)=if(tier==0)a else if(tier==1)b else c

    // Feathered light stroke. Shared edge at the ridge, soft black margins.
    private fun ray(x:Float,y:Float,z:Float,tx:Float,ty:Float,tz:Float,w:Float,c:Int,p:Float){
        val a=ty-y;val b=x-tx;val len=sqrt(a*a+b*b)
        if(len<.0003f || p<.012f || w<.0001f || !light.fits(4))return
        val u=a*w/len;val h=b*w/len
        val col=dim04(c,p)
        val clear=-0x1000000
        for(j in -1..1 step 2){
            l(x,y,z,col);l(tx,ty,tz,clear);l(x+j*u,y+j*h,z,clear)
            l(x,y,z,col);l(x+j*u,y+j*h,z,clear);l(x+b*.14f,y-a*.14f,z,clear)
        }
    }
    private fun glint(x:Float,y:Float,z:Float,r:Float,c:Int,f:Float){
        if(r<.002f || f<.03f)return
        g.aura(x,y,z,r*1.5f,c,.083f*f)
        if(tier==0)g.aura(x,y,z,r*.62f,c,.39f*f)
        for(i in 0..3){
            val len=if(i%2==0)r else r*.64f
            ray(x,y,z,x+dx[i*8+1]*len,y+dy[i*8+1]*len,z,.089f*r,white,f)
        }
    }
    // One continuous tapered brush stroke, with an optional hot central ridge.
    private var px=0f;private var py=0f;private var pz=0f
    private var ax=0f;private var ay=0f;private var last=0
    private fun line(first:Boolean,x:Float,y:Float,z:Float,w:Float,c:Int,soft:Boolean=false) {
        val a=y-py;val b=px-x
        val m=sqrt(a*a+b*b)
        val u=if(first||m<.00001f)0f else a*w/m
        val h=if(first||m<.00001f)0f else b*w/m
        if(!first && m>.00001f) {
            if(soft && light.fits(4)){
                val clear=-0x1000000
                for(i in -1..1 step 2){
                    l(px,py,pz,last);l(px+i*ax,py+i*ay,pz,clear);l(x,y,z,c)
                    l(x,y,z,c);l(px+i*ax,py+i*ay,pz,clear);l(x+i*u,y+i*h,z,clear)
                }
            }else if(!soft && opaque.fits(2)){
                v(px+ax,py+ay,pz,last);v(px-ax,py-ay,pz,last);v(x+u,y+h,z,c)
                v(px-ax,py-ay,pz,last);v(x+u,y+h,z,c);v(x-u,y-h,z,c)
            }
        }
        ax=u;ay=h;px=x;py=y;pz=z;last=c
    }

    fun trail(a:VolumeWorld.Lane,now:Float,life:Float,crowd:Int) {
        val key=a.key-12
        val tracks=if(key==0 || crowd>=4)1 else 2
        for(k in 0 until tracks) {
            var j=0
            while(j<a.count){
                val i=4*((a.head-j) and 31)
                val u=((now-a.path[i])/life).coerceIn(0f,1f)
                val fade=1f-u
                val x=a.path[i+1]-a.x;val y=a.path[i+2]-a.y;val z=a.path[i+3]-a.z
                val h=x*a.c-z*a.s;val d=x*a.s+z*a.c
                val index=((a.path[i]*240f).toInt()*13)
                if(key==0){
                    // A powder wake. No glyphs, glowing halo or magic ribbons.
                    for(m in 0..1){
                        val r=.006f*(.4f+rnd(index+m))*fade
                        g.gem(h+(rnd(index+5*m)-.5f)*.123f,y-.042f*u+(rnd(index+m+19)-.5f)*.071f,
                            d+.04f*rnd(index+m+23),r,.89f*r,frost,rnd(index+m+9)*6f)
                    }
                }else{
                    val col=if(k==0)trailColor[key] else accent[key]
                    val theta=k*3.141593f+u*(if(key==2)3.1f else 5.7f)+now*(if(key==4)14f else 8f)
                    val r=.042f*(1f+.4f*u)
                    val tx=h+cos(theta)*r
                    val ty=y+sin(theta)*r+(if(key==5).064f else -.034f)*u*u
                    line(j==0,tx,ty,d,(if(key==5).038f else .018f)*fade,dim04(col,fade),true)
                    if(j%3==1){
                        val w=fade*(.002f+.005f*rnd(index))
                        g.gem(tx,ty,d,w,2.4f*w,col,theta, true)
                    }
                }
                j+=if(crowd>3)2 else 1
            }
        }
    }

    fun hit(a:VolumeWorld.Lane,crowd:Int,ground:Float) {
        val t=a.age
        floor=ground
        tier=if(crowd>3)2 else if(crowd>1)1 else 0
        if(a.key==12){snow(t);return}
        val flash=fade(t,.024f,.24f)
        val col=trailColor[a.key-12]
        if(flash>.005f){
            g.aura(0f,0f,0f,.19f+.25f*(1f-flash),col,.58f*flash)
            g.aura(0f,0f,.014f,.108f,white,flash)
            val n=n(13,8,2)
            for(i in 0 until n){
                val b=i*2.39996f
                val u=.086f+.44f*arc(t*13f)*rnd(i+18)
                ray(.042f*cos(b),.042f*sin(b),0f,u*cos(b),u*sin(b),u*.27f,u*.066f,col,flash)
            }
        }
        when(a.key){
            13->treasure(t)
            14->freeze(t)
            15->luck(t)
            16->sweets(t)
            17->phoenix(t)
        }
        sparks(t,a.key-12)
    }

    // Irregular rounded clumps. Light from above, ambient bounce at the lower rim.
    private fun chunk(x:Float,y:Float,z:Float,r:Float,b:Float,top:Int,side:Int,shadow:Int){
        if(r<.0008f || !opaque.fits(24))return
        val co=cos(b);val si=sin(b)
        var u=r*co;var h=r*si
        var m=r*.86f*co;var k=r*.86f*si
        for(j in 1..6){
            val a=b+j*TAU04/6f
            val x1=r*cos(a)*(if(j%2==1).86f else 1f)
            val y1=r*sin(a)*(if(j%2==1).86f else 1f)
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
    private fun snow(t:Float){
        // Early LiveMRPlayer A/B/C: delayed clusters, 42 ballistic fragments, 16 cold wisps.
        val big=n(42,30,10)
        val small=n(170,57,22)
        for(j in 0 until big+small){
            val a=rnd(j+4);val u=rnd(j+97);val w=rnd(j+42)
            val sticky=j<big/4
            val age=max(0f,t-(if(sticky).10f+.26f*w else 0f))
            val b=2.399963f*j+.29f*a
            val speed=if(sticky).095f+.11f*u else .48f+1.09f*u
            val coast=arc(age*(if(j<big)1.35f else 3.8f))/(if(j<big)1.35f else 3.8f)
            val r=(if(sticky).054f else .024f)+speed*coast
            val x=cos(b)*r
            val dy=sin(b)*r*.65f+coast*(if(sticky)0f else .12f+.4f*a)
            val y=dy-(if(j<big)4.905f else 1.84f)*age*age
            val z=.024f+(.15f+.40f*w)*coast
            val size=if(j<big).007f+.016f*w*w else .0015f+.0054f*w
            val f=fade(t,.52f+.22f*a,1.09f+.24f*a)*ease04((y-floor)/.067f)
            if(f<.01f)continue
            if(j<big){
                chunk(x,y,z,size*f,b+age*7f,white,frost,inkSnow)
                if(tier==0){
                    val a1=b+age*12f
                    chunk(x+cos(a1)*size*.72f,y+sin(a1)*size*.66f,z+.004f,size*f*.64f,a1,frost,white,inkSnow)
                }
            }
            else g.gem(x,y,z,size*f,.92f*size*f,frost,b)
        }
        for(j in 0 until n(16,10,5)){
            val b=2.399963f*j
            val age=t/(.36f+.32f*rnd(j+78))
            if(age>=1f)continue
            val dist=(.055f+.16f*rnd(j+45))*arc(t*6f)
            g.aura(cos(b)*dist,sin(b)*dist*.76f+.068f*t-.17f*t*t,.04f,
                (.064f+.089f*rnd(j))*(.63f+age),frost,.105f*(1f-age))
        }
    }
    private val inkSnow=ink04(0xa9c8df)
    // Minted coins rotate about two axes. The face, rolled edge and stamped star
    // respond to the spin at different phases. Never substitute a flat yellow dot.
    private fun coin(x:Float,y:Float,z:Float,r:Float,a:Float,b:Float,detail:Boolean) {
        val step=if(detail)2 else 4
        if(r<.002f || !opaque.fits((32/step)*6+10))return
        val sx=cos(a);val sy=sin(a)
        val c=cos(b);val s=sin(b)
        val side=if(c>=0)1f else -1f
        val spec=abs(c)
        val mid=if(spec>.90f)gilt else honey
        val roll=r*.135f*side
        val ox=s*sx*roll;val oy=s*sy*roll;val oz=c*roll
        var u=c*sx*r;var h=c*sy*r;var d=-s*r
        for(j in step..32 step step){
            val a1=(dx[j]*c*sx-dy[j]*sy)*r
            val b1=(dx[j]*c*sy+dy[j]*sx)*r
            val z1=-s*dx[j]*r
            val edge=if(h>r*.33f)white else if(h<-.3f*r)bronze else gilt
            val fill=if(h<-.31f*r)bronze else mid
            v(x+ox,y+oy,z+oz,mid);v(x+ox+.81f*u,y+oy+.81f*h,z+oz+.81f*d,fill);v(x+ox+.81f*a1,y+oy+.81f*b1,z+oz+.81f*z1,fill)
            v(x+ox+.81f*u,y+oy+.81f*h,z+oz+.81f*d,bronze);v(x+ox+.81f*a1,y+oy+.81f*b1,z+oz+.81f*z1,edge);v(x+ox+u,y+oy+h,z+oz+d,edge)
            v(x+ox+u,y+oy+h,z+oz+d,edge);v(x+ox+a1,y+oy+b1,z+oz+z1,edge);v(x+ox+.81f*a1,y+oy+.81f*b1,z+oz+.81f*z1,honey)
            v(x+ox+u,y+oy+h,z+oz+d,edge);v(x-ox+u,y-oy+h,z-oz+d,bronze);v(x+ox+a1,y+oy+b1,z+oz+z1,honey)
            v(x-ox+u,y-oy+h,z-oz+d,bronze);v(x-ox+a1,y-oy+b1,z-oz+z1,bronze);v(x+ox+a1,y+oy+b1,z+oz+z1,edge)
            v(x-ox,y-oy,z-oz,bronze);v(x-ox+u,y-oy+h,z-oz+d,honey);v(x-ox+a1,y-oy+b1,z-oz+z1,bronze)
            u=a1;h=b1;d=z1
        }
        val cx=x+ox*1.16f;val cy=y+oy*1.16f;val cz=z+oz*1.16f
        u*=.67f;h*=.67f;d*=.67f
        for(i in 1..10){
            val scale=r*if(i%2==0).67f else .31f
            val q=cos(TAU04*i/10f)*scale;val p=sin(TAU04*i/10f)*scale
            val un=q*c*sx-p*sy;val hn=q*c*sy+p*sx;val dn=-s*q
            v(cx,cy,cz,white);v(cx+u,cy+h,cz+d,if(i%2==0)bronze else white)
            v(cx+un,cy+hn,cz+dn,if(i%2==0)bronze else honey)
            u=un;h=hn;d=dn
        }
        if(detail && spec>.864f)glint(x+sx*r*.58f,y+abs(sy)*r*.63f,z+r,r*1.7f,honey,ease04((spec-.864f)/.136f))
    }
    private fun treasure(t:Float){
        // Fans of metal with ballistic, staggered apexes. Light trails follow the
        // original paths only over the rising portion of each arc.
        for(j in 0 until n(17,10,4)){
            val age=t-rnd(j+27)*.108f
            if(age<=0f)continue
            val sign=if(j%2==0)1f else -1f
            val speed=.22f+1.18f*rnd(j)
            val vy=.62f+1.82f*rnd(j+53)
            val vz=.43f*(rnd(j+134)-.52f)
            val x=sign*speed*arc(1.9f*age)*.63f
            val y=vy*age-2.88f*age*age
            val z=vz*age+.04f
            val f=ease04(age/.087f)*fade(age,.55f,.97f+.25f*rnd(j+86))*ease04((y-floor)/.08f)
            if(f<.012f)continue
            if(j<n(9,5,0) && age<.62f){
                for(k in 0..10){
                    val h=k*.1f
                    val u=max(0f,age-.20f*(1f-h))
                    line(k==0,sign*speed*arc(1.9f*u)*.63f,vy*u-2.88f*u*u,vz*u+.023f,
                        .032f*h,dim04(honey,h*f*fade(age,.31f,.62f)),true)
                }
            }
            coin(x,y,z,(if(j<3).052f else .021f+.022f*rnd(j+16))*f,
                sign*(age*3.6f+1.98f*rnd(j+61)),age*(5f+7f*rnd(j+48))+j,j<n(9,6,1))
        }
    }
    private fun freeze(t:Float){
        // Flywheel brakes in a fraction of a second, reverses, then casts off
        // twelve hour markers. Crystal fragments coast during the time stop.
        val f=ease04(t/.155f)*fade(t,.67f,1.16f)
        val brake=arc(t*9.1f)
        val shatter=ease04((t-.50f)/.54f)
        val theta=3.51f*brake-.64f*shatter
        for(i in 0 until 12){
            val a=i*TAU04/12f+theta
            val r=.218f*brake+shatter*(.097f+.194f*rnd(i+6))
            val x=r*cos(a);val y=r*sin(a)
            val z=.082f*shatter*sin(i*4f)
            g.gem(x,y,z,.007f*f,(if(i%3==0).034f else .017f)*f,gilt,a-1.57f,true)
            if(i%3==0)g.aura(x,y,z,.066f*f,azure,.55f*f)
        }
        for(j in 0 until n(5,4,2)){
            val turns=if(j%2==1)1f else -1f
            for(i in 0..16){
                val u=i/16f
                val b=theta*turns+1.256637f*j+u*1.55f
                val r=(.244f+.031f*j)*brake+shatter*.22f
                line(i==0,r*cos(b),r*sin(b),turns*.081f*sin(2*b),.006f*f*sin(3.14f*u),
                    if(i<5)azure else if(i<11)frost else ice)
            }
        }
        val time=t*.78f+.5f*brake-1.6f*shatter
        for(i in 0 until n(38,21,9)){
            val a=i*2.39996f+time*.47f
            val r=(.305f+.177f*rnd(i+48))*brake+shatter*(.22f+.176f*rnd(i))
            val x=cos(a)*r;val y=sin(a)*r-.25f*shatter*shatter
            val z=(rnd(i+73)-.5f)*.36f*brake
            val h=f*(.017f+.070f*rnd(i))
            g.gem(x,y,z,h*.25f,h,if(i%2==0)ice else azure,a-1.57f+shatter*4f,true)
            if(i%4==0)g.aura(x,y,z,h*1.9f,azure,.47f*f)
        }
        for(i in 0..1){
            val h=(.19f-.067f*i)*f
            val b=if(i==0)7.15f*brake-4.6f*shatter else 3.28f-.8f*brake+2f*shatter
            g.pen();g.knot(0f,0f,.071f,.013f*f,if(i==0)scarlet else goldHand)
            g.knot(h*cos(b),h*sin(b),.074f,.004f*f,if(i==0)scarlet else white)
            g.gem(h*cos(b),h*sin(b),.074f,.009f*f,.024f*f,if(i==0)scarlet else white,b-1.57f,true)
        }
        g.gem(0f,0f,.084f,.018f*f,.018f*f,honey,theta,true)
    }
    private val goldHand=ink04(0xffcc53)
    private fun luck(t:Float){
        // A broken coal shell spills amber embers. Four folded clover leaves
        // unfurl on separate beats, each lifting away and tumbling as it fades.
        for(j in 0 until n(23,12,4)){
            val b=2.39996f*j+.27f*t
            val r=(.136f+.41f*rnd(j))*arc(5.81f*t)
            val x=cos(b)*r;val y=sin(b)*r+.32f*t-1.08f*t*t
            val z=.19f*sin(2.22f*j)*arc(t*6f)
            val f=fade(t,.35f,.89f)*ease04((y-floor)/.05f)
            val w=(.011f+.025f*rnd(j+54))*f
            chunk(x,y,z,w,b+t*6f,rock,black,ember)
            g.aura(x,y-w*.62f,z,w*2f,fire,.37f*f)
        }
        val late=ease04((t-.63f)/.79f)
        for(i in 0..3){
            val age=t-.045f*i
            if(age<=0)continue
            val f=ease04(age/.30f)*fade(age,.61f,1.24f)
            val b=i*1.5707963f+.54f+1.5f*arc(age*6f)+late*(i-1.5f)
            val co=cos(b);val si=sin(b)
            val x=co*late*.39f;val y=si*late*.39f+.19f*late
            val z=late*.18f*sin(i*1.92f)
            val w=.214f*f
            for(side in -1..1 step 2){
                var u=0f;var h=0f
                for(j in 1..16){
                    val angle=TAU04*j/16f
                    val r=.5f*w*(1f-cos(angle))
                    val p=r*co-w*side*(.21f*sin(angle)+.14f*r/max(w,.001f))*si
                    val q=r*si+w*side*(.21f*sin(angle)+.14f*r/max(w,.001f))*co
                    if(opaque.fits(1)){
                        v(x+w*.44f*co,y+w*.44f*si,z+w*.22f,if(side<0)mint else neon)
                        v(x+u,y+h,z,if(j>8)jade else mint)
                        v(x+p,y+q,z,if(j>8)jade else mint)
                    }
                    line(j==1,x+p,y+q,z+.002f,.0022f*f,if(j<9)gilt else mint)
                    u=p;h=q
                }
            }
            g.aura(x+co*w*.72f,y+si*w*.72f,z,.17f*f,mint,.19f*f)
            if(tier<2)glint(x+co*w,y+si*w,z+.019f,.047f*f,gilt,.88f*f)
        }
    }
    private fun sweets(t:Float){
        // The two-colour icing whips are phase-locked, then break up into
        // non-uniform drops. Three peppermint disks roll away from the centre.
        val q=arc(6f*t)
        for(k in 0 until n(7,5,3)){
            val angle=2.39996f*k
            val age=t-.014f*k
            if(age<=0f)continue
            val f=fade(age,.45f,.84f)
            if(f<=.01f)continue
            for(i in 0..20){
                val u=i/20f
                val r=(.18f+.31f*rnd(k+43))*q*(u+(1f-u)*ease04((age-.23f)/.56f))
                val b=angle+.96f*u+.41f*age
                val x=r*cos(b)
                val y=r*sin(b)+.25f*age-.92f*age*age
                val z=.142f*sin(angle+u*2f)
                val w=.023f*f*sqrt(u)*(.68f+.32f*cos(6.28f*u))
                line(i==0,x,y,z,w,if((i+k)%6<3)scarlet else pale)
                if(i==20)chunk(x,y,z,w*1.2f,b,white,pale,pink)
            }
        }
        for(j in 0 until n(38,22,11)){
            val a=2.39996f*j
            val w=.21f+.34f*rnd(j+61)
            val x=q*w*cos(a);val y=q*w*sin(a)+.67f*t-1.45f*t*t
            val z=.28f*q*(rnd(j)-.5f)
            val f=fade(t,.45f,1.18f)*ease04((y-floor)/.1f)
            if(f<.005f)continue
            val h=(.009f+.026f*rnd(j+103))*f
            if(j%3!=1)chunk(x,y,z,h,t*9f+j,dough,crumb,bronze)
            else g.gem(x,y,z,h*.45f,h,if(j%2==1)pink else mint,j+t*6f)
        }
        for(j in 0 until n(4,3,1)){
            val u=t-.03f*j
            if(u<=0f)continue
            val a=TAU04*j/4f+.46f+u*.23f
            val x=cos(a)*.367f*arc(u*4f)
            val y=sin(a)*.28f*arc(u*4f)+.7f*u-.92f*u*u
            val z=.208f+.07f*sin(a)
            val w=.062f*ease04(u/.142f)*fade(u,.71f,1.23f)
            if(w<.001f || !opaque.fits(96))continue
            val b=4.71f*u+j
            for(i in 0 until 32){
                val c=if(i%8<4)scarlet else white
                val p=b+i*TAU04/32f
                val d=b+(i+1)*TAU04/32f
                val u0=.57f*w*cos(p-.7f);val h0=.57f*w*sin(p-.7f)
                val u1=.57f*w*cos(d-.7f);val h1=.57f*w*sin(d-.7f)
                v(x,y,z+w*.36f,c);v(x+u0,y+h0,z+w*.21f,c);v(x+u1,y+h1,z+w*.21f,c)
                v(x+u0,y+h0,z+w*.21f,c);v(x+w*cos(p),y+w*sin(p),z,dim04(c,.6f));v(x+u1,y+h1,z+w*.21f,c)
                v(x+u1,y+h1,z+w*.21f,c);v(x+w*cos(p),y+w*sin(p),z,dim04(c,.6f));v(x+w*cos(d),y+w*sin(d),z,c)
            }
            glint(x-w*.4f,y+w*.52f,z+w*.4f,.92f*w,pale,.89f)
        }
    }
    private fun phoenix(t:Float){
        // Two banks of feather-shaped flames unfurl from the hot impact up and
        // outwards, then lift into cinders. No rotating chicken-leg meshes.
        val wing=n(9,7,5)
        val beat=sin(t*7.1f)
        for(side in -1..1 step 2){
            for(j in 0 until wing){
                val v=j.toFloat()/(wing-1)
                val age=t-.104f*v-(if(side<0)0f else .018f)
                if(age<0f)continue
                val f=ease04(age/.148f)*fade(age,.45f,.97f+.17f*v)
                if(f<.004f)continue
                val reach=arc(8.9f*age)
                val L=(.659f-.31f*v+.067f*sin(j*2.2f))*reach
                val H=(.41f-.67f*v)*reach+.107f*beat+.063f*cos(j*2.39f+t*5.3f)
                for(pass in 0..1){
                    if(pass==1 && (tier==2 || j%2==0))continue
                    for(i in 0..12){
                        val u=i/12f
                        val lift=ease04((age-.405f)/.67f)
                        val d=u*(1f-lift)+lift
                        val x=side*(d*L+.047f*sin(3.14159f*d)+.118f*lift)
                        val y=d*H-.109f*sin(d*3.14159f*(1.1f+.51f*v))+.38f*lift+.018f*d*sin(d*6f+age*9f)
                        val z=-.13f*v+.11f*sin(d*3.14159f)+.012f*pass
                        val w=sin(3.14159f*u)*(.039f-.018f*v)*f
                        val c=if(u<.27f)gilt else if(u<.62f)honey else if(u<.83f)fire else ember
                        if(pass==0)line(i==0,x,y,z,w,c)
                        else line(i==0,x,y,z,.95f*w,dim04(if(u<.67f)white else honey,f*.78f),true)
                        if(i==11 && pass==0 && (tier<2 || j%2==0))g.aura(x,y,z,.126f*f,fire,.23f*f)
                    }
                }
            }
        }
        val f=ease04(t/.07f)*fade(t,.39f,.91f)
        for(j in 0 until n(13,9,4)){
            val a=j*2.39996f+.91f*t
            val r=.134f*arc(8f*t)*rnd(j+38)
            val x=r*cos(a);val y=r*sin(a)+.28f*t
            g.aura(x,y,.088f,.128f*f,fire,.47f*f)
            ray(x,y,.15f,x+.026f*cos(a),y+.24f*rnd(j+68),.16f,.027f*f,if(j%2==0)honey else fire,f)
        }
    }
    private fun sparks(t:Float,key:Int){
        val count=n(80,36,13)
        for(i in 0 until count){
            val j=i+key*19
            val age=t-.24f*rnd(j)
            if(age<=0)continue
            val u=age/(.56f+.81f*rnd(j+154))
            if(u>=1f)continue
            val h=ease04(u/.095f)*fade(u,.53f,1f)
            val b=2.39996f*i+.61f*rnd(j+79)
            val r=(.174f+.53f*rnd(j+17))*arc(age*4.67f)
            val x=r*cos(b);val z=r*(rnd(j+33)-.5f)
            val y=r*sin(b)*.82f+age*when(key){
                5->.52f
                3->.23f
                2->.1f-.65f*age
                else->.18f-.55f*age
            }
            if(y<floor+.007f)continue
            val w=(.0022f+.0042f*rnd(j+15))*h
            val c=if(i%3==0)trailColor[key] else accent[key]
            g.gem(x,y,z,w,w*(if(key==2)3.6f else 1.6f),c,b-1.57f+age*2f,true)
            if(tier<2 && i%8==1)glint(x,y,z,w*9f,c,h*(.53f+.47f*sin(age*17f+j)))
            else if(i%3==0)g.aura(x,y,z,5.5f*w,c,.28f*h)
        }
    }
}

