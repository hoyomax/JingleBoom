package com.hoyomax.xmasspace.spatial

/** Catalogue key -> flight palette. A single offline draw, stable across devices.
 * The animated wish uses the original catalogue key, independent of this palette.
 * Key 12 (snow) keeps its own non-wearable effect. */
internal fun giftEffect(key: Int): Int = when (key) {
    13 -> 2  // pig     • reindeer
    14 -> 11 // clock   • chimney
    15 -> 1  // coal    • snowman
    16 -> 6  // cookie  • beret
    17 -> 4  // turkey  • candy cane
    else -> key
}
