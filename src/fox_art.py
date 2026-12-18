"""
Original Studio Ghibli-style Small Red Fox Character Rig & Cel Animator (v2 — Theatrical Grade).
Seamless open-joint anime anatomy, soulful 3/4 expressive close-up with lantern catchlights,
pointed red-fox ears, tapered G-pen sepia ink line art, and clean hard-edged cel shadows.
"""
import math
import numpy as np
from engine import (
    Canvas, catmull_rom, lerp, lerp_rgb, smoothstep, hex_rgb,
    INK_SEPIA, INK_COOL, INK_WARM
)


class FoxPalette:
    def __init__(self, fur, fur_sh, fur_hi, cream, cream_sh, dark, dark_sh,
                 ear_in, iris, iris_hi, nose, ink):
        self.fur = fur
        self.fur_sh = fur_sh
        self.fur_hi = fur_hi
        self.cream = cream
        self.cream_sh = cream_sh
        self.dark = dark
        self.dark_sh = dark_sh
        self.ear_in = ear_in
        self.iris = iris
        self.iris_hi = iris_hi
        self.nose = nose
        self.ink = ink


PALETTE_NEUTRAL = FoxPalette(
    fur=hex_rgb("#d6763f"),
    fur_sh=hex_rgb("#a5502b"),
    fur_hi=hex_rgb("#ef9e66"),
    cream=hex_rgb("#f5ecdb"),
    cream_sh=hex_rgb("#cfc1a9"),
    dark=hex_rgb("#3b2b25"),
    dark_sh=hex_rgb("#241916"),
    ear_in=hex_rgb("#e5c4ab"),
    iris=hex_rgb("#5e2d16"),
    iris_hi=hex_rgb("#cc7f38"),
    nose=hex_rgb("#291e1c"),
    ink=hex_rgb("#2d1e18"),
)

PALETTE_MOON_LANTERN = FoxPalette(
    fur=hex_rgb("#ba623a"),
    fur_sh=hex_rgb("#6e3b3f"),
    fur_hi=hex_rgb("#f5af5d"),
    cream=hex_rgb("#ece0ca"),
    cream_sh=hex_rgb("#9a92a5"),
    dark=hex_rgb("#302428"),
    dark_sh=hex_rgb("#1c161e"),
    ear_in=hex_rgb("#cfa898"),
    iris=hex_rgb("#512714"),
    iris_hi=hex_rgb("#df913c"),
    nose=hex_rgb("#241a1b"),
    ink=hex_rgb("#25191a"),
)

PALETTE_SUNRISE = FoxPalette(
    fur=hex_rgb("#de7d3d"),
    fur_sh=hex_rgb("#934935"),
    fur_hi=hex_rgb("#ffdb92"),
    cream=hex_rgb("#fcf2de"),
    cream_sh=hex_rgb("#d3b39c"),
    dark=hex_rgb("#3f2b26"),
    dark_sh=hex_rgb("#271a18"),
    ear_in=hex_rgb("#f0c8a8"),
    iris=hex_rgb("#633217"),
    iris_hi=hex_rgb("#eaa44a"),
    nose=hex_rgb("#2d1f1c"),
    ink=hex_rgb("#311d16"),
)


def _xf(pts, ox, oy, scale, ang=0.0, flip_x=False):
    out = []
    sx = -scale if flip_x else scale
    c, s = math.cos(ang), math.sin(ang)
    for x, y in pts:
        rx = x * sx
        ry = y * scale
        out.append((ox + rx * c - ry * s, oy + rx * s + ry * c))
    return out


def _sp(pts, samples=6, closed=True):
    return catmull_rom(pts, samples_per_seg=samples, closed=closed)


def _make_mask(w, h, poly):
    m = np.zeros((h, w), dtype=np.float32)
    tmp = Canvas(w, h)
    tmp.cel_poly(poly, (1.0, 1.0, 1.0), alpha=1.0, mask_out=m)
    return m


def draw_paper_lantern(canvas, mask, x, y, scale=1.0, tilt=0.0, flame_lean=0.0,
                       flicker=0.0, with_stick=True, seed=11):
    """Traditional Japanese hand-painted paper lantern (chochin) with bamboo rod & living flame."""
    s = scale
    if with_stick:
        stick = _xf([(-24, -24), (22, -28)], x, y, s, tilt * 0.3)
        canvas.ink_curve(stick, width=3.2 * s, rgb=hex_rgb("#4f3523"), alpha=0.98,
                         taper_start=False, taper_end=False, wobble=0.22, mask_out=mask, seed=seed)
        canvas.ink_curve(stick, width=1.1 * s, rgb=INK_SEPIA, alpha=0.8,
                         taper_start=False, taper_end=False, wobble=0.18, mask_out=mask, seed=seed + 1)
        top_cap = _xf([(0, -18)], x, y, s, tilt)[0]
        hang_pt = _xf([(0, -26)], x, y, s, tilt * 0.3)[0]
        canvas.ink_curve([hang_pt, top_cap], width=1.0 * s, rgb=INK_SEPIA, alpha=0.88,
                         wobble=0.12, mask_out=mask, seed=seed + 2)

    body_ctrl = [
        (-8, -17), (-15.5, -10), (-16.5, 0), (-14.5, 11), (-8, 17),
        (8, 17), (14.5, 11), (16.5, 0), (15.5, -10), (8, -17)
    ]
    body_poly = _sp(_xf(body_ctrl, x, y, s, tilt), samples=6, closed=True)
    lmask = _make_mask(canvas.w, canvas.h, body_poly)

    gb = 0.05 * flicker
    base_col = (min(1.0, 0.99 + gb), min(1.0, 0.86 + gb), 0.54)
    edge_sh = hex_rgb("#d49240")
    canvas.cel_poly(body_poly, base_col, alpha=0.99, mask_out=mask)
    canvas.cel_poly(_xf([(-20, -20), (20, -20), (20, -9), (-20, -9)], x, y, s, tilt),
                    edge_sh, alpha=0.38, clip_mask=lmask)
    canvas.cel_poly(_xf([(-20, 9), (20, 9), (20, 20), (-20, 20)], x, y, s, tilt),
                    edge_sh, alpha=0.44, clip_mask=lmask)

    # Inner candle flame silhouette glowing warmly through paper
    fx_off = flame_lean * 9.5
    flame_core = _sp(_xf([
        (fx_off * 0.15, 7), (fx_off * 0.45 - 4.8, 1.5),
        (fx_off * 1.05, -8.5 - flicker * 1.8), (fx_off * 0.45 + 4.8, 1.5)
    ], x, y, s, tilt), samples=5, closed=True)
    canvas.cel_poly(flame_core, (1.0, 0.98, 0.82), alpha=0.92, clip_mask=lmask)

    # Subtle bamboo ribs
    for ry in (-10.5, -4, 3, 10):
        rib = _xf([(-16, ry), (0, ry + 1.5), (16, ry)], x, y, s, tilt)
        canvas.ink_curve(rib, width=0.8 * s, rgb=hex_rgb("#8c5c2d"), alpha=0.52,
                         wobble=0.16, mask_out=mask, seed=seed + int(ry + 30))

    # Lacquered caps
    canvas.cel_poly(_xf([(-9, -19.5), (9, -19.5), (8.2, -15), (-8.2, -15)], x, y, s, tilt),
                    hex_rgb("#2d1f19"), alpha=1.0, mask_out=mask)
    canvas.cel_poly(_xf([(-9, 15), (9, 15), (8.2, 19.5), (-8.2, 19.5)], x, y, s, tilt),
                    hex_rgb("#2d1f19"), alpha=1.0, mask_out=mask)
    canvas.ink_curve(_xf(body_ctrl, x, y, s, tilt), width=1.45 * s, rgb=INK_SEPIA,
                     closed=True, samples_per_seg=6, wobble=0.2, mask_out=mask, seed=seed + 9)


def draw_fox_closeup(canvas, mask, cx, cy, scale=1.0,
                     ear_l_rot=0.0, ear_r_rot=0.0,
                     sniff_t=0.0, blink_t=0.0, fear_t=0.0,
                     look_x=0.0, look_y=0.0, lantern_flicker=0.0,
                     head_tilt=0.0, palette=PALETTE_MOON_LANTERN, seed=301):
    """
    Theatrical Studio Ghibli 3/4-angled close-up of our red fox (Shot 3 & Shot 5D).
    Asymmetric, organic fur locks, open-base swiveling pointed ears,
    soulful slightly angled Ghibli almond eyes with living warm lantern reflections,
    and sweeping shoulder silhouette flowing naturally into the frame.
    """
    s = scale
    pal = palette
    ang = head_tilt
    ox, oy = cx, cy

    # --- 1. SLENDER FOX SHOULDERS & NECK (delicate small-fox proportions, open off bottom edge) ---
    body_ctrl = [
        (-112, 250), (-100, 178), (-82, 126), (-58, 90), (-40, 66),
        (40, 62), (62, 88), (82, 134), (94, 192), (102, 255),
        (-112, 260)
    ]
    body_poly = _sp(_xf(body_ctrl, ox, oy, s, ang * 0.25), samples=6, closed=True)
    bmask = _make_mask(canvas.w, canvas.h, body_poly)
    canvas.cel_poly(body_poly, pal.fur, mask_out=mask)

    # Hard-edged cool shadow across far left back/shoulder
    bsh_poly = _sp(_xf([
        (-125, 260), (-106, 165), (-82, 108), (-44, 74),
        (-28, 128), (-46, 195), (-42, 265)
    ], ox, oy, s, ang * 0.25), samples=5, closed=True)
    canvas.cel_poly(bsh_poly, pal.fur_sh, alpha=0.92, clip_mask=bmask)

    # Fluffy organic cream chest ruff
    ruff_ctrl = [
        (-38, 72), (-46, 108), (-34, 128), (-40, 152), (-18, 174),
        (-8, 164), (8, 192), (24, 166), (40, 172), (48, 144),
        (58, 132), (56, 98), (44, 68), (0, 62)
    ]
    ruff_poly = _sp(_xf(ruff_ctrl, ox, oy, s, ang * 0.35), samples=5, closed=True)
    rmask = _make_mask(canvas.w, canvas.h, ruff_poly)
    canvas.cel_poly(ruff_poly, pal.cream, alpha=1.0, clip_mask=bmask)

    # Soft cast shadow from chin onto cream chest ruff
    chin_sh = _sp(_xf([
        (-48, 60), (54, 60), (42, 102), (10, 116), (-22, 114), (-46, 96)
    ], ox, oy, s, ang * 0.35), samples=5, closed=True)
    canvas.cel_poly(chin_sh, pal.cream_sh, alpha=0.78, clip_mask=rmask)

    # Warm amber lantern bounce along right edge of chest ruff
    ruff_hi = _sp(_xf([
        (30, 84), (60, 96), (64, 146), (36, 180), (20, 158), (30, 120)
    ], ox, oy, s, ang * 0.35), samples=5, closed=True)
    canvas.cel_poly(ruff_hi, pal.fur_hi, alpha=0.22 + 0.08 * lantern_flicker, clip_mask=rmask)

    # Shoulder & back ink outlines (open at bottom!)
    canvas.ink_curve(_xf([(-104, 218), (-94, 156), (-74, 110), (-48, 78)], ox, oy, s, ang * 0.25),
                     width=2.3 * s, rgb=pal.ink, mask_out=mask, seed=seed + 1)
    canvas.ink_curve(_xf([(48, 74), (70, 104), (84, 152), (94, 218)], ox, oy, s, ang * 0.25),
                     width=2.2 * s, rgb=pal.ink, mask_out=mask, seed=seed + 2)
    # Delicate internal chest-fur strokes
    canvas.ink_curve(_xf([(-36, 134), (-18, 170), (-8, 162), (8, 188), (23, 164), (38, 168)],
                         ox, oy, s, ang * 0.35),
                     width=1.4 * s, rgb=pal.ink, alpha=0.62, mask_out=mask, seed=seed + 3)

    # --- 2. POINTED SWIVELING FOX EARS (drawn BEFORE head fill so base merges seamlessly!) ---
    def _draw_ear(side, rot_swivel):
        # Slight 3/4 turn: left ear (-1) slightly further back/angled, right ear (+1) slightly closer!
        px = -56.0 if side < 0 else 50.0
        py = -50.0 + fear_t * 16.0
        pivot = _xf([(px, py)], ox, oy, s, ang)[0]
        base_ang = (side * (0.34 + fear_t * 0.68)) + rot_swivel * 0.58 + (-0.06 if side < 0 else 0.04)
        es = (0.94 if side < 0 else 1.03) * (1.0 - fear_t * 0.12)
        in_vis = max(0.18, 1.0 - abs(rot_swivel) * 0.8 - fear_t * 0.42)

        # Graceful curved triangular fox ear (wide base tapering to pointed dark tip!)
        ear_ctrl = [
            (side * -30, 22),
            (side * -34, -22 * es),
            (side * -18, -74 * es),
            (side * 4, -118 * es),    # crisp elegant pointed fox tip!
            (side * 24, -74 * es),
            (side * 34, -18 * es),
            (side * 26, 26),
        ]
        e_pts = _xf(ear_ctrl, pivot[0], pivot[1], s, ang + base_ang)
        e_poly = _sp(e_pts, samples=6, closed=True)
        emask = _make_mask(canvas.w, canvas.h, e_poly)

        canvas.cel_poly(e_poly, pal.fur_sh if side < 0 else pal.fur, mask_out=mask)
        # Rim highlight on inner-right edge of ear
        if side < 0:
            canvas.cel_poly(_sp(_xf([
                (4, -118 * es), (24, -72 * es), (32, -14 * es), (10, -18 * es), (6, -74 * es)
            ], pivot[0], pivot[1], s, ang + base_ang), samples=4, closed=True),
            pal.fur, alpha=0.95, clip_mask=emask)

        # Signature charcoal-brown pointed ear tip
        tip_poly = _sp(_xf([
            (side * -28, -62 * es), (side * -6, -126 * es),
            (side * 28, -124 * es), (side * 32, -56 * es),
            (side * 2, -72 * es)
        ], pivot[0], pivot[1], s, ang + base_ang), samples=4, closed=True)
        canvas.cel_poly(tip_poly, pal.dark, alpha=1.0, clip_mask=emask)

        # Soft recessed inner ear cavity
        sw = rot_swivel * 8.0
        in_ctrl = [
            (side * -13 * in_vis + sw, 14),
            (side * -15 * in_vis + sw, -26 * es),
            (side * 2 * in_vis + sw, -76 * es),
            (side * 16 * in_vis + sw, -32 * es),
            (side * 15 * in_vis + sw, 16),
        ]
        in_poly = _sp(_xf(in_ctrl, pivot[0], pivot[1], s, ang + base_ang), samples=5, closed=True)
        canvas.cel_poly(in_poly, pal.ear_in, alpha=0.95, clip_mask=emask)
        # Soft cel depth shadow inside ear hollow
        in_sh = _sp(_xf([
            (side * 2 * in_vis + sw, -78 * es),
            (side * 18 * in_vis + sw, -30 * es),
            (side * 16 * in_vis + sw, 16),
            (side * 4 * in_vis + sw, 12),
            (side * 4 * in_vis + sw, -40 * es)
        ], pivot[0], pivot[1], s, ang + base_ang), samples=4, closed=True)
        canvas.cel_poly(in_sh, pal.fur_sh, alpha=0.35, clip_mask=emask)

        # Sculpted soft cream inner-ear fur tuft lock (growing naturally from inner lower rim — NOT stripes!)
        tuft_poly = _sp(_xf([
            (side * -18 * in_vis + sw, 12),
            (side * -18 * in_vis + sw, -24 * es),
            (side * -2 * in_vis + sw, -18 * es),
            (side * -10 * in_vis + sw, -10 * es),
            (side * 4 * in_vis + sw, -2 * es),
            (side * -8 * in_vis + sw, 6),
            (side * 8 * in_vis + sw, 16),
        ], pivot[0], pivot[1], s, ang + base_ang), samples=4, closed=True)
        canvas.cel_poly(tuft_poly, pal.cream, alpha=0.94, clip_mask=emask)

        # OPEN-BASE ear ink outline (stops cleanly where ear meets head fur!)
        outer_rim = _xf([
            (side * -30, 8), (side * -34, -24 * es), (side * -18, -74 * es),
            (side * 4, -118 * es), (side * 24, -74 * es), (side * 33, -18 * es), (side * 25, 10)
        ], pivot[0], pivot[1], s, ang + base_ang)
        canvas.ink_curve(outer_rim, width=2.35 * s, rgb=pal.ink, closed=False,
                         taper_start=True, taper_end=True, samples_per_seg=6, wobble=0.28,
                         mask_out=mask, seed=seed + (10 if side < 0 else 15))

    _draw_ear(-1, ear_l_rot)
    _draw_ear(1, ear_r_rot)

    # --- 3. HEAD SILHOUETTE (subtle 3/4 turn: graceful fox cranium, lush swept cheek fur, tapered snout!) ---
    # Slight 3/4 horizontal shift of muzzle (+7 px to right) makes face come ALIVE!
    mx = 7.0
    head_ctrl = [
        (-4, -80), (-38, -75), (-68, -52), (-80, -18),
        (-98, 8), (-108, 22), (-92, 32), (-96, 44), (-70, 56),   # left swept cheek fur locks
        (-44, 72), (-16, 86), (mx, 90),
        (30, 84), (56, 70),
        (82, 52), (106, 38), (94, 28), (112, 16), (94, 0),       # right fuller cheek fur locks
        (78, -24), (64, -56), (34, -77)
    ]
    head_pts = _xf(head_ctrl, ox, oy, s, ang)
    head_poly = _sp(head_pts, samples=6, closed=True)
    hmask = _make_mask(canvas.w, canvas.h, head_poly)
    canvas.cel_poly(head_poly, pal.fur, mask_out=mask)

    # --- 4. CREAM CHEEK & MUZZLE MASK ---
    sniff_y = -sniff_t * 4.5
    cheek_ctrl = [
        (-110, 22), (-82, 14), (-52, 24), (-26, 36 + sniff_y * 0.4),
        (mx - 16, 46 + sniff_y), (mx, 48 + sniff_y), (mx + 20, 44 + sniff_y),
        (42, 32 + sniff_y * 0.4), (66, 20), (92, 12), (114, 18),
        (106, 44), (82, 60), (48, 80), (mx, 95), (-40, 82), (-74, 62), (-102, 46)
    ]
    cheek_poly = _sp(_xf(cheek_ctrl, ox, oy, s, ang), samples=5, closed=True)
    canvas.cel_poly(cheek_poly, pal.cream, alpha=1.0, clip_mask=hmask)

    # --- 5. SCULPTED HARD-EDGED ANIME CEL SHADOWS & WARM LANTERN RIM ---
    # Cool moonlit shadow along left brow & cheek (clean Ghibli shape, not a harsh cut!)
    brow_sh = _sp(_xf([
        (-102, -88), (2, -88), (-32, -52), (-58, -18), (-76, 12), (-114, 24), (-114, -44)
    ], ox, oy, s, ang), samples=5, closed=True)
    canvas.cel_poly(brow_sh, pal.fur_sh, alpha=0.72, clip_mask=hmask)

    # Soft shadow under left cheek & lower jaw
    jaw_sh = _sp(_xf([
        (-108, 36), (-68, 48), (-34, 68), (mx - 6, 82), (-46, 98), (-106, 70)
    ], ox, oy, s, ang), samples=5, closed=True)
    canvas.cel_poly(jaw_sh, pal.cream_sh, alpha=0.58, clip_mask=hmask)

    # Warm golden lantern bounce on right cheek, nose bridge, and right lower jaw!
    warm_cheek = _sp(_xf([
        (36, 10), (74, -2), (108, 8), (116, 26), (92, 56), (52, 76), (26, 68), (34, 38)
    ], ox, oy, s, ang), samples=5, closed=True)
    canvas.cel_poly(warm_cheek, pal.fur_hi, alpha=0.28 + 0.09 * lantern_flicker, clip_mask=hmask)

    bridge_hi = _sp(_xf([
        (mx - 4, 2), (mx + 14, -2), (mx + 18, 32 + sniff_y * 0.7),
        (mx + 4, 42 + sniff_y), (mx - 6, 30 + sniff_y * 0.7)
    ], ox, oy, s, ang), samples=5, closed=True)
    canvas.cel_poly(bridge_hi, pal.fur_hi, alpha=0.34 + 0.08 * lantern_flicker, clip_mask=hmask)

    # --- 6. SOULFUL STUDIO GHIBLI EYES (slightly tilted gentle almond, warm chestnut iris, living lantern spark!) ---
    def _draw_eye(side):
        # 3/4 eye placement: left eye slightly smaller & closer to outer edge, right eye fuller
        ex = (-37.0 if side < 0 else 44.0)
        ey = -4.0 + fear_t * 2.0
        ew = (21.5 if side < 0 else 23.0) + fear_t * 1.8
        open_h = max(0.0, 1.0 - smoothstep(0.0, 0.90, blink_t))
        eh = (18.8 + fear_t * 2.8) * open_h
        # Gentle fox-almond tilt (outer corner lifts very slightly)
        tilt_out = -4.2

        if open_h > 0.08:
            # Sclera: refined almond shape (NOT a bug-eyed circle!)
            sc_ctrl = [
                (ex - side * ew * 0.94, ey + 5.0),               # inner tear duct corner
                (ex - side * ew * 0.42, ey - eh * 0.96),         # upper inner arch
                (ex + side * ew * 0.42, ey - eh * 0.92 + tilt_out * 0.5),
                (ex + side * ew * 1.00, ey + tilt_out),          # graceful lifted outer corner
                (ex + side * ew * 0.52, ey + eh * 0.68),
                (ex - side * ew * 0.38, ey + eh * 0.72),
            ]
            s_poly = _sp(_xf(sc_ctrl, ox, oy, s, ang), samples=5, closed=True)
            emask = _make_mask(canvas.w, canvas.h, s_poly)
            canvas.cel_poly(s_poly, hex_rgb("#f7f1e5"), alpha=1.0)

            # Deep soulful chestnut-amber iris
            ix = ex + look_x * 5.5 + (1.5 if side < 0 else -1.5)
            iy = ey + look_y * 4.0 + 0.8
            irx = (13.2 if side < 0 else 14.0) - fear_t * 1.0
            iry = 14.6 - fear_t * 0.8
            iris_pts = [(ix + math.cos(a) * irx, iy + math.sin(a) * iry) for a in np.linspace(0, 2 * math.pi, 14, endpoint=False)]
            canvas.cel_poly(_sp(_xf(iris_pts, ox, oy, s, ang), samples=4, closed=True),
                            pal.iris, alpha=1.0, clip_mask=emask)

            # Warm golden-amber lower iris luminosity (classic Ghibli eye glow!)
            cres = [
                (ix - irx * 0.72, iy + iry * 0.14),
                (ix, iy + iry * 0.86),
                (ix + irx * 0.72, iy + iry * 0.14),
                (ix, iy + iry * 0.44),
            ]
            canvas.cel_poly(_sp(_xf(cres, ox, oy, s, ang), samples=4, closed=True),
                            pal.iris_hi, alpha=0.88, clip_mask=emask)

            # Expressive dark pupil
            pr = 6.6 + fear_t * 1.4
            pup = [(ix + math.cos(a) * pr * 0.92, iy + math.sin(a) * pr) for a in np.linspace(0, 2 * math.pi, 12, endpoint=False)]
            canvas.cel_poly(_sp(_xf(pup, ox, oy, s, ang), samples=4, closed=True),
                            hex_rgb("#1a100c"), alpha=0.98, clip_mask=emask)

            # Upper-lid soft cast shadow inside sclera/iris
            lid_sh = _xf([
                (ex - ew * 1.1, ey - eh * 1.3), (ex + ew * 1.1, ey - eh * 1.3),
                (ex + ew * 1.1, ey - eh * 0.34), (ex - ew * 1.1, ey - eh * 0.34)
            ], ox, oy, s, ang)
            canvas.cel_poly(lid_sh, hex_rgb("#2a1712"), alpha=0.34, clip_mask=emask)

            # LIVING WARM LANTERN CATCHLIGHT (primary warm highlight + tiny flame reflection)
            cl_x = ix + 4.8 + lantern_flicker * 0.45
            cl_y = iy - 4.4 - lantern_flicker * 0.35
            cl_r = 3.8 + lantern_flicker * 0.35
            cl = [(cl_x + math.cos(a) * cl_r * 1.12, cl_y + math.sin(a) * cl_r * 0.88) for a in np.linspace(0, 2 * math.pi, 10, endpoint=False)]
            canvas.cel_poly(_sp(_xf(cl, ox, oy, s, ang), samples=3, closed=True),
                            (1.0, 0.96, 0.80), alpha=0.98, clip_mask=emask)
            cl2 = [(ix - 4.2 + math.cos(a) * 1.9, iy + 5.0 + math.sin(a) * 1.9) for a in np.linspace(0, 2 * math.pi, 8, endpoint=False)]
            canvas.cel_poly(_sp(_xf(cl2, ox, oy, s, ang), samples=3, closed=True),
                            (1.0, 0.86, 0.50), alpha=0.88, clip_mask=emask)

            # Crisp Japanese G-pen upper eyelash curve (thickest over arch, tapered tips!)
            lash_top = _xf([
                (ex - side * ew * 0.98, ey + 5.2),
                (ex - side * ew * 0.44, ey - eh * 1.00),
                (ex + side * ew * 0.44, ey - eh * 0.94 + tilt_out * 0.5),
                (ex + side * ew * 1.12, ey + tilt_out - 0.8),
            ], ox, oy, s, ang)
            canvas.ink_curve(lash_top, width=3.6 * s, rgb=pal.ink, alpha=0.98,
                             taper_start=True, taper_end=True, wobble=0.14, seed=seed + 40 + side)
            # Subtle delicate lower lid stroke
            lash_bot = _xf([
                (ex - side * ew * 0.50, ey + eh * 0.72),
                (ex, ey + eh * 0.78),
                (ex + side * ew * 0.62, ey + eh * 0.60),
            ], ox, oy, s, ang)
            canvas.ink_curve(lash_bot, width=1.25 * s, rgb=pal.ink, alpha=0.65,
                             taper_start=True, taper_end=True, wobble=0.12, seed=seed + 44 + side)
            # Subtle upper eyelid fold line
            fold = _xf([
                (ex - side * ew * 0.50, ey - eh * 1.24),
                (ex, ey - eh * 1.32),
                (ex + side * ew * 0.48, ey - eh * 1.20 + tilt_out * 0.4),
            ], ox, oy, s, ang)
            canvas.ink_curve(fold, width=0.95 * s, rgb=pal.ink, alpha=0.45, wobble=0.12, seed=seed + 47 + side)
        else:
            # HELD CLOSED ANIME BLINK (serene, tender curving dark lash arc!)
            closed_arc = _xf([
                (ex - side * ew * 0.95, ey + 3.5),
                (ex - side * ew * 0.25, ey + 9.5),
                (ex + side * ew * 0.35, ey + 8.5),
                (ex + side * ew * 1.05, ey + 0.5),
            ], ox, oy, s, ang)
            canvas.ink_curve(closed_arc, width=3.5 * s, rgb=pal.ink, alpha=0.98,
                             taper_start=True, taper_end=True, wobble=0.14, seed=seed + 50 + side)
            fold = _xf([
                (ex - side * ew * 0.42, ey - 1.5),
                (ex + side * ew * 0.34, ey - 2.2),
            ], ox, oy, s, ang)
            canvas.ink_curve(fold, width=0.95 * s, rgb=pal.ink, alpha=0.42, wobble=0.12, seed=seed + 52 + side)

        # Delicate expressive anime eyebrows (soft cream/fur-tinted subtle dots/arcs!)
        eb_y = ey - 28.0 - fear_t * 4.5 + blink_t * 2.5
        eb_tilt = side * (-3.2 - fear_t * 7.5)
        brow = _xf([
            (ex - side * 12, eb_y + eb_tilt),
            (ex, eb_y - 3.0),
            (ex + side * 11, eb_y - eb_tilt * 0.5),
        ], ox, oy, s, ang)
        canvas.ink_curve(brow, width=1.65 * s, rgb=pal.ink, alpha=0.72,
                         taper_start=True, taper_end=True, wobble=0.15, seed=seed + 56 + side)

    _draw_eye(-1)
    _draw_eye(1)

    # --- 7. DELICATE FOX MUZZLE, WET NOSE & TENDER EXPRESSION ---
    ny = 44.0 + sniff_y
    nose_ctrl = [
        (mx, ny - 8.5), (mx - 10.5, ny - 5.5), (mx - 11.8, ny + 1.0),
        (mx - 4.8, ny + 7.8), (mx, ny + 9.2), (mx + 5.2, ny + 7.6),
        (mx + 12.2, ny + 0.8), (mx + 10.8, ny - 5.5)
    ]
    canvas.cel_poly(_sp(_xf(nose_ctrl, ox, oy, s, ang), samples=5, closed=True), pal.nose, alpha=1.0)
    # Soft warm specular reflection on wet nose
    canvas.cel_poly(_sp(_xf([
        (mx + 1.0, ny - 5.5), (mx + 7.2, ny - 4.2), (mx + 5.8, ny - 1.2), (mx - 1.2, ny - 2.2)
    ], ox, oy, s, ang), samples=4, closed=True), hex_rgb("#a68879"), alpha=0.70)

    # Gentle fox mouth
    canvas.ink_curve(_xf([(mx, ny + 9), (mx, ny + 14.5 + sniff_y * 0.25)], ox, oy, s, ang),
                     width=1.45 * s, rgb=pal.ink, wobble=0.1, seed=seed + 60)
    canvas.ink_curve(_xf([(mx, ny + 14.5), (mx - 9, ny + 18 - fear_t * 2.5), (mx - 20, ny + 14.5 + fear_t * 2.5)], ox, oy, s, ang),
                     width=1.65 * s, rgb=pal.ink, taper_start=False, taper_end=True, wobble=0.12, seed=seed + 61)
    canvas.ink_curve(_xf([(mx, ny + 14.5), (mx + 10, ny + 18 - fear_t * 2.5), (mx + 22, ny + 13.5 + fear_t * 2.5)], ox, oy, s, ang),
                     width=1.65 * s, rgb=pal.ink, taper_start=False, taper_end=True, wobble=0.12, seed=seed + 62)

    # Fine delicate whiskers (subtle, not heavy black spikes!)
    for side in (-1, 1):
        for wi, (wy, ang_w, wlen) in enumerate([(44, -0.05, 52), (51, 0.08, 58), (58, 0.20, 44)]):
            wl = -sniff_t * 3.5 - fear_t * 5.5
            bx = mx + side * (28 if side < 0 else 32)
            p0 = (bx, wy + sniff_y * 0.4)
            p1 = (bx + side * wlen * 0.52, wy + math.sin(ang_w) * wlen * 0.35 + wl * 0.45)
            p2 = (bx + side * wlen, wy + math.sin(ang_w) * wlen + wl)
            canvas.ink_curve(_xf([p0, p1, p2], ox, oy, s, ang),
                             width=1.0 * s, rgb=pal.ink, alpha=0.55,
                             taper_start=False, taper_end=True, wobble=0.16, mask_out=mask, seed=seed + 70 + wi + side * 4)

    # Head outer hand-inked G-pen contours (BROKEN naturally at the ear bases so ears merge cleanly!)
    # Crown between ears
    canvas.ink_curve(_xf([(-32, -75), (-10, -81), (2, -84), (10, -79), (28, -77)], ox, oy, s, ang),
                     width=2.2 * s, rgb=pal.ink, taper_start=True, taper_end=True, wobble=0.25, mask_out=mask, seed=seed + 80)
    # Left cheek & chin contour
    canvas.ink_curve(_xf([(-77, -24), (-84, -8), (-98, 8), (-108, 22), (-92, 32), (-96, 44),
                          (-70, 56), (-44, 72), (-16, 86), (mx, 90), (30, 84), (56, 70),
                          (82, 52), (106, 38), (94, 28), (112, 16), (94, 0), (78, -22)], ox, oy, s, ang),
                     width=2.35 * s, rgb=pal.ink, taper_start=True, taper_end=True,
                     samples_per_seg=6, wobble=0.30, mask_out=mask, seed=seed + 81)


def draw_fox_full_side(canvas, mask, cx, cy, scale=1.0,
                       walk_phase=0.0, walk_amp=1.0, sit_t=0.0,
                       carrying_lantern=True, head_pitch=0.0, ear_rot=0.0,
                       tail_wave=0.0, mouth_open=0.0, wind_t=0.0,
                       flip_x=False, palette=PALETTE_MOON_LANTERN, seed=201):
    """
    Seamless, open-joint Studio Ghibli full-body small red fox (Shots 2, 7, 9).
    Zero puppet-loop seams! Legs, neck, ears, and fluffy tail merge cleanly into
    one fluid hand-inked anime silhouette with pointed fox ears and graceful proportions.
    """
    s = scale
    pal = palette
    fx = -1.0 if flip_x else 1.0

    def pt(x, y):
        return (cx + x * s * fx, cy + y * s)

    def xfp(pts):
        return [pt(x, y) for x, y in pts]

    bob = -abs(math.sin(walk_phase * 2.0)) * 2.8 * walk_amp * (1.0 - sit_t)
    front_lift = -sit_t * 22.0
    hip_drop = sit_t * 24.0
    wind_on = 1.0 if wind_t > 0.001 else 0.0

    # --- 1. LUSH SWEEPING FOX TAIL (open base, curved bushy silhouette, jagged cream tip) ---
    tw1 = math.sin(tail_wave) * 9.0 + math.sin(wind_t * 8.0) * 10.0 * wind_on
    tw2 = math.sin(tail_wave - 0.85) * 15.0 + math.sin(wind_t * 9.5 - 0.8) * 15.0 * wind_on
    tb_x, tb_y = -44.0 + sit_t * 10.0, -20.0 + hip_drop + bob
    tm_x = -86.0 + sit_t * 8.0
    tm_y = -15.0 + hip_drop * 0.72 + tw1 * 0.55 + sit_t * 14.0
    tt_x = -126.0 + sit_t * 18.0
    tt_y = -24.0 + hip_drop * 0.55 + tw2 * 0.70 + sit_t * 10.0

    tail_top = [
        (tb_x + 4, tb_y - 10),
        (lerp(tb_x, tm_x, 0.5), lerp(tb_y, tm_y, 0.5) - 18),
        (tm_x, tm_y - 20),
        (tt_x + 14, tt_y - 11),
        (tt_x - 8, tt_y + 1),
    ]
    tail_bot = [
        (tt_x - 8, tt_y + 1),
        (tt_x + 16, tt_y + 14),
        (tm_x + 4, tm_y + 19),
        (lerp(tb_x, tm_x, 0.5) + 4, lerp(tb_y, tm_y, 0.5) + 17),
        (tb_x + 8, tb_y + 11),
    ]
    tail_ctrl = tail_top + tail_bot[1:]
    tail_poly = _sp(xfp(tail_ctrl), samples=6, closed=True)
    tmask = _make_mask(canvas.w, canvas.h, tail_poly)
    canvas.cel_poly(tail_poly, pal.fur, mask_out=mask)
    # Cel underside shadow
    tsh = _sp(xfp([
        (tb_x, tb_y + 2), (tm_x, tm_y + 5), (tt_x, tt_y + 4),
        (tt_x + 20, tt_y + 22), (tm_x, tm_y + 26), (tb_x + 10, tb_y + 18)
    ]), samples=5, closed=True)
    canvas.cel_poly(tsh, pal.fur_sh, alpha=0.88, clip_mask=tmask)
    # Fluffy white-cream tail tip with organic zig-zag fur division
    tip_cut = _sp(xfp([
        (tt_x - 18, tt_y - 18), (tt_x + 24, tt_y - 18),
        (tt_x + 32, tt_y - 5), (tt_x + 24, tt_y + 3),
        (tt_x + 34, tt_y + 16), (tt_x - 18, tt_y + 24)
    ]), samples=4, closed=True)
    canvas.cel_poly(tip_cut, pal.cream, alpha=1.0, clip_mask=tmask)
    # Open-base tail outlines!
    canvas.ink_curve(xfp(tail_top), width=1.8 * s, rgb=pal.ink, closed=False, taper_start=True, taper_end=False, wobble=0.25, mask_out=mask, seed=seed + 1)
    canvas.ink_curve(xfp(tail_bot), width=1.8 * s, rgb=pal.ink, closed=False, taper_start=False, taper_end=True, wobble=0.25, mask_out=mask, seed=seed + 2)

    # --- 2. FAR-SIDE LEGS (drawn behind torso in slightly deeper cel shade) ---
    def _draw_leg(hip_x, hip_y, phase_off, is_front, is_far):
        ph = walk_phase + phase_off
        stride = math.sin(ph) * 20.0 * walk_amp * (1.0 - sit_t)
        lift = max(0.0, -math.cos(ph)) * 11.0 * walk_amp * (1.0 - sit_t)
        if not is_front and sit_t > 0.12:
            if is_far:
                return  # Far hind leg tucked cleanly behind haunch when seated
            # Seated rounded haunch + tucked ankle & dainty paw resting smoothly forward
            hx0, hy0 = hip_x + 4, hip_y + 2
            paw_x, paw_y = hip_x + 30.0 * sit_t, 22.0
            leg_front = [(hx0 + 14, hy0 - 2), (hx0 + 22, hy0 + 12), (paw_x + 6, paw_y - 3), (paw_x + 12, paw_y + 1)]
            leg_back = [(paw_x + 12, paw_y + 1), (paw_x - 10, paw_y + 2), (hx0 - 10, hy0 + 18), (hx0 - 14, hy0 + 4)]
            lctrl = leg_front + leg_back[1:]
            sock_y = 14.5
        else:
            paw_x = hip_x + stride + (5.0 * sit_t if is_front else 0.0)
            paw_y = 22.0 - lift
            knee_x = (hip_x + paw_x) * 0.5 + (3.5 if is_front else -7.5)
            knee_y = (hip_y + paw_y) * 0.5 + (2.0 if is_front else -2.0)
            wt = 10.5 if not is_front else 8.2
            wm = 5.4
            wa = 4.0
            leg_front = [
                (hip_x + wt, hip_y - 1),
                (knee_x + wm, knee_y - 1),
                (paw_x + wa + 1, paw_y - 4),
                (paw_x + 9.5, paw_y + 1.0),
                (paw_x + 1.0, paw_y + 2.0),
            ]
            leg_back = [
                (paw_x + 1.0, paw_y + 2.0),
                (paw_x - wa, paw_y - 2),
                (knee_x - wm, knee_y + 1),
                (hip_x - wt, hip_y + 1),
            ]
            lctrl = leg_front + leg_back[1:]
            sock_y = lerp(knee_y, paw_y, 0.22)

        lpoly = _sp(xfp(lctrl), samples=5, closed=True)
        lmask = _make_mask(canvas.w, canvas.h, lpoly)
        canvas.cel_poly(lpoly, pal.fur_sh if is_far else pal.fur, mask_out=mask)
        canvas.cel_poly(xfp([(hip_x - 44, sock_y), (hip_x + 56, sock_y), (hip_x + 56, 36), (hip_x - 44, 36)]),
                        pal.dark_sh if is_far else pal.dark, alpha=1.0, clip_mask=lmask)
        # OPEN-TOP leg ink outlines (NO closed horizontal puppet seam at the hip/shoulder!)
        canvas.ink_curve(xfp(leg_front), width=1.65 * s, rgb=pal.ink, closed=False,
                         taper_start=True, taper_end=False, wobble=0.18, mask_out=mask, seed=seed + int(abs(hip_x) + 10))
        canvas.ink_curve(xfp(leg_back), width=1.65 * s, rgb=pal.ink, closed=False,
                         taper_start=False, taper_end=True, wobble=0.18, mask_out=mask, seed=seed + int(abs(hip_x) + 20))

    _draw_leg(-30 + sit_t * 6, -15 + hip_drop + bob, math.pi, is_front=False, is_far=True)
    _draw_leg(23, -17 + front_lift * 0.4 + bob, 0.0, is_front=True, is_far=True)

    # --- 3. LITHE FOX TORSO & ARCHED NECK (seamless body contour) ---
    torso_ctrl = [
        (-46 + sit_t * 8, -22 + hip_drop + bob),
        (-28 + sit_t * 6, -38 + hip_drop * 0.65 + bob),
        (2, -41 + front_lift * 0.45 + bob),
        (34, -44 + front_lift * 0.90 + bob),
        (46, -24 + front_lift * 0.72 + bob),
        (40, -5 + front_lift * 0.35 + bob),
        (16, 1 + bob * 0.6),
        (-16, -1 + hip_drop * 0.45 + bob * 0.6),
        (-42 + sit_t * 8, -2 + hip_drop + bob),
    ]
    torso_poly = _sp(xfp(torso_ctrl), samples=6, closed=True)
    bmask = _make_mask(canvas.w, canvas.h, torso_poly)
    canvas.cel_poly(torso_poly, pal.fur, mask_out=mask)

    # Cream chest & soft underside belly
    belly_poly = _sp(xfp([
        (28, -36 + front_lift * 0.8 + bob),
        (52, -22 + front_lift * 0.6 + bob),
        (44, 6 + bob), (12, 8 + bob), (-24, 4 + hip_drop * 0.5 + bob),
        (-18, -10 + hip_drop * 0.3 + bob), (18, -15 + front_lift * 0.3 + bob)
    ]), samples=5, closed=True)
    canvas.cel_poly(belly_poly, pal.cream, alpha=1.0, clip_mask=bmask)

    # Crisp cel shadow along belly & flank
    bsh = _sp(xfp([
        (-52, -16 + hip_drop + bob), (-12, -14 + bob), (20, -4 + bob),
        (48, 12 + bob), (-52, 18 + hip_drop + bob)
    ]), samples=5, closed=True)
    canvas.cel_poly(bsh, pal.fur_sh, alpha=0.42, clip_mask=bmask)

    # Ink back spine and chest curve cleanly (leaving leg joints seamless!)
    canvas.ink_curve(xfp([
        (-44 + sit_t * 8, -24 + hip_drop + bob),
        (-28 + sit_t * 6, -38 + hip_drop * 0.65 + bob),
        (2, -41 + front_lift * 0.45 + bob),
        (34, -44 + front_lift * 0.90 + bob),
    ]), width=1.85 * s, rgb=pal.ink, closed=False, wobble=0.22, mask_out=mask, seed=seed + 11)
    canvas.ink_curve(xfp([
        (44, -26 + front_lift * 0.7 + bob),
        (40, -6 + front_lift * 0.35 + bob),
        (26, 0 + bob * 0.6),
    ]), width=1.75 * s, rgb=pal.ink, closed=False, taper_start=True, taper_end=True, wobble=0.2, mask_out=mask, seed=seed + 12)
    canvas.ink_curve(xfp([
        (10, 0 + bob * 0.6), (-14, -1 + hip_drop * 0.45 + bob * 0.6), (-26, -1 + hip_drop * 0.7 + bob * 0.6)
    ]), width=1.65 * s, rgb=pal.ink, closed=False, taper_start=True, taper_end=True, wobble=0.18, mask_out=mask, seed=seed + 13)

    # --- 4. NEAR-SIDE LEGS (seamless top joins!) ---
    _draw_leg(-34 + sit_t * 10, -13 + hip_drop + bob, 0.25, is_front=False, is_far=False)
    _draw_leg(17, -15 + front_lift * 0.35 + bob, math.pi + 0.25, is_front=True, is_far=False)

    # --- 5. HEAD & POINTED FOX EARS (seamless neck & ear joins!) ---
    hx = 43.0 - sit_t * 7.0
    hy = -50.0 + front_lift * 0.96 + bob

    def hxf(pts):
        out = []
        c, sn = math.cos(head_pitch), math.sin(head_pitch)
        for x, y in pts:
            rx = x * c - y * sn
            ry = x * sn + y * c
            out.append(pt(hx + rx, hy + ry))
        return out

    # Far pointed fox ear (behind head)
    eb_ctrl = [(-6, -16), (-12, -38), (2, -55), (12, -36), (10, -18)]
    eb_poly = _sp(hxf(eb_ctrl), samples=5, closed=True)
    ebmask = _make_mask(canvas.w, canvas.h, eb_poly)
    canvas.cel_poly(eb_poly, pal.fur_sh, mask_out=mask)
    canvas.cel_poly(hxf([(-16, -60), (20, -60), (20, -37), (-16, -37)]), pal.dark, alpha=1.0, clip_mask=ebmask)
    canvas.ink_curve(hxf([(-10, -24), (-12, -38), (2, -55), (12, -36), (11, -22)]),
                     width=1.55 * s, rgb=pal.ink, closed=False, taper_start=True, taper_end=True, wobble=0.18, mask_out=mask, seed=seed + 21)

    # Head silhouette with delicate fox snout & open neck base
    mo = mouth_open * 5.2
    head_ctrl = [
        (-19, -12), (-14, -25), (4, -26), (19, -15),
        (36, -6), (43, -1), (37, 4),
        (22, 6 + mo * 0.3), (33, 9 + mo), (16, 13 + mo * 0.45),
        (-3, 15), (-18, 12), (-25, 3), (-22, -4)
    ]
    h_poly = _sp(hxf(head_ctrl), samples=5, closed=True)
    hmask = _make_mask(canvas.w, canvas.h, h_poly)
    canvas.cel_poly(h_poly, pal.fur, mask_out=mask)

    # Cream cheek & chin
    canvas.cel_poly(_sp(hxf([
        (-25, 4), (-6, 0), (14, 2), (42, 2), (40, 18), (-20, 22)
    ]), samples=5, closed=True), pal.cream, alpha=1.0, clip_mask=hmask)

    # Wet charcoal nose tip
    canvas.cel_poly(_sp(hxf([(37.5, -4.2), (43.5, -1.8), (42.2, 2.5), (37.0, 1.2)]), samples=4, closed=True), pal.nose)

    # Expressive side-profile Ghibli eye (gentle almond + amber iris + warm catchlight!)
    ey_poly = _sp(hxf([(10.5, -10.5), (16.5, -13.8), (21.5, -8.8), (16.2, -4.5), (10.2, -7.2)]), samples=4, closed=True)
    canvas.cel_poly(ey_poly, hex_rgb("#26150e"), alpha=1.0)
    canvas.cel_poly(_sp(hxf([(13.0, -7.5), (16.5, -5.2), (19.0, -7.8), (15.8, -8.2)]), samples=3, closed=True), pal.iris_hi, alpha=0.8)
    canvas.cel_poly(_sp(hxf([(16.0, -11.2), (18.8, -11.2), (18.5, -8.8), (16.0, -9.0)]), samples=3, closed=True), (1.0, 0.96, 0.82), alpha=0.98)

    # Ink head outer contour (open at near-ear attachment and lower neck!)
    canvas.ink_curve(hxf([
        (-4, -26), (4, -26), (19, -15), (36, -6), (43, -1), (37, 4),
        (22, 6 + mo * 0.3), (33, 9 + mo), (16, 13 + mo * 0.45), (-3, 15), (-18, 12), (-25, 3)
    ]), width=1.75 * s, rgb=pal.ink, closed=False, taper_start=True, taper_end=True, samples_per_seg=5, wobble=0.20, mask_out=mask, seed=seed + 28)

    # Near pointed fox ear (OPEN BASE — zero circle overlap on head!)
    ec, es = math.cos(ear_rot), math.sin(ear_rot)
    def erot(pts):
        return [((-10) + (x + 10) * ec - (y + 16) * es, (-16) + (x + 10) * es + (y + 16) * ec) for x, y in pts]

    en_fill = erot([(-18, -10), (-26, -36), (-14, -57), (0, -34), (2, -16), (-8, -8)])
    en_poly = _sp(hxf(en_fill), samples=5, closed=True)
    enmask = _make_mask(canvas.w, canvas.h, en_poly)
    canvas.cel_poly(en_poly, pal.fur, mask_out=mask)
    # Dark pointed tip
    canvas.cel_poly(hxf(erot([(-34, -64), (8, -64), (8, -37), (-34, -37)])), pal.dark, alpha=1.0, clip_mask=enmask)
    # Warm inner ear cavity
    canvas.cel_poly(_sp(hxf(erot([(-14, -14), (-18, -36), (-11, -40), (-3, -18)])), samples=4, closed=True),
                    pal.ear_in, alpha=0.95, clip_mask=enmask)
    # Open-base ink rim (two tapered strokes meeting cleanly at the pointed tip!)
    canvas.ink_curve(hxf(erot([(-19, -14), (-26, -36), (-14, -57), (0, -34), (2, -18)])),
                     width=1.65 * s, rgb=pal.ink, closed=False, taper_start=True, taper_end=True, wobble=0.18, mask_out=mask, seed=seed + 25)

    # --- 6. OPTIONAL CARRIED PAPER LANTERN ---
    if carrying_lantern:
        mouth_pt = hxf([(32, 6)])[0]
        sway = math.sin(walk_phase) * 0.14 * walk_amp
        lx = mouth_pt[0] + fx * 3.0 * s
        ly = mouth_pt[1] + 24.0 * s
        draw_paper_lantern(canvas, mask, lx, ly, scale=s * 0.85, tilt=sway,
                           flame_lean=-sway * 0.4, flicker=math.sin(walk_phase * 3.1),
                           with_stick=True, seed=seed + 50)
        return (lx, ly)
    return None


def draw_fox_paw_touch(canvas, mask, px, py, scale=1.0, angle=-0.35, palette=PALETTE_MOON_LANTERN, seed=401):
    """
    Close-up delicate charcoal-brown fox forepaw & wrist reaching onto yellowed parchment
    (used in Shot 4 lectern blank book and Shot 9 final blank page!).
    """
    s = scale
    pal = palette
    # Forearm flowing smoothly into tapered slender fox wrist & 4 dainty toes
    arm_ctrl = [
        (-205, -26), (-120, -22), (-52, -18), (2, -14),
        (22, -10), (30, -3), (24, 3),
        (32, 7), (26, 13), (18, 12),
        (22, 18), (12, 22), (-4, 19),
        (-52, 20), (-125, 26), (-205, 36)
    ]
    apoly = _sp(_xf(arm_ctrl, px, py, s, angle), samples=5, closed=True)
    amask = _make_mask(canvas.w, canvas.h, apoly)
    canvas.cel_poly(apoly, pal.fur, mask_out=mask)
    # Dark charcoal-brown fox stocking extending cleanly across forearm & paw
    canvas.cel_poly(_xf([(-72, -40), (48, -40), (48, 40), (-72, 40)], px, py, s, angle),
                    pal.dark, alpha=1.0, clip_mask=amask)
    # Subtle warm cel rim light along upper edge of forearm/paw
    canvas.cel_poly(_sp(_xf([
        (-128, -26), (-60, -22), (8, -15), (28, -4), (10, -4), (-58, -9), (-128, -11)
    ], px, py, s, angle), samples=4, closed=True), pal.fur_hi, alpha=0.22, clip_mask=amask)
    # Crisp hand-inked G-pen outline + dainty toe divisions
    canvas.ink_curve(_xf(arm_ctrl, px, py, s, angle), width=2.2 * s, rgb=pal.ink,
                     closed=False, taper_start=True, taper_end=True, wobble=0.24, mask_out=mask, seed=seed + 1)
    canvas.ink_curve(_xf([(12, -2), (24, 2)], px, py, s, angle), width=1.4 * s, rgb=pal.ink, wobble=0.12, seed=seed + 2)
    canvas.ink_curve(_xf([(10, 8), (22, 12)], px, py, s, angle), width=1.4 * s, rgb=pal.ink, wobble=0.12, seed=seed + 3)
