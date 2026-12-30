// 3D gas on a staggered grid. Units: cells and seconds. x right, y up, z towards the viewer.
// NX NY NZ come from the build options. Scalars are packed: x smoke, y temperature, z fuel, w free tracer.
#define FX (NX + 1)
#define FY (NY + 1)
#define FZ (NZ + 1)
#define CI(i, j, k) ((i) + NX * ((j) + NY * (k)))
#define FI(i, j, k) ((i) + FX * ((j) + FY * (k)))
typedef global const float *Fld;

// ------------------------------------------------------------------ sampling

inline float tri_face(Fld f, float x, float y, float z, float mx, float my, float mz) {
    x = clamp(x, 0.0f, mx); y = clamp(y, 0.0f, my); z = clamp(z, 0.0f, mz);
    int i = min((int)x, (int)mx - 1), j = min((int)y, (int)my - 1), k = min((int)z, (int)mz - 1);
    float a = x - i, b = y - j, c = z - k;
    int o = FI(i, j, k);
    float v0 = mix(mix(f[o], f[o + 1], a), mix(f[o + FX], f[o + FX + 1], a), b);
    o += FX * FY;
    float v1 = mix(mix(f[o], f[o + 1], a), mix(f[o + FX], f[o + FX + 1], a), b);
    return mix(v0, v1, c);
}
inline float smp_u(Fld u, float3 p) { return tri_face(u, p.x, p.y - 0.5f, p.z - 0.5f, NX, NY - 1, NZ - 1); }
inline float smp_v(Fld v, float3 p) { return tri_face(v, p.x - 0.5f, p.y, p.z - 0.5f, NX - 1, NY, NZ - 1); }
inline float smp_w(Fld w, float3 p) { return tri_face(w, p.x - 0.5f, p.y - 0.5f, p.z, NX - 1, NY - 1, NZ); }
inline float3 vel(Fld u, Fld v, Fld w, float3 p) { return (float3)(smp_u(u, p), smp_v(v, p), smp_w(w, p)); }

inline float3 trace(Fld u, Fld v, Fld w, float3 p, float dt) {      // where was p, dt ago (Ralston, third order)
    float3 k1 = vel(u, v, w, p);
    float3 k2 = vel(u, v, w, p - 0.5f * dt * k1);
    float3 k3 = vel(u, v, w, p - 0.75f * dt * k2);
    return p - dt * (2.0f * k1 + 3.0f * k2 + 4.0f * k3) / 9.0f;
}

inline bool outside(float3 p) { return p.x < 0 || p.y < 0 || p.z < 0 || p.x > NX || p.y > NY || p.z > NZ; }

inline float4 tri4(global const float4 *f, float3 p) {
    float x = clamp(p.x - 0.5f, 0.0f, NX - 1.0f), y = clamp(p.y - 0.5f, 0.0f, NY - 1.0f), z = clamp(p.z - 0.5f, 0.0f, NZ - 1.0f);
    int i = min((int)x, NX - 2), j = min((int)y, NY - 2), k = min((int)z, NZ - 2);
    float a = x - i, b = y - j, c = z - k;
    int o = CI(i, j, k);
    float4 v0 = mix(mix(f[o], f[o + 1], a), mix(f[o + NX], f[o + NX + 1], a), b);
    o += NX * NY;
    float4 v1 = mix(mix(f[o], f[o + 1], a), mix(f[o + NX], f[o + NX + 1], a), b);
    return mix(v0, v1, c);
}

// periodic vector noise volume, NV cells per side
inline float4 noise4(global const float4 *n, float3 p) {
    float3 f = floor(p);
    float3 t = p - f;
    int i = (int)f.x & (NV - 1), j = (int)f.y & (NV - 1), k = (int)f.z & (NV - 1);
    int i1 = (i + 1) & (NV - 1), j1 = (j + 1) & (NV - 1), k1 = (k + 1) & (NV - 1);
#define NI(a, b, c) n[(a) + NV * ((b) + NV * (c))]
    float4 v0 = mix(mix(NI(i, j, k), NI(i1, j, k), t.x), mix(NI(i, j1, k), NI(i1, j1, k), t.x), t.y);
    float4 v1 = mix(mix(NI(i, j, k1), NI(i1, j, k1), t.x), mix(NI(i, j1, k1), NI(i1, j1, k1), t.x), t.y);
    return mix(v0, v1, t.z);
}

// ------------------------------------------------------------------ advection (MacCormack, limited)

kernel void adv_s1(global const float4 *S, Fld u, Fld v, Fld w, global float4 *D, float dt) {
    int i = get_global_id(0), j = get_global_id(1), k = get_global_id(2);
    float3 p = (float3)(i + 0.5f, j + 0.5f, k + 0.5f);
    float3 q = trace(u, v, w, p, dt);
    D[CI(i, j, k)] = outside(q) ? (float4)(0.0f) : tri4(S, q);
}

kernel void adv_s2(global const float4 *S, global const float4 *F, Fld u, Fld v, Fld w, global float4 *D, float dt, float sharp) {
    int i = get_global_id(0), j = get_global_id(1), k = get_global_id(2);
    int c = CI(i, j, k);
    float3 p = (float3)(i + 0.5f, j + 0.5f, k + 0.5f);
    float3 q = trace(u, v, w, p, dt);
    if (outside(q)) { D[c] = (float4)(0.0f); return; }
    float3 r = trace(u, v, w, p, -dt);
    float4 f = F[c];
    float4 val = f + 0.5f * sharp * (S[c] - tri4(F, r));
    int a = clamp((int)(q.x - 0.5f), 0, NX - 2), b = clamp((int)(q.y - 0.5f), 0, NY - 2), d = clamp((int)(q.z - 0.5f), 0, NZ - 2);
    int o = CI(a, b, d), o2 = o + NX * NY;
    float4 lo = min(min(min(S[o], S[o + 1]), min(S[o + NX], S[o + NX + 1])), min(min(S[o2], S[o2 + 1]), min(S[o2 + NX], S[o2 + NX + 1])));
    float4 hi = max(max(max(S[o], S[o + 1]), max(S[o + NX], S[o + NX + 1])), max(max(S[o2], S[o2 + 1]), max(S[o2 + NX], S[o2 + NX + 1])));
    D[c] = clamp(val, lo, hi);
}

inline float smp_c(Fld f, float3 p, int c) { return c == 0 ? smp_u(f, p) : (c == 1 ? smp_v(f, p) : smp_w(f, p)); }
inline float3 face_pos(int i, int j, int k, int c) {
    return (float3)(i + (c == 0 ? 0.0f : 0.5f), j + (c == 1 ? 0.0f : 0.5f), k + (c == 2 ? 0.0f : 0.5f));
}
inline bool no_face(int i, int j, int k, int c) { return i > NX - (c != 0) || j > NY - (c != 1) || k > NZ - (c != 2); }

kernel void adv_v1(Fld u, Fld v, Fld w, Fld src, global float *D, float dt, int c) {
    int i = get_global_id(0), j = get_global_id(1), k = get_global_id(2);
    if (no_face(i, j, k, c)) return;
    D[FI(i, j, k)] = smp_c(src, trace(u, v, w, face_pos(i, j, k, c), dt), c);
}

kernel void adv_v2(Fld u, Fld v, Fld w, Fld src, Fld F, global float *D, float dt, int c, float sharp) {
    int i = get_global_id(0), j = get_global_id(1), k = get_global_id(2);
    if (no_face(i, j, k, c)) return;
    int o = FI(i, j, k);
    float3 p = face_pos(i, j, k, c);
    float3 q = trace(u, v, w, p, dt), r = trace(u, v, w, p, -dt);
    float val = F[o] + 0.5f * sharp * (src[o] - smp_c(F, r, c));
    float x = clamp(q.x - (c == 0 ? 0.0f : 0.5f), 0.0f, (float)NX - 1.0f), y = clamp(q.y - (c == 1 ? 0.0f : 0.5f), 0.0f, (float)NY - 1.0f),
          z = clamp(q.z - (c == 2 ? 0.0f : 0.5f), 0.0f, (float)NZ - 1.0f);
    int a = min((int)x, NX - 2), b = min((int)y, NY - 2), d = min((int)z, NZ - 2);
    int e = FI(a, b, d), e2 = e + FX * FY;
    float lo = min(min(min(src[e], src[e + 1]), min(src[e + FX], src[e + FX + 1])), min(min(src[e2], src[e2 + 1]), min(src[e2 + FX], src[e2 + FX + 1])));
    float hi = max(max(max(src[e], src[e + 1]), max(src[e + FX], src[e + FX + 1])), max(max(src[e2], src[e2 + 1]), max(src[e2 + FX], src[e2 + FX + 1])));
    D[o] = clamp(val, lo, hi);
}

// ------------------------------------------------------------------ forces

inline float3 vel_c(Fld u, Fld v, Fld w, int i, int j, int k) {
    i = clamp(i, 0, NX - 1); j = clamp(j, 0, NY - 1); k = clamp(k, 0, NZ - 1);
    int o = FI(i, j, k);
    return 0.5f * (float3)(u[o] + u[o + 1], v[o] + v[o + FX], w[o] + w[o + FX * FY]);
}

kernel void curl(Fld u, Fld v, Fld w, global float4 *W) {
    int i = get_global_id(0), j = get_global_id(1), k = get_global_id(2);
    float3 x0 = vel_c(u, v, w, i - 1, j, k), x1 = vel_c(u, v, w, i + 1, j, k);
    float3 y0 = vel_c(u, v, w, i, j - 1, k), y1 = vel_c(u, v, w, i, j + 1, k);
    float3 z0 = vel_c(u, v, w, i, j, k - 1), z1 = vel_c(u, v, w, i, j, k + 1);
    float3 c = 0.5f * (float3)((y1.z - y0.z) - (z1.y - z0.y), (z1.x - z0.x) - (x1.z - x0.z), (x1.y - x0.y) - (y1.x - y0.x));
    W[CI(i, j, k)] = (float4)(c, length(c));
}

// buoyancy + vorticity confinement + noise stirring, all at cell centres
kernel void forces(global const float4 *S, global const float4 *W, global const float4 *noise, global float4 *F,
                   float4 buoy,     // x per temperature, y per smoke (sinks), z confinement, w confinement velocity limit
                   float4 stir,     // x strength, y lattice cells per grid cell, z time offset, w gain per octave (three octaves)
                   float4 mask,     // x smoke scale, y temperature scale, z ground friction height, w wind x
                   float4 mid) {    // xyz where the noise patterns are anchored: they scale about this point
    int i = get_global_id(0), j = get_global_id(1), k = get_global_id(2);
    int c = CI(i, j, k);
    float4 s = S[c];
    float3 f = (float3)(mask.w * min(s.x, 1.0f), buoy.x * s.y - buoy.y * s.x, 0.0f);
    if (i > 0 && j > 0 && k > 0 && i < NX - 1 && j < NY - 1 && k < NZ - 1) {
        float3 g = (float3)(W[c + 1].w - W[c - 1].w, W[c + NX].w - W[c - NX].w, W[c + NX * NY].w - W[c - NX * NY].w);
        float l = length(g);
        if (l > 1e-6f) {
            float3 q = cross(g / l, W[c].xyz) * buoy.z;
            float m = length(q);
            f += q * (m > buoy.w ? buoy.w / m : 1.0f);
        }
    }
    float m = clamp(s.x * mask.x + s.y * mask.y + s.z * mask.x, 0.0f, 1.0f);
    if (stir.x > 0.0f && m > 0.0f) {
        float3 p = ((float3)(i, j, k) - mid.xyz) * stir.y;
        float3 n = noise4(noise, p + (float3)(stir.z * 3.1f, -stir.z * 5.3f, stir.z * 4.7f)).xyz;
        n += stir.w * noise4(noise, p * 2.17f + (float3)(-stir.z * 6.3f, stir.z * 8.9f, 7.7f)).xyz;
        n += stir.w * stir.w * noise4(noise, p * 4.61f + (float3)(stir.z * 9.7f, 13.1f, -stir.z * 12.3f)).xyz;
        f += stir.x * m * n;
    }
    F[c] = (float4)(f, 0.0f);
}

kernel void apply_force(global const float4 *F, global float *u, global float *v, global float *w, float dt, float keep, int ground) {
    int i = get_global_id(0), j = get_global_id(1), k = get_global_id(2);
    int o = FI(i, j, k);
    int ci = min(i, NX - 1), cj = min(j, NY - 1), ck = min(k, NZ - 1);
    if (!no_face(i, j, k, 0)) u[o] = (u[o] + 0.5f * dt * (F[CI(max(i - 1, 0), cj, ck)].x + F[CI(ci, cj, ck)].x)) * keep;
    if (!no_face(i, j, k, 1)) v[o] = (v[o] + 0.5f * dt * (F[CI(ci, max(j - 1, 0), ck)].y + F[CI(ci, cj, ck)].y)) * keep;
    if (!no_face(i, j, k, 2)) w[o] = (w[o] + 0.5f * dt * (F[CI(ci, cj, max(k - 1, 0))].z + F[CI(ci, cj, ck)].z)) * keep;
    if (ground && j == 0) v[o] = 0.0f;
}

// distance from the middle: 0 centre, 1 on the ball that touches the faces.  flat > 0 makes it a dome standing at that height (ground effects)
inline float rim(float x, float y, float z, float flat) {
    float a = fabs(2.0f * x / NX - 1.0f), c = fabs(2.0f * z / NZ - 1.0f);
    float b = flat > 0.0f ? max(y / NY - flat, 0.0f) / (1.0f - flat) : fabs(2.0f * y / NY - 1.0f);
    return sqrt(a * a + b * b + c * c);
}

// ------------------------------------------------------------------ chemistry, cooling, decay, border sponge

kernel void combust(global float4 *S, global float *DIV, global const float4 *noise, float dt,
                    float4 burn,     // x rate 1/s, y heat per fuel, z smoke per fuel, w expansion per fuel
                    float4 cool,     // x radiative 1/s, y linear 1/s, z smoke decay 1/s, w smoke erosion per s
                    float4 vary,     // x noise amount on the rates, y lattice cells per grid cell, z time offset, w ignition temperature
                    float4 border,   // x where the container starts (0..1), y strength, z flat bottom height or 0, w raggedness
                    float4 swell,    // x expansion 1/s of everything that is there, y how much of that varies with noise, z, w free
                    float4 mid,
                    float4 crisp) {  // x rate 1/s, y threshold: smoke above it is pulled to 1, below it to 0.  Undoes numerical blur.  z rate for the strength pattern
    int i = get_global_id(0), j = get_global_id(1), k = get_global_id(2);
    int c = CI(i, j, k);
    float4 s = S[c];
    float d = 0.0f;
    float m = clamp(2.0f * (s.x + s.y + s.z) - 0.1f, 0.0f, 1.0f);
    float nn = 0.0f;
    if (m > 0.0f && (vary.x > 0.0f || swell.y > 0.0f))
        {
        float3 q = ((float3)(i, j, k) - mid.xyz) * vary.y + (float3)(vary.z, 3.0f * vary.z, 11.0f);
        nn = 0.8f * noise4(noise, q).w + 0.6f * noise4(noise, q * 2.3f + 17.0f).w;
    }
    if (swell.x != 0.0f) d += swell.x * m * clamp(1.0f + swell.y * nn, -0.5f, 3.5f);
    if (s.z > 1e-5f) {
        float r = burn.x * clamp(1.0f + vary.x * nn, 0.05f, 4.0f);
        r *= smoothstep(vary.w * 0.5f, vary.w, s.y + 1e-4f);
        float b = s.z * (1.0f - exp(-r * dt));
        s.z -= b;
        s.y += b * burn.y;
        s.x += b * burn.z;
        d += b * burn.w / dt;
    }
    float t = max(s.y, 0.0f);
    float t2 = t * t;
    float cn = clamp(1.0f - 0.8f * vary.x * nn, 0.1f, 3.0f);
    t = t / pow(1.0f + 3.0f * cool.x * cn * dt * t2 * t, 0.3333333f);   // exact solution of dT/dt = -a T^4
    s.y = t * exp(-cool.y * cn * dt);
    s.x = max(s.x * exp(-cool.z * dt) - cool.w * dt, 0.0f);
    if (crisp.x > 0.0f && s.x > 1e-4f) {                             // exact in logit space, so any step size is stable
        float q = min(s.x, 0.9995f);
        float e = q / (1.0f - q) * exp(crisp.x * dt * (q - crisp.y));
        s.x = e / (1.0f + e);
    }
    if (crisp.z > 0.0f && s.w > 1e-3f) {
        float q = min(s.w, 0.999f);
        float e = q / (1.0f - q) * exp(crisp.z * dt * (q - 0.45f));
        s.w = e / (1.0f + e);
    }
    float e = rim(i + 0.5f, j + 0.5f, k + 0.5f, border.z);              // 0 in the middle, 1 on the wall of the container
    if (e > border.x - 0.3f && border.w > 0.0f)                         // a ragged wall: no part of the outline is ever a clean arc
        e += border.w * noise4(noise, (float3)(i, j, k) * (8.0f / (0.16f * NX)) + (float3)(2.0f * vary.z, 40.0f, 0.0f)).w;
    if (e > border.x) { float q = (e - border.x) / (1.0f - border.x); s *= exp(-dt * border.y * q * q); }
    S[c] = s;
    DIV[c] = d;
}

// mixing with the air: temperature (and a little smoke) leaks through the surface, so skins cool before cores do
kernel void diffuse(global const float4 *S, global float4 *D, float4 k) {
    int i = get_global_id(0), j = get_global_id(1), l = get_global_id(2);
    int c = CI(i, j, l);
    float4 s = S[c];
    if (i > 0 && j > 0 && l > 0 && i < NX - 1 && j < NY - 1 && l < NZ - 1)
        s += k * (S[c - 1] + S[c + 1] + S[c - NX] + S[c + NX] + S[c - NX * NY] + S[c + NX * NY] - 6.0f * s);
    D[c] = s;
}

// moving blobs: a = centre + radius, b = velocity + softness, c = smoke, temperature, fuel, velocity weight.  noise makes them ragged
kernel void emit(global float4 *S, global float *u, global float *v, global float *w, global const float4 *noise,
                 global const float4 *E, int n, float dt, float4 rag) {     // rag: x amount, y scale, z time offset, w temperature variation
    int i = get_global_id(0), j = get_global_id(1), k = get_global_id(2);
    float3 p = (float3)(i + 0.5f, j + 0.5f, k + 0.5f);
    float4 add = (float4)(0.0f);
    float3 dv = (float3)(0.0f);
    float wv = 0.0f, nz = 0.0f;
    bool have = false;
    for (int e = 0; e < n; e++) {
        float4 A = E[3 * e], B = E[3 * e + 1], Q = E[3 * e + 2];
        float r = distance(p, A.xyz);
        if (r > A.w * 2.0f) continue;
        if (!have) {
            float4 n4 = noise4(noise, p * rag.y + (float3)(rag.z, -2.0f * rag.z, 5.0f));
            float4 n5 = noise4(noise, p * rag.y * 2.3f + (float3)(3.0f, rag.z, -rag.z));
            nz = n4.w * 0.7f + n5.w * 0.45f;
            have = true;
        }
        float d = r / A.w + rag.x * nz;
        float m = 1.0f - smoothstep(1.0f - B.w, 1.0f, d);
        add = max(add, m * (float4)(Q.xyz, 0.0f));
        dv += m * Q.w * B.xyz;
        wv += m * Q.w;
    }
    add.y *= clamp(1.0f + rag.w * nz, 0.2f, 1.6f);
    if (i < NX && j < NY && k < NZ && (add.x > 0.0f || add.y > 0.0f || add.z > 0.0f)) {
        int c = CI(i, j, k);
        float4 o = S[c];
        add.w = o.w;
        if (max(add.x, add.y) > max(o.x, o.y))                           // w: random strength of this bit of gas, torn into threads by the flow
            add.w = clamp(0.5f + 0.75f * noise4(noise, p * rag.y * 1.7f + (float3)(9.0f, 21.0f, 4.0f)).w, 0.0f, 1.0f);
        S[c] = max(o, add);
        S[c].w = add.w;
    }
    if (wv > 0.0f) {                                                     // velocities are pulled towards the emitter's
        float a = clamp(wv, 0.0f, 1.0f);
        float3 t = dv / wv;
        int o = FI(i, j, k);
        u[o] = mix(u[o], t.x, a); v[o] = mix(v[o], t.y, a); w[o] = mix(w[o], t.z, a);
    }
}

// ------------------------------------------------------------------ pressure: multigrid, p = 0 on the open faces

kernel void rhs(Fld u, Fld v, Fld w, Fld DIV, global float *b) {
    int i = get_global_id(0), j = get_global_id(1), k = get_global_id(2);
    int o = FI(i, j, k);
    b[CI(i, j, k)] = u[o + 1] - u[o] + v[o + FX] - v[o] + w[o + FX * FY] - w[o] - DIV[CI(i, j, k)];
}

#define P(i, j, k) p[(i) + nx * ((j) + ny * (k))]
inline float nb_sum(Fld p, int i, int j, int k, int nx, int ny, int nz, int ground, float *diag) {
    float c = P(i, j, k), s = 0.0f, d = 6.0f;                           // an open face mirrors with a minus sign: p = 0 right on it
    if (i > 0) s += P(i - 1, j, k); else d += 1.0f;
    if (i < nx - 1) s += P(i + 1, j, k); else d += 1.0f;
    if (j > 0) s += P(i, j - 1, k); else d += ground ? -1.0f : 1.0f;
    if (j < ny - 1) s += P(i, j + 1, k); else d += 1.0f;
    if (k > 0) s += P(i, j, k - 1); else d += 1.0f;
    if (k < nz - 1) s += P(i, j, k + 1); else d += 1.0f;
    *diag = d;
    return s;
}

kernel void mg_smooth(global float *p, Fld b, int nx, int ny, int nz, int color, int ground, float h2) {
    int j = get_global_id(1), k = get_global_id(2);
    int i = 2 * get_global_id(0) + ((j + k + color) & 1);
    float d;
    float s = nb_sum(p, i, j, k, nx, ny, nz, ground, &d);
    P(i, j, k) = (s - h2 * b[i + nx * (j + ny * k)]) / d;
}

kernel void mg_restrict(Fld p, Fld b, global float *bc, int nx, int ny, int nz, int ground, float h2) {   // sizes are the fine ones
    int I = get_global_id(0), J = get_global_id(1), K = get_global_id(2);
    float r = 0.0f;
    for (int c = 0; c < 8; c++) {
        int i = 2 * I + (c & 1), j = 2 * J + ((c >> 1) & 1), k = 2 * K + (c >> 2);
        float d;
        float s = nb_sum(p, i, j, k, nx, ny, nz, ground, &d);
        r += b[i + nx * (j + ny * k)] - (s - d * P(i, j, k)) / h2;
    }
    bc[I + (nx / 2) * (J + (ny / 2) * K)] = r * 0.125f;
}

inline float pc_get(Fld q, int i, int j, int k, int nx, int ny, int nz, int ground) {
    float s = 1.0f;
    if (i < 0) { i = 0; s = -s; } if (i >= nx) { i = nx - 1; s = -s; }
    if (j < 0) { j = 0; if (!ground) s = -s; } if (j >= ny) { j = ny - 1; s = -s; }
    if (k < 0) { k = 0; s = -s; } if (k >= nz) { k = nz - 1; s = -s; }
    return s * q[i + nx * (j + ny * k)];
}

kernel void mg_prolong(global float *p, Fld q, int nx, int ny, int nz, int ground) {                      // sizes are the fine ones
    int i = get_global_id(0), j = get_global_id(1), k = get_global_id(2);
    int I = i / 2, J = j / 2, K = k / 2;
    int di = (i & 1) ? 1 : -1, dj = (j & 1) ? 1 : -1, dk = (k & 1) ? 1 : -1;
    int cx = nx / 2, cy = ny / 2, cz = nz / 2;
    float v = 0.0f;
    for (int c = 0; c < 8; c++) {
        float wt = ((c & 1) ? 0.25f : 0.75f) * ((c & 2) ? 0.25f : 0.75f) * ((c & 4) ? 0.25f : 0.75f);
        v += wt * pc_get(q, I + ((c & 1) ? di : 0), J + ((c & 2) ? dj : 0), K + ((c & 4) ? dk : 0), cx, cy, cz, ground);
    }
    P(i, j, k) += v;
}

kernel void project(Fld p, global float *u, global float *v, global float *w, int ground) {
    int i = get_global_id(0), j = get_global_id(1), k = get_global_id(2);
    int o = FI(i, j, k);
    if (!no_face(i, j, k, 0)) u[o] -= i == 0 ? 2.0f * p[CI(0, j, k)] : (i == NX ? -2.0f * p[CI(NX - 1, j, k)] : p[CI(i, j, k)] - p[CI(i - 1, j, k)]);
    if (!no_face(i, j, k, 1)) {
        if (j == 0 && ground) v[o] = 0.0f;
        else v[o] -= j == 0 ? 2.0f * p[CI(i, 0, k)] : (j == NY ? -2.0f * p[CI(i, NY - 1, k)] : p[CI(i, j, k)] - p[CI(i, j - 1, k)]);
    }
    if (!no_face(i, j, k, 2)) w[o] -= k == 0 ? 2.0f * p[CI(i, j, 0)] : (k == NZ ? -2.0f * p[CI(i, j, NZ - 1)] : p[CI(i, j, k)] - p[CI(i, j, k - 1)]);
}

// ------------------------------------------------------------------ small tools

kernel void row_max(Fld u, Fld v, Fld w, global float *out) {
    int j = get_global_id(0), k = get_global_id(1);
    float m = 0.0f;
    for (int i = 0; i < NX; i++) {
        int o = FI(i, j, k);
        m = max(m, max(fabs(u[o]), max(fabs(v[o]), fabs(w[o]))));
    }
    out[j + NY * k] = m;
}

kernel void row_max_abs(Fld a, global float *out) {
    int j = get_global_id(0), k = get_global_id(1);
    float m = 0.0f;
    for (int i = 0; i < NX; i++) m = max(m, fabs(a[CI(i, j, k)]));
    out[j + NY * k] = m;
}

kernel void nudge(global float *a, global const float *b, float k) { int i = get_global_id(0); a[i] = mix(a[i], b[i], k); }

// speeds die off towards the wall of the container, so nothing is pushed over the edge of the cell
kernel void calm_border(global float *u, global float *v, global float *w, float start, float k, float flat) {
    int x = get_global_id(0), y = get_global_id(1), z = get_global_id(2);
    int o = FI(x, y, z);
    float e = rim(x, y, z, flat);
    if (e > start) { float q = clamp((e - start) / (1.0f - start), 0.0f, 1.0f), a = exp(-k * q * q); u[o] *= a; v[o] *= a; w[o] *= a; }
}

// per row: how many cells hold gas, and their height (for the size control and the centre of mass)
kernel void row_gas(global const float4 *S, global float *out, float cut) {
    int j = get_global_id(0), k = get_global_id(1);
    float m = 0.0f;
    for (int i = 0; i < NX; i++) { float4 s = S[CI(i, j, k)]; if (s.x + s.y + s.z > cut) m += 1.0f; }
    out[j + NY * k] = m;
}
