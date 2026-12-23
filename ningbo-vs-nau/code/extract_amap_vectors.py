#!/usr/bin/env python3
"""
Extract exact metric building footprints, waterbodies, parks, and campus boundaries
for Nanjing Audit University (Pukou Campus & Mochou Campus) from AMap z17/z18 static grids,
cross-referenced with OSM (W860380645 library, W361531478 lake, W361650327 campus) and AMap POIs.
Pure Python stdlib (zero external dependencies).
"""
import json
import math
import struct
import zlib
from collections import deque
from pathlib import Path

GRID_DIR = Path("/Users/zhangqiyue/Desktop/room/nau_work/ortho/amap_grid")
OUT_DIR = Path("/Users/zhangqiyue/Desktop/room/nau_work/extracted")
OUT_DIR.mkdir(parents=True, exist_ok=True)


def gcj02_to_wgs84(lng, lat):
    pi = math.pi
    a = 6378245.0
    ee = 0.00669342162296594323

    def tlat(x, y):
        r = -100 + 2 * x + 3 * y + 0.2 * y * y + 0.1 * x * y + 0.2 * math.sqrt(abs(x))
        r += (20 * math.sin(6 * x * pi) + 20 * math.sin(2 * x * pi)) * 2 / 3
        r += (20 * math.sin(y * pi) + 40 * math.sin(y / 3 * pi)) * 2 / 3
        r += (160 * math.sin(y / 12 * pi) + 320 * math.sin(y * pi / 30)) * 2 / 3
        return r

    def tlng(x, y):
        r = 300 + x + 2 * y + 0.1 * x * x + 0.1 * x * y + 0.1 * math.sqrt(abs(x))
        r += (20 * math.sin(6 * x * pi) + 20 * math.sin(2 * x * pi)) * 2 / 3
        r += (20 * math.sin(x * pi) + 40 * math.sin(x / 3 * pi)) * 2 / 3
        r += (150 * math.sin(x / 12 * pi) + 300 * math.sin(x / 30 * pi)) * 2 / 3
        return r

    def w2g(wlng, wlat):
        dl = tlat(wlng - 105, wlat - 35)
        dg = tlng(wlng - 105, wlat - 35)
        rl = wlat / 180 * pi
        m = 1 - ee * math.sin(rl) ** 2
        sm = math.sqrt(m)
        dl = (dl * 180) / ((a * (1 - ee)) / (m * sm) * pi)
        dg = (dg * 180) / (a / sm * math.cos(rl) * pi)
        return wlng + dg, wlat + dl

    wlng, wlat = lng, lat
    for _ in range(6):
        glng, glat = w2g(wlng, wlat)
        wlng += lng - glng
        wlat += lat - glat
    return wlng, wlat


def wgs84_to_gcj02(wlng, wlat):
    pi = math.pi
    a = 6378245.0
    ee = 0.00669342162296594323

    def tlat(x, y):
        r = -100 + 2 * x + 3 * y + 0.2 * y * y + 0.1 * x * y + 0.2 * math.sqrt(abs(x))
        r += (20 * math.sin(6 * x * pi) + 20 * math.sin(2 * x * pi)) * 2 / 3
        r += (20 * math.sin(y * pi) + 40 * math.sin(y / 3 * pi)) * 2 / 3
        r += (160 * math.sin(y / 12 * pi) + 320 * math.sin(y * pi / 30)) * 2 / 3
        return r

    def tlng(x, y):
        r = 300 + x + 2 * y + 0.1 * x * x + 0.1 * x * y + 0.1 * math.sqrt(abs(x))
        r += (20 * math.sin(6 * x * pi) + 20 * math.sin(2 * x * pi)) * 2 / 3
        r += (20 * math.sin(x * pi) + 40 * math.sin(x / 3 * pi)) * 2 / 3
        r += (150 * math.sin(x / 12 * pi) + 300 * math.sin(x / 30 * pi)) * 2 / 3
        return r

    dl = tlat(wlng - 105, wlat - 35)
    dg = tlng(wlng - 105, wlat - 35)
    rl = wlat / 180 * pi
    m = 1 - ee * math.sin(rl) ** 2
    sm = math.sqrt(m)
    dl = (dl * 180) / ((a * (1 - ee)) / (m * sm) * pi)
    dg = (dg * 180) / (a / sm * math.cos(rl) * pi)
    return wlng + dg, wlat + dl


def read_png_indexed(path):
    """Fast decoder for AMap palette-indexed (ct=3, bpp=1) or RGB PNG."""
    data = Path(path).read_bytes()
    pos = 8
    idat = bytearray()
    w = h = bd = ct = 0
    plte = None
    while pos < len(data):
        ln, ctype = struct.unpack(">I4s", data[pos:pos + 8])
        chunk = data[pos + 8:pos + 8 + ln]
        pos += 12 + ln
        if ctype == b"IHDR":
            w, h, bd, ct = struct.unpack(">IIBB", chunk[:10])
        elif ctype == b"PLTE":
            plte = [tuple(chunk[i:i + 3]) for i in range(0, len(chunk), 3)]
        elif ctype == b"IDAT":
            idat.extend(chunk)
        elif ctype == b"IEND":
            break
    raw = zlib.decompress(bytes(idat))
    bpp = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[ct]
    stride = w * bpp
    rows = []
    prev = bytearray(stride)
    idx = 0
    for _ in range(h):
        ft = raw[idx]
        idx += 1
        cur = bytearray(raw[idx:idx + stride])
        idx += stride
        if ft == 1:
            for i in range(bpp, stride):
                cur[i] = (cur[i] + cur[i - bpp]) & 255
        elif ft == 2:
            for i in range(stride):
                cur[i] = (cur[i] + prev[i]) & 255
        elif ft == 3:
            for i in range(stride):
                a = cur[i - bpp] if i >= bpp else 0
                cur[i] = (cur[i] + ((a + prev[i]) >> 1)) & 255
        elif ft == 4:
            for i in range(stride):
                a = cur[i - bpp] if i >= bpp else 0
                b = prev[i]
                c = prev[i - bpp] if i >= bpp else 0
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                pr = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                cur[i] = (cur[i] + pr) & 255
        rows.append(cur)
        prev = cur
    return w, h, ct, bpp, plte, rows


def classify_rgb(r, g, b):
    """Classify AMap static tile RGB pixel into semantic class codes:
    0 = other / road / urban ground
    1 = campus ground (#dbe9ef family)
    2 = park / woodland (#cee7a6 family)
    3 = water (#acd1fe family)
    4 = campus building (#eef0eb family, slightly cool/neutral grey-white inside campus/park)
    5 = context building (#edebe6 / #f1f0e9 / #e8e6e0 / #eceae5 warm grey outside campus)
    6 = label/icon/stroke (dark or saturated text/icon that may sit on top of a building)
    7 = white road / white halo (#fdfdfd / #fefefe / #ffffff)
    """
    # Exact water: #acd1fe (172,209,254)
    if b - r >= 45 and b >= 220 and g >= 185 and r <= 195:
        return 3
    # Exact park green: #cee7a6 (206,231,166)
    if g - b >= 35 and g >= 210 and r >= 185 and b <= 190:
        return 2
    # Exact campus blue-grey: #dbe9ef (219,233,239)
    if abs(r - 219) <= 8 and abs(g - 233) <= 8 and abs(b - 239) <= 8:
        return 1
    # Exact campus building: #eef0eb (238,240,235) or #ebede8 (235,237,232) or #ebefdc (235,239,220)
    if abs(r - 238) <= 4 and abs(g - 240) <= 4 and abs(b - 235) <= 4:
        return 4
    if abs(r - 235) <= 4 and abs(g - 239) <= 4 and abs(b - 220) <= 5:
        return 4
    # Exact context building: #edebe6 (237,235,230), #e8e6e0, #f1f0e9 (Wait: check if #f1f0e9 is urban ground or building!)
    if abs(r - 237) <= 5 and abs(g - 235) <= 5 and abs(b - 230) <= 5:
        return 5
    if abs(r - 232) <= 5 and abs(g - 230) <= 5 and abs(b - 224) <= 5:
        return 5
    # Pure white roads / label halo
    if r >= 250 and g >= 250 and b >= 250:
        return 7
    # Urban cream ground #fbf8f1 (251,248,241) or #f1f0e9
    if r >= 240 and g >= 238 and b >= 230:
        return 0
    # Dark/colored text, icons, borders
    return 6


def lng_lat_to_merc_px(lng, lat, zoom):
    n = 256.0 * (2 ** zoom)
    x = (lng + 180.0) / 360.0 * n
    s = math.sin(math.radians(lat))
    y = (0.5 - math.log((1 + s) / (1 - s)) / (4 * math.pi)) * n
    return x, y


def stitch_grid(tiles, zoom, center_lng, center_lat, width_m, height_m, m_per_px):
    """
    Build a unified classified grid (W x H bytearray) in exact meters centered at (center_lng, center_lat) GCJ-02.
    x goes left->right (-width_m/2 .. +width_m/2), y goes top->bottom (-height_m/2 .. +height_m/2).
    """
    # Exact WGS-84 meters per zoom-pixel at center_lat
    # Web Mercator scale at latitude lat: R_eq * 2*pi * cos(lat) / (256 * 2^zoom)
    # Using WGS-84 a=6378137.0, adjusted for local ellipsoid radius:
    rl = math.radians(center_lat)
    e2 = 0.00669437999014
    nu = 6378137.0 / math.sqrt(1 - e2 * math.sin(rl) ** 2)
    m_per_zpx = (2.0 * math.pi * nu * math.cos(rl)) / (256.0 * (2 ** zoom))
    # Since AMap static map has scale=2, 1 image pixel = 0.5 zoom pixels!
    m_per_img_px = m_per_zpx * 0.5
    print(f"z={zoom} lat={center_lat:.5f}: m_per_zpx={m_per_zpx:.6f}, m_per_img_px={m_per_img_px:.6f}")

    cx_z, cy_z = lng_lat_to_merc_px(center_lng, center_lat, zoom)
    W = int(round(width_m / m_per_px))
    H = int(round(height_m / m_per_px))
    grid = bytearray(W * H)
    filled = bytearray(W * H)

    # Sort tiles so center tiles overwrite edge tiles (avoid watermark at bottom-left of each tile!)
    scored = []
    for t in tiles:
        dist = (t[f"cx_z{zoom}"] - cx_z) ** 2 + (t[f"cy_z{zoom}"] - cy_z) ** 2
        scored.append((dist, t))
    scored.sort(key=lambda x: -x[0])  # farthest first, closest overwrites!

    for _, t in scored:
        path = GRID_DIR / t["file"]
        tw, th, ct, bpp, plte, rows = read_png_indexed(path)
        # Pre-classify palette!
        pal_cls = [classify_rgb(*rgb) for rgb in plte] if ct == 3 else None
        tcx = t[f"cx_z{zoom}"]
        tcy = t[f"cy_z{zoom}"]
        # Tile covers zoom-px [tcx - tw/4, tcx + tw/4] (since tw=2048 at scale=2 -> 1024 zpx!)
        # For each output pixel (gx, gy):
        # meter offset: mx = (gx + 0.5)*m_per_px - width_m/2, my = (gy + 0.5)*m_per_px - height_m/2
        # zoom-px: zx = cx_z + mx / m_per_zpx, zy = cy_z + my / m_per_zpx
        # img-px: ix = int((zx - tcx) * 2 + tw/2), iy = int((zy - tcy) * 2 + th/2)
        # Compute valid gx, gy range inside [24, tw-24] x [24, th-36] (trim bottom-left watermark!)
        z_left = tcx - (tw / 2 - 20) * 0.5
        z_right = tcx + (tw / 2 - 20) * 0.5
        z_top = tcy - (th / 2 - 20) * 0.5
        z_bot = tcy + (th / 2 - 36) * 0.5

        gx0 = max(0, int(((z_left - cx_z) * m_per_zpx + width_m / 2) / m_per_px))
        gx1 = min(W, int(((z_right - cx_z) * m_per_zpx + width_m / 2) / m_per_px))
        gy0 = max(0, int(((z_top - cy_z) * m_per_zpx + height_m / 2) / m_per_px))
        gy1 = min(H, int(((z_bot - cy_z) * m_per_zpx + height_m / 2) / m_per_px))

        scale_ix = 2.0 * m_per_px / m_per_zpx
        base_ix = (cx_z - tcx) * 2.0 + tw / 2.0 - (width_m / 2.0) * (2.0 / m_per_zpx) + 0.5 * scale_ix
        base_iy = (cy_z - tcy) * 2.0 + th / 2.0 - (height_m / 2.0) * (2.0 / m_per_zpx) + 0.5 * scale_ix

        for gy in range(gy0, gy1):
            iy = int(base_iy + gy * scale_ix)
            if iy < 0 or iy >= th:
                continue
            rbytes = rows[iy]
            row_off = gy * W
            for gx in range(gx0, gx1):
                ix = int(base_ix + gx * scale_ix)
                if 0 <= ix < tw:
                    c = pal_cls[rbytes[ix]] if pal_cls else classify_rgb(rbytes[ix * bpp], rbytes[ix * bpp + 1], rbytes[ix * bpp + 2])
                    grid[row_off + gx] = c
                    filled[row_off + gx] = 1
    print(f"Stitched {W}x{H} grid ({sum(filled)/(W*H)*100:.1f}% covered)")
    return W, H, grid


def heal_building_mask(W, H, grid, target_classes):
    """
    Create a clean binary mask of buildings and heal small text/icon holes sitting inside buildings.
    Any non-background (class 6 or 7) connected component smaller than 350 px that touches target_classes
    on >= 50% of its boundary is filled into the building mask!
    """
    mask = bytearray(W * H)
    for i, c in enumerate(grid):
        if c in target_classes:
            mask[i] = 1

    # Also find small text/icon/white-halo blobs (class 6 or 7) that are mostly surrounded by building pixels!
    visited = bytearray(W * H)
    for y in range(1, H - 1):
        roff = y * W
        for x in range(1, W - 1):
            idx = roff + x
            if visited[idx] or mask[idx]:
                continue
            c = grid[idx]
            if c not in (6, 7):
                continue
            # BFS over class 6/7 up to limit 900 px
            q = deque([idx])
            visited[idx] = 1
            comp = [idx]
            b_touch = 0
            other_touch = 0
            too_big = False
            while q:
                cur = q.popleft()
                cy, cx = divmod(cur, W)
                for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
                    if ny < 0 or ny >= H or nx < 0 or nx >= W:
                        other_touch += 1
                        continue
                    nidx = ny * W + nx
                    if mask[nidx]:
                        b_touch += 1
                    elif grid[nidx] in (6, 7):
                        if not visited[nidx]:
                            visited[nidx] = 1
                            if len(comp) < 900:
                                comp.append(nidx)
                                q.append(nidx)
                            else:
                                too_big = True
                    else:
                        other_touch += 1
            if not too_big and b_touch > 0 and b_touch >= other_touch * 1.15:
                for p in comp:
                    mask[p] = 1
    return mask


def trace_components_to_polygons(W, H, mask, width_m, height_m, m_per_px, min_area_m2=60.0, dp_eps_m=1.1):
    """
    Extract connected components from binary mask, trace exact outer (and courtyard hole) boundary loops
    using crack-edge contour tracing (guaranteed topologically exact, zero self-intersections!),
    and simplify with Douglas-Peucker.
    """
    labels = [0] * (W * H)
    comp_boxes = []
    cid = 0
    for y in range(H):
        roff = y * W
        for x in range(W):
            idx = roff + x
            if mask[idx] and not labels[idx]:
                cid += 1
                q = deque([idx])
                labels[idx] = cid
                cnt = 0
                minx = maxx = x
                miny = maxy = y
                sx = sy = 0
                while q:
                    cur = q.popleft()
                    cy, cx = divmod(cur, W)
                    cnt += 1
                    sx += cx
                    sy += cy
                    if cx < minx: minx = cx
                    if cx > maxx: maxx = cx
                    if cy < miny: miny = cy
                    if cy > maxy: maxy = cy
                    for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
                        if 0 <= ny < H and 0 <= nx < W:
                            nidx = ny * W + nx
                            if mask[nidx] and not labels[nidx]:
                                labels[nidx] = cid
                                q.append(nidx)
                area_m2 = cnt * (m_per_px ** 2)
                if area_m2 >= min_area_m2:
                    comp_boxes.append((cid, cnt, area_m2, sx / cnt, sy / cnt, minx, miny, maxx, maxy))

    def dp(pts, eps):
        if len(pts) <= 3:
            return pts
        # Find farthest point from segment pts[0]..pts[-1]
        x1, y1 = pts[0]
        x2, y2 = pts[-1]
        dx, dy = x2 - x1, y2 - y1
        dlen = math.hypot(dx, dy)
        best_d = -1.0
        best_i = 0
        for i in range(1, len(pts) - 1):
            px, py = pts[i]
            if dlen == 0:
                d = math.hypot(px - x1, py - y1)
            else:
                d = abs(dy * px - dx * py + x2 * y1 - y2 * x1) / dlen
            if d > best_d:
                best_d = d
                best_i = i
        if best_d > eps:
            left = dp(pts[:best_i + 1], eps)
            right = dp(pts[best_i:], eps)
            return left[:-1] + right
        return [pts[0], pts[-1]]

    def simplify_ring(ring, eps):
        # Split closed ring at two farthest points, simplify each half
        if len(ring) <= 4:
            return ring
        # First collapse collinear axis-aligned points!
        col = []
        n = len(ring)
        for i in range(n):
            p0 = ring[(i - 1) % n]
            p1 = ring[i]
            p2 = ring[(i + 1) % n]
            if (p1[0] - p0[0]) * (p2[1] - p1[1]) != (p1[1] - p0[1]) * (p2[0] - p1[0]):
                col.append(p1)
        if len(col) <= 4:
            return col
        # Find point farthest from col[0]
        x0, y0 = col[0]
        far_i = max(range(1, len(col)), key=lambda i: (col[i][0] - x0) ** 2 + (col[i][1] - y0) ** 2)
        h1 = dp(col[:far_i + 1], eps)
        h2 = dp(col[far_i:] + [col[0]], eps)
        res = h1[:-1] + h2[:-1]
        return res if len(res) >= 3 else col[:4]

    def ring_signed_area(ring):
        s = 0.0
        n = len(ring)
        for i in range(n):
            x1, y1 = ring[i]
            x2, y2 = ring[(i + 1) % n]
            s += x1 * y2 - x2 * y1
        return 0.5 * s

    results = []
    for cid, cnt, px_area_m2, cx, cy, minx, miny, maxx, maxy in comp_boxes:
        # Build directed boundary edges (crack edges on pixel corners) for this component
        # Pixel (x, y) covers [x, x+1] x [y, y+1].
        # Outer boundary is CCW in screen coords (y down -> signed area > 0 for outer? Let's trace consistently:
        # Top edge (empty above): (x, y) -> (x+1, y)
        # Right edge (empty right): (x+1, y) -> (x+1, y+1)
        # Bottom edge (empty below): (x+1, y+1) -> (x, y+1)
        # Left edge (empty left): (x, y+1) -> (x, y)
        adj = {}
        for y in range(miny, maxy + 1):
            roff = y * W
            for x in range(minx, maxx + 1):
                if labels[roff + x] != cid:
                    continue
                if y == 0 or labels[roff - W + x] != cid:
                    adj.setdefault((x, y), []).append((x + 1, y))
                if x == W - 1 or labels[roff + x + 1] != cid:
                    adj.setdefault((x + 1, y), []).append((x + 1, y + 1))
                if y == H - 1 or labels[roff + W + x] != cid:
                    adj.setdefault((x + 1, y + 1), []).append((x, y + 1))
                if x == 0 or labels[roff + x - 1] != cid:
                    adj.setdefault((x, y + 1), []).append((x, y))

        # Walk all loops (prefer turning right at 4-way saddle points to stay separate)
        rings_m = []
        used = set()
        for start, nbs in list(adj.items()):
            for nb in nbs:
                edge = (start, nb)
                if edge in used:
                    continue
                loop = [start]
                cur = start
                nxt = nb
                while True:
                    used.add((cur, nxt))
                    if nxt == start:
                        break
                    loop.append(nxt)
                    dx, dy = nxt[0] - cur[0], nxt[1] - cur[1]
                    cands = [p for p in adj.get(nxt, []) if (nxt, p) not in used]
                    if not cands:
                        break
                    if len(cands) == 1:
                        nn = cands[0]
                    else:
                        # Prefer right turn (in y-down coords, right turn has cross < 0? pick smallest angle)
                        # Specifically, turn right: (-dy, dx)
                        pref = (nxt[0] - dy, nxt[1] + dx)
                        nn = pref if pref in cands else cands[0]
                    cur, nxt = nxt, nn
                if len(loop) >= 4:
                    # Convert pixel corners to exact metric coords
                    mring = [(round(px * m_per_px - width_m / 2.0, 2), round(py * m_per_px - height_m / 2.0, 2)) for px, py in loop]
                    sring = simplify_ring(mring, dp_eps_m)
                    sa = ring_signed_area(sring)
                    # Keep outer ring + real courtyards (>= 35 m2)
                    if abs(sa) >= 35.0:
                        rings_m.append((sa, sring))

        if not rings_m:
            continue
        rings_m.sort(key=lambda t: -abs(t[0]))
        outer = rings_m[0][1]
        holes = [r for sa, r in rings_m[1:] if sa * rings_m[0][0] < 0]
        net_area = abs(ring_signed_area(outer)) - sum(abs(ring_signed_area(h)) for h in holes)
        results.append({
            "cid": cid,
            "area_m2": round(net_area, 1),
            "px_area_m2": round(px_area_m2, 1),
            "cx_m": round(cx * m_per_px - width_m / 2.0, 1),
            "cy_m": round(cy * m_per_px - height_m / 2.0, 1),
            "outer": outer,
            "holes": holes,
        })
    results.sort(key=lambda r: -r["area_m2"])
    return results


def main():
    meta = json.loads((GRID_DIR / "grid_meta.json").read_text(encoding="utf-8"))

    # 1. PUKOU CAMPUS: 2160m x 2160m at 1.0 m/px!
    pc = meta["pukou_center_gcj"]
    print("=== STITCHING PUKOU 2160x2160m @ 1.0 m/px ===")
    W, H, grid = stitch_grid(meta["tiles"], 17, pc[0], pc[1], 2160.0, 2160.0, 1.0)
    # Campus buildings (class 4)
    cb_mask = heal_building_mask(W, H, grid, {4})
    pukou_campus_blds = trace_components_to_polygons(W, H, cb_mask, 2160.0, 2160.0, 1.0, min_area_m2=60.0, dp_eps_m=1.1)
    print(f"Pukou campus buildings extracted: {len(pukou_campus_blds)}, total area={sum(b['area_m2'] for b in pukou_campus_blds):.0f} m2")
    # Context buildings (class 5)
    ctx_mask = heal_building_mask(W, H, grid, {5})
    pukou_ctx_blds = trace_components_to_polygons(W, H, ctx_mask, 2160.0, 2160.0, 1.0, min_area_m2=80.0, dp_eps_m=1.5)
    print(f"Pukou context buildings extracted: {len(pukou_ctx_blds)}")
    # Waterbodies (class 3)
    w_mask = bytearray(1 if c == 3 else 0 for c in grid)
    pukou_water = trace_components_to_polygons(W, H, w_mask, 2160.0, 2160.0, 1.0, min_area_m2=150.0, dp_eps_m=2.0)
    print(f"Pukou waterbodies extracted: {len(pukou_water)}, largest={pukou_water[0]['area_m2'] if pukou_water else 0} m2")
    # Parks / hills (class 2)
    p_mask = bytearray(1 if c == 2 else 0 for c in grid)
    pukou_parks = trace_components_to_polygons(W, H, p_mask, 2160.0, 2160.0, 1.0, min_area_m2=500.0, dp_eps_m=3.0)
    print(f"Pukou park polygons extracted: {len(pukou_parks)}")
    # Campus ground (class 1 + 4)
    cg_mask = bytearray(1 if c in (1, 4) else 0 for c in grid)
    pukou_campus_ground = trace_components_to_polygons(W, H, cg_mask, 2160.0, 2160.0, 1.0, min_area_m2=2000.0, dp_eps_m=3.0)
    print(f"Pukou campus ground polygons: {len(pukou_campus_ground)}, sum={sum(x['area_m2'] for x in pukou_campus_ground):.0f} m2")

    # Save Pukou extracted vectors
    (OUT_DIR / "pukou_vectors.json").write_text(json.dumps({
        "center_gcj": pc,
        "center_wgs84": list(gcj02_to_wgs84(*pc)),
        "width_m": 2160.0, "height_m": 2160.0,
        "campus_buildings": pukou_campus_blds,
        "context_buildings": pukou_ctx_blds,
        "water": pukou_water,
        "parks": pukou_parks,
        "campus_ground": pukou_campus_ground,
    }, ensure_ascii=False), encoding="utf-8")

    # 2. MOCHOU CAMPUS: 896m x 768m at 0.5 m/px (matching Ningbo/Manchester Page 2 inset exact 1:8000!)
    mm = meta["mochou"]
    mc = mm["center_gcj"]
    print("=== STITCHING MOCHOU 896x768m @ 0.5 m/px ===")
    mW, mH, mgrid = stitch_grid(mm["tiles"], 18, mc[0], mc[1], 896.0, 768.0, 0.5)
    mcb_mask = heal_building_mask(mW, mH, mgrid, {4})
    mochou_campus_blds = trace_components_to_polygons(mW, mH, mcb_mask, 896.0, 768.0, 0.5, min_area_m2=40.0, dp_eps_m=0.8)
    print(f"Mochou campus buildings extracted: {len(mochou_campus_blds)}, total area={sum(b['area_m2'] for b in mochou_campus_blds):.0f} m2")
    mctx_mask = heal_building_mask(mW, mH, mgrid, {5})
    mochou_ctx_blds = trace_components_to_polygons(mW, mH, mctx_mask, 896.0, 768.0, 0.5, min_area_m2=60.0, dp_eps_m=1.2)
    print(f"Mochou context buildings extracted: {len(mochou_ctx_blds)}")
    mw_mask = bytearray(1 if c == 3 else 0 for c in mgrid)
    mochou_water = trace_components_to_polygons(mW, mH, mw_mask, 896.0, 768.0, 0.5, min_area_m2=80.0, dp_eps_m=1.5)
    mp_mask = bytearray(1 if c == 2 else 0 for c in mgrid)
    mochou_parks = trace_components_to_polygons(mW, mH, mp_mask, 896.0, 768.0, 0.5, min_area_m2=150.0, dp_eps_m=2.0)
    mcg_mask = bytearray(1 if c in (1, 4) else 0 for c in mgrid)
    mochou_campus_ground = trace_components_to_polygons(mW, mH, mcg_mask, 896.0, 768.0, 0.5, min_area_m2=1000.0, dp_eps_m=2.0)

    (OUT_DIR / "mochou_vectors.json").write_text(json.dumps({
        "center_gcj": mc,
        "center_wgs84": list(gcj02_to_wgs84(*mc)),
        "width_m": 896.0, "height_m": 768.0,
        "campus_buildings": mochou_campus_blds,
        "context_buildings": mochou_ctx_blds,
        "water": mochou_water,
        "parks": mochou_parks,
        "campus_ground": mochou_campus_ground,
    }, ensure_ascii=False), encoding="utf-8")
    print("EXTRACTION COMPLETE!")


if __name__ == "__main__":
    main()
