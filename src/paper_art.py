"""
Hand-drawn 2D Anime Paper Birds, Loose Manuscript Pages, the Colossal Great Bird (Shot 8),
Sketched Ink Bird (Shot 4), and Sumi-e Brush Calligraphy + Carved Vermilion Hanko Seal (Shot 9).
Zero vector-clipart look, zero web fonts! Every page has deckled paper character,
creased cel shading, and faded handwritten script & illustrations.
"""
import math
import numpy as np
from engine import (
    Canvas, catmull_rom, lerp, lerp_rgb, smoothstep, hex_rgb,
    INK_SEPIA, INK_COOL, INK_WARM
)


def _rot(pts, cx, cy, scale, ang):
    c, s = math.cos(ang), math.sin(ang)
    return [(cx + (x * c - y * s) * scale, cy + (x * s + y * c) * scale) for x, y in pts]


def _page_colors(lit_mode, seed):
    rng = np.random.default_rng(seed)
    v = rng.uniform(-0.04, 0.04)
    if lit_mode == "moon":
        top = (0.76 + v, 0.78 + v, 0.85 + v)
        sh = (0.42 + v, 0.46 + v, 0.59 + v)
        ink = (0.20, 0.21, 0.30)
    elif lit_mode == "gold_backlit":
        top = (1.0, 0.94 + v * 0.5, 0.78 + v)
        sh = (0.85 + v, 0.65 + v, 0.45 + v)
        ink = (0.36, 0.22, 0.14)
    elif lit_mode == "sunrise":
        top = (0.99, 0.93 + v * 0.5, 0.80 + v)
        sh = (0.78 + v, 0.63 + v, 0.54 + v)
        ink = (0.32, 0.20, 0.15)
    else:  # warm lantern / parchment
        top = (0.94 + v, 0.88 + v, 0.75 + v)
        sh = (0.70 + v, 0.60 + v, 0.48 + v)
        ink = (0.28, 0.19, 0.14)
    return (
        tuple(max(0.0, min(1.0, c)) for c in top),
        tuple(max(0.0, min(1.0, c)) for c in sh),
        ink,
    )


def draw_loose_page(canvas, cx, cy, scale=1.0, angle=0.0, curl=0.3,
                    lit_mode="sunrise", draw_script=True, seed=1):
    """Draw a single aged, curled manuscript sheet with faded sepia handwriting & folded shade."""
    s = scale
    if s < 0.12 or cx < -80 or cx > canvas.w + 80 or cy < -80 or cy > canvas.h + 80:
        return
    c_top, c_sh, c_ink = _page_colors(lit_mode, seed)
    rng = np.random.default_rng(seed)
    w = 18.0 * rng.uniform(0.85, 1.18)
    h = 24.0 * rng.uniform(0.85, 1.18)
    # Organic curved page corners
    cu = math.sin(curl) * 6.0
    cv = math.cos(curl) * 4.0
    poly_raw = [
        (-w * 0.5, -h * 0.5 + cu * 0.5),
        (0.0, -h * 0.5 - cv * 0.35),
        (w * 0.5 + cu * 0.4, -h * 0.5 - cu * 0.4),
        (w * 0.5 + cv * 0.4, 0.0),
        (w * 0.5 - cu * 0.3, h * 0.5 + cu * 0.3),
        (0.0, h * 0.5 + cv * 0.25),
        (-w * 0.5 - cu * 0.4, h * 0.5 - cu * 0.2),
        (-w * 0.5 - cv * 0.2, 0.0),
    ]
    pts = _rot(poly_raw, cx, cy, s, angle)
    poly = catmull_rom(pts, samples_per_seg=3, closed=True)
    canvas.cel_poly(poly, c_top, alpha=0.96)

    # Diagonal crease / curl cel shadow on lower-right half
    sh_raw = [
        (0.0, -h * 0.5 - cv * 0.35),
        (w * 0.5 + cu * 0.4, -h * 0.5 - cu * 0.4),
        (w * 0.5 - cu * 0.3, h * 0.5 + cu * 0.3),
        (-w * 0.2, h * 0.5 + cv * 0.2),
    ]
    canvas.cel_poly(_rot(sh_raw, cx, cy, s, angle), c_sh, alpha=0.38)

    # Tiny faded sepia handwriting lines on medium/large pages!
    if draw_script and s > 0.42:
        n_lines = 4 if s < 1.0 else 6
        for li in range(n_lines):
            ly = -h * 0.32 + li * (h * 0.64 / max(1, n_lines - 1))
            lx0 = -w * 0.33
            lx1 = w * rng.uniform(0.08, 0.34)
            p_line = _rot([(lx0, ly), ((lx0 + lx1) * 0.5, ly + cu * 0.08), (lx1, ly)], cx, cy, s, angle)
            canvas.ink_curve(p_line, width=max(0.55, 0.7 * s), rgb=c_ink, alpha=0.34,
                             wobble=0.35, samples_per_seg=3, seed=seed + li * 7)

    # Crisp hand-inked deckled border
    if s > 0.28:
        canvas.ink_curve(pts, width=max(0.6, 0.95 * s), rgb=c_ink, alpha=0.72,
                         closed=True, samples_per_seg=3, wobble=0.25, seed=seed + 99)


def draw_paper_bird(canvas, cx, cy, scale=1.0, angle=0.0, flap_phase=0.0,
                    fold_t=1.0, lit_mode="moon", smear=0.0, seed=1):
    """
    Hand-drawn 2D anime paper bird made from a folded, creased manuscript page.
    Distinct variations per seed (wingspan, tail length, page tint, sepia writing).
    Smoothly folds from flat fluttering page (fold_t=0) into soaring paper bird (fold_t=1)!
    """
    s = scale
    if s < 0.08 or cx < -120 or cx > canvas.w + 120 or cy < -120 or cy > canvas.h + 120:
        return
    if fold_t < 0.25:
        draw_loose_page(canvas, cx, cy, scale=s * 1.1, angle=angle, curl=flap_phase,
                        lit_mode=lit_mode, draw_script=(s > 0.5), seed=seed)
        return

    c_top, c_sh, c_ink = _page_colors(lit_mode, seed)
    rng = np.random.default_rng(seed)
    ws = rng.uniform(0.86, 1.18)
    tl = rng.uniform(0.85, 1.22)

    # Wingbeat kinematics (asymmetric anime flap: snappy downstroke, graceful arched upstroke!)
    fl = math.sin(flap_phase)
    wing_y = fl * 18.0 * fold_t
    tip_lag = math.sin(flap_phase - 0.65) * 12.0 * fold_t

    # Optional anime motion smear on fast downward stroke!
    if smear > 0.15 and s > 0.45:
        sm_pts = _rot([
            (-6, -2), (-24 * ws, wing_y - 10), (-30 * ws, wing_y + 12), (4, 6)
        ], cx, cy, s, angle)
        canvas.cel_poly(sm_pts, c_top, alpha=0.24 * smear)

    # Far wing (drawn behind body in crease shadow tone!)
    far_w = [
        (4, -2),
        (-2, -12 - wing_y * 0.55),
        (-16 * ws, -16 - wing_y * 0.85 - tip_lag * 0.4),
        (-24 * ws, -8 - wing_y * 0.7 - tip_lag * 0.6),
        (-10, 2),
    ]
    fw_pts = _rot(far_w, cx, cy, s, angle)
    canvas.cel_poly(fw_pts, c_sh, alpha=0.96)
    if s > 0.35:
        canvas.ink_curve(fw_pts, width=max(0.6, 0.9 * s), rgb=c_ink, alpha=0.72,
                         closed=True, samples_per_seg=3, wobble=0.2, seed=seed + 3)

    # Creased origami-paper bird body (sharp pointed beak, folded chest keel, fanned paper tail!)
    body = [
        (22, -2),              # crisp folded paper beak
        (10, -6),              # head crown
        (-6, -3),              # back spine
        (-22 * tl, -9),        # forked paper tail top
        (-16 * tl, 1),
        (-24 * tl, 8),         # tail bottom
        (-4, 6),               # folded belly keel
        (11, 2),
    ]
    b_pts = _rot(body, cx, cy, s, angle)
    canvas.cel_poly(b_pts, c_top, alpha=0.98)
    # Crisp keel fold shadow on lower body
    b_sh = _rot([(22, -2), (-4, 6), (-24 * tl, 8), (-16 * tl, 1), (8, -1)], cx, cy, s, angle)
    canvas.cel_poly(b_sh, c_sh, alpha=0.45)

    # Near wing (sweeping creased parchment page wing with curled corner & faded writing!)
    near_w = [
        (8, -1),
        (2, 4 + wing_y * 0.35),
        (-12 * ws, 16 + wing_y * 0.95 + tip_lag * 0.5),
        (-28 * ws, 14 + wing_y * 1.15 + tip_lag * 0.9),
        (-22 * ws, 2 + wing_y * 0.55 + tip_lag * 0.4),
        (-6, -3),
    ]
    nw_pts = _rot(near_w, cx, cy, s, angle)
    canvas.cel_poly(nw_pts, c_top, alpha=0.98)
    # Crisp folded crease shadow along wing leading edge
    nw_sh = _rot([
        (8, -1), (-6, -3), (-22 * ws, 2 + wing_y * 0.55 + tip_lag * 0.4),
        (-14 * ws, 8 + wing_y * 0.65 + tip_lag * 0.4)
    ], cx, cy, s, angle)
    canvas.cel_poly(nw_sh, c_sh, alpha=0.35)

    # Faded sepia ink handwriting lines visible across larger paper birds!
    if s > 0.65:
        for li in range(3):
            t_l = 0.25 + li * 0.24
            p0 = (lerp(4, -18 * ws, t_l), lerp(1, 10 + wing_y * 0.8 + tip_lag * 0.5, t_l))
            p1 = (p0[0] - 8 * ws, p0[1] + 2.5)
            canvas.ink_curve(_rot([p0, p1], cx, cy, s, angle), width=0.65 * s, rgb=c_ink,
                             alpha=0.32, wobble=0.2, seed=seed + 20 + li)

    # Hand-inked crisp outlines (sharp folded origami paper corners via ink_polygon!)
    if s > 0.25:
        canvas.ink_polygon(b_pts, width=max(0.65, 1.0 * s), rgb=c_ink, alpha=0.80,
                           closed=True, wobble=0.18, seed=seed + 7)
        canvas.ink_polygon(nw_pts, width=max(0.65, 1.05 * s), rgb=c_ink, alpha=0.84,
                           closed=True, wobble=0.20, seed=seed + 11)


def draw_sketched_ink_bird(canvas, origin_x, origin_y, scale, draw_progress,
                           shiver_t=0.0, peel_t=0.0, flap_phase=0.0, seed=401):
    """
    Shot 4 Magic Moment:
    1. One confident, graceful Japanese sumi-e brushstroke sweeps out from under the fox's paw
       to sketch a charming tiny songbird directly on the blank parchment page (draw_progress 0..1).
    2. It shivers with life, peels off the page with a separating shadow, and flaps upward!
    """
    s = scale
    # Graceful, unmistakable sumi-e one-stroke songbird silhouette!
    raw_stroke = [
        (0, 0), (16, -6), (30, -18),                 # flowing ink tendril from paw
        (42, -32), (56, -42), (70, -40), (80, -30),  # graceful round head crown
        (94, -27), (80, -21),                         # crisp delicate pointed beak!
        (76, -10), (64, 4), (44, 12), (24, 10),      # plump curving breast & belly
        (6, 4), (-14, 14), (-22, 10), (-6, -2),      # crisp forked swallow tail!
        (14, -8), (34, -24), (56, -46), (48, -18),   # lifted expressive feathered wing!
        (32, -8), (44, -26), (22, -12)               # inner wing feather flourish
    ]
    full_curve = catmull_rom(raw_stroke, samples_per_seg=7, closed=False)

    if peel_t <= 0.01:
        n_total = len(full_curve)
        n_show = max(2, int(n_total * smoothstep(0.0, 1.0, draw_progress)))
        pts = full_curve[:n_show].copy()

        shx = math.sin(shiver_t * 38.0) * 1.9 * (1.0 if shiver_t > 0 else 0.0)
        shy = math.cos(shiver_t * 45.0) * 1.5 * (1.0 if shiver_t > 0 else 0.0)
        pts_world = np.column_stack([origin_x + (pts[:, 0] + shx) * s, origin_y + (pts[:, 1] + shy) * s]).astype(np.float32)

        ts = np.linspace(0.0, 1.0, len(pts_world), dtype=np.float32)
        radii = (1.5 + 1.35 * np.sin(ts * math.pi * 4.0) ** 2) * s
        radii[0] *= 0.45
        radii[-1] *= 0.35
        canvas.gouache_stroke(pts_world, radii, hex_rgb("#1c1512"), alpha=0.92,
                              bristle=0.58, edge_pool=0.25, dryness=0.08, seed=seed)
        if draw_progress > 0.38:
            ex = origin_x + (69 + shx) * s
            ey = origin_y + (-31 + shy) * s
            canvas.gouache_dab(ex, ey, 2.3 * s, 2.3 * s, 0.0, hex_rgb("#1a1310"), alpha=0.96, seed=seed + 5)
    else:
        lift_y = -peel_t * 225.0 * s
        lift_x = peel_t * 155.0 * s + math.sin(peel_t * 5.0) * 14.0 * s
        bx = origin_x + 48.0 * s + lift_x
        by = origin_y - 16.0 * s + lift_y

        sh_alpha = max(0.0, 0.38 * (1.0 - peel_t * 1.15))
        if sh_alpha > 0.02:
            sh_x = origin_x + 48.0 * s + lift_x * 0.45
            sh_y = origin_y - 4.0 * s + lift_y * 0.12
            canvas.gouache_dab(sh_x, sh_y, 28 * s * (1.0 + peel_t * 0.5), 9 * s, -0.15,
                               hex_rgb("#5a4a3a"), alpha=sh_alpha, bristle=0.3, edge_pool=0.0, dryness=0.0, seed=seed + 9)

        fade_a = max(0.0, 0.70 * (1.0 - peel_t * 1.4))
        if fade_a > 0.03:
            tendril = full_curve[:20]
            tw = np.column_stack([origin_x + tendril[:, 0] * s, origin_y + tendril[:, 1] * s]).astype(np.float32)
            canvas.gouache_stroke(tw, 1.3 * s, hex_rgb("#261c17"), alpha=fade_a, bristle=0.5, dryness=0.15, seed=seed + 11)

        ang = -0.35 + math.sin(flap_phase) * 0.08
        draw_paper_bird(canvas, bx, by, scale=s * (1.42 + 0.15 * peel_t), angle=ang,
                        flap_phase=flap_phase, fold_t=min(1.0, 0.38 + peel_t * 1.6),
                        lit_mode="warm", smear=0.35 if abs(math.cos(flap_phase)) > 0.6 else 0.0, seed=seed + 30)


def draw_great_bird(canvas, cx, cy, scale=1.0, wing_phase=0.0, bank_angle=-0.12,
                    gather_t=1.0, seed=801):
    """
    SHOT 8 CLIMAX — THE COLOSSAL GREAT BIRD MADE OF A HUNDRED THOUSAND PAGES!
    Majestic soaring Studio Ghibli crane/phoenix silhouette built from densely shingled,
    curled parchment-page feathers, splayed fingered primary wingtips, visible sepia handwriting
    and antique celestial/botanical ink illustrations across its wings, noble S-curved neck
    and sculpted paper-folded avian head, and streaming ribbon tail plumes!
    """
    s = scale
    rng = np.random.default_rng(seed)

    wp = wing_phase
    wp_outer = wp * 1.22 - 0.16 * math.sin(wp * math.pi)
    body_lift = -wp * 16.0 * s

    def xfp(pts):
        return _rot(pts, cx, cy + body_lift, s, bank_angle)

    c_gold_hi = hex_rgb("#fff8df")
    c_cream = hex_rgb("#f7e7c2")
    c_warm_mid = hex_rgb("#e2b886")
    c_sh_rose = hex_rgb("#a66b64")
    c_sh_deep = hex_rgb("#6d4458")
    c_ink = hex_rgb("#482b20")

    def _draw_feather_page(px, py, length, width, ang_loc, lit_mode, has_script, fseed):
        """Draw an elongated, curved parchment feather-page shingle with deckled tip & handwriting!"""
        c_t, c_s, c_i = _page_colors(lit_mode, fseed)
        ca, sa = math.cos(ang_loc), math.sin(ang_loc)
        hw = width * 0.5
        # Elongated tapered parchment feather-sheet (tapers slightly like a folded manuscript page feather!)
        raw = [
            (0.0, -hw * 0.85),
            (length * 0.55, -hw * 1.05),
            (length, -hw * 0.45),
            (length * 1.08, 0.0),
            (length * 0.96, hw * 0.65),
            (length * 0.48, hw * 0.95),
            (0.0, hw * 0.80),
        ]
        pts_loc = [(px + rx * ca - ry * sa, py + rx * sa + ry * ca) for rx, ry in raw]
        pts_w = xfp(pts_loc)
        canvas.cel_poly(pts_w, c_t, alpha=0.96)
        # Subtle lower-half fold crease shade
        sh_loc = [(px + rx * ca - ry * sa, py + rx * sa + ry * ca)
                  for rx, ry in [(0, 0), (length * 1.05, 0), (length * 0.95, hw * 0.65), (length * 0.48, hw * 0.95), (0, hw * 0.80)]]
        canvas.cel_poly(xfp(sh_loc), c_s, alpha=0.38)
        # Visible faded sepia handwriting lines along larger manuscript feathers!
        if has_script and length * s > 24:
            for li in (-0.35, 0.0, 0.35):
                p0 = (px + length * 0.16 * ca - hw * li * sa, py + length * 0.16 * sa + hw * li * ca)
                p1 = (px + length * 0.78 * ca - hw * li * sa, py + length * 0.78 * sa + hw * li * ca)
                canvas.ink_line(xfp([p0])[0], xfp([p1])[0], width=max(0.55, 0.72 * s), rgb=c_i, alpha=0.32, wobble=0.25, seed=fseed + int(li * 10))
        canvas.ink_polygon(pts_w, width=max(0.65, 0.9 * s), rgb=c_i, alpha=0.62, closed=True, wobble=0.22, seed=fseed + 9)

    # --- 1. COLOSSAL FAR WING (sweeping high behind the neck with fanned splayed primary feathers!) ---
    fw_mid_x, fw_mid_y = -62, -98 - wp * 58
    fw_tip_x, fw_tip_y = -215, -162 - wp_outer * 98
    far_wing_core = [
        (36, -18), (6, -54 - wp * 22), (fw_mid_x, fw_mid_y),
        (fw_tip_x, fw_tip_y), (fw_tip_x + 28, fw_tip_y + 44),
        (fw_mid_x - 28, fw_mid_y + 52), (-32, -22)
    ]
    canvas.gouache_poly(catmull_rom(xfp(far_wing_core), samples_per_seg=6, closed=True),
                        c_warm_mid, c_sh_rose, alpha=0.96, brush_angle=-0.45, mottle=0.22, seed=seed + 1)

    # Splayed fingered primary parchment feathers fanning out from far wingtip!
    for pi in range(9):
        u = pi / 8.0
        fx = lerp(fw_mid_x - 10, fw_tip_x + 4, u)
        fy = lerp(fw_mid_y + 18, fw_tip_y + 14, u)
        fang = lerp(2.45, 3.05, u) - wp_outer * 0.28
        flen = lerp(55, 86, math.sin(u * math.pi * 0.75 + 0.35))
        _draw_feather_page(fx, fy, flen, 21, fang, "sunrise" if pi > 3 else "warm", True, seed + 100 + pi)

    # Dense overlapping manuscript-page coverts shingling the entire far wing!
    for row in range(3):
        for ci in range(11):
            u = ci / 10.0
            px = lerp(26, fw_tip_x + 25, u)
            py = lerp(-24 + row * 12, fw_tip_y + 12 + row * 18, u)
            ang_f = math.atan2(fw_tip_y - (-20), fw_tip_x - 20) + 0.22 + row * 0.12
            _draw_feather_page(px, py, lerp(34, 48, u), 18, ang_f,
                               "gold_backlit" if row == 0 else "sunrise", (ci % 2 == 0), seed + 140 + row * 20 + ci)

    # --- 2. MAJESTIC STREAMING PAPER TAIL PLUME (fanned crane/phoenix tail feathers!) ---
    for ti in range(9):
        u = (ti - 4) / 4.0
        wave = math.sin(wp * 2.2 + ti * 0.6) * 14.0
        tx0, ty0 = -56, 8 + u * 16
        tlen = lerp(195, 295, 1.0 - abs(u) * 0.55)
        tx1, ty1 = tx0 - tlen, ty0 + u * 48 + wave
        tm = ((tx0 + tx1) * 0.5, (ty0 + ty1) * 0.5 - wave * 0.5)
        # Ribbon vane + shingled loose pages along tail plume
        t_curve = catmull_rom(xfp([(tx0, ty0), tm, (tx1, ty1)]), samples_per_seg=8)
        rads = np.linspace(11.0 * s, 2.5 * s, len(t_curve), dtype=np.float32)
        tcol = c_gold_hi if abs(u) < 0.35 else (c_cream if abs(u) < 0.75 else c_sh_rose)
        canvas.gouache_stroke(t_curve, rads, tcol, alpha=0.86, bristle=0.65, dryness=0.14, seed=seed + 200 + ti)
        if ti % 2 == 0:
            for k in range(3):
                uk = 0.25 + k * 0.30
                qx = lerp(tx0, tx1, uk)
                qy = lerp(ty0, ty1, uk) + wave * 0.3
                _draw_feather_page(qx, qy, 40, 16, math.pi + u * 0.22, "gold_backlit" if k == 2 else "sunrise", True, seed + 240 + ti * 5 + k)

    # --- 3. NOBLE SOARING AVIAN BODY, GRACEFUL S-CURVED NECK & SCULPTED CRESTED HEAD! ---
    # Deep feathered breast, arched crane-like S-neck, sculpted bird head & curved noble beak!
    body_ctrl = [
        (-74, 6), (-42, -18), (12, -24), (62, -22),
        (106, -30), (144, -48), (168, -56),          # graceful S-curved neck rising to noble crown!
        (184, -54), (218, -42), (186, -34),          # sharp majestic avian beak!
        (164, -28), (130, -14), (86, 8),             # throat sweeping into broad feathered chest
        (36, 26), (-20, 30), (-68, 22),
    ]
    b_poly = catmull_rom(xfp(body_ctrl), samples_per_seg=6, closed=True)
    canvas.gouache_poly(b_poly, c_gold_hi, c_warm_mid, alpha=0.99, brush_angle=-0.12, mottle=0.16, seed=seed + 40)
    # Cel underside shadow along feathered breast & neck underside
    b_sh = catmull_rom(xfp([
        (182, -36), (132, -16), (82, 4), (32, 18), (-26, 20), (-72, 16), (-62, 32), (24, 34), (92, 14), (156, -18)
    ]), samples_per_seg=5, closed=True)
    canvas.cel_poly(b_sh, c_sh_rose, alpha=0.62)

    # Flowing layered head-crest paper plumes sweeping proudly back from crown!
    for ci, (ang_c, clen) in enumerate([(2.78, 56), (2.60, 44), (2.94, 38)]):
        _draw_feather_page(166, -54 + ci * 4, clen, 11, ang_c, "gold_backlit", False, seed + 45 + ci)

    # Shingled chest/neck manuscript-page feathers so the body ALSO reads as made of pages!
    for bi in range(10):
        u = bi / 9.0
        px = lerp(-46, 122, u)
        py = lerp(8, -24, u) + math.sin(u * math.pi) * 8.0
        _draw_feather_page(px, py, 32, 15, math.pi + 0.12, "gold_backlit" if bi > 5 else "sunrise", (bi % 2 == 0), seed + 300 + bi)

    # Expressive calm noble eye & beak seam
    eye_p = xfp([(175, -45), (182, -46), (181, -41), (174, -42)])
    canvas.cel_poly(eye_p, hex_rgb("#2e1a12"), alpha=0.95)
    canvas.cel_poly(xfp([(178, -45), (180, -45), (180, -43), (178, -43)]), (1.0, 0.98, 0.85), alpha=0.98)
    canvas.ink_line(xfp([(184, -40)])[0], xfp([(216, -42)])[0], width=1.4 * s, rgb=c_ink, alpha=0.82, seed=seed + 48)
    canvas.ink_curve(xfp(body_ctrl), width=2.0 * s, rgb=c_ink, alpha=0.82, closed=True, wobble=0.25, seed=seed + 49)

    # --- 4. COLOSSAL NEAR WING (IMMENSE, DENSELY FEATHERED IN HANDWRITTEN & ILLUSTRATED PAGES!) ---
    nw_mid_x, nw_mid_y = -68, 22 + wp * 92
    nw_elbow_x, nw_elbow_y = -188, 58 + wp_outer * 135
    nw_tip_x, nw_tip_y = -325, 78 + wp_outer * 158

    # Sculpted primary wing membrane core (rich backlit golden-parchment volume!)
    nw_lead = [(52, -6), (10, 10 + wp * 30), (nw_mid_x, nw_mid_y - 8), (nw_elbow_x, nw_elbow_y - 18), (nw_tip_x, nw_tip_y)]
    nw_trail = [(nw_tip_x, nw_tip_y), (nw_tip_x + 48, nw_tip_y + 42), (nw_elbow_x + 20, nw_elbow_y + 62),
                (nw_mid_x + 8, nw_mid_y + 68), (8, 34 + wp * 18), (52, -6)]
    nw_poly = catmull_rom(xfp(nw_lead + nw_trail[1:-1]), samples_per_seg=6, closed=True)
    canvas.gouache_poly(nw_poly, c_gold_hi, c_warm_mid, alpha=0.98, brush_angle=-0.22, mottle=0.18, seed=seed + 50)

    # Deep cel shadow across lower wing camber for unmistakable anime dimensionality
    nw_sh = catmull_rom(xfp([
        (24, 10 + wp * 18), (nw_mid_x, nw_mid_y + 24), (nw_elbow_x, nw_elbow_y + 24),
        (nw_tip_x + 30, nw_tip_y + 32), (nw_elbow_x + 25, nw_elbow_y + 64), (nw_mid_x + 10, nw_mid_y + 70), (6, 36 + wp * 18)
    ]), samples_per_seg=5, closed=True)
    canvas.cel_poly(nw_sh, c_sh_rose, alpha=0.48)

    # LAYER 1: SPLAYED COLOSSAL PRIMARY FEATHER-PAGES fanning dramatically out of the wingtip!
    for pi in range(11):
        u = pi / 10.0
        px = lerp(nw_elbow_x + 24, nw_tip_x + 12, u)
        py = lerp(nw_elbow_y + 38, nw_tip_y + 8, u)
        # Fan outward like real soaring eagle/crane primaries!
        ang_p = lerp(2.18, 2.95, u) + wp_outer * 0.25
        flen = lerp(64, 118, math.sin(u * math.pi * 0.8 + 0.25))
        _draw_feather_page(px, py, flen, 24, ang_p, "gold_backlit" if u > 0.45 else "sunrise", True, seed + 400 + pi)

    # LAYER 2: SECONDARY & COVERT MANUSCRIPT-PAGE ROWS SHINGLED DENSELY ACROSS THE ENTIRE WING!
    wing_slope = math.atan2(nw_tip_y - (-6), nw_tip_x - 50)
    for row in range(4):
        n_cols = 14 - row
        for ci in range(n_cols):
            u = ci / float(max(1, n_cols - 1))
            # Follow curved wing arch cleanly!
            px = lerp(38, nw_tip_x + 42 + row * 12, u)
            py_lead = lerp(0, nw_tip_y, u) + math.sin(u * math.pi) * (nw_mid_y - lerp(0, nw_tip_y, 0.35)) * 0.55
            py = py_lead + row * lerp(14, 21, math.sin(u * math.pi * 0.85))
            ang_f = wing_slope - 0.12 - row * 0.14 + wp * 0.12
            flen = lerp(36, 56, u) * (1.0 + row * 0.12)
            lmode = "gold_backlit" if row == 0 else ("sunrise" if row < 3 else "warm")
            _draw_feather_page(px, py, flen, 20, ang_f, lmode, True, seed + 500 + row * 30 + ci)

    # ARCHAIC CELESTIAL COMPASS-ROSE & BOTANICAL INK ILLUSTRATIONS VISIBLE RIGHT ACROSS THE WING PAGES!
    ic = xfp([(nw_mid_x - 42, nw_mid_y + 24)])[0]
    for rr in (18 * s, 30 * s, 42 * s):
        rpts = [(ic[0] + math.cos(a) * rr * 1.15, ic[1] + math.sin(a) * rr * 0.72) for a in np.linspace(0, 2 * math.pi, 18, endpoint=False)]
        canvas.ink_curve(rpts, width=1.05 * s, rgb=c_ink, alpha=0.38, closed=True, wobble=0.3, seed=seed + 700 + int(rr))
    for ra in np.linspace(0, 2 * math.pi, 8, endpoint=False):
        canvas.ink_line(ic, (ic[0] + math.cos(ra) * 44 * s, ic[1] + math.sin(ra) * 28 * s),
                        width=0.9 * s, rgb=c_ink, alpha=0.34, wobble=0.2, seed=seed + 720 + int(ra * 10))

    # Radiant sunlit golden rim stroke along the monumental leading wing edge!
    lead_pts = catmull_rom(xfp([(x, y - 3) for x, y in nw_lead]), samples_per_seg=6)
    canvas.gouache_stroke(lead_pts, 4.2 * s, (1.0, 0.99, 0.86), alpha=0.82, bristle=0.55, dryness=0.1, seed=seed + 81)
    canvas.ink_curve(xfp(nw_lead), width=2.2 * s, rgb=c_ink, alpha=0.76, closed=False, wobble=0.3, seed=seed + 80)

    # Loose sunlit paper birds & manuscript sheets peeling off the trailing edge into the golden slipstream!
    for ti in range(16):
        u = 0.22 + ti / 15.0 * 0.78
        px = lerp(-70, nw_tip_x - 30, u) - rng.uniform(18, 62)
        py = lerp(nw_mid_y + 58, nw_tip_y + 52, u) + rng.uniform(-16, 28)
        pw = xfp([(px, py)])[0]
        if ti % 2 == 0:
            draw_paper_bird(canvas, pw[0], pw[1], scale=s * rng.uniform(0.32, 0.58),
                            angle=bank_angle + 0.12 + rng.uniform(-0.2, 0.2),
                            flap_phase=wp * 4.0 + ti * 0.9, fold_t=0.85, lit_mode="gold_backlit", seed=seed + 850 + ti)
        else:
            draw_loose_page(canvas, pw[0], pw[1], scale=s * rng.uniform(0.45, 0.82),
                            angle=bank_angle + rng.uniform(-0.5, 0.5), curl=wp + ti, lit_mode="gold_backlit",
                            draw_script=True, seed=seed + 880 + ti)


# --- SHOT 9: HAND-BRUSHED SUMI-E CALLIGRAPHY ENGINE (ZERO WEB FONTS!) ---
# Each glyph is defined as authentic calligraphic brush strokes: list of [(x, y, pressure), ...]
# Normalized in a 0..1 x 0..1 box per glyph, with expressive hand-brushed flourishes!
_BRUSH_GLYPHS = {
    'F': [
        [(0.18, 0.08, 1.3), (0.15, 0.50, 1.05), (0.10, 0.95, 0.85)],
        [(0.12, 0.10, 1.15), (0.50, 0.06, 1.25), (0.86, 0.03, 0.7)],
        [(0.15, 0.48, 1.05), (0.48, 0.45, 1.0), (0.72, 0.44, 0.55)],
    ],
    'a': [
        [(0.66, 0.44, 0.9), (0.42, 0.38, 1.05), (0.18, 0.56, 1.15), (0.18, 0.84, 1.0),
         (0.42, 0.90, 0.95), (0.64, 0.68, 0.85), (0.68, 0.44, 1.0), (0.66, 0.82, 1.1), (0.82, 0.88, 0.55)],
    ],
    'b': [
        [(0.20, 0.04, 1.15), (0.18, 0.48, 1.05), (0.16, 0.90, 0.95)],
        [(0.20, 0.50, 0.85), (0.52, 0.38, 1.05), (0.74, 0.58, 1.15), (0.64, 0.86, 1.0), (0.20, 0.88, 0.75)],
    ],
    'l': [
        [(0.34, 0.05, 1.15), (0.30, 0.52, 1.05), (0.32, 0.88, 0.95), (0.54, 0.88, 0.5)],
    ],
    'e': [
        [(0.18, 0.64, 0.85), (0.56, 0.60, 0.95), (0.72, 0.46, 0.9), (0.48, 0.36, 1.05),
         (0.18, 0.52, 1.15), (0.20, 0.82, 1.05), (0.52, 0.90, 0.95), (0.78, 0.82, 0.55)],
    ],
    '5': [
        [(0.74, 0.12, 1.1), (0.42, 0.13, 1.15), (0.20, 0.15, 1.05), (0.16, 0.46, 1.0),
         (0.48, 0.40, 1.15), (0.76, 0.56, 1.2), (0.68, 0.84, 1.05), (0.36, 0.92, 0.95), (0.12, 0.84, 0.6)],
    ],
    '.': [
        [(0.32, 0.82, 1.35), (0.38, 0.86, 1.15)],
    ],
    'E': [
        [(0.22, 0.10, 1.1), (0.18, 0.90, 1.0)],
        [(0.20, 0.12, 1.05), (0.76, 0.09, 0.75)],
        [(0.20, 0.49, 0.95), (0.64, 0.47, 0.7)],
        [(0.18, 0.89, 1.0), (0.78, 0.87, 0.75)],
    ],
    'v': [
        [(0.12, 0.40, 1.0), (0.42, 0.88, 1.05), (0.76, 0.38, 0.65)],
    ],
    'r': [
        [(0.22, 0.40, 1.0), (0.20, 0.88, 0.9)],
        [(0.22, 0.54, 0.8), (0.44, 0.40, 1.0), (0.68, 0.44, 0.65)],
    ],
    'y': [
        [(0.14, 0.40, 1.0), (0.42, 0.82, 0.95)],
        [(0.74, 0.40, 0.95), (0.44, 0.84, 1.05), (0.20, 1.16, 0.6)],
    ],
    's': [
        [(0.68, 0.44, 0.9), (0.42, 0.38, 1.0), (0.18, 0.48, 1.0), (0.46, 0.64, 1.05),
         (0.68, 0.78, 1.05), (0.42, 0.90, 0.95), (0.14, 0.84, 0.6)],
    ],
    't': [
        [(0.38, 0.16, 1.05), (0.36, 0.84, 1.0), (0.58, 0.88, 0.6)],
        [(0.16, 0.40, 0.95), (0.62, 0.38, 0.7)],
    ],
    'o': [
        [(0.44, 0.38, 1.0), (0.16, 0.54, 1.1), (0.18, 0.82, 1.05), (0.46, 0.90, 1.0),
         (0.74, 0.74, 1.05), (0.70, 0.46, 0.95), (0.44, 0.38, 0.75)],
    ],
    'g': [
        [(0.66, 0.44, 0.9), (0.38, 0.38, 1.0), (0.16, 0.56, 1.05), (0.22, 0.82, 0.95),
         (0.56, 0.80, 0.9), (0.68, 0.44, 1.0), (0.64, 0.98, 1.05), (0.42, 1.18, 0.9), (0.14, 1.10, 0.55)],
    ],
    'i': [
        [(0.34, 0.42, 1.0), (0.32, 0.88, 0.9)],
        [(0.34, 0.20, 1.2), (0.38, 0.23, 0.95)],
    ],
    'n': [
        [(0.18, 0.40, 1.0), (0.16, 0.88, 0.9)],
        [(0.18, 0.52, 0.85), (0.44, 0.38, 1.05), (0.68, 0.52, 1.05), (0.68, 0.88, 0.85)],
    ],
    'w': [
        [(0.06, 0.40, 1.0), (0.24, 0.88, 1.0), (0.46, 0.52, 0.9), (0.66, 0.88, 1.0), (0.88, 0.40, 0.7)],
    ],
    'h': [
        [(0.18, 0.06, 1.1), (0.16, 0.88, 0.95)],
        [(0.18, 0.52, 0.85), (0.46, 0.38, 1.05), (0.68, 0.54, 1.05), (0.68, 0.88, 0.85)],
    ],
    'k': [
        [(0.18, 0.06, 1.1), (0.16, 0.88, 0.95)],
        [(0.66, 0.38, 0.9), (0.22, 0.64, 1.0), (0.72, 0.88, 0.85)],
    ],
    'p': [
        [(0.20, 0.40, 1.05), (0.18, 1.16, 0.85)],
        [(0.20, 0.48, 0.85), (0.52, 0.38, 1.05), (0.72, 0.58, 1.1), (0.58, 0.86, 1.0), (0.20, 0.86, 0.7)],
    ],
    '"': [
        [(0.22, 0.14, 1.0), (0.18, 0.34, 0.6)],
        [(0.48, 0.14, 1.0), (0.44, 0.34, 0.6)],
    ],
}

# Authentic hand-crafted seal-script / kaisho strokes for Japanese Kanji: 寓 (top) and 話 (bottom)
_KANJI_GUU = [  # 寓 (Fable / allegory)
    # 宀 roof radical
    [(0.48, 0.05, 1.2), (0.50, 0.15, 1.0)],
    [(0.16, 0.16, 1.0), (0.13, 0.28, 0.8)],
    [(0.16, 0.17, 1.1), (0.50, 0.15, 1.15), (0.85, 0.16, 1.15), (0.80, 0.27, 0.8)],
    # 曰/田 upper box
    [(0.26, 0.29, 1.0), (0.28, 0.52, 0.95)],
    [(0.26, 0.29, 1.05), (0.72, 0.28, 1.05), (0.70, 0.52, 0.95)],
    [(0.28, 0.40, 0.9), (0.70, 0.39, 0.9)],
    [(0.28, 0.51, 0.95), (0.70, 0.50, 0.95)],
    # 禸 lower enclosure + central vertical spine + hook
    [(0.18, 0.60, 1.0), (0.18, 0.94, 0.95)],
    [(0.18, 0.61, 1.05), (0.82, 0.59, 1.1), (0.82, 0.92, 1.1), (0.72, 0.95, 0.8)],
    [(0.50, 0.29, 1.05), (0.50, 0.80, 1.0)],
    [(0.34, 0.82, 1.0), (0.64, 0.76, 0.95)],
    [(0.60, 0.69, 0.9), (0.70, 0.84, 1.0)],
]

_KANJI_WA = [  # 話 (Story / tale)
    # 言 (left speech radical)
    [(0.22, 0.08, 1.1), (0.28, 0.16, 0.9)],
    [(0.10, 0.26, 1.05), (0.40, 0.24, 1.0)],
    [(0.14, 0.40, 0.95), (0.36, 0.39, 0.9)],
    [(0.14, 0.53, 0.95), (0.36, 0.52, 0.9)],
    [(0.14, 0.66, 0.95), (0.15, 0.90, 0.9)],
    [(0.14, 0.67, 1.0), (0.37, 0.66, 1.0), (0.35, 0.88, 0.95), (0.15, 0.89, 0.9)],
    # 舌 (right tongue radical)
    [(0.84, 0.10, 1.05), (0.66, 0.18, 1.0), (0.48, 0.22, 0.85)],
    [(0.45, 0.40, 1.05), (0.92, 0.38, 1.05)],
    [(0.68, 0.18, 1.05), (0.68, 0.62, 1.0)],
    [(0.51, 0.63, 1.0), (0.53, 0.92, 0.95)],
    [(0.51, 0.64, 1.05), (0.87, 0.62, 1.05), (0.84, 0.90, 1.0)],
    [(0.53, 0.90, 1.0), (0.85, 0.89, 1.0)],
]


def _draw_brush_text(canvas, text, x_start, y_start, glyph_h, brush_rad,
                     progress, rgb, alpha=0.92, tilt=-0.06, dryness=0.14, seed=901):
    """Progressive organic sumi-e hand-brushed lettering using C++ bristle strokes."""
    if progress <= 0.001:
        return
    # Flatten all strokes across text with cursor advancement
    all_strokes = []
    cx = x_start
    for ch_i, ch in enumerate(text):
        if ch == ' ':
            cx += glyph_h * 0.36
            continue
        strokes = _BRUSH_GLYPHS.get(ch)
        if not strokes:
            cx += glyph_h * 0.35
            continue
        # Natural kerning per glyph
        adv = glyph_h * (0.28 if ch in ('i', 'l', '.') else
                         0.46 if ch in ('t', 'r', 'f', '"') else
                         0.82 if ch in ('w', 'F', '5') else 0.62)
        gw = glyph_h * (0.78 if ch in ('w', 'F', '5', 'E') else 0.64)
        for st in strokes:
            pts = []
            rads = []
            for gx, gy, pr in st:
                # Slight organic calligraphic baseline rhythm
                px = cx + gx * gw + (1.0 - gy) * glyph_h * (-tilt)
                py = y_start + gy * glyph_h + math.sin(ch_i * 1.7) * (glyph_h * 0.018)
                pts.append((px, py))
                rads.append(brush_rad * pr)
            all_strokes.append((pts, rads))
        cx += adv

    total_st = len(all_strokes)
    if total_st == 0:
        return
    # Progressive continuous brush write reveal!
    exact_pos = progress * total_st
    for si, (pts, rads) in enumerate(all_strokes):
        if si >= exact_pos:
            break
        local_p = min(1.0, exact_pos - si)
        curve = catmull_rom(pts, samples_per_seg=8, closed=False)
        r_interp = np.interp(np.linspace(0, 1, len(curve)), np.linspace(0, 1, len(rads)), rads).astype(np.float32)
        n_show = max(2, int(len(curve) * local_p))
        sub_c = curve[:n_show]
        sub_r = r_interp[:n_show]
        # Taper tip organically on stroke end
        if n_show > 3:
            sub_r[-1] *= 0.45
            sub_r[0] *= 0.72
        canvas.gouache_stroke(sub_c, sub_r, rgb, alpha=alpha,
                              bristle=0.68, edge_pool=0.22, dryness=dryness, seed=seed + si * 17)


def draw_hanko_seal(canvas, cx, cy, size, press_t, seed=950):
    """
    Authentic carved Japanese vermilion stone hanko stamp reading 寓話
    (pressed onto aged parchment with cinnabar pigment texture & chipped stone rim!).
    """
    if press_t <= 0.01:
        return
    # Slight realistic stamp settle scale
    sc = lerp(1.08, 1.0, smoothstep(0.0, 0.45, press_t))
    a = smoothstep(0.0, 0.35, press_t) * 0.90
    s = size * sc
    red = hex_rgb("#b92b22")
    red_dark = hex_rgb("#96201a")
    paper_cream = hex_rgb("#f4ebd5")

    # Slightly organic carved rounded-square red hanko stamp body (vertical 1:1.75 classic artist seal!)
    hw = s * 0.44
    hh = s * 0.80
    # Carved stone border with slight hand-chipped corners
    border_pts = [
        (cx - hw, cy - hh + 3), (cx - hw + 3, cy - hh),
        (cx + hw - 3, cy - hh), (cx + hw, cy - hh + 3),
        (cx + hw, cy + hh - 3), (cx + hw - 3, cy + hh),
        (cx - hw + 3, cy + hh), (cx - hw, cy + hh - 3),
    ]
    # Classic red-frame + red kanji shumon (vermilion relief on cream paper) — crisp and unmistakable!
    # Outer carved vermilion frame (dry-brush stone texture!)
    frame_ring = border_pts + [border_pts[0]]
    canvas.gouache_stroke(catmull_rom(frame_ring, samples_per_seg=4), max(1.6, s * 0.065),
                          red, alpha=a, bristle=0.55, edge_pool=0.18, dryness=0.28, seed=seed)

    # Top kanji: 寓  (inside upper half of seal)
    def _draw_kanji(strokes, ox, oy, kw, kh, kseed):
        for si, st in enumerate(strokes):
            pts = [(ox + x * kw, oy + y * kh) for x, y, _ in st]
            rads = [max(1.05, s * 0.044 * pr) for _, _, pr in st]
            curve = catmull_rom(pts, samples_per_seg=6, closed=False)
            r_arr = np.interp(np.linspace(0, 1, len(curve)), np.linspace(0, 1, len(rads)), rads).astype(np.float32)
            canvas.gouache_stroke(curve, r_arr, red_dark, alpha=a,
                                  bristle=0.5, edge_pool=0.15, dryness=0.24, seed=kseed + si * 11)

    pad_x = hw * 0.72
    _draw_kanji(_KANJI_GUU, cx - pad_x, cy - hh * 0.82, pad_x * 2.0, hh * 0.76, seed + 10)
    _draw_kanji(_KANJI_WA, cx - pad_x, cy + hh * 0.04, pad_x * 2.0, hh * 0.76, seed + 40)


def draw_final_page_ink(canvas, page_cx, page_cy, page_scale,
                        bloom_t, title_t, seal_t, sub_t, paw_x, paw_y, seed=901):
    """
    Shot 9 Finale ink choreography on the last blank page:
    1. Sumi ink blooms organically from under the fox's paw (bloom_t)
    2. Hand-brushed 'Fable 5.5' writes confidently across the center (title_t)
    3. Carved vermilion hanko seal '寓話' presses below it (seal_t)
    4. Hand-brushed '"Every story begins with a blank page."' appears below (sub_t)
    """
    s = page_scale
    ink_col = hex_rgb("#1c1512")

    # 1. Capillary sumi-e ink bloom spreading gently from beneath the fox's paw pad on the corner margin
    if bloom_t > 0.01:
        br = smoothstep(0.0, 1.0, bloom_t) * 22.0 * s
        canvas.gouache_dab(paw_x, paw_y, br * 1.15, br * 0.85, 0.25, ink_col,
                           alpha=0.68 * min(1.0, bloom_t * 1.5), bristle=0.65, edge_pool=0.38, dryness=0.20, seed=seed)
        # Subtle delicate capillary ink halo fading smoothly into handmade paper grain
        canvas.gouache_dab(paw_x + 8 * s, paw_y - 4 * s, br * 1.55, br * 1.15, -0.15, ink_col,
                           alpha=0.18 * bloom_t, bristle=0.8, edge_pool=0.25, dryness=0.35, seed=seed + 2)

    # 2. Hand-brushed 'Fable 5.5'
    _draw_brush_text(canvas, "Fable 5.5", page_cx - 142 * s, page_cy - 76 * s,
                     glyph_h=56.0 * s, brush_rad=3.3 * s, progress=title_t,
                     rgb=ink_col, alpha=0.94, tilt=-0.08, dryness=0.14, seed=seed + 20)

    # 3. Carved vermilion hanko seal reading 寓話
    draw_hanko_seal(canvas, page_cx, page_cy + 30 * s, size=34.0 * s, press_t=seal_t, seed=seed + 60)

    # 4. Smaller hand-brushed tagline: "Every story begins with a blank page."
    _draw_brush_text(canvas, '"Every story begins with a blank page."',
                     page_cx - 188 * s, page_cy + 82 * s,
                     glyph_h=17.5 * s, brush_rad=1.05 * s, progress=sub_t,
                     rgb=hex_rgb("#2a201b"), alpha=0.88, tilt=-0.05, dryness=0.16, seed=seed + 90)
