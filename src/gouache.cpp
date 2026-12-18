#include <cmath>
#include <cstdint>
#include <cstring>
#include <algorithm>
#include <vector>

#ifdef _OPENMP
#include <omp.h>
#endif

extern "C" {

static inline uint32_t hash_u32(uint32_t x) {
    x ^= x >> 16;
    x *= 0x7feb352du;
    x ^= x >> 15;
    x *= 0x846ca68bu;
    x ^= x >> 16;
    return x;
}

static inline float rand_f(uint32_t& state) {
    state = hash_u32(state + 0x9e3779b9u);
    return (state & 0x00FFFFFFu) / 16777216.0f;
}

static inline float value_noise_2d(float x, float y, uint32_t seed) {
    int ix = (int)std::floor(x);
    int iy = (int)std::floor(y);
    float fx = x - ix;
    float fy = y - iy;
    float ux = fx * fx * (3.0f - 2.0f * fx);
    float uy = fy * fy * (3.0f - 2.0f * fy);

    auto h = [seed](int px, int py) -> float {
        uint32_t n = hash_u32((uint32_t)(px * 374761393 + py * 668265263) ^ seed);
        return (n & 0x00FFFFFFu) / 16777216.0f;
    };

    float a = h(ix, iy);
    float b = h(ix + 1, iy);
    float c = h(ix, iy + 1);
    float d = h(ix + 1, iy + 1);
    return (a + (b - a) * ux) + ((c + (d - c) * ux) - (a + (b - a) * ux)) * uy;
}

static inline float fbm_2d(float x, float y, uint32_t seed, int octaves = 4) {
    float sum = 0.0f;
    float amp = 0.5f;
    float freq = 1.0f;
    float norm = 0.0f;
    for (int i = 0; i < octaves; ++i) {
        sum += amp * value_noise_2d(x * freq, y * freq, seed + (uint32_t)(i * 1013));
        norm += amp;
        amp *= 0.5f;
        freq *= 2.03f;
    }
    return sum / norm;
}

static inline float clamp01(float v) {
    return v < 0.0f ? 0.0f : (v > 1.0f ? 1.0f : v);
}

static inline float smoothstep(float e0, float e1, float x) {
    float t = clamp01((x - e0) / (e1 - e0 + 1e-8f));
    return t * t * (3.0f - 2.0f * t);
}

void init_paper_grain(float* grain, int w, int h, uint32_t seed) {
    #pragma omp parallel for schedule(static)
    for (int y = 0; y < h; ++y) {
        for (int x = 0; x < w; ++x) {
            float coarse = fbm_2d(x * 0.025f, y * 0.025f, seed, 3);
            float medium = fbm_2d(x * 0.14f, y * 0.14f, seed + 77, 3);
            float fine = value_noise_2d(x * 0.55f, y * 0.55f, seed + 199);
            float fiber_h = value_noise_2d(x * 0.06f, y * 0.45f, seed + 311);
            float fiber_v = value_noise_2d(x * 0.45f, y * 0.06f, seed + 419);
            float g = 0.25f * coarse + 0.35f * medium + 0.22f * fine + 0.09f * fiber_h + 0.09f * fiber_v;
            grain[y * w + x] = clamp01(g);
        }
    }
}

void paint_gouache_dab(
    float* img, const float* grain, int w, int h,
    float cx, float cy, float rx, float ry, float angle,
    float r, float g, float b, float alpha,
    float bristle_amt, float edge_pool, float dryness, uint32_t seed
) {
    if (rx < 0.5f || ry < 0.5f || alpha <= 0.001f) return;
    float ca = std::cos(angle);
    float sa = std::sin(angle);
    float pad = std::max(rx, ry) + 2.5f;
    int x0 = std::max(0, (int)std::floor(cx - pad));
    int x1 = std::min(w - 1, (int)std::ceil(cx + pad));
    int y0 = std::max(0, (int)std::floor(cy - pad));
    int y1 = std::min(h - 1, (int)std::ceil(cy + pad));

    uint32_t s = hash_u32(seed);
    float var_r = (rand_f(s) - 0.5f) * 0.035f;
    float var_g = (rand_f(s) - 0.5f) * 0.030f;
    float var_b = (rand_f(s) - 0.5f) * 0.035f;
    float pr = clamp01(r + var_r);
    float pg = clamp01(g + var_g);
    float pb = clamp01(b + var_b);

    float inv_rx = 1.0f / rx;
    float inv_ry = 1.0f / ry;
    float bristle_freq = std::max(2.0f, ry * 0.85f);
    uint32_t bseed = hash_u32(seed + 17);

    for (int y = y0; y <= y1; ++y) {
        float dy = (float)y - cy;
        for (int x = x0; x <= x1; ++x) {
            float dx = (float)x - cx;
            // local coords: u along stroke length, v across bristles
            float u = (dx * ca + dy * sa) * inv_rx;
            float v = (-dx * sa + dy * ca) * inv_ry;

            // Squircle-filbert brush footprint
            float d2 = u * u * u * u * 0.35f + u * u * 0.65f + v * v * v * v * 0.30f + v * v * 0.70f;
            if (d2 > 1.25f) continue;

            // Bristle streaks along v
            float b_idx = v * bristle_freq;
            float b_noise = value_noise_2d(b_idx * 1.9f, u * 1.4f + 3.1f, bseed);
            float tip_ragged = (b_noise - 0.5f) * 0.38f * bristle_amt;
            float dist = std::sqrt(std::max(0.0f, d2)) + tip_ragged * (0.4f + 0.6f * std::fabs(u));

            float cov = 1.0f - smoothstep(0.72f, 1.05f, dist);
            if (cov <= 0.001f) continue;

            float gr = grain ? grain[y * w + x] : 0.5f;

            // Bristle opacity streak
            float bristle_mod = 1.0f - bristle_amt * (0.35f * (1.0f - b_noise));

            // Dry-brush paper tooth skip
            if (dryness > 0.001f) {
                float tooth = smoothstep(dryness * 0.65f, dryness * 0.65f + 0.32f, gr + 0.25f * b_noise);
                cov *= (1.0f - dryness * 0.85f) + dryness * 0.85f * tooth;
            }

            // Wet-edge pigment pooling (classic gouache/watercolor rim)
            float rim = smoothstep(0.55f, 0.88f, dist) * (1.0f - smoothstep(0.88f, 1.05f, dist));
            float pool_darken = 1.0f - edge_pool * rim * 0.24f;
            float tooth_shade = 0.96f + 0.08f * (gr - 0.5f);

            float a = clamp01(alpha * cov * bristle_mod);
            if (a <= 0.001f) continue;

            int idx = (y * w + x) * 3;
            float cr = clamp01(pr * pool_darken * tooth_shade);
            float cg = clamp01(pg * pool_darken * tooth_shade);
            float cb = clamp01(pb * pool_darken * tooth_shade);

            img[idx + 0] = img[idx + 0] * (1.0f - a) + cr * a;
            img[idx + 1] = img[idx + 1] * (1.0f - a) + cg * a;
            img[idx + 2] = img[idx + 2] * (1.0f - a) + cb * a;
        }
    }
}

void paint_gouache_stroke(
    float* img, const float* grain, int w, int h,
    const float* xs, const float* ys, const float* radii, int n,
    float r, float g, float b, float alpha,
    float bristle_amt, float edge_pool, float dryness, uint32_t seed
) {
    if (n < 2) return;
    uint32_t st = hash_u32(seed);
    for (int i = 0; i < n - 1; ++i) {
        float x0 = xs[i], y0 = ys[i], r0 = radii[i];
        float x1 = xs[i + 1], y1 = ys[i + 1], r1 = radii[i + 1];
        float dx = x1 - x0;
        float dy = y1 - y0;
        float seg_len = std::sqrt(dx * dx + dy * dy);
        if (seg_len < 1e-4f) continue;
        float ang = std::atan2(dy, dx);
        float avg_r = 0.5f * (r0 + r1);
        float step = std::max(1.0f, avg_r * 0.42f);
        int steps = std::max(1, (int)std::ceil(seg_len / step));
        for (int k = 0; k <= steps; ++k) {
            float t = (float)k / (float)steps;
            float px = x0 + dx * t;
            float py = y0 + dy * t;
            float rad = std::max(0.6f, r0 + (r1 - r0) * t);
            float rx = std::max(rad * 1.35f, step * 0.95f);
            float ry = rad;
            uint32_t dseed = hash_u32(st + (uint32_t)(i * 977 + k * 31));
            paint_gouache_dab(
                img, grain, w, h, px, py, rx, ry, ang,
                r, g, b, alpha, bristle_amt, edge_pool, dryness, dseed
            );
        }
    }
}

// Point-in-polygon helper (ray casting)
static inline bool point_in_poly(float x, float y, const float* px, const float* py, int n) {
    bool inside = false;
    for (int i = 0, j = n - 1; i < n; j = i++) {
        float xi = px[i], yi = py[i];
        float xj = px[j], yj = py[j];
        bool intersect = ((yi > y) != (yj > y)) &&
                         (x < (xj - xi) * (y - yi) / (yj - yi + 1e-12f) + xi);
        if (intersect) inside = !inside;
    }
    return inside;
}

static inline float dist_to_segment(float px, float py, float ax, float ay, float bx, float by) {
    float dx = bx - ax, dy = by - ay;
    float l2 = dx * dx + dy * dy;
    if (l2 < 1e-8f) return std::hypot(px - ax, py - ay);
    float t = clamp01(((px - ax) * dx + (py - ay) * dy) / l2);
    return std::hypot(px - (ax + t * dx), py - (ay + t * dy));
}

// Painterly gouache fill for arbitrary polygon with vertical/directional tone gradient,
// mottled pigment, bristle strokes, and paper grain
void paint_gouache_polygon(
    float* img, const float* grain, int w, int h,
    const float* px, const float* py, int n,
    float r_top, float g_top, float b_top,
    float r_bot, float g_bot, float b_bot,
    float alpha, float brush_angle, float mottle, float bristle_scale,
    uint32_t seed
) {
    if (n < 3) return;
    float minx = 1e9f, maxx = -1e9f, miny = 1e9f, maxy = -1e9f;
    for (int i = 0; i < n; ++i) {
        minx = std::min(minx, px[i]);
        maxx = std::max(maxx, px[i]);
        miny = std::min(miny, py[i]);
        maxy = std::max(maxy, py[i]);
    }
    int x0 = std::max(0, (int)std::floor(minx - 2.0f));
    int x1 = std::min(w - 1, (int)std::ceil(maxx + 2.0f));
    int y0 = std::max(0, (int)std::floor(miny - 2.0f));
    int y1 = std::min(h - 1, (int)std::ceil(maxy + 2.0f));
    if (x0 > x1 || y0 > y1) return;

    float inv_h = 1.0f / std::max(1.0f, maxy - miny);
    float ca = std::cos(brush_angle);
    float sa = std::sin(brush_angle);

    #pragma omp parallel for schedule(static) if((y1 - y0) * (x1 - x0) > 12000)
    for (int y = y0; y <= y1; ++y) {
        float fy = (float)y + 0.5f;
        float t_y = clamp01((fy - miny) * inv_h);
        for (int x = x0; x <= x1; ++x) {
            float fx = (float)x + 0.5f;
            bool in_c = point_in_poly(fx, fy, px, py, n);
            // 2x2 subpixel anti-aliasing near boundary
            float cov = 0.0f;
            // quick check: sample 4 subpixels if near edge or always cheap for small polys
            int hits = 0;
            hits += point_in_poly(fx - 0.25f, fy - 0.25f, px, py, n) ? 1 : 0;
            hits += point_in_poly(fx + 0.25f, fy - 0.25f, px, py, n) ? 1 : 0;
            hits += point_in_poly(fx - 0.25f, fy + 0.25f, px, py, n) ? 1 : 0;
            hits += point_in_poly(fx + 0.25f, fy + 0.25f, px, py, n) ? 1 : 0;
            if (hits == 0 && !in_c) continue;
            cov = (hits + (in_c ? 1 : 0)) * 0.2f;

            // Directional gouache bristle texture + mottled pigment
            float u = (fx * ca + fy * sa);
            float v = (-fx * sa + fy * ca);
            float br = fbm_2d(u * 0.018f * bristle_scale, v * 0.14f * bristle_scale, seed + 51, 3);
            float mot = fbm_2d(fx * 0.014f, fy * 0.014f, seed + 131, 3);
            float gr = grain ? grain[y * w + x] : 0.5f;

            float shade = 1.0f + (mot - 0.5f) * mottle + (br - 0.5f) * (mottle * 0.72f) + (gr - 0.5f) * 0.08f;
            // subtle warm/cool shift in pigment
            float temp = (mot - 0.5f) * mottle * 0.22f;

            float cr = clamp01((r_top + (r_bot - r_top) * t_y) * shade + temp);
            float cg = clamp01((g_top + (g_bot - g_top) * t_y) * shade);
            float cb = clamp01((b_top + (b_bot - b_top) * t_y) * shade - temp);

            float a = clamp01(alpha * cov);
            int idx = (y * w + x) * 3;
            img[idx + 0] = img[idx + 0] * (1.0f - a) + cr * a;
            img[idx + 1] = img[idx + 1] * (1.0f - a) + cg * a;
            img[idx + 2] = img[idx + 2] * (1.0f - a) + cb * a;
        }
    }
}

// Clean traditional Japanese anime cel fill (flat solid cel color with subtle analog unity)
// Optional mask_alpha (float HxW) allows clipping cel shadows/highlights to character silhouette
void paint_cel_polygon(
    float* img, float* mask_out, const float* clip_mask, const float* grain, int w, int h,
    const float* px, const float* py, int n,
    float r, float g, float b, float alpha
) {
    if (n < 3) return;
    float minx = 1e9f, maxx = -1e9f, miny = 1e9f, maxy = -1e9f;
    for (int i = 0; i < n; ++i) {
        minx = std::min(minx, px[i]);
        maxx = std::max(maxx, px[i]);
        miny = std::min(miny, py[i]);
        maxy = std::max(maxy, py[i]);
    }
    int x0 = std::max(0, (int)std::floor(minx - 1.5f));
    int x1 = std::min(w - 1, (int)std::ceil(maxx + 1.5f));
    int y0 = std::max(0, (int)std::floor(miny - 1.5f));
    int y1 = std::min(h - 1, (int)std::ceil(maxy + 1.5f));
    if (x0 > x1 || y0 > y1) return;

    // 3x3 supersampled clean cel edges (crisp theatrical cel quality!)
    static const float offs[3] = {-0.33f, 0.0f, 0.33f};

    #pragma omp parallel for schedule(static) if((y1 - y0) * (x1 - x0) > 10000)
    for (int y = y0; y <= y1; ++y) {
        for (int x = x0; x <= x1; ++x) {
            float clip = clip_mask ? clip_mask[y * w + x] : 1.0f;
            if (clip <= 0.001f) continue;

            int hits = 0;
            for (int oy = 0; oy < 3; ++oy) {
                float fy = (float)y + 0.5f + offs[oy];
                for (int ox = 0; ox < 3; ++ox) {
                    float fx = (float)x + 0.5f + offs[ox];
                    if (point_in_poly(fx, fy, px, py, n)) hits++;
                }
            }
            if (hits == 0) continue;
            float cov = hits / 9.0f;
            float a = clamp01(alpha * cov * clip);
            if (a <= 0.001f) continue;

            float gr = grain ? (0.985f + 0.03f * (grain[y * w + x] - 0.5f)) : 1.0f;
            int idx = (y * w + x) * 3;
            img[idx + 0] = img[idx + 0] * (1.0f - a) + clamp01(r * gr) * a;
            img[idx + 1] = img[idx + 1] * (1.0f - a) + clamp01(g * gr) * a;
            img[idx + 2] = img[idx + 2] * (1.0f - a) + clamp01(b * gr) * a;

            if (mask_out) {
                mask_out[y * w + x] = std::max(mask_out[y * w + x], cov * alpha);
            }
        }
    }
}

// Hand-inked G-pen (tsuke-pen) variable-width anime line art!
void ink_polyline(
    float* img, float* mask_out, const float* grain, int w, int h,
    const float* xs, const float* ys, const float* radii, int n,
    float r, float g, float b, float alpha, float softness, uint32_t seed
) {
    if (n < 2 || alpha <= 0.001f) return;
    float minx = 1e9f, maxx = -1e9f, miny = 1e9f, maxy = -1e9f;
    float maxr = 0.0f;
    for (int i = 0; i < n; ++i) {
        minx = std::min(minx, xs[i]);
        maxx = std::max(maxx, xs[i]);
        miny = std::min(miny, ys[i]);
        maxy = std::max(maxy, ys[i]);
        maxr = std::max(maxr, radii[i]);
    }
    float pad = maxr + softness + 2.5f;
    int x0 = std::max(0, (int)std::floor(minx - pad));
    int x1 = std::min(w - 1, (int)std::ceil(maxx + pad));
    int y0 = std::max(0, (int)std::floor(miny - pad));
    int y1 = std::min(h - 1, (int)std::ceil(maxy + pad));
    if (x0 > x1 || y0 > y1) return;

    for (int i = 0; i < n - 1; ++i) {
        float ax = xs[i], ay = ys[i], ra = radii[i];
        float bx = xs[i + 1], by = ys[i + 1], rb = radii[i + 1];
        float seg_pad = std::max(ra, rb) + softness + 2.0f;
        int sx0 = std::max(x0, (int)std::floor(std::min(ax, bx) - seg_pad));
        int sx1 = std::min(x1, (int)std::ceil(std::max(ax, bx) + seg_pad));
        int sy0 = std::max(y0, (int)std::floor(std::min(ay, by) - seg_pad));
        int sy1 = std::min(y1, (int)std::ceil(std::max(ay, by) + seg_pad));
        float dx = bx - ax, dy = by - ay;
        float l2 = dx * dx + dy * dy;

        for (int y = sy0; y <= sy1; ++y) {
            float fy = (float)y + 0.5f;
            for (int x = sx0; x <= sx1; ++x) {
                float fx = (float)x + 0.5f;
                float t = l2 > 1e-6f ? clamp01(((fx - ax) * dx + (fy - ay) * dy) / l2) : 0.0f;
                float cx = ax + t * dx;
                float cy = ay + t * dy;
                float rad = ra + t * (rb - ra);
                float d = std::hypot(fx - cx, fy - cy);

                // subtle ink-on-paper edge absorption
                float gr = grain ? (grain[y * w + x] - 0.5f) * 0.25f : 0.0f;
                float cov = 1.0f - smoothstep(std::max(0.0f, rad - softness * 0.5f), rad + softness * 0.75f + 0.55f, d + gr);
                if (cov <= 0.002f) continue;

                float a = clamp01(alpha * cov);
                int idx = (y * w + x) * 3;
                // Ink blends cleanly without over-darkening overlapping joints using subtle max-like blend
                img[idx + 0] = img[idx + 0] * (1.0f - a) + r * a;
                img[idx + 1] = img[idx + 1] * (1.0f - a) + g * a;
                img[idx + 2] = img[idx + 2] * (1.0f - a) + b * a;
                if (mask_out) {
                    mask_out[y * w + x] = std::max(mask_out[y * w + x], cov * alpha);
                }
            }
        }
    }
}

// Kazuo Oga style Japanese red pine needle fan cluster
void paint_pine_cluster(
    float* img, const float* grain, int w, int h,
    float cx, float cy, float rx, float ry,
    float r_dark, float g_dark, float b_dark,
    float r_mid, float g_mid, float b_mid,
    float r_hi, float g_hi, float b_hi,
    float rim_dir_x, float rim_dir_y, uint32_t seed
) {
    uint32_t s = hash_u32(seed);
    // 1. Deep shadow base pad (gouache dabs)
    int n_base = 10;
    for (int i = 0; i < n_base; ++i) {
        float ang = (rand_f(s) - 0.5f) * 1.1f;
        float ox = (rand_f(s) - 0.5f) * rx * 1.25f;
        float oy = (rand_f(s) - 0.35f) * ry * 0.9f + ry * 0.12f;
        paint_gouache_dab(img, grain, w, h, cx + ox, cy + oy,
                          rx * (0.28f + 0.22f * rand_f(s)), ry * (0.24f + 0.18f * rand_f(s)),
                          ang, r_dark, g_dark, b_dark, 0.88f, 0.7f, 0.2f, 0.12f, s + i * 19);
    }
    // 2. Radiating dark & mid pine needle fans
    int n_needles = std::max(28, (int)(rx * 0.9f));
    for (int i = 0; i < n_needles; ++i) {
        float u = (rand_f(s) - 0.5f) * 1.7f;
        float v = (rand_f(s) - 0.55f) * 1.3f;
        float bx = cx + u * rx * 0.65f;
        float by = cy + v * ry * 0.55f;
        // Fan upward/outward like real Pinus densiflora
        float fan_ang = -1.5708f + u * 0.95f + (rand_f(s) - 0.5f) * 0.7f;
        float nlen = (0.28f + 0.36f * rand_f(s)) * std::min(rx, ry * 1.4f);
        float ex = bx + std::cos(fan_ang) * nlen;
        float ey = by + std::sin(fan_ang) * nlen;
        // Light factor based on rim direction
        float lum = (u * rim_dir_x + (-v) * (-rim_dir_y)) * 0.5f + 0.5f + (rand_f(s) - 0.5f) * 0.3f;
        float cr, cg, cb;
        if (lum < 0.42f) {
            cr = r_dark; cg = g_dark; cb = b_dark;
        } else if (lum < 0.76f) {
            cr = r_mid; cg = g_mid; cb = b_mid;
        } else {
            cr = r_hi; cg = g_hi; cb = b_hi;
        }
        paint_gouache_dab(img, grain, w, h, 0.5f * (bx + ex), 0.5f * (by + ey),
                          nlen * 0.58f, std::max(1.2f, nlen * 0.14f), fan_ang,
                          cr, cg, cb, 0.85f, 0.85f, 0.1f, 0.18f, s + 400 + i * 29);
    }
}

// Kazuo Oga style volumetric gouache cumulus cloud puff
void paint_gouache_cloud(
    float* img, const float* grain, int w, int h,
    float cx, float cy, float rx, float ry,
    float r_sh, float g_sh, float b_sh,
    float r_mid, float g_mid, float b_mid,
    float r_hi, float g_hi, float b_hi,
    float sun_dx, float sun_dy, float alpha, uint32_t seed
) {
    uint32_t s = hash_u32(seed);
    // Build a cloud from 22-40 overlapping painted gouache puffs (bottom shadow -> mid -> sunlit top)
    int n_puffs = std::max(18, std::min(48, (int)((rx + ry) * 0.14f)));
    // Shadow underbelly first
    for (int i = 0; i < n_puffs / 2; ++i) {
        float t = (rand_f(s) - 0.5f) * 1.65f;
        float px = cx + t * rx;
        float py = cy + ry * (0.12f + 0.35f * rand_f(s) - 0.25f * (1.0f - t * t));
        float prx = rx * (0.22f + 0.24f * rand_f(s));
        float pry = ry * (0.28f + 0.22f * rand_f(s));
        paint_gouache_dab(img, grain, w, h, px, py, prx, pry, (rand_f(s) - 0.5f) * 0.4f,
                          r_sh, g_sh, b_sh, alpha * 0.72f, 0.55f, 0.15f, 0.08f, s + i * 31);
    }
    // Mid body puffs
    for (int i = 0; i < n_puffs; ++i) {
        float t = (rand_f(s) - 0.5f) * 1.55f;
        float arch = std::max(0.0f, 1.0f - t * t * 0.85f);
        float px = cx + t * rx;
        float py = cy - arch * ry * (0.15f + 0.55f * rand_f(s)) + ry * 0.1f;
        float prx = rx * (0.16f + 0.22f * rand_f(s));
        float pry = ry * (0.22f + 0.25f * rand_f(s));
        paint_gouache_dab(img, grain, w, h, px, py, prx, pry, (rand_f(s) - 0.5f) * 0.5f,
                          r_mid, g_mid, b_mid, alpha * 0.68f, 0.6f, 0.18f, 0.06f, s + 300 + i * 37);
    }
    // Sunlit crown highlights shifted toward sun direction
    for (int i = 0; i < n_puffs / 2 + 4; ++i) {
        float t = (rand_f(s) - 0.5f) * 1.3f;
        float arch = std::max(0.0f, 1.0f - t * t * 0.9f);
        float px = cx + t * rx + sun_dx * rx * 0.14f;
        float py = cy - arch * ry * (0.45f + 0.35f * rand_f(s)) + sun_dy * ry * 0.12f;
        float prx = rx * (0.14f + 0.18f * rand_f(s));
        float pry = ry * (0.16f + 0.20f * rand_f(s));
        paint_gouache_dab(img, grain, w, h, px, py, prx, pry, (rand_f(s) - 0.5f) * 0.6f,
                          r_hi, g_hi, b_hi, alpha * 0.62f, 0.55f, 0.14f, 0.10f, s + 700 + i * 43);
    }
}

// Additive warm glow / volumetric light shaft helper
void add_radial_glow(
    float* img, int w, int h,
    float cx, float cy, float radius,
    float r, float g, float b, float intensity, float power
) {
    int x0 = std::max(0, (int)std::floor(cx - radius));
    int x1 = std::min(w - 1, (int)std::ceil(cx + radius));
    int y0 = std::max(0, (int)std::floor(cy - radius));
    int y1 = std::min(h - 1, (int)std::ceil(cy + radius));
    float inv_r = 1.0f / std::max(1.0f, radius);
    #pragma omp parallel for schedule(static) if((y1 - y0) * (x1 - x0) > 15000)
    for (int y = y0; y <= y1; ++y) {
        float dy = ((float)y - cy) * inv_r;
        for (int x = x0; x <= x1; ++x) {
            float dx = ((float)x - cx) * inv_r;
            float d = std::sqrt(dx * dx + dy * dy);
            if (d >= 1.0f) continue;
            float f = std::pow(1.0f - d, power) * intensity;
            int idx = (y * w + x) * 3;
            // Screen-like soft additive blend to preserve rich anime highlights without harsh clipping
            img[idx + 0] = clamp01(img[idx + 0] + r * f * (1.0f - img[idx + 0] * 0.45f));
            img[idx + 1] = clamp01(img[idx + 1] + g * f * (1.0f - img[idx + 1] * 0.45f));
            img[idx + 2] = clamp01(img[idx + 2] + b * f * (1.0f - img[idx + 2] * 0.45f));
        }
    }
}

// Theatrical Japanese anime "Satuei" (photography compositing) post-process:
// Optical para bloom, warm/cool color unity, subtle 35mm film grain, gentle cinema vignette
void apply_satuei_finish(
    float* img, const float* grain, int w, int h,
    float bloom_thresh, float bloom_strength,
    float grain_amt, float vignette_amt,
    float warm_shift, uint32_t frame_seed
) {
    // 1. Downsampled separable box-blur bloom (fast & authentic 35mm optical halation)
    int bw = w / 4;
    int bh = h / 4;
    std::vector<float> bright(bw * bh * 3, 0.0f);
    std::vector<float> tmp(bw * bh * 3, 0.0f);

    #pragma omp parallel for schedule(static)
    for (int by = 0; by < bh; ++by) {
        for (int bx = 0; bx < bw; ++bx) {
            float sr = 0, sg = 0, sb = 0;
            for (int oy = 0; oy < 4; ++oy) {
                int y = std::min(h - 1, by * 4 + oy);
                for (int ox = 0; ox < 4; ++ox) {
                    int x = std::min(w - 1, bx * 4 + ox);
                    int idx = (y * w + x) * 3;
                    float r = img[idx], g = img[idx + 1], b = img[idx + 2];
                    float lum = 0.299f * r + 0.587f * g + 0.114f * b;
                    float ex = std::max(0.0f, lum - bloom_thresh) / (1.0f - bloom_thresh + 1e-4f);
                    sr += r * ex;
                    sg += g * ex;
                    sb += b * ex;
                }
            }
            int bidx = (by * bw + bx) * 3;
            bright[bidx + 0] = sr * 0.0625f;
            bright[bidx + 1] = sg * 0.0625f;
            bright[bidx + 2] = sb * 0.0625f;
        }
    }

    // Two-pass box blur (approximates Gaussian optical diffusion)
    int rad = 7;
    for (int pass = 0; pass < 2; ++pass) {
        // Horizontal
        #pragma omp parallel for schedule(static)
        for (int y = 0; y < bh; ++y) {
            for (int x = 0; x < bw; ++x) {
                float sr = 0, sg = 0, sb = 0;
                int cnt = 0;
                int x0 = std::max(0, x - rad), x1 = std::min(bw - 1, x + rad);
                for (int kx = x0; kx <= x1; ++kx) {
                    int idx = (y * bw + kx) * 3;
                    sr += bright[idx]; sg += bright[idx + 1]; sb += bright[idx + 2];
                    cnt++;
                }
                int oidx = (y * bw + x) * 3;
                float inv = 1.0f / cnt;
                tmp[oidx] = sr * inv; tmp[oidx + 1] = sg * inv; tmp[oidx + 2] = sb * inv;
            }
        }
        // Vertical
        #pragma omp parallel for schedule(static)
        for (int y = 0; y < bh; ++y) {
            int y0 = std::max(0, y - rad), y1 = std::min(bh - 1, y + rad);
            for (int x = 0; x < bw; ++x) {
                float sr = 0, sg = 0, sb = 0;
                int cnt = 0;
                for (int ky = y0; ky <= y1; ++ky) {
                    int idx = (ky * bw + x) * 3;
                    sr += tmp[idx]; sg += tmp[idx + 1]; sb += tmp[idx + 2];
                    cnt++;
                }
                int oidx = (y * bw + x) * 3;
                float inv = 1.0f / cnt;
                bright[oidx] = sr * inv; bright[oidx + 1] = sg * inv; bright[oidx + 2] = sb * inv;
            }
        }
    }

    // 2. Composite bloom + gentle 35mm film tone + organic grain + lens vignette
    float inv_w = 1.0f / w;
    float inv_h = 1.0f / h;
    #pragma omp parallel for schedule(static)
    for (int y = 0; y < h; ++y) {
        float fy = (y * 0.25f);
        int by0 = std::min(bh - 1, (int)fy);
        int by1 = std::min(bh - 1, by0 + 1);
        float wy = fy - by0;
        float vy = (y * inv_h - 0.5f) * 2.0f;

        for (int x = 0; x < w; ++x) {
            float fx = (x * 0.25f);
            int bx0 = std::min(bw - 1, (int)fx);
            int bx1 = std::min(bw - 1, bx0 + 1);
            float wx = fx - bx0;

            int i00 = (by0 * bw + bx0) * 3;
            int i10 = (by0 * bw + bx1) * 3;
            int i01 = (by1 * bw + bx0) * 3;
            int i11 = (by1 * bw + bx1) * 3;

            float br = ((bright[i00] * (1 - wx) + bright[i10] * wx) * (1 - wy) +
                        (bright[i01] * (1 - wx) + bright[i11] * wx) * wy) * bloom_strength;
            float bg = ((bright[i00+1] * (1 - wx) + bright[i10+1] * wx) * (1 - wy) +
                        (bright[i01+1] * (1 - wx) + bright[i11+1] * wx) * wy) * bloom_strength;
            float bb = ((bright[i00+2] * (1 - wx) + bright[i10+2] * wx) * (1 - wy) +
                        (bright[i01+2] * (1 - wx) + bright[i11+2] * wx) * wy) * bloom_strength;

            int idx = (y * w + x) * 3;
            float r = img[idx + 0] + br * (1.0f + 0.12f * warm_shift);
            float g = img[idx + 1] + bg;
            float b = img[idx + 2] + bb * (1.0f - 0.10f * warm_shift);

            // Subtle cinema vignette
            float vx = (x * inv_w - 0.5f) * 2.0f;
            float r2 = vx * vx * 0.65f + vy * vy;
            float vig = 1.0f - vignette_amt * std::max(0.0f, r2 - 0.35f) * 0.55f;
            vig = std::max(0.55f, vig);
            r *= vig; g *= vig; b *= vig;

            // Gentle filmic highlight roll-off (preserves soft Ghibli pastel peaks)
            r = r / (1.0f + 0.12f * std::max(0.0f, r - 0.72f));
            g = g / (1.0f + 0.12f * std::max(0.0f, g - 0.72f));
            b = b / (1.0f + 0.12f * std::max(0.0f, b - 0.72f));

            // Organic 35mm celluloid film grain
            uint32_t ns = hash_u32((uint32_t)(x * 1973 + y * 9277) ^ frame_seed);
            float n1 = ((ns & 0xFFFFu) / 65535.0f - 0.5f);
            float p_gr = grain ? (grain[y * w + x] - 0.5f) * 0.35f : 0.0f;
            float gn = (n1 + p_gr) * grain_amt;

            img[idx + 0] = clamp01(r + gn);
            img[idx + 1] = clamp01(g + gn * 0.96f);
            img[idx + 2] = clamp01(b + gn * 1.04f);
        }
    }
}

} // extern "C"
