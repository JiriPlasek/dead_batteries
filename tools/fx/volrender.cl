// Volume renderer for the solver's fields. Orthographic (or slightly perspective) view from +z, row 0 is the top.
// Lights sit exactly above (+y) and to the right (+x), so their shadows are plain running sums along an axis.
#ifndef CI
#define CI(i, j, k) ((i) + NX * ((j) + NY * (k)))
#endif

inline float remap(float x, float lo, float hi, float g) {
    float t = clamp((x - lo) / (hi - lo), 0.0f, 1.0f);
    return g == 1.0f ? t : pow(t, g);
}

// extinction and emission per cell
kernel void prep(global const float4 *S, global float *sig, global float *emi,
                 float4 ks,       // x smoke extinction per cell, y low cut, z high end, w gamma
                 float4 kf,       // x flame extinction per cell, y low cut, z high end, w gamma
                 float4 ke,       // x emission exponent, y temperature scale, z emission of plain hot smoke, w cut
                 float4 tear) {   // x how much, y low, z high: smoke whose strength is below this is gone (wisps)
    int c = get_global_id(0);
    float4 s = S[c];
    float a = ks.x * remap(s.x, ks.y, ks.z, ks.w);
    if (tear.x > 0.0f) a *= mix(1.0f, smoothstep(tear.y, tear.z, s.w), tear.x);
    float t = max(s.y * ke.y - ke.w, 0.0f);
    float b = kf.x * remap(s.y, kf.y, kf.z, kf.w);
    sig[c] = a + b;
    emi[c] = (b + ke.z * a) * pow(min(t, 1.6f), ke.x);
}

// histogram of the strength pattern inside the smoke, so erosion can be asked for as a share of the cloud
kernel void strength_hist(global const float4 *S, global int *H, float cut) {
    float4 s = S[get_global_id(0)];
    if (s.x > cut) atomic_inc(&H[clamp((int)(s.w * 256.0f), 0, 255)]);
}

// the same by rank: every cell's place in the sorted list of strengths (0..1, by amount of smoke) decides when it goes, so any
// share can be taken away evenly, however narrow the range of strengths has become
#define RANKS 1024
kernel void rank_hist(global const float4 *S, global const float *sig, global int *H, float k) {
    int c = get_global_id(0);
    int w = (int)(sig[c] * k);
    if (w > 0) atomic_add(&H[clamp((int)(sqrt(max(S[c].w, 0.0f)) * RANKS), 0, RANKS - 1)], w);
}
kernel void rank_tear(global const float4 *S, global float *sig, global const float *cdf, float much, float lo, float hi) {
    int c = get_global_id(0);
    if (sig[c] <= 0.0f) return;
    float x = clamp(sqrt(max(S[c].w, 0.0f)) * RANKS, 0.0f, RANKS - 0.001f);
    int i = (int)x;
    sig[c] *= mix(1.0f, smoothstep(lo, hi, mix(cdf[i], cdf[i + 1], x - i)), much);
}

inline float octaves(float tau, float a, float b, int n) {      // cheap multiple scattering: each bounce sees a thinner medium
    float s = 0.0f, w = 1.0f, k = 1.0f, t = 0.0f;
    for (int i = 0; i < n; i++) { s += w * exp(-k * tau); t += w; w *= a; k *= b; }
    return s / t;
}

kernel void light_top(global const float *sig, global float2 *L, float a, float b, int n) {
    int i = get_global_id(0), k = get_global_id(1);
    float tau = 0.0f;
    for (int j = NY - 1; j >= 0; j--) {
        int c = CI(i, j, k);
        float s = sig[c];
        L[c].x = octaves(tau + 0.5f * s, a, b, n);
        tau += s;
    }
}
kernel void light_right(global const float *sig, global float2 *L, float a, float b, int n) {
    int j = get_global_id(0), k = get_global_id(1);
    float tau = 0.0f;
    for (int i = NX - 1; i >= 0; i--) {
        int c = CI(i, j, k);
        float s = sig[c];
        L[c].y = octaves(tau + 0.5f * s, a, b, n);
        tau += s;
    }
}

// optical depth towards both lights, for the path tracer
kernel void tau_top(global const float *sig, global float2 *T) {
    int i = get_global_id(0), k = get_global_id(1);
    float tau = 0.0f;
    for (int j = NY - 1; j >= 0; j--) { int c = CI(i, j, k); T[c].x = tau + 0.5f * sig[c]; tau += sig[c]; }
}
kernel void tau_right(global const float *sig, global float2 *T) {
    int j = get_global_id(0), k = get_global_id(1);
    float tau = 0.0f;
    for (int i = NX - 1; i >= 0; i--) { int c = CI(i, j, k); T[c].y = tau + 0.5f * sig[c]; tau += sig[c]; }
}

kernel void down4(global const float *a, global float *d) {
    int i = get_global_id(0), j = get_global_id(1), k = get_global_id(2);
    float s = 0.0f;
    for (int z = 0; z < 4; z++) for (int y = 0; y < 4; y++) for (int x = 0; x < 4; x++) s += a[CI(4 * i + x, 4 * j + y, 4 * k + z)];
    d[i + (NX / 4) * (j + (NY / 4) * k)] = s / 64.0f;
}

inline float bil(global const float *f, float x, float y, int k) {
    x = clamp(x - 0.5f, 0.0f, NX - 1.001f); y = clamp(y - 0.5f, 0.0f, NY - 1.001f);
    int i = (int)x, j = (int)y;
    float a = x - i, b = y - j;
    int o = CI(i, j, k);
    return mix(mix(f[o], f[o + 1], a), mix(f[o + NX], f[o + NX + 1], a), b);
}
inline float2 bil2(global const float2 *f, float x, float y, int k) {
    x = clamp(x - 0.5f, 0.0f, NX - 1.001f); y = clamp(y - 0.5f, 0.0f, NY - 1.001f);
    int i = (int)x, j = (int)y;
    float a = x - i, b = y - j;
    int o = CI(i, j, k);
    return mix(mix(f[o], f[o + 1], a), mix(f[o + NX], f[o + NX + 1], a), b);
}
inline float tri_low(global const float *f, float x, float y, float z) {
    int nx = NX / 4, ny = NY / 4, nz = NZ / 4;
    x = clamp(x / 4 - 0.5f, 0.0f, nx - 1.001f); y = clamp(y / 4 - 0.5f, 0.0f, ny - 1.001f); z = clamp(z / 4 - 0.5f, 0.0f, nz - 1.001f);
    int i = (int)x, j = (int)y, k = (int)z;
    float a = x - i, b = y - j, c = z - k;
    int o = i + nx * (j + ny * k), q = o + nx * ny;
    return mix(mix(mix(f[o], f[o + 1], a), mix(f[o + nx], f[o + nx + 1], a), b),
               mix(mix(f[q], f[q + 1], a), mix(f[q + nx], f[q + nx + 1], a), b), c);
}

// thins whatever has little company: low = how much smoke there is in the neighbourhood (0..1, quarter resolution)
kernel void thin_strays(global float *sig, global const float *low, float much, float lo, float hi) {
    int i = get_global_id(0), j = get_global_id(1), k = get_global_id(2);
    int c = CI(i, j, k);
    if (sig[c] > 0.0f) sig[c] *= mix(1.0f, smoothstep(lo, hi, tri_low(low, i + 0.5f, j + 0.5f, k + 0.5f)), much);
}

// out: x light from above, y radiance of the fire, z light from the right, w opacity.  x y z are weighted by opacity.
kernel void march(global const float *sig, global const float *emi, global const float2 *L, global const float *glow,
                  global float4 *img, int W, int H, float persp, float gk, float4 view) {   // view: middle x, middle y, width (parts of NX)
    int px = get_global_id(0), py = get_global_id(1);
    float x0 = (((px + 0.5f) / W - 0.5f) * view.z + view.x) * NX, y0 = ((0.5f - (py + 0.5f) / H) * view.z + view.y) * NX;
    float T = 1.0f, r = 0.0f, b = 0.0f, g = 0.0f;
    for (int k = NZ - 1; k >= 0; k--) {
        float q = 1.0f - persp * ((k + 0.5f) / NZ - 0.5f);
        float x = (x0 - 0.5f * NX) * q + 0.5f * NX, y = (y0 - 0.5f * NY) * q + 0.5f * NY;
        if (x < 0 || y < 0 || x > NX || y > NY) continue;
        float s = bil(sig, x, y, k);
        if (s < 1e-6f) continue;
        float2 l = bil2(L, x, y, k);
        float e = bil(emi, x, y, k) / s;
        float a = 1.0f - exp(-s);
        r += T * a * l.x;
        b += T * a * l.y;
        g += T * a * (e + gk * tri_low(glow, x, y, k + 0.5f));
        T *= 1.0f - a;
        if (T < 0.002f) break;
    }
    img[px + W * py] = (float4)(r, g, b, 1.0f - T);
}

// ------------------------------------------------------------------ path traced multiple scattering
// Delta tracking through the same grid. At every collision both lights are gathered from the running sums.
inline uint rnd_u(uint4 *s) {                                      // xoshiro128+
    uint r = s->x + s->w, t = s->y << 9;
    s->z ^= s->x; s->w ^= s->y; s->y ^= s->z; s->x ^= s->w; s->z ^= t;
    s->w = (s->w << 11) | (s->w >> 21);
    return r;
}
inline float rnd(uint4 *s) { return (rnd_u(s) >> 8) * 5.9604645e-8f; }
inline uint hash(uint x) { x ^= x >> 16; x *= 0x7feb352dU; x ^= x >> 15; x *= 0x846ca68bU; x ^= x >> 16; return x; }

inline int cell(float3 p, uint4 *s) {                              // stochastic trilinear: picks one neighbour, right on average
    int i = (int)floor(p.x - 0.5f + rnd(s)), j = (int)floor(p.y - 0.5f + rnd(s)), k = (int)floor(p.z - 0.5f + rnd(s));
    return CI(clamp(i, 0, NX - 1), clamp(j, 0, NY - 1), clamp(k, 0, NZ - 1));
}
inline float hg(float c, float g) { float d = 1 + g * g - 2 * g * c; return (1 - g * g) / (d * sqrt(d)); }     // times 4 pi
inline float3 turn(float3 d, float g, uint4 *s) {
    float u = rnd(s), c;
    if (fabs(g) < 1e-3f) c = 1 - 2 * u;
    else { float q = (1 - g * g) / (1 - g + 2 * g * u); c = (1 + g * g - q * q) / (2 * g); }
    c = clamp(c, -1.0f, 1.0f);
    float n = sqrt(max(0.0f, 1 - c * c)), f = 6.2831853f * rnd(s);
    float3 a = fabs(d.x) > 0.9f ? (float3)(0, 1, 0) : (float3)(1, 0, 0);
    float3 t = normalize(cross(a, d)), b = cross(d, t);
    return normalize(t * (n * cos(f)) + b * (n * sin(f)) + d * c);
}

kernel void trace_paths(global const float *sig, global const float *emi, global const float2 *T, global float4 *acc,
                        int W, int H, int spp, int seed, float persp, float smax, float albedo, float gs, int bounces, float4 view) {
    int px = get_global_id(0), py = get_global_id(1);
    uint h = hash(px + 7919 * py + 104729 * seed);
    uint4 rs = (uint4)(h, hash(h + 1), hash(h + 2), hash(h + 3) | 1);
    float4 sum = (float4)(0.0f);
    float inv = 1.0f / smax;
    for (int n = 0; n < spp; n++) {
        float x0 = (((px + rnd(&rs)) / W - 0.5f) * view.z + view.x - 0.5f) * NX, y0 = ((0.5f - (py + rnd(&rs)) / H) * view.z + view.y) * NX - 0.5f * NY;
        float qn = 1.0f - persp * 0.5f, qf = 1.0f + persp * 0.5f;
        float3 a = (float3)(x0 * qn + 0.5f * NX, y0 * qn + 0.5f * NY, NZ), e = (float3)(x0 * qf + 0.5f * NX, y0 * qf + 0.5f * NY, 0);
        float3 d = normalize(e - a), p = a;
        float w = 1.0f;
        for (int m = 0; m < bounces; m++) {
            bool hit = false;
            int c = 0;
            for (int q = 0; q < 4000; q++) {
                p -= d * (log(1.0f - rnd(&rs)) * inv);
                if (p.x < 0 || p.y < 0 || p.z < 0 || p.x > NX || p.y > NY || p.z > NZ) break;
                c = cell(p, &rs);
                if (rnd(&rs) * smax < sig[c]) { hit = true; break; }
            }
            if (!hit) break;
            if (m > 0) {                                           // the first collision is done without noise in march()
                float2 t = T[c];
                sum.x += w * exp(-t.x) * hg(d.y, gs);
                sum.z += w * exp(-t.y) * hg(d.x, gs);
                sum.y += w * emi[c] / max(sig[c], 1e-6f);
            } else sum.w += 1.0f;
            w *= albedo;
            if (m > 3) { if (rnd(&rs) > 0.85f) break; w /= 0.85f; }
            d = turn(d, gs, &rs);
        }
    }
    acc[px + W * py] += sum / spp;
}
// ------------------------------------------------------------------ grains: dust specks carried by the gas, splatted into the extinction
kernel void grains_move(global float4 *P, global float4 *V, Fld u, Fld v, Fld w, float dt, float drag, float fall, float floor_y) {
    int i = get_global_id(0);
    float4 p = P[i];
    if (p.w <= 0.0f) return;
    float4 q = V[i];                                              // w: how strongly this grain follows the gas
    float3 g = vel(u, v, w, p.xyz);
    float a = 1.0f - exp(-dt * drag * q.w);
    q.xyz = q.xyz + (g - q.xyz) * a;
    q.y -= fall * dt;
    p.xyz += q.xyz * dt;
    if (p.y < floor_y) p.w = 0.0f;                                // landed: gone
    if (p.x < 1 || p.y < 0 || p.z < 1 || p.x > NX - 1 || p.y > NY - 1 || p.z > NZ - 1) p.w = 0.0f;
    P[i] = p; V[i] = q;
}
kernel void grains_clear(global int *G) { G[get_global_id(0)] = 0; }
kernel void grains_splat(global const float4 *P, global int *G) {
    float4 p = P[get_global_id(0)];
    if (p.w <= 0.0f) return;
    float x = p.x - 0.5f, y = p.y - 0.5f, z = p.z - 0.5f;
    int i = (int)floor(x), j = (int)floor(y), k = (int)floor(z);
    float a = x - i, b = y - j, c = z - k;
    for (int n = 0; n < 8; n++) {
        int ii = i + (n & 1), jj = j + ((n >> 1) & 1), kk = k + (n >> 2);
        if (ii < 0 || jj < 0 || kk < 0 || ii >= NX || jj >= NY || kk >= NZ) continue;
        float t = ((n & 1) ? a : 1 - a) * ((n & 2) ? b : 1 - b) * ((n & 4) ? c : 1 - c);
        atomic_add(&G[CI(ii, jj, kk)], (int)(t * p.w * 1024.0f));
    }
}
kernel void grains_add(global float *sig, global const int *G, float k) { int c = get_global_id(0); sig[c] += k * G[c] / 1024.0f; }

// density dies away towards the ground with a ragged edge, so the cloud never ends in a ruled line
kernel void ground_fade(global float *sig, global const float4 *noise, float h, float wave, float ragged) {
    int i = get_global_id(0), j = get_global_id(1), k = get_global_id(2);
    if (j > 2.5f * h) return;
    float n = noise4(noise, (float3)(i, 0.4f * j, k) * (8.0f / wave)).w;
    sig[CI(i, j, k)] *= smoothstep(0.0f, 1.0f, (j + 0.5f) / h + ragged * n);
}

// adds the light of a thin, see-through flame to a picture (long exposure)
kernel void sum_light(global const float *emi, global float *img, int W, int H, float w) {
    int px = get_global_id(0), py = get_global_id(1);
    float x = (px + 0.5f) / W * NX, y = (1.0f - (py + 0.5f) / H) * NY, s = 0.0f;
    for (int k = 0; k < NZ; k++) s += bil(emi, x, y, k);
    img[px + W * py] += s * w;
}
kernel void clear4(global float4 *a) { a[get_global_id(0)] = (float4)(0.0f); }

// a clean flame: only hot gas glows, and most of it in the skin where fuel has already met air, not in the unburnt core
kernel void prep_fire(global const float4 *S, global float *sig, global float *emi,
                      float4 kf,       // x extinction per cell, y temperature where it starts to glow, z full glow, w how much darker the fuel core is
                      float4 ke) {     // x emission exponent, y brightness, z soot extinction per cell, w free
    int c = get_global_id(0);
    float4 s = S[c];
    float a = kf.x * smoothstep(kf.y, kf.z, s.y) * (1.0f - kf.w * clamp(s.z, 0.0f, 1.0f));
    sig[c] = a + ke.z * clamp(s.x, 0.0f, 1.0f);
    emi[c] = a * ke.y * pow(clamp(s.y, 0.0f, 1.5f), ke.x);
}

// Light spreads sideways as it is scattered. Box blur of the light grid along one axis (running sum); sel picks top light / right light.
kernel void light_blur(global const float2 *A, global float2 *B, int axis, int r, float4 sel) {
    int a = get_global_id(0), b = get_global_id(1);
    int n = axis == 0 ? NX : (axis == 1 ? NY : NZ);
    int st = axis == 0 ? 1 : (axis == 1 ? NX : NX * NY);
    int o = axis == 0 ? CI(0, a, b) : (axis == 1 ? CI(a, 0, b) : CI(a, b, 0));
    float2 s = (float2)(0.0f);
    for (int i = -r; i <= r; i++) s += A[o + st * clamp(i, 0, n - 1)];
    float q = 1.0f / (2 * r + 1);
    for (int i = 0; i < n; i++) {
        B[o + st * i] = mix(A[o + st * i], s * q, sel.xy);
        s += A[o + st * min(i + r + 1, n - 1)] - A[o + st * max(i - r, 0)];
    }
}
// where light has come through a lot of smoke it is soft, where it arrives directly it stays sharp
kernel void light_mix(global float2 *L, global const float2 *B, float k) {
    int i = get_global_id(0);
    float2 l = L[i];
    L[i] = mix(l, B[i], clamp((1.0f - l) * k, 0.0f, 1.0f));
}
