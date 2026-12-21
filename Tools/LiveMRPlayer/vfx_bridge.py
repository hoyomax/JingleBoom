"""
Plug-and-play Custom VFX & Hat-Count/Blessing Integration Bridge for the PC Real-Time GPU MR Player.
Mirrors `app/src/main/java/com/hoyomax/xmasspace/spatial/BlessingVfxBridge.kt` 1-to-1 so any custom
blessing VFX, particle emitter, or hat-count/blessing-text HUD overlay can be hot-loaded via:
    --vfx-mode builtin|hybrid|custom --vfx-plugin path/to/my_vfx_plugin.py

Plugin contract (module-level factory `create_vfx_plugin()` or class `VfxPlugin`):
    class MyCustomVfxPlugin:
        def on_attach(self, ctx, viewport_wh): ...
        def on_event(self, event_code: int, pose: dict, stats: BlessingStats): ...
        def update(self, sim_out, hat_skin_cache, hat_tips, dt: float, stats: BlessingStats): ...
        def build_star_verts(self) -> np.ndarray | None: ...   # optional (N, 10) additive vertices
        def render_overlay_bgr(self, frame_bgr, stats: BlessingStats): ...  # optional 2D/UI blessing HUD pass
        def close(self): ...
"""

import importlib.util
from pathlib import Path
import numpy as np

STYLE_COUNT = 9
HAT_COUNT = 6
OUT_HEADER_SIZE = 32
OUT_HAT_STRIDE = 96
OUT_EVENT = 15
OUT_EVENT_HAT = 16
OUT_REPLENISH_HAT = 17
OUT_HAT_STYLE_BASE = 656
EVT_LANDED = 4

SHORT_STYLE_NAMES_ZH = [
    "圣诞", "福神", "地精", "虎头", "牛仔", "锦鲤", "星愿", "柿子", "财神"
]

BLESSING_PHRASES_ZH = [
    "圣诞快乐 · 喜乐常伴",
    "福星高照 · 鸿运当头",
    "奇遇不断 · 惊喜连连",
    "虎虎生威 · 岁岁平安",
    "马到成功 · 好运相随",
    "锦鲤附体 · 好运连连",
    "心想事成 · 星愿成真",
    "事事如意 · 万事顺心",
    "财源广进 · 八方来财",
]


class BlessingStats:
    """Real-time hat count statistics & per-style auspicious blessing phrases (mirrors BlessingStatsTracker.kt)."""

    def __init__(self):
        self.worn_by_style = [0] * STYLE_COUNT
        self.blessed_by_style = [0] * STYLE_COUNT
        self.total_worn_now = 0
        self.total_blessed_ever = 0
        self.last_blessed_style = -1
        self.last_blessing_phrase = "捏起祝福帽送给身边的人吧"
        self._cached_summary = "等待送出第一顶祝福帽"
        self._dirty = False

    def reset(self):
        self.worn_by_style = [0] * STYLE_COUNT
        self.blessed_by_style = [0] * STYLE_COUNT
        self.total_worn_now = 0
        self.total_blessed_ever = 0
        self.last_blessed_style = -1
        self.last_blessing_phrase = "捏起祝福帽送给身边的人吧"
        self._cached_summary = "等待送出第一顶祝福帽"
        self._dirty = False

    @property
    def compact_summary_zh(self) -> str:
        if self._dirty:
            if self.total_blessed_ever <= 0:
                self._cached_summary = "等待送出第一顶祝福帽"
            else:
                parts = []
                for s in range(STYLE_COUNT):
                    c = self.blessed_by_style[s]
                    if c > 0:
                        parts.append(f"{SHORT_STYLE_NAMES_ZH[s]}×{c}")
                        if len(parts) >= 4:
                            break
                tail = (" · " + " ".join(parts)) if parts else ""
                self._cached_summary = f"已送出 {self.total_blessed_ever} 顶{tail}"
            self._dirty = False
        return self._cached_summary

    def update_from_sim(self, sim_out: np.ndarray):
        for s in range(STYLE_COUNT):
            self.worn_by_style[s] = 0
        worn_sum = 0
        for hi in range(HAT_COUNT):
            hb = OUT_HEADER_SIZE + hi * OUT_HAT_STRIDE
            if sim_out[hb + 1] > 0.5 and int(round(sim_out[hb + 0])) == 3:
                st = max(0, min(STYLE_COUNT - 1, int(round(sim_out[OUT_HAT_STYLE_BASE + hi]))))
                self.worn_by_style[st] += 1
                worn_sum += 1
        self.total_worn_now = worn_sum

        evt = int(round(sim_out[OUT_EVENT]))
        evt_hat = int(round(sim_out[OUT_EVENT_HAT]))
        if evt == EVT_LANDED and 0 <= evt_hat < HAT_COUNT:
            st = max(0, min(STYLE_COUNT - 1, int(round(sim_out[OUT_HAT_STYLE_BASE + evt_hat]))))
            self.blessed_by_style[st] += 1
            self.total_blessed_ever += 1
            self.last_blessed_style = st
            self.last_blessing_phrase = BLESSING_PHRASES_ZH[st]
            self._dirty = True


class PCBlessingVfxHost:
    """Zero-overhead host for optional external Python VFX plugins + live BlessingStats."""

    def __init__(self, mode: str = "builtin", plugin_path: str | None = None):
        self.mode = mode if mode in ("builtin", "hybrid", "custom") else "builtin"
        self.stats = BlessingStats()
        self.plugins = []
        if plugin_path:
            self.load_plugin_file(Path(plugin_path))
            if self.mode == "builtin":
                self.mode = "hybrid"

    @property
    def builtin_enabled(self) -> bool:
        return self.mode != "custom"

    def load_plugin_file(self, path: Path):
        if not path.exists():
            raise FileNotFoundError(f"Custom VFX plugin not found: {path}")
        spec = importlib.util.spec_from_file_location(f"xmas_vfx_plugin_{path.stem}", str(path))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        if hasattr(mod, "create_vfx_plugin"):
            inst = mod.create_vfx_plugin()
        elif hasattr(mod, "VfxPlugin"):
            inst = mod.VfxPlugin()
        else:
            raise AttributeError(f"Plugin {path.name} must define create_vfx_plugin() or class VfxPlugin")
        self.plugins.append(inst)

    def attach(self, ctx, viewport_wh: tuple[int, int]):
        for p in self.plugins:
            if hasattr(p, "on_attach"):
                p.on_attach(ctx, viewport_wh)

    def step(self, sim_out: np.ndarray, hat_skin_cache: dict, hat_tips: list, dt: float):
        self.stats.update_from_sim(sim_out)
        if not self.plugins:
            return
        evt = int(round(sim_out[OUT_EVENT]))
        evt_slot = int(round(sim_out[OUT_EVENT_HAT]))
        if evt != 0:
            pose = self._build_pose(sim_out, hat_tips, evt_slot)
            for p in self.plugins:
                if hasattr(p, "on_event"):
                    p.on_event(evt, pose, self.stats)
        for p in self.plugins:
            if hasattr(p, "update"):
                p.update(sim_out, hat_skin_cache, hat_tips, dt, self.stats)

    def _build_pose(self, sim_out: np.ndarray, hat_tips: list, slot: int) -> dict:
        if 0 <= slot < HAT_COUNT:
            hb = OUT_HEADER_SIZE + slot * OUT_HAT_STRIDE
            return {
                "hat_index": slot,
                "style_id": int(round(sim_out[OUT_HAT_STYLE_BASE + slot])),
                "state": int(round(sim_out[hb + 0])),
                "target_index": int(round(sim_out[hb + 2])),
                "pos": sim_out[hb + 3 : hb + 6].copy(),
                "quat": sim_out[hb + 6 : hb + 10].copy(),
                "scale": float(sim_out[hb + 10]),
                "tip": hat_tips[slot].copy() if (hat_tips and hat_tips[slot] is not None) else None,
            }
        return {"hat_index": slot, "style_id": -1}

    def collect_star_verts(self) -> np.ndarray | None:
        if not self.plugins:
            return None
        chunks = []
        for p in self.plugins:
            if hasattr(p, "build_star_verts"):
                arr = p.build_star_verts()
                if arr is not None and len(arr) > 0:
                    chunks.append(arr)
        if not chunks:
            return None
        return chunks[0] if len(chunks) == 1 else np.vstack(chunks)

    def render_scene_gl(self, vp_m: np.ndarray, cam_pos: np.ndarray, clock: float):
        for p in self.plugins:
            if hasattr(p, "render_scene_gl"):
                p.render_scene_gl(vp_m, cam_pos, clock)

    def render_overlay_bgr(self, frame_bgr: np.ndarray):
        for p in self.plugins:
            if hasattr(p, "render_overlay_bgr"):
                p.render_overlay_bgr(frame_bgr, self.stats)

    def close(self):
        for p in self.plugins:
            if hasattr(p, "close"):
                p.close()
        self.plugins.clear()
