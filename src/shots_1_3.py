"""
Shots 1, 2, and 3 of "THE LAST PAGE" (Fable 5.5 Launch Film):
  - Shot 1: Before Dawn (0:00 - 0:07, frames 0..167)
  - Shot 2: The Reading Hall (0:07 - 0:14, frames 168..335)
  - Shot 3: The Fox (0:14 - 0:18, frames 336..431)
"""
import math
import numpy as np
from engine import (
    Canvas, W_FILM, H_FILM, FPS, catmull_rom, lerp, lerp_rgb,
    smoothstep, ease_in_out, ease_out_cubic, hex_rgb,
    draw_cel_layer, composite_cel, INK_SEPIA, INK_COOL
)
from fox_art import (
    draw_fox_full_side, draw_fox_closeup, draw_paper_lantern,
    PALETTE_MOON_LANTERN
)

_BG_CACHE = {}


def _draw_gnarled_pine(c, base_x, base_y, scale, flip=1.0, lit="night", seed=101):
    """Paint a gnarled Japanese red pine (Pinus densiflora) in Kazuo Oga gouache brushwork."""
    s = scale
    f = flip
    rng = np.random.default_rng(seed)

    if lit == "night":
        bark_d = hex_rgb("#1c1c28")
        bark_m = hex_rgb("#31303f")
        bark_hi = hex_rgb("#52546c")
        p_d = hex_rgb("#14222c")
        p_m = hex_rgb("#243e47")
        p_hi = hex_rgb("#486d75")
        rim = (0.7, -0.7)
    else:  # sunrise
        bark_d = hex_rgb("#2c1d1c")
        bark_m = hex_rgb("#52362a")
        bark_hi = hex_rgb("#b07449")
        p_d = hex_rgb("#1f3028")
        p_m = hex_rgb("#3b5a3d")
        p_hi = hex_rgb("#b59c54")
        rim = (0.85, -0.5)

    # Twisted trunk spline
    trunk = [
        (base_x, base_y),
        (base_x - 14 * s * f, base_y - 38 * s),
        (base_x + 12 * s * f, base_y - 84 * s),
        (base_x - 6 * s * f, base_y - 128 * s),
        (base_x + 18 * s * f, base_y - 165 * s),
    ]
    t_curve = catmull_rom(trunk, samples_per_seg=8)
    rads = np.linspace(13.0 * s, 3.2 * s, len(t_curve), dtype=np.float32)
    c.gouache_stroke(t_curve, rads, bark_d, alpha=0.98, bristle=0.72, edge_pool=0.18, seed=seed)
    c.gouache_stroke(t_curve + np.array([2.0 * s * f, -1.0 * s], dtype=np.float32),
                     rads * 0.58, bark_m, alpha=0.78, bristle=0.75, dryness=0.22, seed=seed + 1)
    c.gouache_stroke(t_curve + np.array([3.5 * s * f, -1.5 * s], dtype=np.float32),
                     rads * 0.28, bark_hi, alpha=0.45, bristle=0.8, dryness=0.35, seed=seed + 2)

    # Spreading gnarled limbs + layered Oga pine needle fan pads
    limbs = [
        ([(base_x + 4 * s * f, base_y - 72 * s), (base_x - 36 * s * f, base_y - 86 * s), (base_x - 78 * s * f, base_y - 80 * s)], 46 * s, 22 * s),
        ([(base_x + 8 * s * f, base_y - 96 * s), (base_x + 44 * s * f, base_y - 108 * s), (base_x + 76 * s * f, base_y - 102 * s)], 48 * s, 21 * s),
        ([(base_x - 2 * s * f, base_y - 124 * s), (base_x - 42 * s * f, base_y - 140 * s), (base_x - 74 * s * f, base_y - 134 * s)], 52 * s, 24 * s),
        ([(base_x + 8 * s * f, base_y - 148 * s), (base_x + 36 * s * f, base_y - 162 * s), (base_x + 62 * s * f, base_y - 156 * s)], 44 * s, 20 * s),
        ([(base_x + 12 * s * f, base_y - 162 * s), (base_x - 4 * s * f, base_y - 182 * s)], 58 * s, 26 * s),
    ]
    for li, (lpts, prx, pry) in enumerate(limbs):
        lc = catmull_rom(lpts, samples_per_seg=6)
        lr = np.linspace(5.2 * s, 1.8 * s, len(lc), dtype=np.float32)
        c.gouache_stroke(lc, lr, bark_d, alpha=0.96, bristle=0.7, seed=seed + 10 + li)
        tip = lpts[-1]
        mid = lpts[1]
        c.pine_cluster(tip[0], tip[1] - 4 * s, prx, pry, p_d, p_m, p_hi, rim_dir=rim, seed=seed + 100 + li * 17)
        c.pine_cluster(mid[0], mid[1] - 6 * s, prx * 0.72, pry * 0.78, p_d, p_m, p_hi, rim_dir=rim, seed=seed + 200 + li * 17)


def _build_shot1_bg():
    """Shot 1 Master Gouache Background: Pre-dawn cliff library tower with cracked copper dome above sea of clouds."""
    c = Canvas(W_FILM, H_FILM, grain_seed=101)

    # 1. Pre-dawn deep blue-violet to faint silver-rose horizon watercolor/gouache sky
    c.fill_sky_wash([
        (0.00, hex_rgb("#111730")),
        (0.24, hex_rgb("#1c2447")),
        (0.46, hex_rgb("#2e3762")),
        (0.62, hex_rgb("#4b4c77")),
        (0.72, hex_rgb("#756888")),
        (0.80, hex_rgb("#a08998")),
        (1.00, hex_rgb("#484d72")),
    ], brush_strength=0.055, seed=101)

    # Faint paling stars high in the indigo sky (subtle, delicate!)
    rng = np.random.default_rng(109)
    for _ in range(55):
        sx = rng.uniform(20, W_FILM - 20)
        sy = rng.uniform(12, H_FILM * 0.42)
        sr = rng.uniform(0.8, 1.8)
        c.add_glow(sx, sy, sr * 2.5, hex_rgb("#dce4ff"), intensity=rng.uniform(0.18, 0.55), power=2.4)

    # Soft distant pre-dawn horizon glow band on the right
    c.add_glow(W_FILM * 0.86, H_FILM * 0.62, 340, hex_rgb("#c5a4a8"), intensity=0.22, power=2.2)

    # Wispy high twilight clouds across upper sky
    for i, (cx, cy, rx, ry) in enumerate([
        (820, 145, 220, 26), (1080, 195, 240, 32), (620, 230, 180, 22),
        (980, 310, 260, 28), (1180, 355, 200, 25), (140, 170, 190, 26)
    ]):
        c.cloud(cx, cy, rx, ry, hex_rgb("#262d54"), hex_rgb("#3e456e"), hex_rgb("#7d7694"),
                sun_dir=(0.7, 0.4), alpha=0.52, seed=120 + i * 19)

    # 2. VAST BLUE-VIOLET SEA OF CLOUDS (layered from far horizon to near foreground!)
    # Far misty horizon cloud layer
    for i in range(18):
        cx = -40 + i * 82 + rng.uniform(-22, 22)
        cy = 435 + rng.uniform(-16, 18)
        c.cloud(cx, cy, rng.uniform(95, 165), rng.uniform(28, 48),
                hex_rgb("#3b416a"), hex_rgb("#5a5f88"), hex_rgb("#9a92aa"),
                sun_dir=(0.6, -0.6), alpha=0.82, seed=200 + i * 13)
    # Mid cloud billows
    for i in range(16):
        cx = -60 + i * 94 + rng.uniform(-28, 28)
        cy = 505 + rng.uniform(-20, 24)
        c.cloud(cx, cy, rng.uniform(120, 210), rng.uniform(44, 72),
                hex_rgb("#2b3259"), hex_rgb("#48507a"), hex_rgb("#8888ab"),
                sun_dir=(0.55, -0.7), alpha=0.90, seed=300 + i * 17)
    # Near billowing cloud ocean sweeping across bottom right
    for i in range(12):
        cx = 280 + i * 105 + rng.uniform(-30, 30)
        cy = 605 + rng.uniform(-24, 34)
        c.cloud(cx, cy, rng.uniform(145, 240), rng.uniform(62, 96),
                hex_rgb("#1d2342"), hex_rgb("#343c65"), hex_rgb("#6d7298"),
                sun_dir=(0.5, -0.75), alpha=0.95, seed=400 + i * 23)

    # 3. CRAGGY MOSSY CLIFF RISING ABOVE THE CLOUDS (left-center!)
    cliff_main = [
        (-20, 695), (-10, 470), (75, 435), (175, 412), (255, 392),
        (365, 385), (465, 398), (528, 445), (568, 530), (610, 630), (635, 695)
    ]
    c.gouache_poly(cliff_main, hex_rgb("#343c4c"), hex_rgb("#181e2c"),
                   alpha=1.0, brush_angle=1.15, mottle=0.26, bristle_scale=1.2, seed=501)

    # Faceted rock planes & mossy ledges on cliff face
    rock_facets = [
        ([(85, 440), (240, 415), (275, 515), (125, 560), (45, 510)], hex_rgb("#485060"), hex_rgb("#262d3d")),
        ([(240, 415), (445, 405), (495, 490), (355, 540), (275, 515)], hex_rgb("#3d4656"), hex_rgb("#1e2536")),
        ([(355, 540), (495, 490), (565, 595), (440, 690), (305, 685)], hex_rgb("#2a3244"), hex_rgb("#151b28")),
        ([(125, 560), (275, 515), (340, 688), (85, 688)], hex_rgb("#232a3b"), hex_rgb("#141925")),
    ]
    for fi, (fpts, ct, cb) in enumerate(rock_facets):
        c.gouache_poly(fpts, ct, cb, alpha=0.92, brush_angle=0.8 + fi * 0.25, mottle=0.28, seed=510 + fi)
        c.ink_polygon(fpts, width=1.1, rgb=INK_COOL, alpha=0.45, wobble=0.55, seed=520 + fi)

    # Mossy turf & fern cushions clinging along cliff crown and crevices
    for mi in range(38):
        mx = rng.uniform(25, 520)
        my = lerp(445, 400, smoothstep(40, 380, mx)) + rng.uniform(-8, 125)
        if my > 660:
            continue
        c.gouache_dab(mx, my, rng.uniform(14, 34), rng.uniform(6, 15), rng.uniform(-0.3, 0.3),
                      hex_rgb("#28433c") if mi % 2 == 0 else hex_rgb("#38584a"),
                      alpha=0.82, bristle=0.75, dryness=0.18, seed=540 + mi)

    # 4. ANCIENT STONE LIBRARY TOWER WITH CRACKED VERDIGRIS COPPER DOME!
    tx, ty = 372, 275  # Tower center
    tw = 104           # Half-width of circular stone tower

    # Main cylindrical stone drum
    tower_poly = [
        (tx - tw, ty - 62), (tx + tw, ty - 62),
        (tx + tw + 8, ty + 148), (tx - tw - 8, ty + 148)
    ]
    c.gouache_poly(tower_poly, hex_rgb("#656873"), hex_rgb("#3f4453"),
                   alpha=1.0, brush_angle=0.05, mottle=0.22, seed=601)

    # Cylindrical left-side cool twilight shadow + right-side subtle pre-dawn rim highlight!
    c.gouache_poly([
        (tx - tw, ty - 62), (tx - 18, ty - 62), (tx - 10, ty + 148), (tx - tw - 8, ty + 148)
    ], hex_rgb("#373d52"), hex_rgb("#262b3e"), alpha=0.62, brush_angle=0.0, mottle=0.18, seed=602)
    c.gouache_poly([
        (tx + 55, ty - 62), (tx + tw, ty - 62), (tx + tw + 8, ty + 148), (tx + 62, ty + 148)
    ], hex_rgb("#888491"), hex_rgb("#5e6070"), alpha=0.38, brush_angle=0.0, mottle=0.15, seed=603)

    # Individually painted weathered ashlar stone blocks across the tower!
    for row in range(13):
        ry0 = ty - 56 + row * 15.5
        ry1 = ry0 + 14.0
        n_cols = 7
        off = 0.5 if row % 2 == 1 else 0.0
        for col in range(n_cols):
            u0 = (col + off) / n_cols
            u1 = min(1.0, (col + 1 + off) / n_cols)
            if u0 >= 1.0:
                continue
            bx0 = tx - tw + u0 * (2 * tw)
            bx1 = tx - tw + u1 * (2 * tw)
            arch = math.sin((u0 + u1) * 0.5 * math.pi) * 4.5
            sv = rng.uniform(-0.07, 0.07)
            light_s = 0.72 + 0.36 * (u0 + u1) * 0.5
            sr = max(0.0, min(1.0, (0.43 + sv) * light_s))
            sg = max(0.0, min(1.0, (0.44 + sv + (0.04 if rng.random() < 0.25 else 0.0)) * light_s))
            sb = max(0.0, min(1.0, (0.49 + sv) * light_s))
            bpts = [(bx0 + 1, ry0 + arch), (bx1 - 1, ry0 + arch), (bx1 - 1, ry1 + arch), (bx0 + 1, ry1 + arch)]
            c.gouache_poly(bpts, (sr, sg, sb), (sr * 0.88, sg * 0.88, sb * 0.90), alpha=0.82, mottle=0.20, seed=620 + row * 13 + col)
        c.ink_curve([(tx - tw, ry1), (tx, ry1 + 4.5), (tx + tw, ry1)], width=0.85, rgb=INK_COOL, alpha=0.45, wobble=0.35, seed=680 + row)

    # Ornate carved stone cornice & parapet ring below the dome (crisp ink_polygon!)
    cornice = [(tx - tw - 12, ty - 74), (tx + tw + 12, ty - 74), (tx + tw + 6, ty - 56), (tx - tw - 6, ty - 56)]
    c.gouache_poly(cornice, hex_rgb("#787985"), hex_rgb("#484c5c"), alpha=1.0, mottle=0.18, seed=700)
    c.ink_polygon(cornice, width=1.4, rgb=INK_COOL, closed=True, wobble=0.28, seed=701)

    # GRAND CRACKED OXIDIZED VERDIGRIS-GREEN COPPER DOME!
    dome_pts = []
    for k in range(25):
        a = math.pi + (k / 24.0) * math.pi
        dx = math.cos(a) * (tw + 3)
        dy = math.sin(a) * 116.0 - (math.sin(a) ** 3) * 10.0
        dome_pts.append((tx + dx, ty - 72 + dy))
    dome_pts.append((tx + tw + 3, ty - 70))
    dome_pts.append((tx - tw - 3, ty - 70))
    c.gouache_poly(dome_pts, hex_rgb("#68a196"), hex_rgb("#35615e"),
                   alpha=1.0, brush_angle=-0.35, mottle=0.28, bristle_scale=1.1, seed=710)

    for pi in range(55):
        ang = rng.uniform(math.pi + 0.12, 2 * math.pi - 0.12)
        rad_f = rng.uniform(0.25, 0.96)
        px = tx + math.cos(ang) * (tw * rad_f)
        py = ty - 72 + math.sin(ang) * (112 * rad_f)
        if py > ty - 73:
            continue
        is_right = px > tx + 10
        col = hex_rgb("#8ec2b3") if (is_right and rng.random() < 0.65) else (
              hex_rgb("#26494a") if px < tx - 20 else hex_rgb("#4a7c73"))
        if rng.random() < 0.18:
            col = hex_rgb("#5a4a3f")
        c.gouache_dab(px, py, rng.uniform(10, 26), rng.uniform(6, 14), rng.uniform(-0.8, 0.8),
                      col, alpha=0.58, bristle=0.72, edge_pool=0.18, dryness=0.22, seed=730 + pi)

    for rib_u in (-0.78, -0.45, -0.14, 0.18, 0.50, 0.80):
        rpts = []
        for k in range(9):
            t = k / 8.0
            rx = tx + rib_u * (tw + 2) * math.cos(t * math.pi * 0.5)
            ry = ty - 72 - math.sin(t * math.pi * 0.5) * 116.0
            rpts.append((rx, ry))
        c.ink_curve(rpts, width=1.6, rgb=hex_rgb("#1c3638"), alpha=0.72, wobble=0.35, seed=780 + int(rib_u * 20))

    crack = [
        (tx + 24, ty - 164), (tx + 34, ty - 142), (tx + 26, ty - 122),
        (tx + 40, ty - 98), (tx + 36, ty - 76)
    ]
    c.ink_curve(crack, width=2.2, rgb=hex_rgb("#141a24"), alpha=0.88, wobble=0.45, seed=795)
    c.ink_curve([(x + 2, y) for x, y in crack], width=1.0, rgb=hex_rgb("#a0cfc0"), alpha=0.55, wobble=0.3, seed=796)

    c.ink_curve([(tx, ty - 186), (tx, ty - 216)], width=2.4, rgb=hex_rgb("#2a4a48"), wobble=0.2, seed=798)
    c.gouache_dab(tx, ty - 190, 7, 5, 0.0, hex_rgb("#6ea498"), alpha=0.95, seed=799)

    for side in (-1, 1):
        dx = tx + side * (tw - 14)
        dy = ty - 84
        turret = [(dx - 16, dy - 18), (dx + 16, dy - 18), (dx + 18, dy + 14), (dx - 18, dy + 14)]
        c.gouache_poly(turret, hex_rgb("#6d707e"), hex_rgb("#424756"), alpha=1.0, mottle=0.2, seed=810 + side)
        cap = [(dx - 18, dy - 18), (dx, dy - 36), (dx + 18, dy - 18)]
        c.gouache_poly(cap, hex_rgb("#5d938a"), hex_rgb("#315756"), alpha=1.0, mottle=0.2, seed=812 + side)
        c.ink_polygon(turret, width=1.2, rgb=INK_COOL, closed=True, wobble=0.22, seed=814 + side)
        c.ink_polygon(cap, width=1.2, rgb=INK_COOL, closed=True, wobble=0.22, seed=816 + side)

    # Arched Library Window midway up the tower (dark interior frame ready for moving warm lantern!)
    wx, wy = tx + 22, ty + 28
    win_arch = [
        (wx - 17, wy + 26), (wx - 17, wy - 8), (wx - 11, wy - 22),
        (wx, wy - 27), (wx + 11, wy - 22), (wx + 17, wy - 8), (wx + 17, wy + 26)
    ]
    # Recessed stone surround
    win_frame = [(wx + (x - wx) * 1.24, wy + (y - wy) * 1.18) for x, y in win_arch]
    c.gouache_poly(win_frame, hex_rgb("#4c5060"), hex_rgb("#2e3342"), alpha=1.0, mottle=0.18, seed=820)
    c.cel_poly(catmull_rom(win_arch, samples_per_seg=4, closed=True), hex_rgb("#131522"), alpha=1.0)
    c.ink_curve(win_arch, width=1.8, rgb=INK_COOL, closed=True, wobble=0.25, seed=821)

    # Thick climbing ivy draping organically across tower masonry!
    ivy_vines = [
        [(tx - 88, ty + 145), (tx - 65, ty + 88), (tx - 48, ty + 32), (tx - 26, ty - 28), (tx - 10, ty - 62)],
        [(tx - 24, ty + 145), (tx - 12, ty + 96), (tx - 4, ty + 48), (tx + 10, ty - 14)],
        [(tx + 88, ty + 130), (tx + 96, ty + 62), (tx + 82, ty - 4), (tx + 66, ty - 54)],
    ]
    for vi, vine in enumerate(ivy_vines):
        vc = catmull_rom(vine, samples_per_seg=8)
        c.ink_curve(vc, width=1.6, rgb=hex_rgb("#182b24"), alpha=0.85, wobble=0.45, seed=830 + vi)
        for p in vc[::2]:
            for _ in range(3):
                lx = p[0] + rng.uniform(-14, 14)
                ly = p[1] + rng.uniform(-10, 10)
                col = hex_rgb("#1e3932") if rng.random() < 0.55 else hex_rgb("#355c4d")
                c.gouache_dab(lx, ly, rng.uniform(5.5, 11.0), rng.uniform(3.5, 6.5),
                              rng.uniform(-1.5, 1.5), col, alpha=0.88, bristle=0.6, seed=840 + int(lx + ly))

    # 5. GNARLED OLD JAPANESE PINES CLINGING TO THE CLIFF AROUND THE TOWER!
    _draw_gnarled_pine(c, 185, 455, scale=1.22, flip=1.0, lit="night", seed=860)
    _draw_gnarled_pine(c, 492, 468, scale=0.88, flip=-1.0, lit="night", seed=890)
    _draw_gnarled_pine(c, 75, 515, scale=0.95, flip=1.0, lit="night", seed=920)

    # Hand-inked crisp outer tower contours
    c.ink_curve([(tx - tw, ty - 62), (tx - tw - 8, ty + 148)], width=1.6, rgb=INK_COOL, alpha=0.78, wobble=0.35, seed=940)
    c.ink_curve([(tx + tw, ty - 62), (tx + tw + 8, ty + 148)], width=1.6, rgb=INK_COOL, alpha=0.78, wobble=0.35, seed=941)
    c.ink_curve(dome_pts[:-2], width=1.8, rgb=INK_COOL, alpha=0.82, wobble=0.35, seed=942)

    # Subtle mist veil hugging the cliff base where it meets the cloud sea
    for i in range(9):
        c.cloud(80 + i * 72, 625 + rng.uniform(-16, 18), rng.uniform(95, 165), rng.uniform(32, 52),
                hex_rgb("#262d50"), hex_rgb("#3f4770"), hex_rgb("#6e7398"),
                sun_dir=(0.5, -0.7), alpha=0.42, seed=960 + i)

    return c


def render_shot1(frame_in_shot, total_frames):
    """Shot 1: Before Dawn (0:00-0:07). Wind first on black, fade up, moving warm window light, swaying pampas grass."""
    if "shot1" not in _BG_CACHE:
        _BG_CACHE["shot1"] = _build_shot1_bg()
    c = _BG_CACHE["shot1"].copy()
    t = frame_in_shot / float(FPS)

    # Stepped anime timing on 2s for foreground pampas grass & candle flicker
    t2 = (frame_in_shot // 2) * 2 / float(FPS)

    # 1. One small warm lantern light moving slowly across the arched tower window (0:02.2 - 0:06.2)
    wx, wy = 394, 303
    if t > 1.8:
        lt = smoothstep(2.0, 6.2, t)
        lx = lerp(wx - 12.0, wx + 11.0, lt)
        ly = wy + 10.0 - math.sin(t * 3.5) * 1.2
        flick = 0.88 + 0.12 * math.sin(t2 * 14.0)
        # Warm interior glow clipped softly inside window arch
        c.add_glow(lx, ly, 16.0, (1.0, 0.78, 0.35), intensity=0.82 * flick, power=1.7)
        c.add_glow(lx, ly, 42.0, (1.0, 0.62, 0.22), intensity=0.32 * flick, power=2.4)
        # Tiny bright lantern core dot
        c.gouache_dab(lx, ly, 3.2, 4.2, 0.0, (1.0, 0.96, 0.78), alpha=0.96, bristle=0.1, seed=11)
        # Warm subtle bounce on the window's bottom stone sill
        c.add_glow(lx, wy + 25, 20.0, (1.0, 0.72, 0.30), intensity=0.28 * flick, power=2.0)

    # 2. Foreground Pampas Grass (susuki) swaying gently in the pre-dawn wind!
    # Layered dark silhouettes in bottom-left and bottom-right corners
    rng = np.random.default_rng(144)
    grass_tufts = []
    # Right foreground hillside grass
    for i in range(28):
        bx = W_FILM - rng.uniform(-10, 390)
        by = H_FILM + 12
        h_blade = rng.uniform(75, 225)
        lean = rng.uniform(-0.35, -0.05)
        plume = (i % 3 == 0)
        grass_tufts.append((bx, by, h_blade, lean, plume, rng.uniform(0, 6.28)))
    # Left lower foreground grass
    for i in range(18):
        bx = rng.uniform(-10, 260)
        by = H_FILM + 12
        h_blade = rng.uniform(65, 190)
        lean = rng.uniform(0.05, 0.38)
        plume = (i % 3 == 0)
        grass_tufts.append((bx, by, h_blade, lean, plume, rng.uniform(0, 6.28)))

    for gi, (bx, by, hb, lean, has_plume, ph) in enumerate(grass_tufts):
        # Gentle rhythmic pre-dawn wind wave (animated on 2s!)
        sway = math.sin(t2 * 1.65 + ph + bx * 0.006) * 18.0 + math.sin(t2 * 3.1 + ph) * 5.0
        p0 = (bx, by)
        p1 = (bx + lean * hb * 0.45 + sway * 0.35, by - hb * 0.52)
        p2 = (bx + lean * hb + sway, by - hb)
        col_g = hex_rgb("#111524") if gi % 2 == 0 else hex_rgb("#1a2035")
        c.ink_curve([p0, p1, p2], width=3.4 if has_plume else 2.4, rgb=col_g, alpha=0.95,
                    taper_start=False, taper_end=True, wobble=0.3, seed=1500 + gi)
        if has_plume:
            # Soft feathery silver-lavender pampas plume swaying at tip!
            tip_ang = math.atan2(p2[1] - p1[1], p2[0] - p1[0])
            for pk in range(5):
                u = pk / 4.0
                px = lerp(p1[0], p2[0], 0.58 + u * 0.45) + sway * 0.08 * u
                py = lerp(p1[1], p2[1], 0.58 + u * 0.45)
                c.gouache_dab(px, py, 14.0 - u * 5.0, 5.2 - u * 1.5, tip_ang + 0.12,
                              hex_rgb("#5a5c7a") if pk > 2 else hex_rgb("#31354e"),
                              alpha=0.72, bristle=0.85, dryness=0.35, seed=1700 + gi * 7 + pk)

    # 3. 35mm theatrical satuei finish
    c.satuei(bloom_thresh=0.65, bloom_strength=0.36, grain_amt=0.022, vignette_amt=0.28, warm_shift=-0.1, frame_idx=frame_in_shot)

    # 4. Opening black hold (0:00 - 0:00.9 wind comes first!) -> gentle fade up (0:00.9 - 0:02.4)
    if t < 0.85:
        c.fade(1.0)
    elif t < 2.45:
        c.fade(1.0 - smoothstep(0.85, 2.45, t))

    return c


def _paint_book_row(c, x0, y_shelf_bot, x1, shelf_h, lit_x, lit_strength, seed=100, moss_prob=0.18):
    """
    Paint a genuinely unique, individualized Studio Ghibli row of antique books:
    varied heights, widths, lean angles, sagging clusters, sun-faded gouache spines,
    raised leather bands, horizontal stacked piles, and creeping soft green moss!
    """
    rng = np.random.default_rng(seed)
    # Authentic Ghibli muted antique bookbinding palette (never neon, never uniform!)
    book_cols = [
        hex_rgb("#6e3531"), hex_rgb("#804b36"), hex_rgb("#8c6b3f"), hex_rgb("#5c5a3e"),
        hex_rgb("#3d4d58"), hex_rgb("#4c3a4e"), hex_rgb("#7c6854"), hex_rgb("#55382e"),
        hex_rgb("#6b593c"), hex_rgb("#394842"), hex_rgb("#88755c"), hex_rgb("#483834"),
    ]
    x = x0 + rng.uniform(2, 6)
    bi = 0
    while x < x1 - 10:
        # Occasional gap or leaning book!
        if rng.random() < 0.08:
            x += rng.uniform(8, 22)
            continue
        bw = rng.uniform(9.5, 21.0)
        if x + bw > x1 - 3:
            break
        bh = shelf_h * rng.uniform(0.58, 0.89)
        lean = rng.uniform(-0.18, 0.18) if rng.random() < 0.25 else rng.uniform(-0.04, 0.04)
        top_dx = math.sin(lean) * bh
        col = book_cols[int(rng.integers(0, len(book_cols)))]

        # Lighting modulation by distance from moonlight shaft!
        dist_lit = abs((x + bw * 0.5) - lit_x)
        moon_f = max(0.0, 1.0 - dist_lit / 320.0) * lit_strength
        shade_f = 0.52 + 0.55 * moon_f + rng.uniform(-0.07, 0.07)
        ct = tuple(max(0.0, min(1.0, col[k] * shade_f + (0.06 * moon_f if k == 2 else 0.02 * moon_f))) for k in range(3))
        cb = tuple(max(0.0, min(1.0, ct[k] * 0.72)) for k in range(3))

        pts = [
            (x + top_dx, y_shelf_bot - bh),
            (x + bw + top_dx, y_shelf_bot - bh),
            (x + bw, y_shelf_bot),
            (x, y_shelf_bot),
        ]
        c.gouache_poly(pts, ct, cb, alpha=0.96, brush_angle=1.5, mottle=0.22, seed=seed + bi * 13)

        # Raised leather spine bands / faded gold-leaf accent stripes
        if bw > 11 and rng.random() < 0.65:
            for band_f in (0.18, 0.78):
                by = y_shelf_bot - bh * band_f
                bx_off = top_dx * band_f
                band_col = lerp_rgb(ct, hex_rgb("#c4a86e"), 0.45)
                c.ink_line((x + bx_off + 1.5, by), (x + bx_off + bw - 1.5, by),
                           width=1.1, rgb=band_col, alpha=0.58, wobble=0.15, seed=seed + bi * 19 + int(band_f * 10))

        # Crisp hand-inked dark outline separating each book (ink_polygon -> zero oval overshoot!)
        c.ink_polygon(pts, width=1.05, rgb=INK_COOL, alpha=0.72, closed=True, wobble=0.18, seed=seed + bi * 23)

        # Occasional soft green moss clinging along book top/spine!
        if rng.random() < moss_prob:
            mx = x + top_dx + bw * 0.5
            my = y_shelf_bot - bh + rng.uniform(-2, 6)
            c.gouache_dab(mx, my, rng.uniform(5, 12), rng.uniform(3, 6), rng.uniform(-0.4, 0.4),
                          hex_rgb("#35523c") if moon_f < 0.3 else hex_rgb("#4e7054"),
                          alpha=0.85, bristle=0.8, dryness=0.25, seed=seed + bi * 31)

        x += bw + max(0.0, top_dx * 0.35) + rng.uniform(0.5, 2.2)
        bi += 1


def _build_shot2_bg():
    """Shot 2 Master Gouache Background: Vast cavernous ancient library reading hall with dusty moonlight shaft."""
    c = Canvas(W_FILM, H_FILM, grain_seed=202)

    c.fill_sky_wash([
        (0.00, hex_rgb("#0c1020")),
        (0.45, hex_rgb("#161d32")),
        (0.76, hex_rgb("#222638")),
        (1.00, hex_rgb("#1c1922")),
    ], brush_strength=0.05, seed=202)

    # 1. BACK GALLERY WALL & TOWERING SHELVES CLIMBING INTO DARKNESS
    c.gouache_poly([(290, 0), (1030, 0), (1030, 495), (290, 495)],
                   hex_rgb("#181e30"), hex_rgb("#222434"), alpha=0.95, mottle=0.18, seed=210)

    for tier in range(3):
        ty0 = 25 + tier * 155
        c.gouache_poly([(335, ty0), (990, ty0), (990, ty0 + 135), (335, ty0 + 135)],
                       hex_rgb("#121523"), hex_rgb("#1a1c2c"), alpha=0.95, seed=220 + tier)
        for sub in range(2):
            sy_bot = ty0 + 64 + sub * 66
            _paint_book_row(c, 345, sy_bot, 980, 58, lit_x=640, lit_strength=0.65 if tier > 0 else 0.35,
                            seed=250 + tier * 40 + sub * 17, moss_prob=0.15)
            c.gouache_poly([(330, sy_bot), (995, sy_bot), (995, sy_bot + 8), (330, sy_bot + 8)],
                           hex_rgb("#352927"), hex_rgb("#1f181a"), alpha=1.0, seed=290 + tier * 5 + sub)
        if tier < 2:
            ry = ty0 + 135
            c.gouache_poly([(320, ry), (1005, ry), (1005, ry + 18), (320, ry + 18)],
                           hex_rgb("#3c3030"), hex_rgb("#221c22"), alpha=1.0, seed=310 + tier)
            for bx in range(340, 995, 28):
                c.gouache_poly([(bx, ry - 26), (bx + 7, ry - 26), (bx + 8, ry), (bx - 1, ry)],
                               hex_rgb("#332a2d"), hex_rgb("#201a21"), alpha=0.95, seed=320 + bx + tier)
            c.gouache_poly([(320, ry - 30), (1005, ry - 30), (1005, ry - 23), (320, ry - 23)],
                           hex_rgb("#483c3c"), hex_rgb("#2a2328"), alpha=1.0, seed=340 + tier)

    for px in (330, 560, 795, 995):
        c.gouache_poly([(px - 14, 0), (px + 14, 0), (px + 16, 495), (px - 16, 495)],
                       hex_rgb("#342a2b"), hex_rgb("#1c171d"), alpha=0.98, mottle=0.22, seed=360 + px)
        c.ink_line((px - 14, 0), (px - 16, 495), width=1.4, rgb=INK_COOL, alpha=0.7, seed=361 + px)
        c.ink_line((px + 14, 0), (px + 16, 495), width=1.4, rgb=INK_COOL, alpha=0.7, seed=362 + px)

    # Spiral staircase silhouette winding up into darkness
    sx_c = 710
    c.gouache_poly([(sx_c - 6, 120), (sx_c + 6, 120), (sx_c + 8, 488), (sx_c - 8, 488)],
                   hex_rgb("#26222a"), hex_rgb("#181620"), alpha=0.95, seed=380)
    for st in range(16):
        sy = 165 + st * 20
        sw = math.sin(st * 0.55) * 44
        c.gouache_poly([(sx_c, sy), (sx_c + sw, sy + 4), (sx_c + sw, sy + 10), (sx_c, sy + 6)],
                       hex_rgb("#3a3238"), hex_rgb("#201c24"), alpha=0.9, seed=385 + st)

    # 2. WIDE WORN WOODEN PLANK FLOOR
    floor_poly = [(0, 485), (W_FILM, 485), (W_FILM, H_FILM), (0, H_FILM)]
    c.gouache_poly(floor_poly, hex_rgb("#342c33"), hex_rgb("#261f24"),
                   alpha=1.0, brush_angle=0.02, mottle=0.24, bristle_scale=1.3, seed=401)
    vp_x, vp_y = 650, 395
    for fi in range(-14, 16):
        bx0 = vp_x + fi * 95
        tx0 = vp_x + fi * 28
        c.ink_line((tx0, 488), (bx0, H_FILM + 10), width=1.15, rgb=hex_rgb("#18141c"), alpha=0.62, wobble=0.35, seed=410 + fi)
    for row_y in (512, 545, 588, 638):
        c.ink_line((0, row_y), (W_FILM, row_y), width=0.8, rgb=hex_rgb("#1a151d"), alpha=0.38, wobble=0.4, seed=440 + row_y)

    c.add_glow(700, 565, 220, hex_rgb("#7ea2cc"), intensity=0.36, power=1.75)

    # 3. FOREGROUND PERSPECTIVE TOWERING BOOKSHELVES ON LEFT AND RIGHT!
    left_wall = [(0, 0), (318, 68), (318, 525), (0, 620)]
    c.gouache_poly(left_wall, hex_rgb("#261f22"), hex_rgb("#151218"), alpha=1.0, mottle=0.22, seed=450)
    for si in range(5):
        y_l = 70 + si * 112
        y_r = 115 + si * 82
        rng = np.random.default_rng(460 + si * 31)
        x = 12
        while x < 292:
            u = x / 310.0
            bw = rng.uniform(14, 24) * (1.0 - u * 0.35)
            bh = rng.uniform(62, 84) * (1.0 - u * 0.25)
            yb = lerp(y_l, y_r, u)
            yb2 = lerp(y_l, y_r, (x + bw) / 310.0)
            bcol = [hex_rgb("#683733"), hex_rgb("#7d5b3a"), hex_rgb("#485549"), hex_rgb("#404c5c"), hex_rgb("#5e463a")][int(rng.integers(0, 5))]
            sf = 0.55 + 0.32 * u
            ct = tuple(c_v * sf for c_v in bcol)
            lean = rng.uniform(-5, 5) if rng.random() < 0.25 else 0.0
            bpts = [(x + lean, yb - bh), (x + bw + lean, yb2 - bh), (x + bw, yb2), (x, yb)]
            c.gouache_poly(bpts, ct, tuple(v * 0.72 for v in ct), alpha=0.96, seed=480 + si * 50 + int(x))
            c.ink_polygon(bpts, width=1.1, rgb=INK_COOL, alpha=0.72, closed=True, wobble=0.18, seed=490 + si * 50 + int(x))
            if rng.random() < 0.22:
                c.gouache_dab(x + bw * 0.5, yb - bh + 2, 10, 5, 0.2, hex_rgb("#35553d"), alpha=0.82, bristle=0.8, seed=510 + si * 50 + int(x))
            x += bw + rng.uniform(1.5, 4.5)
        c.gouache_poly([(0, y_l), (318, y_r), (318, y_r + 12), (0, y_l + 18)],
                       hex_rgb("#3f312e"), hex_rgb("#211a1d"), alpha=1.0, seed=550 + si)
        c.ink_line((0, y_l), (318, y_r), width=1.6, rgb=INK_COOL, alpha=0.8, seed=555 + si)

    c.gouache_poly([(295, 52), (326, 62), (326, 535), (295, 545)],
                   hex_rgb("#3c302e"), hex_rgb("#1f191e"), alpha=1.0, mottle=0.22, seed=560)
    c.ink_polygon([(295, 52), (326, 62), (326, 535), (295, 545)], width=1.6, rgb=INK_COOL, closed=True, wobble=0.25, seed=561)

    # RIGHT FOREGROUND TOWERING BOOKSHELF WALL (NOW PACKED WITH UNIQUE LEANING OLD BOOKS!)
    right_wall = [(W_FILM, 0), (1035, 60), (1035, 525), (W_FILM, 635)]
    c.gouache_poly(right_wall, hex_rgb("#221c22"), hex_rgb("#121018"), alpha=1.0, mottle=0.22, seed=570)
    for si in range(5):
        y_r = 65 + si * 114
        y_l = 110 + si * 84
        rng_r = np.random.default_rng(575 + si * 37)
        x = 1048.0
        while x < W_FILM - 12:
            u = (x - 1035.0) / (W_FILM - 1035.0)
            bw = rng_r.uniform(13, 23) * (0.72 + u * 0.40)
            bh = rng_r.uniform(60, 82) * (0.76 + u * 0.32)
            yb = lerp(y_l, y_r, u)
            yb2 = lerp(y_l, y_r, (x + bw - 1035.0) / (W_FILM - 1035.0))
            bcol = [hex_rgb("#5e3230"), hex_rgb("#705236"), hex_rgb("#3f4c42"), hex_rgb("#384354"), hex_rgb("#523d35")][int(rng_r.integers(0, 5))]
            sf = 0.48 + 0.25 * (1.0 - u)
            ct = tuple(v * sf for v in bcol)
            lean = rng_r.uniform(-5, 5) if rng_r.random() < 0.25 else 0.0
            bpts = [(x + lean, yb - bh), (x + bw + lean, yb2 - bh), (x + bw, yb2), (x, yb)]
            c.gouache_poly(bpts, ct, tuple(v * 0.70 for v in ct), alpha=0.96, seed=581 + si * 50 + int(x))
            c.ink_polygon(bpts, width=1.1, rgb=INK_COOL, alpha=0.72, closed=True, wobble=0.18, seed=582 + si * 50 + int(x))
            if rng_r.random() < 0.18:
                c.gouache_dab(x + bw * 0.5, yb - bh + 2, 9, 4, -0.2, hex_rgb("#2f4a36"), alpha=0.78, bristle=0.8, seed=583 + si * 50 + int(x))
            x += bw + rng_r.uniform(1.5, 4.0)
        c.gouache_poly([(1035, y_l), (W_FILM, y_r), (W_FILM, y_r + 18), (1035, y_l + 12)],
                       hex_rgb("#35292b"), hex_rgb("#1b151a"), alpha=1.0, seed=580 + si)
        c.ink_line((1035, y_l), (W_FILM, y_r), width=1.5, rgb=INK_COOL, alpha=0.75, seed=585 + si)

    c.gouache_poly([(1018, 56), (1046, 48), (1046, 535), (1018, 525)],
                   hex_rgb("#332829"), hex_rgb("#1a151b"), alpha=1.0, mottle=0.22, seed=588)
    c.ink_polygon([(1018, 56), (1046, 48), (1046, 535), (1018, 525)], width=1.5, rgb=INK_COOL, closed=True, wobble=0.25, seed=589)

    # 4. DISTANT CARVED WOODEN LECTERN WAITING IN THE MOONBEAM
    lx, ly = 835, 495
    c.gouache_poly([(lx - 26, ly + 8), (lx + 26, ly + 8), (lx + 36, ly + 22), (lx - 36, ly + 22)],
                   hex_rgb("#483a36"), hex_rgb("#261f22"), alpha=1.0, seed=600)
    c.gouache_poly([(lx - 18, ly - 58), (lx + 18, ly - 58), (lx + 22, ly + 10), (lx - 22, ly + 10)],
                   hex_rgb("#54443e"), hex_rgb("#2e2629"), alpha=1.0, mottle=0.2, seed=601)
    c.gouache_poly([(lx - 36, ly - 76), (lx + 38, ly - 80), (lx + 34, ly - 54), (lx - 32, ly - 54)],
                   hex_rgb("#68584e"), hex_rgb("#382f30"), alpha=1.0, mottle=0.18, seed=602)
    c.gouache_poly([(lx - 28, ly - 82), (lx + 28, ly - 86), (lx + 24, ly - 68), (lx - 24, ly - 66)],
                   hex_rgb("#c5c8d4"), hex_rgb("#8892a8"), alpha=0.95, seed=603)
    c.ink_polygon([(lx - 36, ly - 76), (lx + 38, ly - 80), (lx + 34, ly - 54), (lx + 22, ly + 10),
                   (lx + 36, ly + 22), (lx - 36, ly + 22), (lx - 22, ly + 10), (lx - 32, ly - 54)],
                  width=1.4, rgb=INK_COOL, closed=True, wobble=0.22, seed=604)

    # 5. HIGH ARCHED STONE GOTHIC WINDOW WITH DARK MULLIONS (set recessed into upper-left stone wall!)
    win_outer = [(340, 26), (370, 4), (402, 28), (402, 138), (340, 128)]
    win_glass = [(346, 30), (370, 12), (396, 32), (396, 132), (346, 123)]
    c.gouache_poly(win_outer, hex_rgb("#2d3242"), hex_rgb("#1c202e"), alpha=1.0, mottle=0.18, seed=605)
    c.gouache_poly(win_glass, hex_rgb("#9ec0e8"), hex_rgb("#6588b8"), alpha=0.88, mottle=0.14, seed=606)
    # Dark gothic iron/timber window mullions (cross-bars so it reads unmistakably as an antique library window!)
    c.ink_line((371, 14), (371, 128), width=2.8, rgb=hex_rgb("#1e202c"), alpha=0.92, seed=607)
    c.ink_line((346, 62), (396, 67), width=2.4, rgb=hex_rgb("#1e202c"), alpha=0.92, seed=608)
    c.ink_line((346, 98), (396, 103), width=2.2, rgb=hex_rgb("#1e202c"), alpha=0.90, seed=609)
    c.ink_polygon(win_outer, width=2.0, rgb=INK_COOL, closed=True, wobble=0.22, seed=610)
    c.add_glow(372, 78, 82, hex_rgb("#8cb4e6"), intensity=0.35, power=2.0)

    # Dusty diagonal moonlight shaft pouring cleanly from the arched window across the hall!
    c.add_light_beam(x_top=376, y_top=45, w_top=105, x_bot=735, y_bot=600, w_bot=330,
                     rgb=hex_rgb("#8eb2e0"), intensity=0.26, seed=202)

    return c


def render_shot2(frame_in_shot, total_frames):
    """
    Shot 2: The Reading Hall (0:07-0:14).
    Tiny red fox pads in from left carrying glowing paper lantern, stops, sets lantern down, and looks up!
    """
    if "shot2" not in _BG_CACHE:
        _BG_CACHE["shot2"] = _build_shot2_bg()
    c = _BG_CACHE["shot2"].copy()
    t = frame_in_shot / float(FPS)

    f2 = (frame_in_shot // 2) * 2
    t2 = f2 / float(FPS)

    def moon_beam_fn(x, y):
        ty = max(0.0, min(1.0, (y - 45.0) / 555.0))
        bx = lerp(376.0, 735.0, ty)
        hw = lerp(68.0, 175.0, ty)
        return max(0.0, 1.0 - abs(x - bx) / hw)

    c.add_dust_motes(75, t, (320, 60, 920, 585), rgb=(0.82, 0.90, 1.0),
                     beam_fn=moon_beam_fn, intensity=0.55, seed=277, drift_y=5.5)

    if t2 < 4.0:
        u = ease_out_cubic(t2 / 4.0)
        fx = lerp(-20.0, 515.0, u)
        fy = lerp(612.0, 588.0, u)
        walk_amp = 1.0 - smoothstep(3.4, 4.0, t2)
        walk_ph = t2 * 6.8
        sit_t = 0.0
        carrying = True
        head_p = 0.04 * math.sin(t2 * 3.4)
        lantern_on_floor = False
    elif t2 < 5.0:
        fx, fy = 515.0, 588.0
        u_set = ease_in_out((t2 - 4.0) / 1.0)
        walk_amp = 0.0
        walk_ph = 0.0
        sit_t = 0.0
        carrying = (u_set < 0.62)
        head_p = lerp(0.0, 0.42, math.sin(u_set * math.pi))
        lantern_on_floor = not carrying
    else:
        fx, fy = 515.0, 588.0
        u_up = ease_in_out((t2 - 5.0) / 1.4)
        walk_amp = 0.0
        walk_ph = 0.0
        sit_t = smoothstep(0.0, 0.75, u_up)
        carrying = False
        head_p = lerp(0.0, -0.46, u_up)
        lantern_on_floor = True

    fox_scale = 0.74
    flick = math.sin(t2 * 13.0) * 0.5 + math.cos(t2 * 7.5) * 0.5
    lantern_pos = [fx + 62.0, fy + 4.0]

    def _draw_fox_and_lantern(cel_c, cel_m):
        lp = draw_fox_full_side(
            cel_c, cel_m, fx, fy, scale=fox_scale,
            walk_phase=walk_ph, walk_amp=walk_amp, sit_t=sit_t,
            carrying_lantern=carrying, head_pitch=head_p,
            ear_rot=0.06 * math.sin(t2 * 2.5), tail_wave=t2 * 2.8,
            palette=PALETTE_MOON_LANTERN, seed=210 + (frame_in_shot // 4)
        )
        if lp is not None:
            lantern_pos[0], lantern_pos[1] = lp[0], lp[1]
        if lantern_on_floor:
            lx_f, ly_f = fx + 62.0, fy + 4.0
            lantern_pos[0], lantern_pos[1] = lx_f, ly_f
            draw_paper_lantern(cel_c, cel_m, lx_f, ly_f, scale=fox_scale * 0.92,
                               tilt=0.0, flame_lean=0.04 * flick, flicker=flick,
                               with_stick=False, seed=255)

    cel_rgb, cel_mask = draw_cel_layer(W_FILM, H_FILM, _draw_fox_and_lantern, grain_seed=202)

    lx, ly = lantern_pos
    if lx > -30:
        c.add_glow(lx, ly + 10, 155, (1.0, 0.68, 0.25), intensity=0.44 + 0.05 * flick, power=1.9)
        c.add_glow(lx, ly + 12, 65, (1.0, 0.85, 0.45), intensity=0.48 + 0.06 * flick, power=1.8)
    c.gouache_dab(fx - 4, fy + 16, 46, 9, 0.0, hex_rgb("#0b0a12"), alpha=0.52, bristle=0.1, seed=299)

    composite_cel(c, cel_rgb, cel_mask,
                  tint=(0.94, 0.93, 0.99),
                  rim_rgb=(1.0, 0.82, 0.48), rim_dir=(0.8, -0.4), rim_strength=0.38)

    if lx > -30:
        c.add_glow(lx, ly, 36, (1.0, 0.88, 0.52), intensity=0.38 + 0.05 * flick, power=2.0)

    c.satuei(bloom_thresh=0.66, bloom_strength=0.38, grain_amt=0.022, vignette_amt=0.25, warm_shift=0.05, frame_idx=168 + frame_in_shot)
    return c


def _build_shot3_bg():
    """Shot 3 Softly Painted Out-of-Focus Gouache Interior Background for Hero Fox Close-Up."""
    c = Canvas(W_FILM, H_FILM, grain_seed=303)
    c.fill_sky_wash([
        (0.00, hex_rgb("#0c1122")),
        (0.45, hex_rgb("#171e35")),
        (0.75, hex_rgb("#262232")),
        (1.00, hex_rgb("#201820")),
    ], brush_strength=0.06, seed=303)

    # Softly painted out-of-focus library bookshelves (authentic blurred rectangular spines + timber uprights!)
    rng = np.random.default_rng(311)
    for row_y in (145, 315, 485, 655):
        for bx in range(10, W_FILM - 10, 42):
            bw = rng.uniform(24, 38)
            bh = rng.uniform(85, 132)
            col = [hex_rgb("#3e252b"), hex_rgb("#46382d"), hex_rgb("#253445"), hex_rgb("#323d36"), hex_rgb("#382b3a")][int(rng.integers(0, 5))]
            c.gouache_poly([(bx, row_y - bh), (bx + bw, row_y - bh), (bx + bw, row_y), (bx, row_y)],
                           col, tuple(v * 0.65 for v in col), alpha=0.42, mottle=0.18, seed=340 + bx + row_y)
        c.gouache_poly([(0, row_y), (W_FILM, row_y), (W_FILM, row_y + 22), (0, row_y + 22)],
                       hex_rgb("#1c171f"), hex_rgb("#120f17"), alpha=0.78, seed=330 + row_y)
    for col_x in (140, 480, 860, 1180):
        c.gouache_poly([(col_x - 28, 0), (col_x + 28, 0), (col_x + 28, H_FILM), (col_x - 28, H_FILM)],
                       hex_rgb("#131624"), hex_rgb("#0f111c"), alpha=0.62, seed=320 + col_x)
    # Soften background gently with real optical bokeh blur!
    import cv2
    c.img = cv2.GaussianBlur(c.img, (19, 19), 5.5)

    c.add_light_beam(x_top=220, y_top=0, w_top=260, x_bot=540, y_bot=688, w_bot=420,
                     rgb=hex_rgb("#7ba2dc"), intensity=0.20, seed=303)
    return c


def render_shot3(frame_in_shot, total_frames):
    """
    Shot 3: The Fox (0:14-0:18, 4.0 seconds = 96 frames).
    Hero intimate close-up! Independent ear swivels (left then right), delicate fox sniff,
    authentic anime blink with a HELD closed frame, warm lantern light dancing in soulful eyes!
    """
    if "shot3" not in _BG_CACHE:
        _BG_CACHE["shot3"] = _build_shot3_bg()
    c = _BG_CACHE["shot3"].copy()
    t = frame_in_shot / float(FPS)
    f2 = (frame_in_shot // 2) * 2
    t2 = f2 / float(FPS)

    # Warm living lantern glow rising softly from lower-right foreground!
    flick = math.sin(t2 * 11.0) * 0.5 + math.sin(t2 * 17.3 + 1.2) * 0.35
    c.add_glow(960, 620, 460, (1.0, 0.66, 0.24), intensity=0.40 + 0.05 * flick, power=1.75)

    # Drifting soft bokeh dust motes
    c.add_dust_motes(35, t, (60, 40, 1220, 640), rgb=(0.95, 0.88, 0.72),
                     intensity=0.38, seed=388, drift_y=4.0)

    # --- EXPRESSIVE CHARACTER ACTING TIMELINE (4.0 seconds) ---
    # 1. Left ear swivels independently (0.45s -> 1.15s)
    ear_l = 0.0
    if 0.45 <= t2 <= 1.25:
        u = (t2 - 0.45) / 0.80
        ear_l = -0.62 * math.sin(u * math.pi)
    # 2. Right ear swivels independently (1.20s -> 1.95s)
    ear_r = 0.0
    if 1.15 <= t2 <= 1.95:
        u = (t2 - 1.15) / 0.80
        ear_r = 0.58 * math.sin(u * math.pi)
    # 3. Delicate double fox sniff (1.85s -> 2.45s)
    sniff = 0.0
    if 1.85 <= t2 <= 2.45:
        u = (t2 - 1.85) / 0.60
        sniff = max(0.0, math.sin(u * math.pi * 2.0)) ** 1.2
    # 4. AUTHENTIC ANIME BLINK WITH HOLD ON CLOSED FRAME (2.55s -> 3.05s)!
    #    2.55-2.67 (3 frames): snappy close
    #    2.67-2.88 (5 frames): CLEAN HOLD on closed eyes!
    #    2.88-3.04 (4 frames): gentle open
    blink = 0.0
    if 2.54 <= t < 2.67:
        blink = smoothstep(2.54, 2.67, t)
    elif 2.67 <= t <= 2.88:
        blink = 1.0  # HELD CLOSED ANIME FRAME!
    elif 2.88 < t <= 3.05:
        blink = 1.0 - smoothstep(2.88, 3.05, t)

    # Gentle curious eye glance (looks slightly up-left, then curiously toward lower-right lectern after blink!)
    look_x = lerp(-0.35, 0.45, smoothstep(2.75, 3.65, t2))
    look_y = lerp(-0.30, 0.15, smoothstep(2.75, 3.65, t2))
    head_tilt = lerp(-0.04, 0.05, smoothstep(1.8, 3.6, t2))
    # Subtle tender push-in (1.0 -> 1.04)
    cam_scale = lerp(2.15, 2.25, ease_in_out(t / 4.0))

    def _draw_hero_fox(cel_c, cel_m):
        draw_fox_closeup(
            cel_c, cel_m, cx=W_FILM * 0.47, cy=H_FILM * 0.56 + math.sin(t2 * 1.8) * 3.0,
            scale=cam_scale, ear_l_rot=ear_l, ear_r_rot=ear_r,
            sniff_t=sniff, blink_t=blink, fear_t=0.14,   # curious & just a little timid!
            look_x=look_x, look_y=look_y, lantern_flicker=flick,
            head_tilt=head_tilt, palette=PALETTE_MOON_LANTERN,
            seed=301  # Fixed seed keeps hand-inked line work rock-solid with zero AI flicker!
        )

    cel_rgb, cel_mask = draw_cel_layer(W_FILM, H_FILM, _draw_hero_fox, grain_seed=303)
    composite_cel(c, cel_rgb, cel_mask,
                  tint=(0.98, 0.96, 1.0),
                  rim_rgb=(1.0, 0.80, 0.44), rim_dir=(0.85, 0.35), rim_strength=0.45)

    # Subtle soft out-of-focus foreground lantern glow spill in bottom-right corner
    c.add_glow(1080, 665, 230, (1.0, 0.78, 0.38), intensity=0.35 + 0.06 * flick, power=1.8)

    c.satuei(bloom_thresh=0.64, bloom_strength=0.40, grain_amt=0.020, vignette_amt=0.30, warm_shift=0.12, frame_idx=336 + frame_in_shot)
    return c
