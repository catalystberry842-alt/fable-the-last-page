"""
Painterly Studio Ghibli 2D Anime Rendering Engine (Python wrapper around libgouache.so).
Handles cold-pressed watercolor paper grain, directional gouache brushwork,
hand-inked variable-width G-pen curves, traditional flat cel shading with clip masks,
volumetric light shafts, dust motes, and 35mm theatrical satuei compositing.
"""
import ctypes
import math
import os
import numpy as np
from PIL import Image

_LIB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "libgouache.so")
_lib = ctypes.CDLL(_LIB_PATH)

_c_f_p = ctypes.POINTER(ctypes.c_float)

_lib.init_paper_grain.argtypes = [_c_f_p, ctypes.c_int, ctypes.c_int, ctypes.c_uint32]

_lib.paint_gouache_dab.argtypes = [
    _c_f_p, _c_f_p, ctypes.c_int, ctypes.c_int,
    ctypes.c_float, ctypes.c_float, ctypes.c_float, ctypes.c_float, ctypes.c_float,
    ctypes.c_float, ctypes.c_float, ctypes.c_float, ctypes.c_float,
    ctypes.c_float, ctypes.c_float, ctypes.c_float, ctypes.c_uint32
]

_lib.paint_gouache_stroke.argtypes = [
    _c_f_p, _c_f_p, ctypes.c_int, ctypes.c_int,
    _c_f_p, _c_f_p, _c_f_p, ctypes.c_int,
    ctypes.c_float, ctypes.c_float, ctypes.c_float, ctypes.c_float,
    ctypes.c_float, ctypes.c_float, ctypes.c_float, ctypes.c_uint32
]

_lib.paint_gouache_polygon.argtypes = [
    _c_f_p, _c_f_p, ctypes.c_int, ctypes.c_int,
    _c_f_p, _c_f_p, ctypes.c_int,
    ctypes.c_float, ctypes.c_float, ctypes.c_float,
    ctypes.c_float, ctypes.c_float, ctypes.c_float,
    ctypes.c_float, ctypes.c_float, ctypes.c_float, ctypes.c_float,
    ctypes.c_uint32
]

_lib.paint_cel_polygon.argtypes = [
    _c_f_p, _c_f_p, _c_f_p, _c_f_p, ctypes.c_int, ctypes.c_int,
    _c_f_p, _c_f_p, ctypes.c_int,
    ctypes.c_float, ctypes.c_float, ctypes.c_float, ctypes.c_float
]

_lib.ink_polyline.argtypes = [
    _c_f_p, _c_f_p, _c_f_p, ctypes.c_int, ctypes.c_int,
    _c_f_p, _c_f_p, _c_f_p, ctypes.c_int,
    ctypes.c_float, ctypes.c_float, ctypes.c_float, ctypes.c_float,
    ctypes.c_float, ctypes.c_uint32
]

_lib.paint_pine_cluster.argtypes = [
    _c_f_p, _c_f_p, ctypes.c_int, ctypes.c_int,
    ctypes.c_float, ctypes.c_float, ctypes.c_float, ctypes.c_float,
    ctypes.c_float, ctypes.c_float, ctypes.c_float,
    ctypes.c_float, ctypes.c_float, ctypes.c_float,
    ctypes.c_float, ctypes.c_float, ctypes.c_float,
    ctypes.c_float, ctypes.c_float, ctypes.c_uint32
]

_lib.paint_gouache_cloud.argtypes = [
    _c_f_p, _c_f_p, ctypes.c_int, ctypes.c_int,
    ctypes.c_float, ctypes.c_float, ctypes.c_float, ctypes.c_float,
    ctypes.c_float, ctypes.c_float, ctypes.c_float,
    ctypes.c_float, ctypes.c_float, ctypes.c_float,
    ctypes.c_float, ctypes.c_float, ctypes.c_float,
    ctypes.c_float, ctypes.c_float, ctypes.c_float, ctypes.c_uint32
]

_lib.add_radial_glow.argtypes = [
    _c_f_p, ctypes.c_int, ctypes.c_int,
    ctypes.c_float, ctypes.c_float, ctypes.c_float,
    ctypes.c_float, ctypes.c_float, ctypes.c_float,
    ctypes.c_float, ctypes.c_float
]

_lib.apply_satuei_finish.argtypes = [
    _c_f_p, _c_f_p, ctypes.c_int, ctypes.c_int,
    ctypes.c_float, ctypes.c_float, ctypes.c_float, ctypes.c_float,
    ctypes.c_float, ctypes.c_uint32
]

# Standard theatrical anime dimensions: 1.86:1 (Studio Ghibli theatrical widescreen)
W_FILM = 1280
H_FILM = 688
FPS = 24

# Classic Studio Ghibli warm sepia-umber ink (never harsh digital #000000)
INK_SEPIA = (0.16, 0.11, 0.09)
INK_COOL = (0.11, 0.11, 0.17)
INK_WARM = (0.21, 0.13, 0.09)


def hex_rgb(h):
    h = h.lstrip("#")
    return (int(h[0:2], 16) / 255.0, int(h[2:4], 16) / 255.0, int(h[4:6], 16) / 255.0)


def lerp(a, b, t):
    return a + (b - a) * t


def lerp_rgb(c0, c1, t):
    t = max(0.0, min(1.0, t))
    return (c0[0] + (c1[0] - c0[0]) * t,
            c0[1] + (c1[1] - c0[1]) * t,
            c0[2] + (c1[2] - c0[2]) * t)


def smoothstep(e0, e1, x):
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0 + 1e-9)))
    return t * t * (3.0 - 2.0 * t)


def ease_in_out(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


def ease_out_cubic(t):
    t = max(0.0, min(1.0, t))
    return 1.0 - (1.0 - t) ** 3


def ease_in_cubic(t):
    t = max(0.0, min(1.0, t))
    return t ** 3


def catmull_rom(pts, samples_per_seg=10, closed=False):
    """Smooth Catmull-Rom spline through 2D control points."""
    pts = [tuple(p) for p in pts]
    n = len(pts)
    if n < 2:
        return np.array(pts, dtype=np.float32)
    if n == 2:
        ts = np.linspace(0.0, 1.0, samples_per_seg + 1)
        return np.array([(lerp(pts[0][0], pts[1][0], t), lerp(pts[0][1], pts[1][1], t)) for t in ts], dtype=np.float32)

    out = []
    segs = n if closed else n - 1
    for i in range(segs):
        if closed:
            p0 = pts[(i - 1) % n]
            p1 = pts[i % n]
            p2 = pts[(i + 1) % n]
            p3 = pts[(i + 2) % n]
        else:
            p0 = pts[max(0, i - 1)]
            p1 = pts[i]
            p2 = pts[min(n - 1, i + 1)]
            p3 = pts[min(n - 1, i + 2)]
        count = samples_per_seg if (i < segs - 1 or closed) else samples_per_seg + 1
        for k in range(count):
            t = k / float(samples_per_seg)
            t2 = t * t
            t3 = t2 * t
            x = 0.5 * ((2 * p1[0]) + (-p0[0] + p2[0]) * t +
                       (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2 +
                       (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3)
            y = 0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * t +
                       (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2 +
                       (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3)
            out.append((x, y))
    return np.array(out, dtype=np.float32)


def wobble_points(pts, amp=0.6, freq=0.18, seed=101, closed=False):
    """Add subtle organic hand-drafted tremor to polyline points (avoids stiff computer geometry)."""
    pts = np.asarray(pts, dtype=np.float32)
    n = len(pts)
    if n < 2 or amp <= 0.0:
        return pts.copy()
    rng = np.random.default_rng(seed)
    phase1 = rng.uniform(0, 6.283)
    phase2 = rng.uniform(0, 6.283)
    out = pts.copy()
    for i in range(n):
        if not closed and (i == 0 or i == n - 1):
            continue
        p_prev = pts[(i - 1) % n]
        p_next = pts[(i + 1) % n]
        dx = p_next[0] - p_prev[0]
        dy = p_next[1] - p_prev[1]
        ln = math.hypot(dx, dy) + 1e-6
        nx, ny = -dy / ln, dx / ln
        w = (math.sin(i * freq + phase1) * 0.65 + math.sin(i * freq * 2.37 + phase2) * 0.35) * amp
        out[i, 0] += nx * w
        out[i, 1] += ny * w
    return out


_GRAIN_CACHE = {}


def get_paper_grain(w, h, seed=42):
    key = (w, h, seed)
    if key not in _GRAIN_CACHE:
        g = np.zeros((h, w), dtype=np.float32)
        _lib.init_paper_grain(g.ctypes.data_as(_c_f_p), w, h, seed)
        _GRAIN_CACHE[key] = g
    return _GRAIN_CACHE[key]


class Canvas:
    def __init__(self, w=W_FILM, h=H_FILM, grain_seed=42, base_rgb=None):
        self.w = int(w)
        self.h = int(h)
        if base_rgb is not None:
            self.img = np.ascontiguousarray(base_rgb.astype(np.float32))
        else:
            self.img = np.zeros((self.h, self.w, 3), dtype=np.float32)
        self.grain = get_paper_grain(self.w, self.h, grain_seed)

    def copy(self):
        c = Canvas(self.w, self.h, base_rgb=self.img.copy())
        c.grain = self.grain
        return c

    def _ptr(self):
        return self.img.ctypes.data_as(_c_f_p)

    def _gptr(self):
        return self.grain.ctypes.data_as(_c_f_p)

    def fill_sky_wash(self, stops, brush_strength=0.055, seed=101):
        """
        Painterly Studio Ghibli watercolor/gouache sky wash with subtle horizontal
        wet-on-wet atmospheric banding and paper tooth absorption.
        stops: list of (y_frac 0..1, (r, g, b))
        """
        ys = np.linspace(0.0, 1.0, self.h, dtype=np.float32)
        sky = np.zeros((self.h, 3), dtype=np.float32)
        for ch in range(3):
            xp = [s[0] for s in stops]
            fp = [s[1][ch] for s in stops]
            sky[:, ch] = np.interp(ys, xp, fp)
        self.img[:] = sky[:, None, :]

        # Subtle watercolor paper granulation + gentle horizontal brush sweep variation
        rng = np.random.default_rng(seed)
        xx = np.linspace(0, 1, self.w, dtype=np.float32)[None, :]
        yy = np.linspace(0, 1, self.h, dtype=np.float32)[:, None]
        wave = (np.sin(yy * 28.0 + xx * 3.2 + rng.uniform(0, 6.28)) * 0.5 +
                np.sin(yy * 67.0 - xx * 5.7 + rng.uniform(0, 6.28)) * 0.3 +
                np.cos(xx * 9.5 + yy * 14.0) * 0.2)
        mod = 1.0 + (self.grain - 0.5) * (brush_strength * 1.6) + wave * (brush_strength * 0.55)
        self.img = np.clip(self.img * mod[:, :, None], 0.0, 1.0).astype(np.float32)

        # Lay soft translucent horizontal gouache sky brushstrokes
        for i in range(65):
            y_f = rng.uniform(0.03, 0.94)
            x = rng.uniform(-60, self.w + 60)
            y = y_f * self.h
            rx = rng.uniform(70, 230)
            ry = rng.uniform(10, 34)
            col = [float(np.interp(y_f, [s[0] for s in stops], [s[1][ch] for s in stops])) for ch in range(3)]
            shift = rng.uniform(-0.04, 0.05)
            col = tuple(max(0.0, min(1.0, c + shift)) for c in col)
            self.gouache_dab(x, y, rx, ry, rng.uniform(-0.08, 0.08), col, alpha=rng.uniform(0.09, 0.22),
                             bristle=0.65, edge_pool=0.12, dryness=0.22, seed=seed + i * 23)

    def gouache_dab(self, cx, cy, rx, ry, angle, rgb, alpha=0.85,
                    bristle=0.6, edge_pool=0.18, dryness=0.1, seed=1):
        _lib.paint_gouache_dab(
            self._ptr(), self._gptr(), self.w, self.h,
            float(cx), float(cy), float(rx), float(ry), float(angle),
            float(rgb[0]), float(rgb[1]), float(rgb[2]), float(alpha),
            float(bristle), float(edge_pool), float(dryness), int(seed) & 0xFFFFFFFF
        )

    def gouache_stroke(self, pts, radii, rgb, alpha=0.85,
                       bristle=0.65, edge_pool=0.15, dryness=0.12, seed=1):
        pts = np.asarray(pts, dtype=np.float32)
        if len(pts) < 2:
            return
        xs = np.ascontiguousarray(pts[:, 0], dtype=np.float32)
        ys = np.ascontiguousarray(pts[:, 1], dtype=np.float32)
        if np.isscalar(radii):
            rs = np.full(len(pts), float(radii), dtype=np.float32)
        else:
            rs = np.ascontiguousarray(radii, dtype=np.float32)
        _lib.paint_gouache_stroke(
            self._ptr(), self._gptr(), self.w, self.h,
            xs.ctypes.data_as(_c_f_p), ys.ctypes.data_as(_c_f_p), rs.ctypes.data_as(_c_f_p),
            len(pts), float(rgb[0]), float(rgb[1]), float(rgb[2]), float(alpha),
            float(bristle), float(edge_pool), float(dryness), int(seed) & 0xFFFFFFFF
        )

    def gouache_poly(self, pts, rgb_top, rgb_bot=None, alpha=1.0,
                     brush_angle=0.0, mottle=0.18, bristle_scale=1.0, seed=1):
        pts = np.asarray(pts, dtype=np.float32)
        if len(pts) < 3:
            return
        if rgb_bot is None:
            rgb_bot = rgb_top
        xs = np.ascontiguousarray(pts[:, 0], dtype=np.float32)
        ys = np.ascontiguousarray(pts[:, 1], dtype=np.float32)
        _lib.paint_gouache_polygon(
            self._ptr(), self._gptr(), self.w, self.h,
            xs.ctypes.data_as(_c_f_p), ys.ctypes.data_as(_c_f_p), len(pts),
            float(rgb_top[0]), float(rgb_top[1]), float(rgb_top[2]),
            float(rgb_bot[0]), float(rgb_bot[1]), float(rgb_bot[2]),
            float(alpha), float(brush_angle), float(mottle), float(bristle_scale),
            int(seed) & 0xFFFFFFFF
        )

    def cel_poly(self, pts, rgb, alpha=1.0, mask_out=None, clip_mask=None):
        pts = np.asarray(pts, dtype=np.float32)
        if len(pts) < 3:
            return
        xs = np.ascontiguousarray(pts[:, 0], dtype=np.float32)
        ys = np.ascontiguousarray(pts[:, 1], dtype=np.float32)
        mp = mask_out.ctypes.data_as(_c_f_p) if mask_out is not None else ctypes.cast(0, _c_f_p)
        cp = clip_mask.ctypes.data_as(_c_f_p) if clip_mask is not None else ctypes.cast(0, _c_f_p)
        _lib.paint_cel_polygon(
            self._ptr(), mp, cp, self._gptr(), self.w, self.h,
            xs.ctypes.data_as(_c_f_p), ys.ctypes.data_as(_c_f_p), len(pts),
            float(rgb[0]), float(rgb[1]), float(rgb[2]), float(alpha)
        )

    def ink_curve(self, pts, width=1.4, rgb=INK_SEPIA, alpha=0.92,
                  taper_start=True, taper_end=True, closed=False,
                  samples_per_seg=8, wobble=0.35, softness=0.45,
                  mask_out=None, seed=7, widths_override=None):
        """Draw hand-inked variable-pressure G-pen anime line art."""
        curve = catmull_rom(pts, samples_per_seg=samples_per_seg, closed=closed)
        if closed and len(curve) > 2:
            curve = np.vstack([curve, curve[0:1]])
        if wobble > 0.0:
            curve = wobble_points(curve, amp=wobble, freq=0.22, seed=seed, closed=closed)
        n = len(curve)
        if n < 2:
            return
        if widths_override is not None:
            rs = np.ascontiguousarray(widths_override, dtype=np.float32)
        else:
            ts = np.linspace(0.0, 1.0, n, dtype=np.float32)
            # Natural G-pen pressure swell + subtle hand rhythm
            press = 0.86 + 0.24 * np.sin(ts * math.pi * 1.0) + 0.08 * np.sin(ts * 11.3 + seed)
            if taper_start and not closed:
                press *= np.clip(ts / 0.14, 0.25, 1.0)
            if taper_end and not closed:
                press *= np.clip((1.0 - ts) / 0.14, 0.25, 1.0)
            rs = np.ascontiguousarray(press * float(width) * 0.5, dtype=np.float32)
        xs = np.ascontiguousarray(curve[:, 0], dtype=np.float32)
        ys = np.ascontiguousarray(curve[:, 1], dtype=np.float32)
        mp = mask_out.ctypes.data_as(_c_f_p) if mask_out is not None else ctypes.cast(0, _c_f_p)
        _lib.ink_polyline(
            self._ptr(), mp, self._gptr(), self.w, self.h,
            xs.ctypes.data_as(_c_f_p), ys.ctypes.data_as(_c_f_p), rs.ctypes.data_as(_c_f_p),
            n, float(rgb[0]), float(rgb[1]), float(rgb[2]), float(alpha),
            float(softness), int(seed) & 0xFFFFFFFF
        )

    def ink_line(self, p0, p1, width=1.2, rgb=INK_SEPIA, alpha=0.88, wobble=0.35, seed=7, mask_out=None):
        mid = ((p0[0] + p1[0]) * 0.5, (p0[1] + p1[1]) * 0.5)
        self.ink_curve([p0, mid, p1], width=width, rgb=rgb, alpha=alpha,
                       samples_per_seg=4, wobble=wobble, seed=seed, mask_out=mask_out)

    def ink_polygon(self, pts, width=1.3, rgb=INK_SEPIA, alpha=0.85,
                    closed=True, wobble=0.32, seed=7, mask_out=None):
        """Hand-inked polygon with crisp corners (zero Catmull-Rom overshoot!) and organic hand-drafted edge tremor."""
        n = len(pts)
        if n < 2:
            return
        segs = n if closed else n - 1
        for i in range(segs):
            p0 = pts[i]
            p1 = pts[(i + 1) % n]
            dx, dy = p1[0] - p0[0], p1[1] - p0[1]
            ln = math.hypot(dx, dy)
            if ln < 1e-3:
                continue
            steps = max(3, min(14, int(ln / 18.0) + 2))
            ts = np.linspace(0.0, 1.0, steps, dtype=np.float32)
            edge = np.column_stack([p0[0] + dx * ts, p0[1] + dy * ts]).astype(np.float32)
            if wobble > 0.0 and steps > 2:
                edge = wobble_points(edge, amp=wobble, freq=0.45, seed=seed + i * 31, closed=False)
            # Subtle hand-inked pressure variation along edge (firm at corners, slight natural breath mid-edge)
            press = 0.88 + 0.18 * np.sin(ts * math.pi)
            rs = np.ascontiguousarray(press * float(width) * 0.5, dtype=np.float32)
            xs = np.ascontiguousarray(edge[:, 0], dtype=np.float32)
            ys = np.ascontiguousarray(edge[:, 1], dtype=np.float32)
            mp = mask_out.ctypes.data_as(_c_f_p) if mask_out is not None else ctypes.cast(0, _c_f_p)
            _lib.ink_polyline(
                self._ptr(), mp, self._gptr(), self.w, self.h,
                xs.ctypes.data_as(_c_f_p), ys.ctypes.data_as(_c_f_p), rs.ctypes.data_as(_c_f_p),
                len(edge), float(rgb[0]), float(rgb[1]), float(rgb[2]), float(alpha),
                0.42, int(seed + i * 19) & 0xFFFFFFFF
            )

    def pine_cluster(self, cx, cy, rx, ry, c_dark, c_mid, c_hi, rim_dir=(0.6, -0.8), seed=1):
        _lib.paint_pine_cluster(
            self._ptr(), self._gptr(), self.w, self.h,
            float(cx), float(cy), float(rx), float(ry),
            float(c_dark[0]), float(c_dark[1]), float(c_dark[2]),
            float(c_mid[0]), float(c_mid[1]), float(c_mid[2]),
            float(c_hi[0]), float(c_hi[1]), float(c_hi[2]),
            float(rim_dir[0]), float(rim_dir[1]), int(seed) & 0xFFFFFFFF
        )

    def cloud(self, cx, cy, rx, ry, c_sh, c_mid, c_hi, sun_dir=(0.4, -0.8), alpha=0.92, seed=1):
        _lib.paint_gouache_cloud(
            self._ptr(), self._gptr(), self.w, self.h,
            float(cx), float(cy), float(rx), float(ry),
            float(c_sh[0]), float(c_sh[1]), float(c_sh[2]),
            float(c_mid[0]), float(c_mid[1]), float(c_mid[2]),
            float(c_hi[0]), float(c_hi[1]), float(c_hi[2]),
            float(sun_dir[0]), float(sun_dir[1]), float(alpha), int(seed) & 0xFFFFFFFF
        )

    def add_glow(self, cx, cy, radius, rgb, intensity=0.5, power=2.0):
        _lib.add_radial_glow(
            self._ptr(), self.w, self.h,
            float(cx), float(cy), float(radius),
            float(rgb[0]), float(rgb[1]), float(rgb[2]),
            float(intensity), float(power)
        )

    def add_light_beam(self, x_top, y_top, w_top, x_bot, y_bot, w_bot, rgb, intensity=0.28, seed=11):
        """Volumetric diagonal shaft of moonlight or golden sunrise with subtle streaky rays."""
        yy, xx = np.mgrid[0:self.h, 0:self.w].astype(np.float32)
        t_y = np.clip((yy - y_top) / (y_bot - y_top + 1e-6), 0.0, 1.0)
        in_y = (yy >= y_top) & (yy <= y_bot)
        cx = x_top + (x_bot - x_top) * t_y
        hw = 0.5 * (w_top + (w_bot - w_top) * t_y)
        u = (xx - cx) / (hw + 1e-6)
        # Soft cross-beam profile + subtle volumetric rays
        profile = np.clip(1.0 - u * u, 0.0, 1.0) ** 1.65
        rays = 0.78 + 0.22 * np.sin(u * 14.0 + seed) * np.cos(u * 6.5 - seed * 0.7)
        fade_v = np.clip(1.0 - t_y * 0.52, 0.15, 1.0) * np.clip(t_y * 8.0, 0.0, 1.0)
        mask = np.where(in_y, profile * rays * fade_v * intensity, 0.0)
        col = np.array(rgb, dtype=np.float32)[None, None, :]
        # Soft screen-like light addition
        self.img = np.clip(self.img + col * mask[:, :, None] * (1.0 - self.img * 0.35), 0.0, 1.0).astype(np.float32)

    def add_dust_motes(self, n_motes, time_s, region, rgb=(0.88, 0.93, 1.0),
                       beam_fn=None, intensity=0.65, seed=77, drift_y=6.0):
        """Drifting delicate dust motes illuminated softly when inside a light shaft."""
        rng = np.random.default_rng(seed)
        x0, y0, x1, y1 = region
        for i in range(n_motes):
            bx = rng.uniform(x0, x1)
            by = rng.uniform(y0, y1)
            sp = rng.uniform(0.35, 1.1)
            ph = rng.uniform(0, 6.283)
            rad = rng.uniform(1.1, 2.8)
            x = bx + math.sin(time_s * sp + ph) * rng.uniform(5, 16)
            y = by + (time_s * drift_y * sp + math.cos(time_s * sp * 0.7 + ph) * 5.0)
            y = y0 + ((y - y0) % (y1 - y0))
            if x < -5 or x > self.w + 5 or y < -5 or y > self.h + 5:
                continue
            b_mult = beam_fn(x, y) if beam_fn else 1.0
            if b_mult <= 0.05:
                continue
            twinkle = 0.65 + 0.35 * math.sin(time_s * 2.4 + ph * 2.0)
            self.add_glow(x, y, rad * 2.4, rgb, intensity=intensity * b_mult * twinkle, power=2.2)

    def satuei(self, bloom_thresh=0.68, bloom_strength=0.35, grain_amt=0.022,
               vignette_amt=0.22, warm_shift=0.0, frame_idx=0):
        _lib.apply_satuei_finish(
            self._ptr(), self._gptr(), self.w, self.h,
            float(bloom_thresh), float(bloom_strength),
            float(grain_amt), float(vignette_amt),
            float(warm_shift), int((frame_idx + 1) * 2654435761) & 0xFFFFFFFF
        )

    def fade(self, alpha_black):
        """Multiply image by (1 - alpha_black) for cinema fade from/to black."""
        f = max(0.0, min(1.0, 1.0 - alpha_black))
        self.img *= f

    def to_uint8(self):
        return np.clip(self.img * 255.0 + 0.5, 0, 255).astype(np.uint8)

    def save_png(self, path):
        Image.fromarray(self.to_uint8()).save(path)


def draw_cel_layer(w, h, draw_fn, grain_seed=42):
    """
    Helper to draw a character/object on a clean RGBA cel layer (with alpha mask)
    so it can be color-graded to match scene lighting (moonlight / lantern / sunrise)
    and composited cleanly onto any painted background!
    """
    c = Canvas(w, h, grain_seed=grain_seed)
    mask = np.zeros((h, w), dtype=np.float32)
    draw_fn(c, mask)
    return c.img, mask


def composite_cel(bg_canvas, cel_rgb, cel_mask,
                  tint=(1.0, 1.0, 1.0), rim_rgb=None, rim_dir=(1.0, -0.5),
                  rim_strength=0.0, shadow_offset=None, shadow_alpha=0.0):
    """Composite a hand-inked cel layer onto a painted background with theatrical anime color styling."""
    h, w = bg_canvas.h, bg_canvas.w
    a = np.clip(cel_mask, 0.0, 1.0)
    rgb = cel_rgb.copy()

    # Apply scene lighting color styling (iro-shitei)
    rgb[:, :, 0] *= tint[0]
    rgb[:, :, 1] *= tint[1]
    rgb[:, :, 2] *= tint[2]

    # Optional directional rim-light pass (computed from silhouette alpha gradient!)
    if rim_rgb is not None and rim_strength > 0.01:
        gy, gx = np.gradient(a)
        # Edge facing rim_dir gets crisp anime rim highlight!
        # Outward normal is (-gx, -gy)
        dot = (-gx * rim_dir[0] - gy * rim_dir[1])
        rim = np.clip(dot * 2.2, 0.0, 1.0) * (a > 0.35).astype(np.float32)
        # Keep rim inside silhouette near boundary
        rim = np.clip(rim * rim_strength, 0.0, 0.92)
        rc = np.array(rim_rgb, dtype=np.float32)[None, None, :]
        rgb = np.clip(rgb * (1.0 - rim[:, :, None] * 0.55) + rc * rim[:, :, None], 0.0, 1.0)

    # Optional soft contact shadow cast onto floor/surface
    if shadow_offset is not None and shadow_alpha > 0.01:
        dx, dy = int(shadow_offset[0]), int(shadow_offset[1])
        sh = np.roll(np.roll(a, dy, axis=0), dx, axis=1) * shadow_alpha
        bg_canvas.img *= (1.0 - sh[:, :, None])

    bg_canvas.img = np.clip(
        bg_canvas.img * (1.0 - a[:, :, None]) + rgb * a[:, :, None],
        0.0, 1.0
    ).astype(np.float32)
