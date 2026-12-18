"""
Shots 7, 8, and 9 of "THE LAST PAGE" (Fable 5.5 Launch Film):
  - Shot 7: Sunrise (0:39 - 0:44, frames 936..1055) — Balcony above cloud sea, wind-whipped fox & expanding cloud ring
  - Shot 8: The Great Bird (0:44 - 0:52, frames 1056..1247) — CLIMAX! Colossal bird of 100,000 pages tearing across golden sky
  - Shot 9: The Last Page (0:52 - 1:00, frames 1248..1439) — Spiraling pages, blank page at fox's paws, Fable 5.5 + 寓話 seal + tail flick + fade to paper then black
"""
import math
import numpy as np
from engine import (
    Canvas, W_FILM, H_FILM, FPS, catmull_rom, lerp, lerp_rgb,
    smoothstep, ease_in_out, ease_out_cubic, ease_in_cubic, hex_rgb,
    draw_cel_layer, composite_cel, INK_SEPIA, INK_WARM
)
from fox_art import (
    draw_fox_full_side, draw_fox_closeup, draw_fox_paw_touch,
    PALETTE_SUNRISE
)
from paper_art import (
    draw_paper_bird, draw_loose_page, draw_great_bird, draw_final_page_ink
)

_BG_CACHE = {}


def _build_shot7_bg():
    """Shot 7 Master Gouache Background: Glorious Studio Ghibli sunrise clearing the sea of clouds from the tower balcony."""
    c = Canvas(W_FILM, H_FILM, grain_seed=707)

    # Breathtaking radiant Studio Ghibli sunrise sky wash (azure -> warm rose -> luminous honey-gold!)
    c.fill_sky_wash([
        (0.00, hex_rgb("#3c6da6")),
        (0.22, hex_rgb("#6898c6")),
        (0.42, hex_rgb("#b9b8cc")),
        (0.56, hex_rgb("#f2c294")),
        (0.66, hex_rgb("#ffe39e")),
        (0.76, hex_rgb("#f7c586")),
        (1.00, hex_rgb("#8e7994")),
    ], brush_strength=0.05, seed=707)

    # Radiant morning sun just clearing the sea of clouds at right-center horizon!
    sun_x, sun_y = 895.0, 442.0
    c.add_glow(sun_x, sun_y, 520, (1.0, 0.88, 0.52), intensity=0.58, power=1.7)
    c.add_glow(sun_x, sun_y, 240, (1.0, 0.96, 0.74), intensity=0.72, power=1.9)
    c.add_glow(sun_x, sun_y, 92, (1.0, 0.99, 0.90), intensity=0.92, power=1.6)

    # High sunlit cirrus & cumulus morning clouds
    rng = np.random.default_rng(715)
    for i, (cx, cy, rx, ry) in enumerate([
        (260, 145, 220, 42), (620, 115, 240, 38), (1080, 165, 230, 46),
        (440, 245, 195, 34), (1160, 290, 210, 38)
    ]):
        c.cloud(cx, cy, rx, ry, hex_rgb("#a88ea4"), hex_rgb("#efd1b5"), hex_rgb("#fff6dc"),
                sun_dir=(0.6, 0.4), alpha=0.68, seed=720 + i * 17)

    # VAST GOLDEN-LIT SEA OF CLOUDS stretching to the horizon!
    for i in range(20):
        cx = -50 + i * 74 + rng.uniform(-18, 18)
        cy = 468 + rng.uniform(-12, 16)
        c.cloud(cx, cy, rng.uniform(95, 155), rng.uniform(26, 44),
                hex_rgb("#9e7c8c"), hex_rgb("#e5b592"), hex_rgb("#fff1c4"),
                sun_dir=(0.3, -0.8), alpha=0.88, seed=740 + i * 11)
    for i in range(16):
        cx = -60 + i * 92 + rng.uniform(-24, 24)
        cy = 538 + rng.uniform(-18, 22)
        c.cloud(cx, cy, rng.uniform(125, 215), rng.uniform(44, 68),
                hex_rgb("#786584"), hex_rgb("#c89d94"), hex_rgb("#ffe4b0"),
                sun_dir=(0.45, -0.75), alpha=0.94, seed=770 + i * 13)
    for i in range(12):
        cx = 220 + i * 105 + rng.uniform(-28, 28)
        cy = 628 + rng.uniform(-22, 28)
        c.cloud(cx, cy, rng.uniform(145, 235), rng.uniform(58, 86),
                hex_rgb("#5e5375"), hex_rgb("#a8868a"), hex_rgb("#f7cc9a"),
                sun_dir=(0.5, -0.75), alpha=0.96, seed=800 + i * 19)

    # WEATHERED MOSSY STONE BALCONY & CARVED BALUSTRADE ON LOWER LEFT!
    balc_floor = [(0, 565), (455, 578), (520, 688), (0, 688)]
    c.gouache_poly(balc_floor, hex_rgb("#887b74"), hex_rgb("#4c4347"), alpha=1.0, mottle=0.25, seed=820)
    parapet = [(0, 520), (432, 545), (456, 588), (0, 572)]
    c.gouache_poly(parapet, hex_rgb("#9e8d7e"), hex_rgb("#5b4e4c"), alpha=1.0, mottle=0.26, seed=821)
    # Subtle stone masonry seams along balcony wall
    for bx in (95, 195, 295, 385):
        c.ink_line((bx, lerp(520, 545, bx / 432.0)), (bx + 6, lerp(572, 588, bx / 432.0)),
                   width=1.2, rgb=INK_WARM, alpha=0.52, seed=821 + bx)
    c.gouache_stroke(catmull_rom([(0, 520), (220, 533), (432, 545)], samples_per_seg=6), 4.0,
                     hex_rgb("#ffe7a6"), alpha=0.85, bristle=0.6, seed=822)
    # Carved stone corner pillar & weathered cap (crisp ink_polygon!)
    pillar = [(392, 488), (448, 492), (458, 610), (384, 612)]
    cap_p = [(384, 476), (456, 480), (454, 494), (386, 490)]
    c.gouache_poly(pillar, hex_rgb("#a89382"), hex_rgb("#5c4d4a"), alpha=1.0, mottle=0.25, seed=823)
    c.gouache_poly(cap_p, hex_rgb("#d6b992"), hex_rgb("#7e6a5e"), alpha=1.0, mottle=0.2, seed=824)
    c.ink_polygon(pillar, width=1.8, rgb=INK_WARM, closed=True, wobble=0.25, seed=825)
    c.ink_polygon(cap_p, width=1.6, rgb=INK_WARM, closed=True, wobble=0.22, seed=826)
    c.ink_polygon(parapet, width=1.8, rgb=INK_WARM, closed=True, wobble=0.28, seed=827)

    # Moss & climbing ivy cushions glowing with golden morning rim light along stone ledge!
    for mi in range(32):
        mx = rng.uniform(10, 445)
        my = lerp(525, 558, mx / 450.0) + rng.uniform(-12, 45)
        col = hex_rgb("#48643a") if mi % 3 != 0 else hex_rgb("#889a48")
        c.gouache_dab(mx, my, rng.uniform(10, 24), rng.uniform(5, 11), rng.uniform(-0.5, 0.5),
                      col, alpha=0.88, bristle=0.75, dryness=0.18, seed=840 + mi)

    return c


def render_shot7(frame_in_shot, total_frames):
    """
    Shot 7: Sunrise (0:39-0:44, 5.0s = 120 frames).
    Outside on the mossy stone balcony: tiny red fox looks up with mouth slightly open,
    fur and wild grass whipping in the wind; a great ring of wind rolls outward across the clouds!
    """
    if "shot7" not in _BG_CACHE:
        _BG_CACHE["shot7"] = _build_shot7_bg()
    c = _BG_CACHE["shot7"].copy()
    t = frame_in_shot / float(FPS)
    f2 = (frame_in_shot // 2) * 2
    t2 = f2 / float(FPS)

    # 1. GREAT EXPANDING RING OF WIND ROLLING OUTWARD ACROSS THE SEA OF CLOUDS!
    ring_u = ease_out_cubic(min(1.0, t / 4.5))
    rx = lerp(120.0, 860.0, ring_u)
    ry = rx * 0.14
    rcx, rcy = 680.0 + ring_u * 85.0, 525.0 + ring_u * 18.0
    ring_alpha = (1.0 - ring_u * 0.58) * smoothstep(0.0, 0.35, t)
    if ring_alpha > 0.04:
        for k_arc, (rm, al, col) in enumerate([
            (1.00, 0.55, (1.0, 0.97, 0.85)),
            (0.92, 0.35, hex_rgb("#ffdba0")),
            (1.07, 0.25, (1.0, 0.99, 0.92)),
        ]):
            pts = [(rcx + math.cos(a) * rx * rm, rcy + math.sin(a) * ry * rm)
                   for a in np.linspace(-0.35, math.pi + 0.35, 36)]
            c.gouache_stroke(pts, lerp(16.0, 5.5, ring_u), col, alpha=al * ring_alpha,
                             bristle=0.78, dryness=0.28, seed=7100 + k_arc)

    # 2. Distant joyous stream of paper birds soaring up into the sunrise sky!
    rng = np.random.default_rng(7150)
    for bi in range(42):
        u_b = (bi / 42.0 + t2 * 0.18) % 1.15
        bx = lerp(310.0, 1180.0, u_b) + math.sin(u_b * 7.0 + bi) * 45.0
        by = lerp(420.0, 40.0, u_b ** 0.85) + math.cos(u_b * 5.0 + bi * 1.3) * 36.0
        sc = lerp(0.52, 0.16, u_b) * rng.uniform(0.8, 1.25)
        draw_paper_bird(c, bx, by, scale=sc, angle=-0.42 + math.sin(t2 * 3 + bi) * 0.12,
                        flap_phase=t2 * 14.0 + bi * 1.1, fold_t=1.0, lit_mode="gold_backlit", seed=7200 + bi)

    # 3. TINY FOX ON THE STONE BALCONY LOOKING UP WITH MOUTH SLIGHTLY OPEN (fur whipping in wind!)
    fox_x, fox_y = 268.0, 526.0
    def _draw_sunrise_fox(cel_c, cel_m):
        draw_fox_full_side(
            cel_c, cel_m, fox_x, fox_y, scale=0.88,
            walk_phase=0.0, walk_amp=0.0, sit_t=0.88,
            carrying_lantern=False, head_pitch=-0.56,
            ear_rot=-0.22 + math.sin(t2 * 11.0) * 0.08,
            tail_wave=t2 * 8.5, mouth_open=0.52,
            wind_t=t2 + 1.0, flip_x=False,
            palette=PALETTE_SUNRISE, seed=7300
        )

    cel_rgb, cel_mask = draw_cel_layer(W_FILM, H_FILM, _draw_sunrise_fox, grain_seed=707)
    c.gouache_dab(fox_x - 24, fox_y + 19, 44, 8, 0.0, hex_rgb("#3c2e32"), alpha=0.45, bristle=0.1, seed=7305)
    composite_cel(c, cel_rgb, cel_mask,
                  tint=(1.0, 0.96, 0.92),
                  rim_rgb=(1.0, 0.92, 0.56), rim_dir=(0.9, -0.45), rim_strength=0.68)

    # 4. WILD BALCONY GRASS & TRAILING IVY WHIPPING VIGOROUSLY IN THE MORNING WIND (on 2s!)
    rng_g = np.random.default_rng(7400)
    for gi in range(36):
        bx = rng_g.uniform(-5, 455)
        by = lerp(555, 590, bx / 460.0) + rng_g.uniform(0, 115)
        hlen = rng_g.uniform(45, 135)
        gust = -hlen * rng_g.uniform(0.55, 0.95) - math.sin(t2 * 11.5 + gi * 0.8) * 22.0
        p0 = (bx, by)
        p1 = (bx + gust * 0.45, by - hlen * 0.52)
        p2 = (bx + gust, by - hlen * 0.72 + math.cos(t2 * 13.0 + gi) * 10.0)
        gcol = hex_rgb("#2e4429") if gi % 3 != 0 else hex_rgb("#9ca34c")
        c.ink_curve([p0, p1, p2], width=2.8 if gi % 3 == 0 else 2.1, rgb=gcol, alpha=0.92,
                    taper_start=False, taper_end=True, wobble=0.35, seed=7450 + gi)

    c.add_light_beam(895, 442, 120, 260, 0, 480, rgb=(1.0, 0.90, 0.56), intensity=0.18, seed=707)
    c.satuei(bloom_thresh=0.60, bloom_strength=0.48, grain_amt=0.020, vignette_amt=0.18, warm_shift=0.32, frame_idx=936 + frame_in_shot)
    return c


def _build_shot8_bg():
    """Shot 8 Master Gouache Background: THE WIDEST, MOST AWE-INSPIRING GOLDEN SUNRISE SKY OVER ENDLESS CLOUDS!"""
    c = Canvas(W_FILM, H_FILM, grain_seed=808)

    c.fill_sky_wash([
        (0.00, hex_rgb("#2c5a98")),
        (0.18, hex_rgb("#4f84ba")),
        (0.38, hex_rgb("#8eb2cf")),
        (0.55, hex_rgb("#f0c496")),
        (0.70, hex_rgb("#ffe59f")),
        (0.82, hex_rgb("#ffd184")),
        (1.00, hex_rgb("#c5978d")),
    ], brush_strength=0.05, seed=808)

    sun_x, sun_y = 1090.0, 515.0
    c.add_glow(sun_x, sun_y, 640, (1.0, 0.88, 0.50), intensity=0.58, power=1.65)
    c.add_glow(sun_x, sun_y, 260, (1.0, 0.97, 0.78), intensity=0.78, power=1.8)

    rng = np.random.default_rng(818)
    for i, (cx, cy, rx, ry) in enumerate([
        (140, 470, 260, 120), (420, 515, 290, 95), (780, 535, 310, 88),
        (1140, 490, 260, 115), (960, 150, 240, 42), (240, 175, 210, 38)
    ]):
        c.cloud(cx, cy, rx, ry, hex_rgb("#8f768e"), hex_rgb("#e8be9c"), hex_rgb("#fff5d4"),
                sun_dir=(0.55, -0.65), alpha=0.86, seed=820 + i * 23)

    for i in range(18):
        cx = -50 + i * 82 + rng.uniform(-22, 22)
        cy = 605 + rng.uniform(-22, 34)
        c.cloud(cx, cy, rng.uniform(125, 210), rng.uniform(44, 72),
                hex_rgb("#6e5c7e"), hex_rgb("#c89892"), hex_rgb("#ffe2a8"),
                sun_dir=(0.6, -0.7), alpha=0.95, seed=860 + i * 17)

    c.add_light_beam(1090, 515, 140, 160, 0, 540, rgb=(1.0, 0.92, 0.62), intensity=0.16, seed=808)
    c.add_light_beam(1090, 515, 110, 620, 0, 420, rgb=(1.0, 0.94, 0.70), intensity=0.14, seed=809)
    return c


def render_shot8(frame_in_shot, total_frames):
    """
    Shot 8: The Great Bird (0:44-0:52, 8.0s = 192 frames) — CLIMAX!
    """
    if "shot8" not in _BG_CACHE:
        _BG_CACHE["shot8"] = _build_shot8_bg()
    c = _BG_CACHE["shot8"].copy()
    t = frame_in_shot / float(FPS)
    f2 = (frame_in_shot // 2) * 2
    t2 = f2 / float(FPS)

    if t2 < 2.2:
        u = ease_out_cubic(t2 / 2.2)
        bx = lerp(340.0, 595.0, u)
        by = lerp(435.0, 318.0, u)
        sc = lerp(0.88, 1.34, u)
        bank = lerp(-0.24, -0.08, u)
        wing_ph = lerp(0.25, -0.95, u)
        gather = smoothstep(0.0, 1.65, t2)
    elif t2 < 4.5:
        u = (t2 - 2.2) / 2.3
        bx = lerp(595.0, 685.0, ease_in_out(u))
        downstroke = smoothstep(0.22, 0.78, u)
        by = lerp(318.0, 268.0, downstroke) + math.sin(u * math.pi) * 14.0
        sc = lerp(1.34, 1.44, ease_in_out(u))
        bank = lerp(-0.08, -0.15, downstroke)
        if u < 0.25:
            wing_ph = -0.95 - math.sin((u / 0.25) * math.pi * 0.5) * 0.12
        elif u < 0.72:
            wing_ph = lerp(-1.07, 1.08, ease_in_out((u - 0.25) / 0.47))
        else:
            wing_ph = lerp(1.08, 0.18, ease_out_cubic((u - 0.72) / 0.28))
        gather = 1.0
    else:
        u = (t2 - 4.5) / 3.5
        e = ease_in_cubic(u * 0.85) + u * 0.15
        bx = lerp(685.0, 1380.0, e)
        by = lerp(268.0, 118.0, e) - math.sin(u * math.pi) * 65.0
        sc = lerp(1.44, 0.72, u)
        bank = lerp(-0.15, -0.34, u)
        wing_ph = 0.18 - math.sin(u * math.pi * 1.4) * 0.42
        gather = 1.0

    if t > 2.8:
        trail_u = smoothstep(2.8, 7.6, t)
        trail_pts = [
            (lerp(180.0, 260.0, trail_u), 445.0),
            (460.0, 368.0),
            (lerp(560.0, 740.0, trail_u), lerp(318.0, 255.0, trail_u)),
            (min(W_FILM + 80, bx - 65 * sc), by + 18 * sc),
        ]
        tc = catmull_rom(trail_pts, samples_per_seg=10)
        rads = np.linspace(4.0, 26.0 * sc, len(tc), dtype=np.float32)
        c.gouache_stroke(tc, rads, (1.0, 0.95, 0.74), alpha=0.34 * min(1.0, (t - 2.8) * 0.8),
                         bristle=0.75, dryness=0.28, seed=8801)
        c.gouache_stroke(tc, rads * 0.45, (1.0, 0.99, 0.90), alpha=0.45 * min(1.0, (t - 2.8) * 0.8),
                         bristle=0.5, dryness=0.15, seed=8802)

    rng = np.random.default_rng(8810)
    for fi in range(85):
        if t2 < 2.2:
            ang = rng.uniform(0, 2 * math.pi)
            dist = rng.uniform(160, 560) * (1.0 - gather * 0.82)
            px = bx + math.cos(ang + t2 * 1.6) * dist * 1.3
            py = by + math.sin(ang + t2 * 1.6) * dist * 0.65
            draw_paper_bird(c, px, py, scale=rng.uniform(0.32, 0.68),
                            angle=math.atan2(by - py, bx - px),
                            flap_phase=t2 * 14.0 + fi, fold_t=1.0, lit_mode="gold_backlit", seed=8900 + fi)
        else:
            u_w = rng.uniform(0.0, 1.0)
            age = max(0.0, t2 - 2.6 - u_w * 2.4)
            if age <= 0.0:
                continue
            wx0 = lerp(340.0, min(1150.0, bx - 90), u_w)
            wy0 = lerp(400.0, by + 30, u_w)
            px = wx0 - age * rng.uniform(35, 95) + math.sin(t2 * 2.5 + fi) * 28.0
            py = wy0 + age * rng.uniform(12, 48) + math.cos(t2 * 2.1 + fi) * 18.0
            if fi % 3 == 0:
                draw_paper_bird(c, px, py, scale=rng.uniform(0.22, 0.52),
                                angle=-0.25 + math.sin(t2 * 3 + fi) * 0.2,
                                flap_phase=t2 * 12.0 + fi, fold_t=0.85, lit_mode="gold_backlit", seed=8950 + fi)
            else:
                draw_loose_page(c, px, py, scale=rng.uniform(0.32, 0.78),
                                angle=t2 * rng.uniform(-2.0, 2.0) + fi,
                                curl=t2 * 2.5 + fi, lit_mode="gold_backlit", draw_script=(fi % 2 == 0), seed=8990 + fi)

    if 2.85 <= t <= 4.15:
        beat_peak = math.sin(((t - 2.85) / 1.30) * math.pi)
        c.add_glow(bx - 60, by + 40, 440, (1.0, 0.94, 0.70), intensity=0.38 * beat_peak, power=1.7)
        for sw_i in range(4):
            a_pts = [
                (bx - 240 - sw_i * 35, by - 40 + sw_i * 22),
                (bx - 120 - sw_i * 20, by + 115 + sw_i * 32),
                (bx + 70, by + 165 + sw_i * 26),
            ]
            c.gouache_stroke(catmull_rom(a_pts, samples_per_seg=6), 4.5 - sw_i * 0.8,
                             (1.0, 0.98, 0.86), alpha=0.45 * beat_peak, bristle=0.8, dryness=0.3, seed=8770 + sw_i)

    draw_great_bird(c, bx, by, scale=sc, wing_phase=wing_ph, bank_angle=bank, gather_t=gather, seed=801)
    c.add_dust_motes(55, t, (40, 20, W_FILM - 40, H_FILM - 80), rgb=(1.0, 0.96, 0.76),
                     intensity=0.55, seed=8888, drift_y=-8.0)

    c.satuei(bloom_thresh=0.60, bloom_strength=0.46, grain_amt=0.019, vignette_amt=0.16, warm_shift=0.30, frame_idx=1056 + frame_in_shot)
    return c


def _build_shot9b_bg():
    """Shot 9B Master Gouache Background: Sunlit mossy stone balcony flagstones (crisp ink_polygon!)."""
    c = Canvas(W_FILM, H_FILM, grain_seed=909)

    c.fill_sky_wash([
        (0.00, hex_rgb("#968672")),
        (0.35, hex_rgb("#b29e84")),
        (0.75, hex_rgb("#a28f78")),
        (1.00, hex_rgb("#827160")),
    ], brush_strength=0.07, seed=909)

    rng = np.random.default_rng(915)
    stone_rows = [(0, 175), (175, 365), (365, 555), (555, 695)]
    for ri, (y0, y1) in enumerate(stone_rows):
        x = -30.0 + (95.0 if ri % 2 == 1 else 0.0)
        si = 0
        while x < W_FILM + 40:
            sw = rng.uniform(195, 295)
            sv = rng.uniform(-0.06, 0.06)
            ct = (max(0, min(1, 0.67 + sv)), max(0, min(1, 0.60 + sv)), max(0, min(1, 0.50 + sv)))
            cb = (ct[0] * 0.88, ct[1] * 0.87, ct[2] * 0.86)
            pts = [(x + 3, y0 + 3), (x + sw - 3, y0 + 2), (x + sw - 2, y1 - 3), (x + 2, y1 - 2)]
            c.gouache_poly(pts, ct, cb, alpha=0.92, brush_angle=rng.uniform(-0.15, 0.15), mottle=0.22, seed=920 + ri * 20 + si)
            c.ink_polygon(pts, width=1.4, rgb=hex_rgb("#544539"), alpha=0.45, closed=True, wobble=0.45, seed=940 + ri * 20 + si)
            x += sw
            si += 1

    for mi in range(38):
        if mi < 20:
            mx = rng.uniform(10, 340) if mi % 2 == 0 else rng.uniform(960, W_FILM - 10)
            my = rng.uniform(10, H_FILM - 10)
        else:
            mx = rng.uniform(40, W_FILM - 40)
            my = rng.choice([175, 365, 555]) + rng.uniform(-16, 16)
        col = hex_rgb("#587442") if mi % 2 == 0 else hex_rgb("#7c9452")
        c.gouache_dab(mx, my, rng.uniform(14, 38), rng.uniform(8, 18), rng.uniform(-0.6, 0.6),
                      col, alpha=0.72, bristle=0.8, dryness=0.25, seed=960 + mi)

    for pi, (px, py, ang) in enumerate([(145, 118, -0.35), (1120, 145, 0.42), (1145, 565, -0.22), (965, 610, 0.55)]):
        draw_loose_page(c, px, py, scale=2.2, angle=ang, curl=0.25, lit_mode="sunrise", draw_script=True, seed=980 + pi)

    c.add_light_beam(920, -40, 340, 520, H_FILM + 40, 620, rgb=(1.0, 0.94, 0.72), intensity=0.20, seed=909)
    return c


def render_shot9(frame_in_shot, total_frames):
    """
    Shot 9: The Last Page (0:52-1:00, 8.0s = 192 frames).
    """
    t = frame_in_shot / float(FPS)
    f2 = (frame_in_shot // 2) * 2
    t2 = f2 / float(FPS)

    if t < 2.20:
        if "shot7" not in _BG_CACHE:
            _BG_CACHE["shot7"] = _build_shot7_bg()
        c = _BG_CACHE["shot7"].copy()

        fox_x, fox_y = 268.0, 526.0
        look_down = ease_in_out(smoothstep(0.5, 2.0, t2))
        def _draw_calm_fox(cel_c, cel_m):
            draw_fox_full_side(
                cel_c, cel_m, fox_x, fox_y, scale=0.88,
                walk_phase=0.0, walk_amp=0.0, sit_t=0.92,
                carrying_lantern=False, head_pitch=lerp(-0.42, 0.24, look_down),
                ear_rot=0.04, tail_wave=t2 * 1.6, mouth_open=0.0,
                wind_t=0.0, flip_x=False, palette=PALETTE_SUNRISE, seed=9010
            )
        cel_rgb, cel_mask = draw_cel_layer(W_FILM, H_FILM, _draw_calm_fox, grain_seed=707)
        c.gouache_dab(fox_x - 20, fox_y + 19, 44, 8, 0.0, hex_rgb("#3c2e32"), alpha=0.45, bristle=0.1, seed=9011)
        composite_cel(c, cel_rgb, cel_mask,
                      tint=(1.0, 0.97, 0.93),
                      rim_rgb=(1.0, 0.92, 0.62), rim_dir=(0.85, -0.45), rim_strength=0.55)

        c.add_light_beam(940, 0, 260, 320, 688, 520, rgb=(1.0, 0.93, 0.68), intensity=0.20, seed=9012)

        rng = np.random.default_rng(9020)
        for pi in range(26):
            bx = rng.uniform(60, 1200)
            by0 = rng.uniform(-120, 440)
            px = bx + math.sin(t2 * 1.9 + pi * 1.3) * 42.0
            py = by0 + t2 * rng.uniform(62, 108)
            if py < 660:
                draw_loose_page(c, px, py, scale=rng.uniform(0.45, 0.95),
                                angle=math.sin(t2 * 2.2 + pi) * 0.65,
                                curl=t2 * 2.0 + pi, lit_mode="sunrise", draw_script=True, seed=9050 + pi)

        u_p = ease_out_cubic(min(1.0, t2 / 1.95))
        lp_x = lerp(495.0, 336.0, u_p) + math.sin(u_p * math.pi * 2.2) * 52.0 * (1.0 - u_p)
        lp_y = lerp(95.0, 546.0, u_p)
        lp_ang = math.sin(u_p * math.pi * 2.0) * 0.45 * (1.0 - u_p)
        draw_loose_page(c, lp_x, lp_y, scale=1.25, angle=lp_ang, curl=0.25 * (1.0 - u_p),
                        lit_mode="gold_backlit", draw_script=False, seed=9099)

        c.satuei(bloom_thresh=0.62, bloom_strength=0.42, grain_amt=0.019, vignette_amt=0.18, warm_shift=0.26, frame_idx=1248 + frame_in_shot)
        return c

    else:
        if "shot9b" not in _BG_CACHE:
            _BG_CACHE["shot9b"] = _build_shot9b_bg()
        c = _BG_CACHE["shot9b"].copy()
        lt = t - 2.20
        lt2 = t2 - 2.20

        # 1. THE SINGLE BLANK HANDMADE WASHI PAGE (warm cream grain, crisp hand-deckled border via ink_polygon!)
        pcx, pcy = 720.0, 345.0
        pscale = 1.25
        c.gouache_poly([(428, 148), (1024, 136), (1044, 562), (414, 574)],
                       hex_rgb("#54463b"), hex_rgb("#463a31"), alpha=0.36, mottle=0.1, seed=9200)
        page_corners = [(418, 136), (1012, 126), (1032, 552), (406, 562)]
        c.gouache_poly(page_corners, hex_rgb("#f3e8cf"), hex_rgb("#e4d4b4"),
                       alpha=1.0, brush_angle=-0.04, mottle=0.14, bristle_scale=0.85, seed=9201)
        c.ink_polygon(page_corners, width=1.6, rgb=hex_rgb("#8c7860"), alpha=0.62, closed=True, wobble=0.55, seed=9202)

        # 2. FOX CHOREOGRAPHY (NATURAL PAW ANATOMY: rests gently on clean lower-left corner margin of page!)
        paw_in = ease_out_cubic(smoothstep(0.55, 1.15, lt2))
        paw_x = lerp(310.0, 442.0, paw_in)
        paw_y = lerp(575.0, 502.0, paw_in)
        paw_ang = lerp(-0.45, -0.24, paw_in)

        bloom_t = smoothstep(1.10, 1.75, lt)
        title_t = smoothstep(1.65, 3.05, lt)
        seal_t = smoothstep(3.05, 3.52, lt)
        sub_t = smoothstep(3.50, 4.35, lt)

        draw_final_page_ink(c, pcx, pcy, pscale,
                            bloom_t=bloom_t, title_t=title_t, seal_t=seal_t, sub_t=sub_t,
                            paw_x=462.0, paw_y=496.0, seed=901)

        look_us = smoothstep(0.20, 0.72, lt2)
        tail_flick_u = smoothstep(4.35, 4.92, lt2)
        tail_flick = math.sin(tail_flick_u * math.pi) * 2.2 if (0.0 < tail_flick_u < 1.0) else 0.0

        def _draw_finale_fox(cel_c, cel_m):
            # Fluffy bushy fox tail curving gracefully at lower-left — FLICKS ONCE joyfully!
            tw = tail_flick * 24.0
            tail_pts = [
                (70, 645), (135, 600 - tw * 0.4), (235, 575 - tw), (292, 602 - tw * 1.2),
                (252, 642 - tw * 0.8), (175, 668 - tw * 0.3), (85, 682)
            ]
            tpoly = catmull_rom(tail_pts, samples_per_seg=5, closed=True)
            tmask = np.zeros((H_FILM, W_FILM), dtype=np.float32)
            tmp_t = Canvas(W_FILM, H_FILM)
            tmp_t.cel_poly(tpoly, (1, 1, 1), alpha=1.0, mask_out=tmask)
            cel_c.cel_poly(tpoly, PALETTE_SUNRISE.fur, mask_out=cel_m)
            cel_c.cel_poly([(218, 510), (325, 510), (325, 680), (228, 680)],
                           PALETTE_SUNRISE.cream, alpha=1.0, clip_mask=tmask)
            cel_c.ink_curve(tail_pts, width=2.4, rgb=PALETTE_SUNRISE.ink, closed=False, wobble=0.3, mask_out=cel_m, seed=9301)

            # Forepaw reaching NATURALLY from shoulder below chin onto the blank page!
            draw_fox_paw_touch(cel_c, cel_m, paw_x, paw_y, scale=1.32, angle=paw_ang,
                               palette=PALETTE_SUNRISE, seed=9310)
            draw_fox_closeup(
                cel_c, cel_m, cx=210.0, cy=388.0, scale=1.36,
                ear_l_rot=-0.04 + tail_flick * 0.08, ear_r_rot=0.05,
                sniff_t=0.0, blink_t=0.0, fear_t=0.0,
                look_x=lerp(0.62, 0.05, look_us), look_y=lerp(0.32, -0.04, look_us),
                lantern_flicker=0.2, head_tilt=lerp(0.08, -0.05, look_us),
                palette=PALETTE_SUNRISE, seed=9320
            )

        cel_rgb, cel_mask = draw_cel_layer(W_FILM, H_FILM, _draw_finale_fox, grain_seed=909)
        c.gouache_dab(paw_x + 6, paw_y + 18, 42, 11, paw_ang, hex_rgb("#9a8870"), alpha=0.35 * paw_in, bristle=0.15, seed=9325)
        composite_cel(c, cel_rgb, cel_mask,
                      tint=(1.0, 0.98, 0.95),
                      rim_rgb=(1.0, 0.94, 0.68), rim_dir=(0.85, -0.5), rim_strength=0.45)

        c.add_dust_motes(26, t, (120, 40, 1160, 620), rgb=(1.0, 0.95, 0.74), intensity=0.38, seed=9399, drift_y=4.0)
        c.satuei(bloom_thresh=0.76, bloom_strength=0.22, grain_amt=0.018, vignette_amt=0.18, warm_shift=0.18, frame_idx=1248 + frame_in_shot)

        if lt > 5.00:
            to_paper = smoothstep(5.00, 5.42, lt)
            paper_col = np.array([0.95, 0.90, 0.81], dtype=np.float32)[None, None, :]
            paper_tex = paper_col * (0.95 + 0.10 * c.grain[:, :, None])
            c.img = np.clip(c.img * (1.0 - to_paper) + paper_tex * to_paper, 0.0, 1.0)
        if lt > 5.42:
            to_black = smoothstep(5.42, 5.78, lt)
            c.fade(to_black)

        return c
