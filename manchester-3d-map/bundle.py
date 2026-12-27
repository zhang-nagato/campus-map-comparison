#!/usr/bin/env python3
"""Bundle the University of Manchester 3D Interactive Campus Map into a single
zero-dependency offline HTML file (works directly via double-click or local HTTP).

Steps:
 1. Refresh the compact verified_98_specs payload embedded inside arch_engine.js
    (between /*__SPECS_BEGIN__*/ ... /*__SPECS_END__*/), so index.html works with
    zero extra fetch in file:// mode.
 2. Inline app.css, three.min.js, uom_3d_data.json, arch_engine.js,
    arch_landmarks_heritage.js, arch_landmarks_modern.js and app.js.
"""
import json
import os
import re
import shutil

WORK = "/Users/zhangqiyue/Desktop/room/manchester_3d_map"
THREE_SRC = "/Users/zhangqiyue/Desktop/room/campus21/three.min.js"
THREE_DST = os.path.join(WORK, "three.min.js")
SPECS_PATH = os.path.join(WORK, "verified_98_specs.json")
ENGINE_PATH = os.path.join(WORK, "arch_engine.js")

ARCH_SCRIPTS = [
    "arch_engine.js",
    "arch_landmarks_heritage.js",
    "arch_landmarks_modern.js",
]


def compact_specs():
    specs = json.load(open(SPECS_PATH, "r", encoding="utf-8"))
    out = {}
    for bid, s in specs.items():
        roof = s.get("roof", {}) or {}
        out[bid] = {
            "name": s.get("name", ""),
            "massing_type": s.get("massing_type", ""),
            "use_osm_parts": bool(s.get("use_osm_parts", False)),
            "facade": s.get("facade", {}) or {},
            "roof": {
                "shape": roof.get("shape", "flat_gravel_plant"),
                "roof_hex": roof.get("roof_hex", "#6E7277"),
                "has_penthouses": bool(roof.get("has_penthouses", False)),
                "has_skylights": bool(roof.get("has_skylights", False)),
                "has_green_roof": bool(roof.get("has_green_roof", False)),
            },
        }
    return out


def refresh_engine_specs():
    src = open(ENGINE_PATH, "r", encoding="utf-8").read()
    payload = json.dumps(compact_specs(), separators=(",", ":"), ensure_ascii=False)
    pat = re.compile(r"/\*__SPECS_BEGIN__\*/.*?/\*__SPECS_END__\*/", re.S)
    assert pat.search(src), "SPECS markers missing in arch_engine.js"
    new_src = pat.sub(lambda _m: "/*__SPECS_BEGIN__*/" + payload + "/*__SPECS_END__*/", src, count=1)
    if new_src != src:
        with open(ENGINE_PATH, "w", encoding="utf-8") as f:
            f.write(new_src)
    return len(payload)


def main():
    if not os.path.exists(THREE_DST):
        shutil.copy2(THREE_SRC, THREE_DST)

    spec_bytes = refresh_engine_specs()

    html = open(os.path.join(WORK, "index.html"), "r", encoding="utf-8").read()
    css = open(os.path.join(WORK, "app.css"), "r", encoding="utf-8").read()
    three_js = open(THREE_DST, "r", encoding="utf-8").read()
    data_json = open(os.path.join(WORK, "uom_3d_data.json"), "r", encoding="utf-8").read()
    app_js = open(os.path.join(WORK, "app.js"), "r", encoding="utf-8").read()

    arch_blobs = []
    for name in ARCH_SCRIPTS:
        p = os.path.join(WORK, name)
        if os.path.exists(p):
            arch_blobs.append((name, open(p, "r", encoding="utf-8").read()))
        else:
            print(f"WARNING: {name} missing — skipped (engine falls back to defaults)")

    css_tag = '<link rel="stylesheet" href="app.css" />'
    script_tag = (
        '<script src="three.min.js"></script>\n'
        '  <script src="arch_engine.js"></script>\n'
        '  <script src="arch_landmarks_heritage.js"></script>\n'
        '  <script src="arch_landmarks_modern.js"></script>\n'
        '  <script src="app.js"></script>'
    )
    assert css_tag in html, "Missing app.css link tag in index.html"
    assert script_tag in html, "Missing script tags in index.html"

    def safe(js):
        # Never allow a literal closing script tag inside inlined JS
        return js.replace("</script", "<\\/script")

    inline = [f"<script>\n{three_js}\n</script>",
              f"<script>window.__UOM_3D_DATA__={data_json};</script>"]
    for name, blob in arch_blobs:
        inline.append(f"<script>\n/* ---- {name} ---- */\n{safe(blob)}\n</script>")
    inline.append(f"<script>\n{safe(app_js)}\n</script>")

    bundled = html.replace(css_tag, f"<style>\n{css}\n</style>", 1)
    bundled = bundled.replace(script_tag, "\n".join(inline), 1)

    out_path = os.path.join(WORK, "曼彻斯特大学3D交互式校园地图.html")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(bundled)

    sz_mb = os.path.getsize(out_path) / (1024 * 1024)
    print(f"Embedded verified specs into arch_engine.js ({spec_bytes / 1024:.1f} KB)")
    print(f"Bundled standalone interactive 3D map -> {out_path} ({sz_mb:.2f} MB)")


if __name__ == "__main__":
    main()
