package com.hoyomax.xmasspace.spatial

import java.util.concurrent.ConcurrentLinkedQueue

/**
 * Unified Doubao (豆包) & PICO OS 6 Spatial AI voice/intent command router.
 * Handles natural Chinese/English voice phrases, Android Intents/Broadcasts,
 * and PICO Spatial SDK `AccessibilityComponent` / `setAccessibilityActions` triggers.
 */
sealed class DoubaoAction {
    data class RecolorGazedHat(val hatIndex: Int = -1) : DoubaoAction()
    data object RecallAllHats : DoubaoAction()
    data object DressAllInView : DoubaoAction()
    data class ThrowSnowball(val targetIndex: Int = -1) : DoubaoAction()
    data class SwitchVfxStyle(val styleIndex: Int = -1) : DoubaoAction()
    data class SetHatStyle(val styleArg: Int) : DoubaoAction()
}

data class DoubaoDispatch(
    val action: DoubaoAction,
    val utterance: String,
    val replyZh: String
)

object DoubaoCommandRouter {
    const val ACTION_DOUBAO_COMMAND = "com.hoyomax.xmasspace.DOUBAO_COMMAND"
    const val EXTRA_COMMAND = "command"
    const val EXTRA_UTTERANCE = "utterance"
    const val EXTRA_HAT_INDEX = "hat_index"

    private val queue = ConcurrentLinkedQueue<DoubaoDispatch>()

    fun parse(rawUtterance: String?, explicitHatIndex: Int = -1): DoubaoDispatch? {
        val text = rawUtterance?.trim().orEmpty()
        if (text.isEmpty()) return null
        val lower = text.lowercase()
        val clean = lower.replace("！", "").replace("!", "").replace("。", "").replace("，", "").replace(",", "").trim()

        // 1. Recall all hats: "帽子收回" / "收回帽子" / "全部收回" / "收回" / "收" / "收!"
        if (clean == "收" ||
            clean.contains("收回") ||
            clean.contains("召回") ||
            clean.contains("收帽") ||
            clean.contains("recall")
        ) {
            return DoubaoDispatch(
                action = DoubaoAction.RecallAllHats,
                utterance = text,
                replyZh = "豆包：全部圣诞帽已收回 ✨"
            )
        }

        // 2. Recolor eye-gazed hat: "帮我改个颜色" / "换个颜色" / "改色" / "换色" / "变色"
        if (clean.contains("颜色") ||
            clean.contains("改色") ||
            clean.contains("换色") ||
            clean.contains("变色") ||
            clean.contains("recolor") ||
            clean.contains("color")
        ) {
            return DoubaoDispatch(
                action = DoubaoAction.RecolorGazedHat(explicitHatIndex),
                utterance = text,
                replyZh = "豆包：已为注视的圣诞帽随机换色 ✨"
            )
        }

        // 3. Snowball throw: "丢雪球" / "扔雪球" / "砸雪球" / "打雪仗"
        if (clean.contains("雪球") || clean.contains("打雪仗") || clean.contains("snowball")) {
            return DoubaoDispatch(
                action = DoubaoAction.ThrowSnowball(),
                utterance = text,
                replyZh = "豆包：雪球已发射 ❄️"
            )
        }

        val winter = when {
            clean.startsWith("winter_") -> clean.removePrefix("winter_").toIntOrNull()?.minus(1) ?: -1
            clean.contains("温度计") || clean.contains("冰晶帽") -> 5
            clean.contains("弹簧帽") || clean.contains("礼盒帽") -> 7
            clean.contains("烟囱") -> 11
            clean.contains("麋鹿") -> 2
            else -> SimFrame.WINTER_NAMES.indexOfFirst { clean.contains(it) }
        }
        if (winter in 0 until SimFrame.WINTER_COUNT) {
            return DoubaoDispatch(DoubaoAction.SetHatStyle(SimFrame.WINTER_SINGLE + winter),
                text, "已换到${SimFrame.WINTER_NAMES[winter]}款")
        }

        // 4. Dress everyone in FOV: "全部戴上" / "都戴上" / "全员戴帽"
        if (clean.contains("全戴") || clean.contains("全部戴") || clean.contains("都戴") || clean.contains("dress all")) {
            return DoubaoDispatch(
                action = DoubaoAction.DressAllInView,
                utterance = text,
                replyZh = "豆包：视野内全员已戴上随机圣诞帽 🎅"
            )
        }

        // 5. Switch magic VFX style: fusion 1+2(0), classic(1), helix A2(2), nebula C4(3), or cycle(-1)
        if (clean.contains("融合") || clean.contains("叠加") || clean.contains("fusion")) {
            return DoubaoDispatch(DoubaoAction.SwitchVfxStyle(0), text, "豆包：已切换「1+2 极光星光融合」特效 ✨")
        }
        if (clean.contains("经典特效") || clean.contains("classic")) {
            return DoubaoDispatch(DoubaoAction.SwitchVfxStyle(1), text, "豆包：已切换「迪士尼经典星光」特效 ✨")
        }
        if (clean.contains("极光") || clean.contains("丝带") || clean.contains("helix")) {
            return DoubaoDispatch(DoubaoAction.SwitchVfxStyle(2), text, "豆包：已切换「极光流彩丝带 A2」特效 ✨")
        }
        if (clean.contains("星云") || clean.contains("彗星") || clean.contains("nebula")) {
            return DoubaoDispatch(DoubaoAction.SwitchVfxStyle(3), text, "豆包：已切换「星云鎏金彗尾 C4」特效 ✨")
        }
        if (clean.contains("特效") || clean.contains("vfx")) {
            return DoubaoDispatch(DoubaoAction.SwitchVfxStyle(-1), text, "豆包：已切换魔法星星特效 ✨")
        }

        // 6. Switch blessing hat style: 财神帽 / 福神帽 / 地精帽 / 虎头帽 / 牛仔帽 / 锦鲤帽 / 星愿帽 / 柿子帽 / 圣诞帽 / 随机祝福帽
        if (clean.contains("财神") || clean.contains("铜钱")) {
            return DoubaoDispatch(DoubaoAction.SetHatStyle(100 + SimFrame.STYLE_CAISHEN), text, "豆包：已切换「中式财神帽 · 双纯金铜钱」🧧")
        }
        if (clean.contains("福神")) {
            return DoubaoDispatch(DoubaoAction.SetHatStyle(100 + SimFrame.STYLE_FUSHEN), text, "豆包：已切换「中式福神帽」🏮")
        }
        if (clean.contains("地精") || clean.contains("goblin")) {
            return DoubaoDispatch(DoubaoAction.SetHatStyle(100 + SimFrame.STYLE_GOBLIN), text, "豆包：已切换「奇幻地精帽」🍀")
        }
        if (clean.contains("虎头") || clean.contains("老虎") || clean.contains("tiger")) {
            return DoubaoDispatch(DoubaoAction.SetHatStyle(100 + SimFrame.STYLE_TIGER), text, "豆包：已切换「中式虎头帽」🐯")
        }
        if (clean.contains("牛仔") || clean.contains("cowboy")) {
            return DoubaoDispatch(DoubaoAction.SetHatStyle(100 + SimFrame.STYLE_COWBOY), text, "豆包：已切换「幸运牛仔帽」🤠")
        }
        if (clean.contains("锦鲤") || clean.contains("koi")) {
            return DoubaoDispatch(DoubaoAction.SetHatStyle(100 + SimFrame.STYLE_KOI), text, "豆包：已切换「锦鲤附体帽」🎏")
        }
        if (clean.contains("星愿") || clean.contains("毛线帽") || clean.contains("星星帽")) {
            return DoubaoDispatch(DoubaoAction.SetHatStyle(100 + SimFrame.STYLE_STAR_BEANIE), text, "豆包：已切换「心想事成星愿帽 · 3D星光光环」⭐")
        }
        if (clean.contains("柿子") || clean.contains("柿柿如意") || clean.contains("福果")) {
            return DoubaoDispatch(DoubaoAction.SetHatStyle(100 + SimFrame.STYLE_PERSIMMON), text, "豆包：已切换「柿柿如意福果帽」🍊")
        }
        if (clean.contains("随机帽") || clean.contains("随机祝福") || clean.contains("换个帽")) {
            return DoubaoDispatch(DoubaoAction.SetHatStyle(-1), text, "豆包：已切换「全9款祝福帽随机轮换」🎁")
        }
        if ((clean.contains("换") || clean.contains("切")) && clean.contains("圣诞帽")) {
            return DoubaoDispatch(DoubaoAction.SetHatStyle(100 + SimFrame.STYLE_SANTA), text, "豆包：已切换「经典圣诞帽」🎅")
        }

        return null
    }

    fun enqueueUtterance(utterance: String?, explicitHatIndex: Int = -1): Boolean {
        val dispatch = parse(utterance, explicitHatIndex) ?: return false
        queue.offer(dispatch)
        return true
    }

    fun enqueueAction(action: DoubaoAction, utterance: String, replyZh: String) {
        queue.offer(DoubaoDispatch(action, utterance, replyZh))
    }

    fun poll(): DoubaoDispatch? = queue.poll()

    fun clear() {
        queue.clear()
    }
}
