package com.hoyomax.xmasspace.spatial

/**
 * The drum's decal order differs from the native catalogue. Keep the selected item
 * through charging and ejection, even if the drum moves or a display slot is reused.
 * Only key is a native ID. Neither the control number nor ordinal is a model ID.
 */
internal enum class CatalogueItem(val key: Int, label: String) {
    SNOWMAN(1, "01_Snowman"),
    TREE(0, "02_Pine"),
    REINDEER(2, "03_Reindeer"),
    CLOCK(14, "04_Clock"),
    BERET(6, "05_Beret"),
    GINGERBREAD(3, "06_Gingerbread"),
    CANDY_CANE(4, "07_Peppermint"),
    ICE(5, "08_Ice"),
    SPRING_BOX(7, "09_Surprise"),
    APPLE(8, "10_Apple"),
    BAUBLE(9, "11_Bauble"),
    STOCKING(10, "12_Stocking"),
    CHIMNEY(11, "13_Chimney"),
    SNOWBALL(12, "14_Snowball"),
    PIG(13, "15_Pig"),
    COAL(15, "16_Coal"),
    COOKIE(16, "17_Cookie"),
    TURKEY(17, "18_Roast");

    val noelControl = "CTRL_Press_$label"
    val winter = key < SimFrame.WINTER_COUNT
    val slotCount get() = if (winter) SimFrame.HAT_COUNT else SimFrame.SNOWBALL_COUNT

    /** Slot is local to the item's display pool, before a prop becomes a worn hood. */
    fun bind(out: FloatArray, slot: Int) {
        require(slot in 0 until slotCount)
        val field = if (winter) SimFrame.OUT_WINTER_IDS else SimFrame.OUT_GESTURE_FLAGS
        val shift = if (winter) slot * 4 else 8 + slot * 3
        val mask = (if (winter) 15 else 7) shl shift
        val id = if (winter) key + 1 else key - SimFrame.WINTER_COUNT
        out[field] = ((out[field].toInt() and mask.inv()) or (id shl shift)).toFloat()
    }

    companion object {
        private val byKey = entries.sortedBy { it.key }
        private val byControl = entries.associateBy { it.noelControl }

        fun forKey(key: Int) = byKey[key]

        // An unknown or mismatched node must not dispense the item at the same index.
        fun fromNoelControl(name: String): CatalogueItem? = byControl[name]
    }
}
