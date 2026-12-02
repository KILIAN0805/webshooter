"""Kleiner Z-Buffer-Renderer mit Glanz-Shading (numpy), damit die Vorschau sauber aussieht."""
import numpy as np, trimesh


def mesh_of(wp, tol=0.06, ang=0.12):
    v, f = wp.val().tessellate(tol, ang)
    m = trimesh.Trimesh(np.array([[p.x, p.y, p.z] for p in v]), np.array(f), process=True)
    return m


def render(items, el, az, size=(1100, 760), bg=(0.94, 0.95, 0.97), ss=2, margin=0.08, bounds=None):
    W, H = size[0] * ss, size[1] * ss
    e, a = np.radians(el), np.radians(az)
    vdir = np.array([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)])   # zur Kamera
    right = np.cross([0, 0, 1], vdir); right /= np.linalg.norm(right)
    up = np.cross(vdir, right)
    allv = np.concatenate([m.vertices for m, _ in items]) if bounds is None else bounds
    P = np.stack([allv @ right, allv @ up], 1)
    lo, hi = P.min(0), P.max(0)
    span = hi - lo
    scale = min(W * (1 - 2 * margin) / span[0], H * (1 - 2 * margin) / span[1])
    off = np.array([W, H]) / 2 - (lo + hi) / 2 * scale
    zbuf = np.full((H, W), -1e9)
    img = np.empty((H, W, 3)); img[:] = bg
    L1 = np.array([0.4, -0.6, 0.7]); L1 /= np.linalg.norm(L1)
    L2 = np.array([-0.6, 0.5, 0.3]); L2 /= np.linalg.norm(L2)
    for m, (col, gloss) in items:
        sm = m.smooth_shaded
        V = sm.vertices; F = sm.faces; N = sm.vertex_normals
        sx = V @ right * scale + off[0]
        sy = H - (V @ up * scale + off[1])
        sz = V @ vdir
        # Shading pro Vertex
        n = N.copy()
        flip = (n @ vdir) < 0
        n[flip] *= -1
        d1 = np.clip(n @ L1, 0, 1); d2 = np.clip(n @ L2, 0, 1)
        hvec = (L1 + vdir); hvec /= np.linalg.norm(hvec)
        spec = np.clip(n @ hvec, 0, 1) ** 40 * gloss
        rim = (1 - np.clip(n @ vdir, 0, 1)) ** 3 * 0.15
        shade = 0.28 + 0.62 * d1 + 0.18 * d2
        vc = np.clip(np.outer(shade, col) + spec[:, None] + rim[:, None], 0, 1)
        for f in F:
            xs, ys = sx[f], sy[f]
            x0, x1 = int(max(np.floor(xs.min()), 0)), int(min(np.ceil(xs.max()), W - 1))
            y0, y1 = int(max(np.floor(ys.min()), 0)), int(min(np.ceil(ys.max()), H - 1))
            if x1 < x0 or y1 < y0:
                continue
            (ax_, ay), (bx, by), (cx, cy) = zip(xs, ys)
            den = (by - cy) * (ax_ - cx) + (cx - bx) * (ay - cy)
            if abs(den) < 1e-12:
                continue
            gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
            w0 = ((by - cy) * (gx - cx) + (cx - bx) * (gy - cy)) / den
            w1 = ((cy - ay) * (gx - cx) + (ax_ - cx) * (gy - cy)) / den
            w2 = 1 - w0 - w1
            ins = (w0 >= -1e-6) & (w1 >= -1e-6) & (w2 >= -1e-6)
            if not ins.any():
                continue
            z = w0 * sz[f[0]] + w1 * sz[f[1]] + w2 * sz[f[2]]
            sub = zbuf[y0:y1 + 1, x0:x1 + 1]
            upd = ins & (z > sub)
            if not upd.any():
                continue
            sub[upd] = z[upd]
            c = (w0[..., None] * vc[f[0]] + w1[..., None] * vc[f[1]] + w2[..., None] * vc[f[2]])
            img[y0:y1 + 1, x0:x1 + 1][upd] = c[upd]
    # weiche Kontur
    mask = zbuf > -1e8
    edge = np.zeros_like(mask)
    edge[1:-1, 1:-1] = mask[1:-1, 1:-1] & ~(mask[:-2, 1:-1] & mask[2:, 1:-1] & mask[1:-1, :-2] & mask[1:-1, 2:])
    img[edge] *= 0.55
    img = img.reshape(H // ss, ss, W // ss, ss, 3).mean((1, 3))
    return (np.clip(img, 0, 1) * 255).astype(np.uint8)
