#!/usr/bin/env python3
"""Parse vector building polygons from uncompressed QDF PDFs of UMIST (~2004) and VUM (~2003-2004)."""
import json
import math
import re

WORK = "/Users/zhangqiyue/Desktop/room/manchester_merger_work"


def parse_pdf_paths(stream_text, color_mode="rg"):
    """Lightweight PDF vector path parser handling m, l, c, h, re, f, f*, B, B*, q, Q, cm, rg, scn."""
    # Tokenize numbers, strings, names, and operators
    tokens = re.findall(r"/[^\s\[\]()<>/{}%]+|\((?:\\.|[^\\()])*\)|\[[^\]]*\]|[^\s\[\]()<>/{}%]+", stream_text)
    stack = []
    ctm_stack = [(1, 0, 0, 1, 0, 0)]
    fill_color = None
    cur_path = []  # list of subpaths (list of (x,y))
    cur_sub = []
    results = []

    def apply_ctm(x, y):
        a, b, c, d, e, f = ctm_stack[-1]
        return (a * x + c * y + e, b * x + d * y + f)

    def mat_mul(m1, m2):
        a1, b1, c1, d1, e1, f1 = m1
        a2, b2, c2, d2, e2, f2 = m2
        return (
            a1 * a2 + b1 * c2,
            a1 * b2 + b1 * d2,
            c1 * a2 + d1 * c2,
            c1 * b2 + d1 * d2,
            e1 * a2 + f1 * c2 + e2,
            e1 * b2 + f1 * d2 + f2,
        )

    for tok in tokens:
        if tok == "q":
            ctm_stack.append(ctm_stack[-1])
            stack.clear()
        elif tok == "Q":
            if len(ctm_stack) > 1:
                ctm_stack.pop()
            stack.clear()
        elif tok == "cm":
            if len(stack) >= 6:
                vals = [float(x) for x in stack[-6:]]
                ctm_stack[-1] = mat_mul(tuple(vals), ctm_stack[-1])
            stack.clear()
        elif tok == "rg":
            if len(stack) >= 3:
                fill_color = tuple(round(float(x), 4) for x in stack[-3:])
            stack.clear()
        elif tok in ("scn", "sc"):
            nums = []
            for x in stack:
                try:
                    nums.append(round(float(x), 4))
                except ValueError:
                    pass
            if nums:
                fill_color = tuple(nums)
            stack.clear()
        elif tok == "g":
            if stack:
                try:
                    fill_color = (round(float(stack[-1]), 4),)
                except ValueError:
                    pass
            stack.clear()
        elif tok == "k":
            if len(stack) >= 4:
                fill_color = tuple(round(float(x), 4) for x in stack[-4:])
            stack.clear()
        elif tok == "m":
            if len(stack) >= 2:
                if cur_sub:
                    cur_path.append(cur_sub)
                x, y = float(stack[-2]), float(stack[-1])
                cur_sub = [apply_ctm(x, y)]
            stack.clear()
        elif tok == "l":
            if len(stack) >= 2:
                x, y = float(stack[-2]), float(stack[-1])
                cur_sub.append(apply_ctm(x, y))
            stack.clear()
        elif tok in ("c", "v", "y"):
            # Sample bezier endpoint (plus midpoint approximation for c)
            if tok == "c" and len(stack) >= 6 and cur_sub:
                x0, y0 = cur_sub[-1]
                x1, y1 = apply_ctm(float(stack[-6]), float(stack[-5]))
                x2, y2 = apply_ctm(float(stack[-4]), float(stack[-3]))
                x3, y3 = apply_ctm(float(stack[-2]), float(stack[-1]))
                for t in (0.25, 0.5, 0.75, 1.0):
                    mt = 1 - t
                    px = mt**3 * x0 + 3 * mt**2 * t * x1 + 3 * mt * t**2 * x2 + t**3 * x3
                    py = mt**3 * y0 + 3 * mt**2 * t * y1 + 3 * mt * t**2 * y2 + t**3 * y3
                    cur_sub.append((px, py))
            elif len(stack) >= 2:
                cur_sub.append(apply_ctm(float(stack[-2]), float(stack[-1])))
            stack.clear()
        elif tok == "re":
            if len(stack) >= 4:
                x, y, w, h = [float(v) for v in stack[-4:]]
                if cur_sub:
                    cur_path.append(cur_sub)
                cur_path.append([
                    apply_ctm(x, y), apply_ctm(x + w, y),
                    apply_ctm(x + w, y + h), apply_ctm(x, y + h),
                ])
                cur_sub = []
            stack.clear()
        elif tok == "h":
            if cur_sub:
                cur_path.append(cur_sub)
                cur_sub = []
            stack.clear()
        elif tok in ("f", "F", "f*", "B", "B*", "b", "b*"):
            if cur_sub:
                cur_path.append(cur_sub)
                cur_sub = []
            if cur_path:
                results.append({"color": fill_color, "op": tok, "subpaths": cur_path})
            cur_path = []
            stack.clear()
        elif tok in ("S", "s", "n", "W", "W*"):
            if tok in ("S", "s", "n"):
                cur_path = []
                cur_sub = []
            stack.clear()
        elif tok in ("BT", "ET", "Tf", "Td", "TD", "Tm", "Tj", "TJ", "RG", "G", "K", "w", "J", "j", "M", "d", "gs", "cs", "CS", "SCN", "SC", "Do", "BDC", "EMC", "BMC", "ri", "i", "Tz", "Tc", "Tw", "TL", "Tr", "Ts", "T*", "'", '"'):
            stack.clear()
        else:
            stack.append(tok)
    return results


def poly_area(pts):
    if len(pts) < 3:
        return 0.0
    s = 0.0
    n = len(pts)
    for i in range(n):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % n]
        s += x1 * y2 - x2 * y1
    return abs(s) * 0.5


def poly_bbox(subpaths):
    xs = [p[0] for sp in subpaths for p in sp]
    ys = [p[1] for sp in subpaths for p in sp]
    return (min(xs), min(ys), max(xs), max(ys))


def total_area(subpaths):
    # Largest ring minus inner rings (for courtyards)
    areas = sorted([poly_area(sp) for sp in subpaths], reverse=True)
    if not areas:
        return 0.0
    return areas[0] - sum(areas[1:]) if len(areas) > 1 and sum(areas[1:]) < areas[0] else sum(areas)


# 1. Extract UMIST navy-blue buildings
raw_u = open(f"{WORK}/pdf_qdf/umist_qdf.pdf", "rb").read()
u_streams = re.findall(rb"stream\r?\n(.*?)\r?\nendstream", raw_u, re.S)
u_txt = u_streams[0].decode("latin1", errors="ignore")
u_paths = parse_pdf_paths(u_txt)
u_navy = [p for p in u_paths if p["color"] == (0.0, 0.1647, 0.3686)]
print(f"UMIST total filled paths: {len(u_paths)}, navy buildings: {len(u_navy)}")
u_out = []
for idx, p in enumerate(u_navy):
    bb = poly_bbox(p["subpaths"])
    ar = total_area(p["subpaths"])
    cx, cy = (bb[0] + bb[2]) / 2, (bb[1] + bb[3]) / 2
    u_out.append({"idx": idx, "area_pt2": round(ar, 2), "cx": round(cx, 1), "cy": round(cy, 1),
                  "bbox": [round(v, 1) for v in bb], "n_rings": len(p["subpaths"]),
                  "subpaths": [[[round(x, 2), round(y, 2)] for x, y in sp] for sp in p["subpaths"]]})
    print(f"  U#{idx:02d}: cx={cx:6.1f} cy={cy:6.1f} w={bb[2]-bb[0]:5.1f} h={bb[3]-bb[1]:5.1f} rings={len(p['subpaths'])} area_pt2={ar:8.1f}")

# Also inspect UMIST scale bar (0 50 100 METRES) near bottom-left (x < 200, y < 100)
print("\nUMIST bottom-left scale bar candidates (x<200, y<100):")
for p in u_paths:
    bb = poly_bbox(p["subpaths"])
    if bb[0] < 200 and bb[1] < 80 and bb[2] - bb[0] > 20 and bb[3] - bb[1] < 15:
        print(f"  col={p['color']} bbox={[round(v,2) for v in bb]} w={bb[2]-bb[0]:.2f} h={bb[3]-bb[1]:.2f}")

json.dump(u_out, open(f"{WORK}/umist_pdf_polys.json", "w"), indent=1)

# 2. Extract Victoria University of Manchester sky-blue roof polygons (streams 1..8 = page 1)
raw_v = open(f"{WORK}/pdf_qdf/victoria_qdf.pdf", "rb").read()
v_streams = re.findall(rb"stream\r?\n(.*?)\r?\nendstream", raw_v, re.S)
v_p1 = "\n".join(s.decode("latin1", errors="ignore") for s in v_streams[1:9])
v_paths = parse_pdf_paths(v_p1)
from collections import Counter
print("\nVUM Page 1 top fill colors:", Counter(p["color"] for p in v_paths).most_common(15))
v_roof = [p for p in v_paths if p["color"] == (0.553, 0.847, 0.973)]
print(f"VUM sky-blue building roofs: {len(v_roof)}")
v_out = []
for idx, p in enumerate(v_roof):
    bb = poly_bbox(p["subpaths"])
    ar = total_area(p["subpaths"])
    cx, cy = (bb[0] + bb[2]) / 2, (bb[1] + bb[3]) / 2
    v_out.append({"idx": idx, "area_pt2": round(ar, 2), "cx": round(cx, 1), "cy": round(cy, 1),
                  "bbox": [round(v, 1) for v in bb], "n_rings": len(p["subpaths"]),
                  "subpaths": [[[round(x, 2), round(y, 2)] for x, y in sp] for sp in p["subpaths"]]})
    if ar > 30:
        print(f"  V#{idx:02d}: cx={cx:6.1f} cy={cy:6.1f} w={bb[2]-bb[0]:5.1f} h={bb[3]-bb[1]:5.1f} rings={len(p['subpaths'])} area_pt2={ar:8.1f}")
json.dump(v_out, open(f"{WORK}/vum_pdf_polys.json", "w"), indent=1)
