"""
Shots 4, 5, and 6 of "THE LAST PAGE" (Fable 5.5 Launch Film):
  - Shot 4: The Blank Book (0:18 - 0:25, frames 432..599)
  - Shot 5: The Library Stirs (0:25 - 0:32, frames 600..767) — 4 hard tension cuts + held beat of stillness
  - Shot 6: The Pages Burst (0:32 - 0:39, frames 768..935) — Cut 6A erupting shelves + Cut 6B worm's-eye stairwell vortex & dome opening
"""
import math
import numpy as np
from engine import (
    Canvas, W_FILM, H_FILM, FPS, catmull_rom, lerp, lerp_rgb,
    smoothstep, ease_in_out, ease_out_cubic, ease_in_cubic, hex_rgb,
    draw_cel_layer, composite_cel, INK_SEPIA, INK_COOL
)
from fox_art import (
    draw_fox_closeup, draw_fox_paw_touch, draw_paper_lantern,
    PALETTE_MOON_LANTERN
)
from paper_art import (
    draw_sketched_ink_bird, draw_paper_bird, draw_loose_page
)
from shots_1_3 import _paint_book_row, _build_shot2_bg

_BG_CACHE = {}


def _build_shot4_bg():
    """Shot 4 Master Gouache Background: Enormous open empty yellowed book resting on ornate wooden lectern."""
    import cv2
    c = Canvas(W_FILM, H_FILM, grain_seed=404)
    c.fill_sky_wash([
        (0.00, hex_rgb("#0b1020")),
        (0.45, hex_rgb("#161d34")),
        (1.00, hex_rgb("#1c1720")),
    ], brush_strength=0.05, seed=404)

    # Softly blurred authentic background library shelves (real shallow DOF, not oval blobs!)
    rng = np.random.default_rng(410)
    for ry in (110, 235, 340):
        for bx in range(20, W_FILM - 20, 34):
            bw = rng.uniform(18, 30)
            bh = rng.uniform(62, 95)
            col = [hex_rgb("#40242a"), hex_rgb("#4a382c"), hex_rgb("#263547"), hex_rgb("#313d36")][int(rng.integers(0, 4))]
            c.gouache_poly([(bx, ry - bh), (bx + bw, ry - bh), (bx + bw, ry), (bx, ry)],
                           col, tuple(v * 0.65 for v in col), alpha=0.52, seed=430 + bx + ry)
        c.gouache_poly([(0, ry), (W_FILM, ry), (W_FILM, ry + 16), (0, ry + 16)],
                       hex_rgb("#1e1820"), hex_rgb("#130f18"), alpha=0.82, seed=420 + ry)
    c.img = cv2.GaussianBlur(c.img, (15, 15), 4.2)

    # Ornate carved wooden lectern desk angled in dramatic 3/4 overhead perspective!
    desk_poly = [(185, 265), (1095, 250), (1215, 688), (65, 688)]
    c.gouache_poly(desk_poly, hex_rgb("#4d382d"), hex_rgb("#271c1b"),
                   alpha=1.0, brush_angle=0.04, mottle=0.24, bristle_scale=1.2, seed=440)
    ledge = [(120, 622), (1160, 612), (1185, 668), (95, 678)]
    c.gouache_poly(ledge, hex_rgb("#634939"), hex_rgb("#30221d"), alpha=1.0, mottle=0.22, seed=441)
    c.ink_polygon(ledge, width=2.0, rgb=INK_SEPIA, closed=True, wobble=0.30, seed=442)
    c.ink_polygon(desk_poly, width=2.0, rgb=INK_SEPIA, closed=True, wobble=0.32, seed=443)

    # ENORMOUS ANCIENT OPEN LEATHER-BOUND TOME resting on the lectern!
    cover = [(235, 282), (1045, 270), (1118, 608), (162, 618)]
    c.gouache_poly(cover, hex_rgb("#482422"), hex_rgb("#251314"), alpha=1.0, mottle=0.25, seed=450)
    c.ink_polygon(cover, width=2.2, rgb=INK_SEPIA, closed=True, wobble=0.30, seed=451)

    for layer in range(5):
        dy = (4 - layer) * 5.2
        dx = (4 - layer) * 3.5
        edge_pts = [
            (258 - dx, 294 + dy), (640, 310 + dy), (1022 + dx, 284 + dy),
            (1082 + dx, 578 + dy), (640, 600 + dy), (198 - dx, 588 + dy)
        ]
        col_e = lerp_rgb(hex_rgb("#8c7658"), hex_rgb("#d6c29a"), layer / 4.0)
        c.gouache_poly(edge_pts, col_e, lerp_rgb(col_e, hex_rgb("#5e4b38"), 0.35), alpha=0.98, mottle=0.18, seed=455 + layer)
        c.ink_polygon(edge_pts[3:], width=1.0, rgb=hex_rgb("#503d2c"), alpha=0.55, closed=False, wobble=0.25, seed=462 + layer)

    # Warm yellowed empty parchment pages (rich parchment warmth without blowing out to pure white!)
    left_page = catmull_rom([
        (264, 290), (455, 276), (636, 306),
        (638, 594), (425, 576), (206, 582)
    ], samples_per_seg=6, closed=True)
    c.gouache_poly(left_page, hex_rgb("#dfd0aa"), hex_rgb("#cbb58c"),
                   alpha=1.0, brush_angle=-0.12, mottle=0.18, bristle_scale=0.9, seed=470)

    right_page = catmull_rom([
        (636, 306), (828, 272), (1016, 282),
        (1076, 574), (855, 572), (638, 594)
    ], samples_per_seg=6, closed=True)
    c.gouache_poly(right_page, hex_rgb("#e5dbc0"), hex_rgb("#cbc0a6"),
                   alpha=1.0, brush_angle=0.10, mottle=0.18, bristle_scale=0.9, seed=471)

    gutter = [(606, 304), (668, 304), (674, 594), (602, 594)]
    c.gouache_poly(gutter, hex_rgb("#9a8468"), hex_rgb("#7a644e"), alpha=0.34, mottle=0.12, seed=472)
    c.ink_line((636, 306), (638, 594), width=2.2, rgb=hex_rgb("#544030"), alpha=0.72, wobble=0.25, seed=473)
    c.ink_polygon(left_page.tolist(), width=1.6, rgb=INK_SEPIA, alpha=0.78, closed=True, wobble=0.18, seed=474)
    c.ink_polygon(right_page.tolist(), width=1.6, rgb=INK_SEPIA, alpha=0.78, closed=True, wobble=0.18, seed=475)

    c.add_light_beam(x_top=760, y_top=0, w_top=220, x_bot=900, y_bot=640, w_bot=420,
                     rgb=hex_rgb("#9abce8"), intensity=0.18, seed=404)
    c.add_glow(190, 560, 340, (1.0, 0.72, 0.30), intensity=0.28, power=1.8)
    return c


def render_shot4(frame_in_shot, total_frames):
    """
    Shot 4: The Blank Book (0:18-0:25, 7.0s = 168 frames).
    Fox hops up and reaches its slender forepaw naturally from its shoulder onto the blank yellowed page!
    """
    if "shot4" not in _BG_CACHE:
        _BG_CACHE["shot4"] = _build_shot4_bg()
    c = _BG_CACHE["shot4"].copy()
    t = frame_in_shot / float(FPS)
    f2 = (frame_in_shot // 2) * 2
    t2 = f2 / float(FPS)

    c.add_dust_motes(42, t, (520, 20, 1180, 620), rgb=(0.86, 0.93, 1.0), intensity=0.42, seed=488, drift_y=4.5)

    # NATURAL ANATOMY: Fox head peeks curiously on lower-left (x=218, y=508),
    # while its slender dark forepaw reaches UP from its right shoulder below its chin (y=640 -> y=515)!
    hop_u = ease_out_cubic(min(1.0, t2 / 1.45))
    paw_x = lerp(320.0, 488.0, hop_u)
    paw_y = lerp(675.0, 518.0, hop_u) - math.sin(hop_u * math.pi) * 52.0
    paw_ang = lerp(-0.85, -0.48, hop_u)

    head_rise = ease_out_cubic(min(1.0, t2 / 1.35))
    fx_h = lerp(165.0, 212.0, head_rise)
    fy_h = lerp(700.0, 495.0, head_rise)
    bird_lift = smoothstep(4.9, 7.0, t2)
    look_x = lerp(0.55, 0.72, bird_lift)
    look_y = lerp(0.10, -0.78, bird_lift)

    ink_start = 2.05
    draw_prog = smoothstep(ink_start, 4.05, t2)
    shiver = (t2 - 4.05) if (4.05 <= t2 < 4.90) else 0.0
    peel = smoothstep(4.90, 6.95, t2)

    if draw_prog > 0.0 and peel <= 0.01:
        draw_sketched_ink_bird(c, origin_x=522.0, origin_y=504.0, scale=1.62,
                               draw_progress=draw_prog, shiver_t=shiver, peel_t=0.0,
                               flap_phase=0.0, seed=401)

    def _draw_fox_lectern(cel_c, cel_m):
        # Draw forepaw reaching from shoulder FIRST, then head & shoulders overlapping cleanly!
        draw_fox_paw_touch(cel_c, cel_m, paw_x, paw_y, scale=1.32, angle=paw_ang,
                           palette=PALETTE_MOON_LANTERN, seed=410)
        draw_fox_closeup(cel_c, cel_m, fx_h, fy_h, scale=1.18,
                         ear_l_rot=-0.08 + bird_lift * 0.12, ear_r_rot=0.06,
                         look_x=look_x, look_y=look_y, head_tilt=0.10 - bird_lift * 0.16,
                         lantern_flicker=math.sin(t2 * 10.0) * 0.4,
                         palette=PALETTE_MOON_LANTERN, seed=420)

    cel_rgb, cel_mask = draw_cel_layer(W_FILM, H_FILM, _draw_fox_lectern, grain_seed=404)
    c.gouache_dab(paw_x + 4, paw_y + 18 + (1.0 - hop_u) * 28, 42, 11, paw_ang,
                  hex_rgb("#5a4a3a"), alpha=0.32 * hop_u, bristle=0.2, seed=429)
    composite_cel(c, cel_rgb, cel_mask,
                  tint=(0.95, 0.94, 1.0),
                  rim_rgb=(1.0, 0.80, 0.44), rim_dir=(-0.5, 0.6), rim_strength=0.34)

    if peel > 0.01:
        draw_sketched_ink_bird(c, origin_x=522.0, origin_y=504.0, scale=1.62,
                               draw_progress=1.0, shiver_t=0.0, peel_t=peel,
                               flap_phase=(t2 - 4.90) * 16.5, seed=401)

    c.satuei(bloom_thresh=0.72, bloom_strength=0.28, grain_amt=0.021, vignette_amt=0.26, warm_shift=0.06, frame_idx=432 + frame_in_shot)
    return c


def _build_shot5a_bg():
    """Shot 5A: Tight dramatic close-up of a high ancient mossy library shelf (crisp ink_polygon books!)."""
    c = Canvas(W_FILM, H_FILM, grain_seed=501)
    c.fill_sky_wash([(0.0, hex_rgb("#0d1122")), (1.0, hex_rgb("#1c1a26"))], brush_strength=0.05, seed=501)

    for si, (y_bot, sh) in enumerate([(268, 220), (578, 245)]):
        c.gouache_poly([(0, y_bot - sh - 20), (W_FILM, y_bot - sh - 20), (W_FILM, y_bot), (0, y_bot)],
                       hex_rgb("#131522"), hex_rgb("#1d1b26"), alpha=0.95, seed=505 + si)
        rng = np.random.default_rng(515 + si * 33)
        cols = [hex_rgb("#5e3630"), hex_rgb("#785a38"), hex_rgb("#3e4c5a"), hex_rgb("#4d5944"), hex_rgb("#68473e"), hex_rgb("#483a4d")]
        x = 18.0
        bi = 0
        while x < W_FILM - 25:
            bw = rng.uniform(34, 62)
            if si == 1 and 625 < x < 720:
                x = 730.0
                continue
            bh = sh * rng.uniform(0.68, 0.92)
            lean = rng.uniform(-0.07, 0.07)
            tdx = math.sin(lean) * bh
            col = cols[int(rng.integers(0, len(cols)))]
            mf = max(0.0, 1.0 - abs(x - 670) / 480.0)
            ct = tuple(max(0.0, min(1.0, col[k] * (0.62 + 0.45 * mf) + (0.04 * mf if k == 2 else 0.0))) for k in range(3))
            pts = [(x + tdx, y_bot - bh), (x + bw + tdx, y_bot - bh), (x + bw, y_bot), (x, y_bot)]
            c.gouache_poly(pts, ct, tuple(v * 0.72 for v in ct), alpha=0.98, brush_angle=1.55, mottle=0.24, seed=520 + si * 80 + bi)
            for bf in (0.16, 0.24, 0.76, 0.84):
                by = y_bot - bh * bf
                c.ink_line((x + tdx * bf + 3, by), (x + tdx * bf + bw - 3, by),
                           width=2.0, rgb=lerp_rgb(ct, hex_rgb("#c8ad72"), 0.5), alpha=0.62, seed=540 + si * 80 + bi * 5 + int(bf * 10))
            c.ink_polygon(pts, width=1.8, rgb=INK_COOL, alpha=0.82, closed=True, wobble=0.28, seed=560 + si * 80 + bi)
            if rng.random() < 0.28:
                c.gouache_dab(x + tdx + bw * 0.5, y_bot - bh + 4, 22, 9, 0.15, hex_rgb("#395840"), alpha=0.84, bristle=0.8, seed=580 + bi)
            x += bw + rng.uniform(2, 5)
            bi += 1

        c.gouache_poly([(0, y_bot), (W_FILM, y_bot), (W_FILM, y_bot + 42), (0, y_bot + 42)],
                       hex_rgb("#483834"), hex_rgb("#221b1e"), alpha=1.0, mottle=0.25, seed=590 + si)
        c.ink_line((0, y_bot), (W_FILM, y_bot), width=2.4, rgb=INK_COOL, alpha=0.85, seed=592 + si)
        c.ink_line((0, y_bot + 42), (W_FILM, y_bot + 42), width=2.0, rgb=INK_COOL, alpha=0.82, seed=593 + si)

    c.add_light_beam(x_top=460, y_top=0, w_top=260, x_bot=820, y_bot=688, w_bot=460,
                     rgb=hex_rgb("#88aedc"), intensity=0.22, seed=501)
    return c


def _build_shot5c_bg():
    """Shot 5C: Low floor close-up inside the ancient Reading Hall for the leaning paper lantern flame."""
    import cv2
    c = Canvas(W_FILM, H_FILM, grain_seed=503)
    c.fill_sky_wash([
        (0.0, hex_rgb("#0b0f1e")),
        (0.55, hex_rgb("#181c2c")),
        (1.0, hex_rgb("#251e22")),
    ], brush_strength=0.05, seed=503)
    # Softly blurred ancient lower library bookshelves & carved baseboard behind the lantern!
    rng = np.random.default_rng(5033)
    for ry in (155, 315):
        for bx in range(15, W_FILM - 15, 36):
            bw = rng.uniform(20, 32)
            bh = rng.uniform(82, 128)
            col = [hex_rgb("#3e242a"), hex_rgb("#47362b"), hex_rgb("#253445"), hex_rgb("#2f3b34")][int(rng.integers(0, 4))]
            c.gouache_poly([(bx, ry - bh), (bx + bw, ry - bh), (bx + bw, ry), (bx, ry)],
                           col, tuple(v * 0.65 for v in col), alpha=0.68, seed=5034 + bx + ry)
        c.gouache_poly([(0, ry), (W_FILM, ry), (W_FILM, ry + 18), (0, ry + 18)],
                       hex_rgb("#221b20"), hex_rgb("#141018"), alpha=0.88, seed=5036 + ry)
    c.gouache_poly([(0, 333), (W_FILM, 333), (W_FILM, 398), (0, 398)],
                   hex_rgb("#261e20"), hex_rgb("#17131a"), alpha=0.95, seed=5038)
    c.img[:398] = cv2.GaussianBlur(c.img[:398], (13, 13), 3.6)

    # Crisp worn wooden floorboards filling lower half
    c.gouache_poly([(0, 395), (W_FILM, 395), (W_FILM, H_FILM), (0, H_FILM)],
                   hex_rgb("#3e312d"), hex_rgb("#221a1c"), alpha=1.0, brush_angle=0.02, mottle=0.25, seed=5040)
    for fi in range(-8, 10):
        c.ink_line((640 + fi * 48, 395), (640 + fi * 145, H_FILM + 10),
                   width=1.6, rgb=hex_rgb("#161117"), alpha=0.65, wobble=0.35, seed=5050 + fi)
    return c


def render_shot5(frame_in_shot, total_frames):
    """
    Shot 5: The Library Stirs (0:25-0:32, 7.0s = 168 frames).
    Hard rhythmic anime suspense cuts on held key poses + 1.0s beat of total stillness!
    """
    t = frame_in_shot / float(FPS)
    f2 = (frame_in_shot // 2) * 2
    t2 = f2 / float(FPS)

    if t < 1.50:
        if "shot5a" not in _BG_CACHE:
            _BG_CACHE["shot5a"] = _build_shot5a_bg()
        c = _BG_CACHE["shot5a"].copy()
        trem = smoothstep(0.20, 1.45, t2)
        sh_x = math.sin(f2 * 2.8) * 5.5 * trem
        sh_rot = math.sin(f2 * 2.3) * 0.045 * trem
        jut_y = trem * 12.0

        bx, by = 640.0 + sh_x, 578.0 + jut_y
        bw, bh = 78.0, 218.0
        pts = [
            (bx + math.sin(sh_rot) * bh, by - bh),
            (bx + bw + math.sin(sh_rot) * bh, by - bh),
            (bx + bw, by),
            (bx, by),
        ]
        c.gouache_poly(pts, hex_rgb("#883935"), hex_rgb("#4f2123"), alpha=1.0, brush_angle=1.55, mottle=0.25, seed=5555)
        for bf in (0.18, 0.25, 0.75, 0.82):
            ry = by - bh * bf
            c.ink_line((bx + 5, ry), (bx + bw - 5, ry), width=2.4, rgb=hex_rgb("#d6ba7c"), alpha=0.72, seed=5560 + int(bf * 10))
        c.ink_polygon(pts, width=2.2, rgb=INK_COOL, closed=True, wobble=0.28, seed=5565)

        for stream_x in (290, 642, 718, 960):
            for di in range(18):
                dy = ((t * 145.0 + di * 36.0) % 440.0)
                dx = stream_x + math.sin(dy * 0.04 + di) * 5.0
                if dy < 20:
                    continue
                c.add_glow(dx, 268 + dy, 3.5, hex_rgb("#cad6ea"), intensity=0.38 * trem, power=2.0)

        c.satuei(bloom_thresh=0.68, bloom_strength=0.32, grain_amt=0.024, vignette_amt=0.30, warm_shift=-0.1, frame_idx=600 + frame_in_shot)
        return c

    elif t < 3.00:
        if "shot2" not in _BG_CACHE:
            _BG_CACHE["shot2"] = _build_shot2_bg()
        lt = t - 1.50
        base = _BG_CACHE["shot2"].img
        vib = smoothstep(0.0, 0.8, lt)
        ox = int(math.sin(f2 * 3.1) * 5.0 * vib)
        oy = int(math.cos(f2 * 2.5) * 3.5 * vib)
        import cv2
        x0 = max(0, min(W_FILM - 920, 120 + ox))
        y0 = max(0, min(H_FILM - 495, 25 + oy))
        crop = base[y0:y0 + 495, x0:x0 + 920]
        zoomed = cv2.resize(crop, (W_FILM, H_FILM), interpolation=cv2.INTER_CUBIC)
        c = Canvas(W_FILM, H_FILM, grain_seed=502, base_rgb=zoomed)

        for sx in (185, 340, 515, 695, 860, 1045):
            for di in range(22):
                dy = (lt * 210.0 + di * 32.0 + sx * 0.7) % H_FILM
                dx = sx + math.sin(dy * 0.035 + sx) * 6.0
                c.add_glow(dx, dy, 3.8, hex_rgb("#c6d6ee"), intensity=0.36 * vib, power=2.0)

        c.satuei(bloom_thresh=0.66, bloom_strength=0.34, grain_amt=0.025, vignette_amt=0.30, warm_shift=-0.08, frame_idx=600 + frame_in_shot)
        return c

    elif t < 4.50:
        if "shot5c" not in _BG_CACHE:
            _BG_CACHE["shot5c"] = _build_shot5c_bg()
        c = _BG_CACHE["shot5c"].copy()
        lt = t2 - 3.00
        lean = ease_in_out(min(1.0, lt / 1.15)) * 1.15 + math.sin(lt * 16.0) * 0.08
        flick = math.sin(lt * 15.0) * 0.6

        lx, ly = W_FILM * 0.48, H_FILM * 0.64
        c.add_glow(lx + lean * 85, ly + 45, 360, (1.0, 0.66, 0.22), intensity=0.52 + 0.06 * flick, power=1.7)
        c.add_glow(lx + lean * 45, ly + 15, 165, (1.0, 0.86, 0.45), intensity=0.55 + 0.06 * flick, power=1.75)
        c.gouache_dab(lx - lean * 12, ly + 98, 84, 18, 0.0, hex_rgb("#0b0810"), alpha=0.62, bristle=0.1, seed=5301)

        def _draw_hero_lantern(cel_c, cel_m):
            draw_paper_lantern(cel_c, cel_m, lx, ly, scale=4.6, tilt=0.0,
                               flame_lean=lean, flicker=flick, with_stick=False, seed=5305)

        cel_rgb, cel_mask = draw_cel_layer(W_FILM, H_FILM, _draw_hero_lantern, grain_seed=503)
        composite_cel(c, cel_rgb, cel_mask)
        c.add_dust_motes(28, t, (260, 120, 1080, 620), rgb=(1.0, 0.88, 0.60), intensity=0.45, seed=5310, drift_y=3.0)
        c.satuei(bloom_thresh=0.60, bloom_strength=0.46, grain_amt=0.023, vignette_amt=0.34, warm_shift=0.18, frame_idx=600 + frame_in_shot)
        return c

    else:
        from shots_1_3 import _build_shot3_bg
        if "shot3" not in _BG_CACHE:
            _BG_CACHE["shot3"] = _build_shot3_bg()
        c = _BG_CACHE["shot3"].copy()
        lt = t - 4.50
        is_still_beat = (t >= 6.00)
        t_anim = min(lt, 1.50) if is_still_beat else lt
        t_step = (int(t_anim * FPS) // 2) * 2 / float(FPS)

        fear = ease_out_cubic(min(1.0, t_step / 0.52))
        flick = 0.0 if is_still_beat else (math.sin(t_step * 14.0) * 0.5)
        c.add_glow(960, 620, 440, (1.0, 0.64, 0.22), intensity=0.36 + 0.05 * flick, power=1.8)

        dust_t = 6.00 if is_still_beat else t
        c.add_dust_motes(32, dust_t, (80, 40, 1200, 640), rgb=(0.86, 0.91, 1.0), intensity=0.42, seed=5410, drift_y=5.0)

        def _draw_alarmed_fox(cel_c, cel_m):
            draw_fox_closeup(
                cel_c, cel_m, cx=W_FILM * 0.48, cy=H_FILM * 0.58 + fear * 14.0,
                scale=2.24, ear_l_rot=-0.22 * fear, ear_r_rot=0.22 * fear,
                sniff_t=0.0, blink_t=0.0, fear_t=0.18 + 0.82 * fear,
                look_x=0.15, look_y=-0.52 * fear, lantern_flicker=flick,
                head_tilt=-0.06 * fear, palette=PALETTE_MOON_LANTERN, seed=301
            )

        cel_rgb, cel_mask = draw_cel_layer(W_FILM, H_FILM, _draw_alarmed_fox, grain_seed=303)
        composite_cel(c, cel_rgb, cel_mask,
                      tint=(0.94, 0.94, 1.02),
                      rim_rgb=(1.0, 0.78, 0.42), rim_dir=(0.85, 0.35), rim_strength=0.42)
        c.satuei(bloom_thresh=0.64, bloom_strength=0.38, grain_amt=0.020, vignette_amt=0.34, warm_shift=0.04, frame_idx=600 + frame_in_shot)
        return c


def _build_shot6b_bg(dome_open_amount=0.0):
    """Shot 6B Master Background: Worm's-eye low angle looking straight up circular stone stairwell to copper dome."""
    c = Canvas(W_FILM, H_FILM, grain_seed=606)
    cx, cy = W_FILM * 0.50, H_FILM * 0.46
    o = max(0.0, min(1.0, dome_open_amount))

    bg_dark = lerp_rgb(hex_rgb("#0d1224"), hex_rgb("#3c2a24"), o * 0.75)
    bg_mid = lerp_rgb(hex_rgb("#1c243e"), hex_rgb("#7c5338"), o * 0.80)
    c.fill_sky_wash([(0.0, bg_dark), (0.5, bg_mid), (1.0, bg_dark)], brush_strength=0.05, seed=606)

    ring_radii = [780, 595, 445, 330, 242, 178]
    for ri, rad in enumerate(ring_radii):
        pts = [(cx + math.cos(a) * rad * 1.15, cy + math.sin(a) * rad * 0.92) for a in np.linspace(0, 2 * math.pi, 36, endpoint=False)]
        f_depth = ri / float(len(ring_radii) - 1)
        c_wall = lerp_rgb(hex_rgb("#242230"), hex_rgb("#3e3c4c"), f_depth)
        if o > 0.05:
            c_wall = lerp_rgb(c_wall, hex_rgb("#9e734c"), o * (0.25 + 0.55 * f_depth))
        c.gouache_poly(pts, c_wall, lerp_rgb(c_wall, hex_rgb("#141520"), 0.35), alpha=0.95, mottle=0.22, seed=620 + ri)

        if ri < len(ring_radii) - 1:
            n_posts = 24
            for pi in range(n_posts):
                a = (pi / float(n_posts)) * 2 * math.pi + ri * 0.14
                r_in = rad * 0.84
                p0 = (cx + math.cos(a) * rad * 1.12, cy + math.sin(a) * rad * 0.89)
                p1 = (cx + math.cos(a) * r_in * 1.12, cy + math.sin(a) * r_in * 0.89)
                c.ink_line(p0, p1, width=2.2 - f_depth * 0.9, rgb=INK_COOL if o < 0.5 else INK_SEPIA, alpha=0.72, seed=630 + ri * 30 + pi)
        c.ink_curve(pts, width=3.2 - f_depth * 1.2, rgb=INK_COOL if o < 0.5 else hex_rgb("#482d1c"),
                    alpha=0.82, closed=True, wobble=0.45, seed=690 + ri)

    # Sweeping spiral stone staircase steps (crisp ink_polygon!)
    for st in range(28):
        u = st / 27.0
        a = -2.4 + u * 5.6
        r_out = lerp(700, 195, u)
        r_in = r_out * 0.78
        s_pts = [
            (cx + math.cos(a) * r_out * 1.12, cy + math.sin(a) * r_out * 0.88),
            (cx + math.cos(a + 0.19) * r_out * 1.12, cy + math.sin(a + 0.19) * r_out * 0.88),
            (cx + math.cos(a + 0.19) * r_in * 1.12, cy + math.sin(a + 0.19) * r_in * 0.88),
            (cx + math.cos(a) * r_in * 1.12, cy + math.sin(a) * r_in * 0.88),
        ]
        scol = lerp_rgb(hex_rgb("#3a3238"), hex_rgb("#b08456"), o * (0.3 + 0.6 * u))
        c.gouache_poly(s_pts, scol, lerp_rgb(scol, hex_rgb("#1a1620"), 0.45), alpha=0.92, mottle=0.18, seed=710 + st)
        c.ink_polygon(s_pts, width=1.4, rgb=INK_COOL if o < 0.5 else INK_SEPIA, alpha=0.72, closed=True, wobble=0.22, seed=740 + st)

    dome_r = 166.0
    dome_circle = [(cx + math.cos(a) * dome_r * 1.08, cy + math.sin(a) * dome_r * 0.94) for a in np.linspace(0, 2 * math.pi, 32, endpoint=False)]
    if o < 0.05:
        c.gouache_poly(dome_circle, hex_rgb("#48756e"), hex_rgb("#264648"), alpha=1.0, mottle=0.28, seed=780)
        for wi in range(8):
            a = wi * math.pi * 0.25
            p_edge = (cx + math.cos(a) * dome_r * 1.08, cy + math.sin(a) * dome_r * 0.94)
            c.ink_line((cx, cy), p_edge, width=2.8, rgb=hex_rgb("#182c30"), alpha=0.88, wobble=0.4, seed=785 + wi)
            if wi % 2 == 0:
                c.ink_line((cx, cy), p_edge, width=1.2, rgb=hex_rgb("#f5d68e"), alpha=0.55, wobble=0.3, seed=795 + wi)
    else:
        c.cel_poly(dome_circle, (1.0, 0.95, 0.74), alpha=1.0)
        c.add_glow(cx, cy, 420 * (0.4 + 0.7 * o), (1.0, 0.86, 0.46), intensity=0.78 * o, power=1.6)
        for wi in range(8):
            a = wi * math.pi * 0.25 + 0.12
            open_r = dome_r * lerp(0.15, 0.72, o)
            leaf = [
                (cx + math.cos(a - 0.18) * dome_r * 1.08, cy + math.sin(a - 0.18) * dome_r * 0.94),
                (cx + math.cos(a + 0.18) * dome_r * 1.08, cy + math.sin(a + 0.18) * dome_r * 0.94),
                (cx + math.cos(a + 0.11) * open_r * 1.08, cy + math.sin(a + 0.11) * open_r * 0.94),
                (cx + math.cos(a - 0.11) * open_r * 1.08, cy + math.sin(a - 0.11) * open_r * 0.94),
            ]
            c.gouache_poly(leaf, hex_rgb("#649b8d"), hex_rgb("#2e5854"), alpha=0.96, mottle=0.25, seed=810 + wi)
            c.ink_polygon(leaf, width=1.8, rgb=hex_rgb("#1f3432"), closed=True, wobble=0.25, seed=820 + wi)

    c.ink_curve(dome_circle, width=5.5, rgb=hex_rgb("#26242c"), alpha=0.92, closed=True, wobble=0.4, seed=840)
    return c


# Pre-generate deterministic flock particle table for Cut 6A & Cut 6B so every bird moves smoothly on 2s!
_FLOCK_6A = None
_FLOCK_6B = None


def _get_flock_6a():
    global _FLOCK_6A
    if _FLOCK_6A is None:
        rng = np.random.default_rng(6601)
        items = []
        for i in range(115):
            # Erupting from left, back, and right shelves!
            side = i % 3
            if side == 0:
                sx, sy = rng.uniform(20, 320), rng.uniform(90, 560)
                vx, vy = rng.uniform(180, 420), rng.uniform(-280, -80)
            elif side == 1:
                sx, sy = rng.uniform(330, 980), rng.uniform(40, 460)
                vx, vy = rng.uniform(-140, 140), rng.uniform(-240, -60)
            else:
                sx, sy = rng.uniform(980, 1260), rng.uniform(90, 560)
                vx, vy = rng.uniform(-420, -180), rng.uniform(-280, -80)
            items.append((sx, sy, vx, vy, rng.uniform(0.45, 1.35), rng.uniform(0.0, 0.55), rng.uniform(0, 6.28), i))
        _FLOCK_6A = items
    return _FLOCK_6A


def _get_flock_6b():
    global _FLOCK_6B
    if _FLOCK_6B is None:
        rng = np.random.default_rng(6602)
        items = []
        # 165 birds spiraling in a true 3D rising helical vortex toward the central dome!
        for i in range(165):
            ang0 = rng.uniform(0, 2 * math.pi)
            z0 = rng.uniform(-0.35, 1.15)  # 0 = near foreground bottom, 1 = high at dome!
            speed_z = rng.uniform(0.26, 0.42)
            rad_mul = rng.uniform(0.68, 1.18)
            flap_sp = rng.uniform(11.0, 17.0)
            ph0 = rng.uniform(0, 6.28)
            items.append((ang0, z0, speed_z, rad_mul, flap_sp, ph0, i))
        _FLOCK_6B = items
    return _FLOCK_6B


def render_shot6(frame_in_shot, total_frames):
    """
    Shot 6: The Pages Burst (0:32-0:39, 7.0s = 168 frames).
      - Cut 6A (0.0 - 2.2s): Every book flies open at once! Hundreds of pages tear free & fold into paper birds mid-air!
      - Cut 6B (2.2 - 7.0s): Dramatic worm's-eye circular stairwell vortex spiraling up to the copper dome ->
                             at 4.4s dome shutters burst wide open & crashing golden sunrise floods the shaft!
    """
    t = frame_in_shot / float(FPS)
    f2 = (frame_in_shot // 2) * 2
    t2 = f2 / float(FPS)

    # --- CUT 6A: BOOKS ERUPT & PAGES FOLD INTO BIRDS MID-AIR! (0.0 - 2.2s) ---
    if t < 2.20:
        if "shot2" not in _BG_CACHE:
            _BG_CACHE["shot2"] = _build_shot2_bg()
        c = _BG_CACHE["shot2"].copy()

        # Subtle explosive energy flash on the very first 2 frames of release!
        if frame_in_shot < 3:
            c.img = np.clip(c.img * 1.18 + 0.08, 0.0, 1.0)

        # Draw 115 torn pages bursting outward from the shelves and snapping into folded paper birds mid-air!
        flock = _get_flock_6a()
        for sx, sy, vx, vy, sc, delay, ph0, idx in flock:
            lt = max(0.0, t2 - delay)
            if lt <= 0.0:
                continue
            # Sweeping upward swirl acceleration toward the upper center stairwell!
            px = sx + vx * lt * (1.0 - lt * 0.15) + math.sin(lt * 4.5 + ph0) * 35.0
            py = sy + vy * lt - lt * lt * 95.0
            ang = math.atan2(vy - lt * 190.0, vx)
            # Crisp anime fold transformation mid-air (first 0.35s torn loose sheet -> snaps into flapping paper bird!)
            fold_t = smoothstep(0.18, 0.52, lt)
            draw_paper_bird(
                c, px, py, scale=sc * (0.9 + 0.35 * lt), angle=ang,
                flap_phase=lt * 16.0 + ph0, fold_t=fold_t,
                lit_mode="moon" if (px > 340 and px < 920) else "warm",
                smear=0.65 if lt < 0.7 else 0.25, seed=6100 + idx
            )

        c.satuei(bloom_thresh=0.64, bloom_strength=0.38, grain_amt=0.024, vignette_amt=0.25, warm_shift=0.0, frame_idx=768 + frame_in_shot)
        return c

    # --- CUT 6B: WORM'S-EYE CIRCULAR STAIRWELL VORTEX & DOME BREAKS OPEN! (2.2 - 7.0s) ---
    else:
        lt = t - 2.20        # 0.0 .. 4.8s
        lt2 = t2 - 2.20
        cx, cy = W_FILM * 0.50, H_FILM * 0.46

        # At lt = 2.15s (film time 0:36.35): THE CRACKED COPPER DOME SHUTTERS BREAK OPEN!
        open_t = smoothstep(2.10, 2.75, lt)
        # Quantize background open stage slightly into 5 cached painterly stages (closed, cracking, half, wide, full!)
        open_key = int(round(open_t * 4.0))
        cache_k = f"shot6b_{open_key}"
        if cache_k not in _BG_CACHE:
            _BG_CACHE[cache_k] = _build_shot6b_bg(open_key / 4.0)
        c = _BG_CACHE[cache_k].copy()

        # Dramatic anime impact light burst right as the shutters wrench open!
        burst = math.exp(-((lt - 2.28) / 0.28) ** 2)
        if open_t > 0.05:
            # Crashing radial shafts of blinding golden sunrise flooding straight down the stairwell!
            for ray_a in (-2.4, -1.7, -0.9, -0.2, 0.5, 1.3, 2.1, 2.8):
                bx = cx + math.cos(ray_a) * 620
                by = cy + math.sin(ray_a) * 480
                c.add_light_beam(cx, cy, 95, bx, by, 260,
                                 rgb=(1.0, 0.88, 0.52), intensity=0.20 * open_t, seed=660 + int(ray_a * 10))
            c.add_glow(cx, cy, 520, (1.0, 0.92, 0.62), intensity=0.52 * open_t + 0.45 * burst, power=1.65)

        # SPIRALING 3D HELICAL VORTEX OF 165 HAND-DRAWN PAPER BIRDS!
        # Depth-sort from far (high near dome) to near (swooping huge across foreground edges!)
        flock = _get_flock_6b()
        draw_list = []
        for ang0, z0, sp_z, rmul, fl_sp, ph0, idx in flock:
            z = (z0 + lt2 * sp_z) % 1.38
            if z < 0.02 or z > 1.30:
                continue
            # Perspective radius shrinks cleanly as birds spiral upward toward the dome (z -> 1.2)
            persp = max(0.14, 1.18 - z * 0.85)
            rad = 640.0 * persp * rmul
            ang = ang0 + z * 5.2 + lt2 * 1.45
            bx = cx + math.cos(ang) * rad * 1.12
            by = cy + math.sin(ang) * rad * 0.86
            # Tangent heading along rising spiral!
            tang = ang + math.pi * 0.5 - 0.28
            sc = max(0.16, 1.45 * (persp ** 1.15))
            draw_list.append((z, bx, by, sc, tang, lt2 * fl_sp + ph0, idx))

        # Farther birds (higher z) drawn first, huge foreground swooping birds drawn last!
        draw_list.sort(key=lambda item: -item[0])
        for z, bx, by, sc, tang, fl_ph, idx in draw_list:
            # Transition bird lighting from cool moonlit blue to radiant backlit gold as shutters open!
            if open_t > 0.35 and (z > 0.35 or idx % 2 == 0):
                lmode = "gold_backlit"
            elif open_t > 0.15:
                lmode = "sunrise"
            else:
                lmode = "moon"
            draw_paper_bird(c, bx, by, scale=sc, angle=tang, flap_phase=fl_ph,
                            fold_t=1.0, lit_mode=lmode, smear=0.45 if sc > 0.8 else 0.15, seed=6200 + idx)

        # Shattered oxidized copper dust & golden sparkles crashing down with the first light!
        if open_t > 0.1:
            c.add_dust_motes(65, t, (120, 40, 1160, 650), rgb=(1.0, 0.94, 0.68),
                             intensity=0.72 * open_t, seed=6888, drift_y=32.0)

        # Brief exhilarating white-gold flash at peak shutter break!
        if burst > 0.08:
            c.img = np.clip(c.img + np.array([1.0, 0.95, 0.78], dtype=np.float32) * (burst * 0.42), 0.0, 1.0)

        c.satuei(bloom_thresh=0.58 if open_t > 0.3 else 0.65,
                 bloom_strength=0.48 if open_t > 0.3 else 0.36,
                 grain_amt=0.022, vignette_amt=0.28, warm_shift=0.25 * open_t, frame_idx=768 + frame_in_shot)
        return c
