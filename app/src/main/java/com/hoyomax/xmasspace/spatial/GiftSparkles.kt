package com.hoyomax.xmasspace.spatial

import kotlin.math.cos
import kotlin.math.sin

/** Opening of the 1.2 m and 1.6 m baskets. Trajectories stay fixed as the viewer moves.
 * The short ground bounce and two staggered rim cascades share the stage's solid and light buffers.
 */
internal class GiftSparkles {
    private val gold = ink04(0xffbf39)
    private val honey = ink04(0xff981d)
    private val lemon = ink04(0xffe884)
    private val count = 24
    private val directionX = FloatArray(count) { cos(it*2.3999631f + .41f) }
    private val directionZ = FloatArray(count) { sin(it*2.3999631f + .41f) }

    fun draw(g: VolumeGeometry, elapsed: Float, x: Float, y: Float, z: Float, rim: Float) {
        if (elapsed !in 0f..1.8f || !rim.isFinite() || rim<0f ||
            !x.isFinite() || !y.isFinite() || !z.isFinite()) return
        val c = g.right
        val s = g.depth
        // The opening track supplies rim height, not diameter. Only the compact
        // basket has the 0.8523 m rim. Other tracks can vary rim height independently.
        // Scale the horizontal path only, keeping each star and its glow legible.
        val footprint = if (kotlin.math.abs(rim-.8523f)<.005f) .75f else 1f
        for (i in 0 until count) {
            val ground = i<9
            val seed = ((i*37+17)%101)*.01f
            val bias = ((i*73+23)%97)/97f
            val start = if (ground) .116f*(i%5)/4f else .145f+(i-9)*.069f+.047f*bias
            val life = if (ground) .325f+.229f*seed else .463f+.274f*seed
            val u = (elapsed-start)/life
            if (u<=0f || u>=1f) continue
            val envelope = ease04(u/.16f)*ease04((1f-u)/.47f)*ease04((1.8f-elapsed)/.3f)
            val pulse = .5f+.5f*cos(12.56f*u+6.28f*bias)
            val shine = envelope*(.57f+.43f*pulse*pulse)
            if (shine<.055f) continue
            val drift = u*(2f-u)
            val radius = if (ground) .80f+(.15f+.14f*seed)*drift else .81f+.052f*bias+.058f*drift
            val h = if (ground) .032f+(.063f+.118f*bias)*4f*u*(1f-u)
                else rim+.018f+(.134f+.174f*seed)*drift-.051f*u*u
            val curl = (.025f+.031f*bias)*sin(4.5f*u+6.28f*seed)
            val px = x+footprint*(directionX[i]*radius-directionZ[i]*curl)
            val pz = z+footprint*(directionZ[i]*radius+directionX[i]*curl)
            // Only the glint axes turn to the viewer. The footprint does not rotate.
            g.origin(px,y+h,pz,c,s)
            val hero = i%3!=1
            val size = (.014f+.016f*bias)*shine*(if (hero) 1f else .73f)
            val tilt = .35f*sin(4.8f*u+i)+.42f*(seed-.5f)
            val hue = if (i%3==0) lemon else gold
            // Two intersecting solid octahedra give the long and short points of the star.
            g.gem(0f,0f,0f,.165f*size,size,hue,tilt,true)
            if (hero) g.gem(0f,0f,0f,.138f*size,.685f*size,gold,tilt+1.5707964f,true)
            val glow = (.046f+.029f*bias)*(.61f+.39f*shine)
            g.aura(0f,0f,0f,glow,honey,.22f*shine)
            if (hero) g.aura(0f,0f,0f,glow*.48f,lemon,.44f*shine)
        }
    }
}
