package com.hoyomax.xmasspace.content

/** A two-second aggregate during ordinary play. Callback times exclude the
 * compositor and are not presented as GPU timings. No positions or images. */
internal class PlayCosts {
    private var first=0L
    private var frames=0
    private var spin=0
    private var hidden=0
    private var reused=0
    private var maxWorn=0
    private var late=0
    private var tracked=0
    private var age=0L
    private var update=0L
    private var longest=0L
    private var hands=0L
    private var deck=0L
    private var sim=0L
    private var render=0L
    private var volume=0L
    private var audio=0L

    fun frame(start:Long,dt:Float,read:Long,handDone:Long,deckStart:Long,deckDone:Long,
              renderStart:Long,renderDone:Long,end:Long,fx:Long,spinning:Boolean,off:Int,
              reusedHands:Boolean,worn:Int,sampleAge:Long):String? {
        if(first==0L || dt<=0f || dt>.38f) {
            first=start;frames=0;spin=0;hidden=0;reused=0;maxWorn=0;late=0;tracked=0;age=0
            update=0;longest=0;hands=0;deck=0;sim=0;render=0;volume=0;audio=0
        }
        frames++
        if(spinning)spin++
        if(reusedHands)reused++
        if(dt>.016667f)late++
        if(sampleAge in 0L..220L){tracked++;age+=sampleAge}
        hidden+=off
        maxWorn=maxOf(worn,maxWorn)
        update+=end-start;longest=maxOf(longest,end-start)
        hands+=handDone-read;deck+=deckDone-deckStart;sim+=renderStart-deckDone
        render+=renderDone-renderStart;volume+=fx;audio+=end-renderDone
        if(start-first<2_000_000_000L)return null
        first=0L
        return "PlayCost frames=$frames longGaps=$late spin=$spin hidden10="+(hidden*10/frames)+
            " handReuse=$reused wornMax=$maxWorn tracked=$tracked ageMs="+(if(tracked>0)age/tracked else -1L)+
            " updateUs="+(update/frames/1000)+" maxUs="+(longest/1000)+
            " handsUs="+(hands/frames/1000)+" deckUs="+(deck/frames/1000)+
            " simUs="+(sim/frames/1000)+" drawUs="+(render/frames/1000)+
            " fxUs="+(volume/frames/1000)+" mixUs="+(audio/frames/1000)
    }
}
