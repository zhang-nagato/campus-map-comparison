/* ==========================================================================
   University of Manchester 3D Map — Modern, Brutalist & Contemporary Landmarks
   Handcrafted photo-accurate multi-part 3D models registered on
   window.UOM_MODERN_MODELS using window.UOM_GEO (Zero Z-fighting, real WWR).
   ========================================================================== */
(function () {
  'use strict';

  const REG = (window.UOM_MODERN_MODELS = window.UOM_MODERN_MODELS || {});

  // --------------------------------------------------------------------------
  // Shared Orientation-Safe Local Frame & Zero-Z-Fighting Geometry Helpers
  // --------------------------------------------------------------------------
  function makeFrame(G, ob) {
    const o = G.localToWorld(ob.cx, ob.cz, ob.angDeg, 0, 0, 0);
    const px = G.localToWorld(ob.cx, ob.cz, ob.angDeg, 1, 0, 0);
    const pz = G.localToWorld(ob.cx, ob.cz, ob.angDeg, 0, 0, 1);
    const ux = px[0] - o[0];
    const uz = px[2] - o[2];
    const vx = pz[0] - o[0];
    const vz = pz[2] - o[2];
    return {
      cx: ob.cx,
      cz: ob.cz,
      w: ob.w,
      d: ob.d,
      ang: ob.angDeg,
      ux,
      uz,
      vx,
      vz,
      pt(lx, lz) {
        return [ob.cx + lx * ux + lz * vx, ob.cz + lx * uz + lz * vz];
      },
      pt3(lx, y, lz) {
        return [ob.cx + lx * ux + lz * vx, y, ob.cz + lx * uz + lz * vz];
      },
      toLocal(wx, wz) {
        const dx = wx - ob.cx;
        const dz = wz - ob.cz;
        return [dx * ux + dz * uz, dx * vx + dz * vz];
      },
      // Returns { axis: 'x'|'z', sign: +1|-1 } pointing closest to world vector (dx, dz)
      dirAxis(dx, dz) {
        const len = Math.hypot(dx, dz) || 1;
        const nx = dx / len;
        const nz = dz / len;
        const dotX = ux * nx + uz * nz;
        const dotZ = vx * nx + vz * nz;
        if (Math.abs(dotX) >= Math.abs(dotZ)) {
          return { axis: 'x', sign: dotX >= 0 ? 1 : -1 };
        }
        return { axis: 'z', sign: dotZ >= 0 ? 1 : -1 };
      },
      // Return sign (+1/-1) along local X pointing closest to world vector (dx, dz)
      signX(dx, dz) {
        return ux * dx + uz * dz >= 0 ? 1 : -1;
      },
      // Return sign (+1/-1) along local Z pointing closest to world vector (dx, dz)
      signZ(dx, dz) {
        return vx * dx + vz * dz >= 0 ? 1 : -1;
      },
      box(bk, lx, lz, bw, bd, y0, y1, opts) {
        if (bw <= 0.05 || bd <= 0.05 || y1 <= y0 + 0.01) return;
        const p = this.pt(lx, lz);
        G.addBox(bk, p[0], p[1], bw, bd, y0, y1, ob.angDeg, opts || {});
      },
      cyl(bk, lx, lz, r, y0, y1, segs, opts) {
        if (r <= 0.02 || y1 <= y0 + 0.01) return;
        const p = this.pt(lx, lz);
        G.addCylinder(bk, p[0], p[1], r, y0, y1, segs || 16, opts || {});
      },
      slopedBox(bk, lx, lz, bw, bd, y0, fnH, opts) {
        const p = this.pt(lx, lz);
        const h4 = [fnH(-1, -1), fnH(1, -1), fnH(1, 1), fnH(-1, 1)];
        G.addSlopedBox(bk, p[0], p[1], bw, bd, y0, h4, ob.angDeg, opts || {});
      },
      pergola(bk, lx, lz, bw, bd, yBase, h, colsX, colsZ, beamSize, slot) {
        const p = this.pt(lx, lz);
        G.addPergolaFrame(bk, p[0], p[1], bw, bd, yBase, h, ob.angDeg, colsX, colsZ, beamSize, slot);
      },
      colonnade(bk, lx0, lz0, lx1, lz1, y0, y1, count, radius, slot, opts) {
        const a = this.pt(lx0, lz0);
        const b = this.pt(lx1, lz1);
        G.addColonnade(bk, a[0], a[1], b[0], b[1], y0, y1, count, radius, slot, opts || {});
      },
    };
  }

  // Push quad with guaranteed outward normal alignment against reference vector (nx, ny, nz)
  function pushQuadOut(bk, G, slot, a, b, c, d, nx, ny, nz, uvA, uvB, uvC, uvD) {
    const abx = b[0] - a[0], aby = b[1] - a[1], abz = b[2] - a[2];
    const acx = c[0] - a[0], acy = c[1] - a[1], acz = c[2] - a[2];
    const cx = aby * acz - abz * acy;
    const cy = abz * acx - abx * acz;
    const cz = abx * acy - aby * acx;
    if (cx * nx + cy * ny + cz * nz >= 0) {
      G.pushQuad(bk, slot, a, b, c, d, uvA, uvB, uvC, uvD);
    } else {
      G.pushQuad(bk, slot, a, d, c, b, uvA, uvD, uvC, uvB);
    }
  }

  function pushTriOut(bk, G, slot, a, b, c, nx, ny, nz) {
    const abx = b[0] - a[0], aby = b[1] - a[1], abz = b[2] - a[2];
    const acx = c[0] - a[0], acy = c[1] - a[1], acz = c[2] - a[2];
    const cx = aby * acz - abz * acy;
    const cy = abz * acx - abx * acz;
    const cz = abx * acy - aby * acx;
    if (cx * nx + cy * ny + cz * nz >= 0) {
      G.pushTri(bk, slot, a, b, c);
    } else {
      G.pushTri(bk, slot, a, c, b);
    }
  }

  // True 3D sloped/angled cylindrical strut between any two world 3D points p0, p1
  function addStrut3D(bk, G, slot, p0, p1, radius, segs) {
    const n = segs || 8;
    const dx = p1[0] - p0[0], dy = p1[1] - p0[1], dz = p1[2] - p0[2];
    const L = Math.hypot(dx, dy, dz);
    if (L < 0.05) return;
    const ax = dx / L, ay = dy / L, az = dz / L;
    // Choose helper up vector not parallel to axis
    const hx = Math.abs(ay) > 0.9 ? 1 : 0;
    const hy = Math.abs(ay) > 0.9 ? 0 : 1;
    const hz = 0;
    // u = normalize(h x a)
    let ux = hy * az - hz * ay;
    let uy = hz * ax - hx * az;
    let uz = hx * ay - hy * ax;
    const ul = Math.hypot(ux, uy, uz) || 1;
    ux /= ul; uy /= ul; uz /= ul;
    // v = a x u
    const vx = ay * uz - az * uy;
    const vy = az * ux - ax * uz;
    const vz = ax * uy - ay * ux;
    const r0 = [], r1 = [];
    for (let i = 0; i < n; i++) {
      const th = (i / n) * Math.PI * 2;
      const c = Math.cos(th) * radius;
      const s = Math.sin(th) * radius;
      const ox = ux * c + vx * s;
      const oy = uy * c + vy * s;
      const oz = uz * c + vz * s;
      r0.push([p0[0] + ox, p0[1] + oy, p0[2] + oz]);
      r1.push([p1[0] + ox, p1[1] + oy, p1[2] + oz]);
    }
    for (let i = 0; i < n; i++) {
      const j = (i + 1) % n;
      const mx = (r0[i][0] + r0[j][0]) * 0.5 - p0[0];
      const my = (r0[i][1] + r0[j][1]) * 0.5 - p0[1];
      const mz = (r0[i][2] + r0[j][2]) * 0.5 - p0[2];
      pushQuadOut(bk, G, slot, r0[i], r0[j], r1[j], r1[i], mx, my, mz);
    }
  }

  // Place projecting 3D vertical fins cleanly proud of a local Z-side or X-side wall
  // Never coplanar: inner face embeds 0.08m inside wall, outer face protrudes +depth
  function addWallFinsX(bk, F, lzWall, outSignZ, xStart, xEnd, y0, y1, count, depth, thick, slots, capTop) {
    if (count < 1 || y1 <= y0 + 0.1) return;
    const arr = Array.isArray(slots) ? slots : [slots];
    const embed = 0.08;
    const totalD = depth + embed;
    const cz = lzWall + outSignZ * (depth - embed) * 0.5;
    for (let i = 0; i < count; i++) {
      const t = count === 1 ? 0.5 : i / (count - 1);
      const lx = xStart + (xEnd - xStart) * t;
      const s = arr[i % arr.length];
      F.box(bk, lx, cz, thick, totalD, y0, y1, {
        wallSlot: s,
        roofSlot: s,
        skipRoof: capTop === false,
        capBottom: true,
      });
    }
  }

  function addWallFinsZ(bk, F, lxWall, outSignX, zStart, zEnd, y0, y1, count, depth, thick, slots, capTop) {
    if (count < 1 || y1 <= y0 + 0.1) return;
    const arr = Array.isArray(slots) ? slots : [slots];
    const embed = 0.08;
    const totalW = depth + embed;
    const cx = lxWall + outSignX * (depth - embed) * 0.5;
    for (let i = 0; i < count; i++) {
      const t = count === 1 ? 0.5 : i / (count - 1);
      const lz = zStart + (zEnd - zStart) * t;
      const s = arr[i % arr.length];
      F.box(bk, cx, lz, totalW, thick, y0, y1, {
        wallSlot: s,
        roofSlot: s,
        skipRoof: capTop === false,
        capBottom: true,
      });
    }
  }

  // Place projecting vertical fins along every edge of an arbitrary polygon ring
  function addRingFins(bk, G, ring, y0, y1, spacing, depth, thick, slot, minEdgeLen) {
    if (!ring || ring.length < 3) return;
    const ccw = G.ensureCCW(ring);
    const minL = minEdgeLen || 5.0;
    for (let i = 0; i < ccw.length; i++) {
      const a = ccw[i];
      const b = ccw[(i + 1) % ccw.length];
      const dx = b[0] - a[0];
      const dz = b[1] - a[1];
      const L = Math.hypot(dx, dz);
      if (L < minL) continue;
      // For CCW ring in (x, z) where +X East, +Z South: check outward normal via centroid test
      const tx = dx / L, tz = dz / L;
      let nx = tz, nz = -tx;
      const mx = (a[0] + b[0]) * 0.5, mz = (a[1] + b[1]) * 0.5;
      if (G.pointInRing(mx + nx * 0.4, mz + nz * 0.4, ccw)) {
        nx = -nx; nz = -nz;
      }
      const angDeg = Math.atan2(dz, dx) * (180 / Math.PI);
      const count = Math.max(2, Math.floor((L - 1.4) / spacing));
      const embed = 0.08;
      const shift = (depth - embed) * 0.5;
      for (let k = 0; k < count; k++) {
        const t = (k + 0.5) / count;
        const px = a[0] + dx * t + nx * shift;
        const pz = a[1] + dz * t + nz * shift;
        G.addBox(bk, px, pz, thick, depth + embed, y0, y1, angDeg, {
          wallSlot: slot,
          roofSlot: slot,
          capBottom: true,
        });
      }
    }
  }

  // Place perimeter colonnade along every long edge of a ring, inset cleanly from outer edge
  function addRingColonnade(bk, G, ring, y0, y1, spacing, radius, insetDist, slot, minEdgeLen) {
    const insetR = G.insetPolygon(ring, insetDist);
    if (!insetR || insetR.length < 3) return;
    const minL = minEdgeLen || 6.0;
    for (let i = 0; i < insetR.length; i++) {
      const a = insetR[i];
      const b = insetR[(i + 1) % insetR.length];
      const L = Math.hypot(b[0] - a[0], b[1] - a[1]);
      if (L < minL) continue;
      const count = Math.max(2, Math.round(L / spacing));
      G.addColonnade(bk, a[0], a[1], b[0], b[1], y0, y1, count, radius, slot, {
        segs: 8,
        insetEnd: 1.0,
      });
    }
  }

  // Safe polygon inset fallback
  function safeInset(G, ring, dist) {
    const r = G.insetPolygon(ring, dist);
    if (r && r.length >= 3 && Math.abs(G.polygonArea(r)) > 6) return r;
    return ring;
  }

  // Helper to get main outer ring & OBB
  function mainOBB(G, b) {
    const r = b.outers && b.outers[0];
    return G.orientedFootprintBox(r);
  }

  // ==========================================================================
  // 1. M43 — ALAN GILBERT LEARNING COMMONS (AGLC-3.jpg Photo-Verified!)
  // ==========================================================================
  // ZERO gold diagrid! ZERO oversized roof lid!
  // Ground 0->4.8m: recessed (-1.4m) dark-framed clear glass + grey cylindrical columns.
  // Upper 2-storey cantilevered box (4.8->15.2m raking UP to ~18.5m at 90° Oxford Rd /
  // Burlington St prow): crisp pale-silver brushed aluminium frame (#C8CDD2), 3x4 bays
  // unobstructed clear wraparound corner glass at prow, vibrant rainbow 3D vertical
  // glass fins along street flanks, 3 horizontal silver brise-soleil shelves on
  // Burlington St, and slightly taller dark-grey glazed rear core (~20.5m) at back-left.
  REG['M43'] = function (b, spec, G) {
    const bk = G.createBuckets();
    const ob = mainOBB(G, b);
    const F = makeFrame(G, ob);

    // Custom photo-accurate materials
    const mSilver = G.addCustomMaterial(bk, {
      color: '#C8CDD2',
      kind: 'metal',
      roughness: 0.30,
      metalness: 0.48,
    });
    const mSilverBright = G.addCustomMaterial(bk, {
      color: '#D8DDE3',
      kind: 'metal',
      roughness: 0.25,
      metalness: 0.52,
    });
    const mGlass = G.addCustomMaterial(bk, {
      color: '#4F7189',
      kind: 'glass',
      roughness: 0.14,
      metalness: 0.25,
      nightGlow: 0.65,
    });
    const mFrame = G.addCustomMaterial(bk, {
      color: '#252B33',
      kind: 'dark_steel',
      roughness: 0.42,
      metalness: 0.40,
    });
    const mCol = G.addCustomMaterial(bk, {
      color: '#8E959D',
      kind: 'metal',
      roughness: 0.38,
      metalness: 0.38,
    });
    const mDarkRoof = G.addCustomMaterial(bk, {
      color: '#485059',
      kind: 'solid',
      roughness: 0.85,
      metalness: 0.05,
    });
    const mRearCore = G.addCustomMaterial(bk, {
      color: '#3D444E',
      kind: 'windowed',
      wwr: 0.56,
      bay_width_m: 3.8,
      window_style: 'curtain_wall_mullions',
      glass_hex: '#4C6C84',
      mullion_hex: '#22272F',
      nightGlow: 0.48,
    });

    // Vibrant rainbow vertical translucent glass fins (AGLC-3.jpg!)
    const rainbowHexes = ['#c026d3', '#dc2626', '#ea580c', '#eab308', '#0d9488', '#7e22ce'];
    const rainbowSlots = rainbowHexes.map((hex) =>
      G.addCustomMaterial(bk, {
        color: hex,
        kind: 'colored_fin',
        roughness: 0.18,
        metalness: 0.12,
        nightGlow: 0.32,
      })
    );

    // Identify exact real-world Oxford Rd (ENE) & Burlington St (NNW) axes
    // M43 OBB is ~58.8m (w, ENE-WSW along Burlington St) x ~32.2m (d, NNW-SSE along Oxford Rd)
    const sOx = F.signX(0.89, -0.45); // +1/-1 along local X facing Oxford Rd (ENE)
    const sBu = F.signZ(-0.45, -0.89); // +1/-1 along local Z facing Burlington St (NNW)
    const W = ob.w;
    const D = ob.d;
    const hw = W * 0.5;
    const hd = D * 0.5;

    // 1) Ground Floor (0 -> 4.8m): Recessed (-1.45m inset) clear curtain-wall glass
    const gW = W - 2.9;
    const gD = D - 2.9;
    F.box(bk, 0, 0, gW, gD, 0.0, 4.82, {
      wallSlot: mGlass,
      roofSlot: mFrame,
      skipRoof: true,
    });
    // Crisp dark ground-floor window mullions + mid horizontal transom
    F.box(bk, 0, 0, gW + 0.14, gD + 0.14, 0.0, 0.38, {
      wallSlot: mFrame,
      roofSlot: mFrame,
      skipRoof: true,
    });
    F.box(bk, 0, 0, gW + 0.12, gD + 0.12, 2.55, 2.75, {
      wallSlot: mFrame,
      roofSlot: mFrame,
      skipRoof: true,
    });
    addWallFinsX(bk, F, sBu * (gD * 0.5), sBu, -gW * 0.47, gW * 0.47, 0.35, 4.8, 16, 0.12, 0.12, mFrame, false);
    addWallFinsX(bk, F, -sBu * (gD * 0.5), -sBu, -gW * 0.47, gW * 0.47, 0.35, 4.8, 14, 0.12, 0.12, mFrame, false);
    addWallFinsZ(bk, F, sOx * (gW * 0.5), sOx, -gD * 0.46, gD * 0.46, 0.35, 4.8, 9, 0.12, 0.12, mFrame, false);
    addWallFinsZ(bk, F, -sOx * (gW * 0.5), -sOx, -gD * 0.46, gD * 0.46, 0.35, 4.8, 8, 0.12, 0.12, mFrame, false);

    // Grey cylindrical perimeter columns visible under the cantilevered overhang
    const colX = hw - 0.65;
    const colZ = hd - 0.65;
    F.colonnade(bk, -colX, sBu * colZ, colX, sBu * colZ, 0.0, 4.82, 10, 0.28, mCol, { segs: 10, insetEnd: 0.4 });
    F.colonnade(bk, -colX, -sBu * colZ, colX, -sBu * colZ, 0.0, 4.82, 8, 0.28, mCol, { segs: 10, insetEnd: 0.4 });
    F.colonnade(bk, sOx * colX, -colZ + 3.0, sOx * colX, colZ - 3.0, 0.0, 4.82, 5, 0.28, mCol, { segs: 10, insetEnd: 0.2 });

    // 2) Cantilevered Lower Silver Aluminium Soffit & Spandrel Band (4.78 -> 5.85m)
    F.box(bk, 0, 0, W, D, 4.78, 5.85, {
      wallSlot: mSilver,
      roofSlot: mSilver,
      capBottom: true,
    });

    // Helper for the smooth raked roofline sloping UP to sharp 90° Oxford Rd x Burlington St prow!
    // Prow is at (lx = sOx * hw, lz = sBu * hd) -> y = 18.6m
    // Slopes smoothly down to ~15.0m at rear-west corner (-sOx * hw, -sBu * hd)
    function rakeY(lx, lz) {
      const tx = (lx * sOx + hw) / W; // 0 at rear-west -> 1 at Oxford Rd
      const tz = (lz * sBu + hd) / D; // 0 at south -> 1 at Burlington St
      return 14.8 + 2.45 * tx + 1.35 * tz; // 14.8 .. 18.6m cleanly planar!
    }

    // 3) Upper 2-Storey Glazed Core (5.85m -> rakeY - 1.15m) inset cleanly by 0.28m
    //    Unobstructed 3x4 bays clear wraparound glass at the (sOx, sBu) sharp corner prow!
    const uW = W - 0.56;
    const uD = D - 0.56;
    F.slopedBox(bk, 0, 0, uW, uD, 5.85, (sx, sz) => rakeY(sx * uW * 0.5, sz * uD * 0.5) - 1.12, {
      wallSlot: mGlass,
      roofSlot: mDarkRoof,
      skipRoof: true,
    });

    // Subtle interior horizontal floor-plate bands visible behind glass (recessed +0.08m proud of glass)
    const floorBands = [9.5, 13.1];
    for (const fy of floorBands) {
      F.box(bk, 0, 0, uW + 0.14, uD + 0.14, fy, fy + 0.28, {
        wallSlot: mFrame,
        roofSlot: mFrame,
        skipRoof: true,
      });
    }

    // Fine dark mullions across the 3x4 unobstructed clear wraparound 90° corner prow glass!
    // Prow clear zone: ~14m along Burlington St (sBu) and ~11.5m along Oxford Rd (sOx)
    const prowBuStart = sOx * (hw - 14.2);
    const prowBuEnd = sOx * (hw - 0.5);
    const prowOxStart = sBu * (hd - 11.5);
    const prowOxEnd = sBu * (hd - 0.5);
    // 4 bays along Burlington St corner glass
    for (let i = 0; i <= 4; i++) {
      const lx = prowBuStart + (prowBuEnd - prowBuStart) * (i / 4);
      const yTop = rakeY(lx, sBu * hd) - 1.15;
      F.box(bk, lx, sBu * (uD * 0.5 + 0.06), 0.14, 0.22, 5.85, yTop, {
        wallSlot: mFrame,
        roofSlot: mFrame,
        skipRoof: true,
      });
    }
    // 3 bays along Oxford Rd corner glass
    for (let i = 0; i <= 3; i++) {
      const lz = prowOxStart + (prowOxEnd - prowOxStart) * (i / 3);
      const yTop = rakeY(sOx * hw, lz) - 1.15;
      F.box(bk, sOx * (uW * 0.5 + 0.06), lz, 0.22, 0.14, 5.85, yTop, {
        wallSlot: mFrame,
        roofSlot: mFrame,
        skipRoof: true,
      });
    }
    // Crisp dark vertical corner post at exact 90° prow
    const yProw = rakeY(sOx * hw, sBu * hd);
    F.box(bk, sOx * (uW * 0.5 + 0.06), sBu * (uD * 0.5 + 0.06), 0.28, 0.28, 5.85, yProw - 1.1, {
      wallSlot: mFrame,
      roofSlot: mFrame,
      skipRoof: true,
    });

    // 4) Crisp Pale-Silver Brushed Aluminium Upper Raked Fascia & Roof Shell
    //    Starts cleanly at rakeY - 1.25m up to rakeY (proud by +0.28m over glass, ZERO Z-fighting!)
    //    Build the raked outer silver fascia rim + dark recessed roof membrane inside
    const fasciaBotFn = (sx, sz) => rakeY(sx * hw, sz * hd) - 1.32;
    const fasciaTopFn = (sx, sz) => rakeY(sx * hw, sz * hd);
    // Build the 4 sloped fascia perimeter walls explicitly via outward-verified quads so the bottom
    // overhang soffit and raked top rim are razor crisp!
    const corners2D = [
      [-hw, -hd],
      [hw, -hd],
      [hw, hd],
      [-hw, hd],
    ];
    for (let i = 0; i < 4; i++) {
      const c0 = corners2D[i];
      const c1 = corners2D[(i + 1) % 4];
      const y0b = rakeY(c0[0], c0[1]) - 1.32;
      const y0t = rakeY(c0[0], c0[1]);
      const y1b = rakeY(c1[0], c1[1]) - 1.32;
      const y1t = rakeY(c1[0], c1[1]);
      const p0b = F.pt3(c0[0], y0b, c0[1]);
      const p0t = F.pt3(c0[0], y0t, c0[1]);
      const p1b = F.pt3(c1[0], y1b, c1[1]);
      const p1t = F.pt3(c1[0], y1t, c1[1]);
      const mx = (c0[0] + c1[0]) * 0.5;
      const mz = (c0[1] + c1[1]) * 0.5;
      const outW = F.pt(mx * 1.1, mz * 1.1);
      const midW = F.pt(mx, mz);
      pushQuadOut(bk, G, mSilverBright, p0b, p1b, p1t, p0t, outW[0] - midW[0], 0, outW[1] - midW[1]);
      // Underside silver soffit lip closing gap to glass
      const i0 = [c0[0] * (uW / W), c0[1] * (uD / D)];
      const i1 = [c1[0] * (uW / W), c1[1] * (uD / D)];
      const q0 = F.pt3(i0[0], y0b, i0[1]);
      const q1 = F.pt3(i1[0], y1b, i1[1]);
      pushQuadOut(bk, G, mSilver, p0b, q0, q1, p1b, 0, -1, 0);
    }
    // Crisp dark charcoal raked membrane roof cap sitting cleanly at top (0.08m inset coping border!)
    const r0 = F.pt3(-hw, fasciaTopFn(-1, -1), -hd);
    const r1 = F.pt3(hw, fasciaTopFn(1, -1), -hd);
    const r2 = F.pt3(hw, fasciaTopFn(1, 1), hd);
    const r3 = F.pt3(-hw, fasciaTopFn(-1, 1), hd);
    pushQuadOut(bk, G, mDarkRoof, r0, r1, r2, r3, 0, 1, 0);

    // 5) Solid Vertical Pale-Silver Brushed Aluminium End Piers framing the glazed bands!
    //    West end of Burlington St facade, South end of Oxford Rd facade, and solid west return
    const endPierW = 4.6;
    // Far-west Burlington St solid silver pier
    const lxWestPier = -sOx * (hw - endPierW * 0.5);
    const yWestBu = rakeY(lxWestPier, sBu * hd) - 1.28;
    F.box(bk, lxWestPier, sBu * (hd - 0.35), endPierW, 0.72, 5.82, yWestBu, {
      wallSlot: mSilver,
      roofSlot: mSilver,
      skipRoof: true,
    });
    // Far-south Oxford Rd solid silver pier
    const lzSouthPier = -sBu * (hd - 3.2);
    const ySouthOx = rakeY(sOx * hw, lzSouthPier) - 1.28;
    F.box(bk, sOx * (hw - 0.35), lzSouthPier, 0.72, 6.4, 5.82, ySouthOx, {
      wallSlot: mSilver,
      roofSlot: mSilver,
      skipRoof: true,
    });
    // Solid silver cladding framing the south-west service flank
    const ySwMid = rakeY(-sOx * (hw - 6.0), -sBu * hd) - 1.28;
    F.box(bk, -sOx * (hw - 7.0), -sBu * (hd - 0.35), 14.0, 0.72, 5.82, ySwMid, {
      wallSlot: mSilver,
      roofSlot: mSilver,
      skipRoof: true,
    });

    // 6) VIBRANT RAINBOW MULTI-COLORED PROJECTING 3D VERTICAL GLASS FINS!
    //    Burlington St flank: from west pier up to the clear 3x4 corner prow glass
    const buFinX0 = -sOx * (hw - endPierW - 1.2);
    const buFinX1 = sOx * (hw - 15.2);
    const buFinCount = 15;
    for (let i = 0; i < buFinCount; i++) {
      const t = i / (buFinCount - 1);
      const lx = buFinX0 + (buFinX1 - buFinX0) * t;
      const yTop = rakeY(lx, sBu * hd) - 1.32;
      const slot = rainbowSlots[i % rainbowSlots.length];
      F.box(bk, lx, sBu * (hd + 0.32), 0.14, 0.92, 5.88, yTop, {
        wallSlot: slot,
        roofSlot: slot,
        capBottom: true,
      });
    }
    //    Oxford Rd flank: from south pier up to the clear 3x4 corner prow glass
    const oxFinZ0 = -sBu * (hd - 6.8);
    const oxFinZ1 = sBu * (hd - 12.2);
    const oxFinCount = 8;
    for (let i = 0; i < oxFinCount; i++) {
      const t = i / (oxFinCount - 1);
      const lz = oxFinZ0 + (oxFinZ1 - oxFinZ0) * t;
      const yTop = rakeY(sOx * hw, lz) - 1.32;
      const slot = rainbowSlots[(i + 2) % rainbowSlots.length];
      F.box(bk, sOx * (hw + 0.32), lz, 0.92, 0.14, 5.88, yTop, {
        wallSlot: slot,
        roofSlot: slot,
        capBottom: true,
      });
    }
    //    South flank accent rainbow fins
    const soFinX0 = -sOx * (hw - 16.0);
    const soFinX1 = sOx * (hw - 5.5);
    for (let i = 0; i < 10; i++) {
      const t = i / 9;
      const lx = soFinX0 + (soFinX1 - soFinX0) * t;
      const yTop = rakeY(lx, -sBu * hd) - 1.32;
      const slot = rainbowSlots[(i + 4) % rainbowSlots.length];
      F.box(bk, lx, -sBu * (hd + 0.28), 0.14, 0.80, 5.88, yTop, {
        wallSlot: slot,
        roofSlot: slot,
        capBottom: true,
      });
    }

    // 7) 3 Projecting Horizontal Silver Aluminium Brise-Soleil Shelves along Burlington St!
    const briseW = Math.abs(buFinX1 - buFinX0) + 1.4;
    const briseCx = (buFinX0 + buFinX1) * 0.5;
    const briseHeights = [8.6, 11.4, 13.8];
    for (const by of briseHeights) {
      F.box(bk, briseCx, sBu * (hd + 0.52), briseW, 1.18, by, by + 0.18, {
        wallSlot: mSilverBright,
        roofSlot: mSilverBright,
        capBottom: true,
      });
    }

    // 8) Slightly Taller Dark-Grey Glazed Rear Core (~20.5m) at back-left (-sOx, -sBu)
    const coreW = W * 0.30;
    const coreD = D * 0.56;
    const coreLx = -sOx * (hw - coreW * 0.5 - 2.6);
    const coreLz = -sBu * (hd - coreD * 0.5 - 2.4);
    const coreBaseY = rakeY(coreLx, coreLz) - 0.5;
    F.box(bk, coreLx, coreLz, coreW, coreD, coreBaseY, 20.4, {
      wallSlot: mRearCore,
      roofSlot: mDarkRoof,
    });
    // Crisp dark steel coping rim around rear core
    F.box(bk, coreLx, coreLz, coreW + 0.28, coreD + 0.28, 20.25, 20.62, {
      wallSlot: mFrame,
      roofSlot: mDarkRoof,
      capBottom: true,
    });

    // Slim central glazed skylight strip on the raked roof
    const skyY = rakeY(sOx * 3.0, 0) + 0.05;
    F.box(bk, sOx * 3.0, 0, 14.0, 4.2, skyY - 0.4, skyY + 0.75, {
      wallSlot: mFrame,
      roofSlot: mGlass,
    });

    return { geo: G.finalizeBuckets(bk), topY: 20.7 };
  };

  // ==========================================================================
  // 2. M18 — UNIVERSITY PLACE ("THE TIN CAN") — Photo-Verified #22!
  // ==========================================================================
  // 1F Circular Glazed Plinth (0->5.2m): 100% clear dark-framed curtain-wall glass.
  // Upper Brushed Silver-Grey Ribbed Zinc Drum (5.2->25.5m): COMPLETELY SOLID &
  // WINDOWLESS (0% windows) with horizontal seam bands & flush circular parapet,
  // interlocked behind with taller warm buff/terracotta-brick rectilinear wings!
  REG['M18'] = function (b, spec, G) {
    const bk = G.createBuckets();
    const parts = b.osm_parts || [];

    const mZincDrum = G.addCustomMaterial(bk, {
      color: '#B6BEC6',
      color2: '#9BA4AD',
      kind: 'ribbed_metal',
      roughness: 0.30,
      metalness: 0.56,
    });
    const mZincSeam = G.addCustomMaterial(bk, {
      color: '#88919B',
      kind: 'metal',
      roughness: 0.35,
      metalness: 0.55,
    });
    const mDrumRoof = G.addCustomMaterial(bk, {
      color: '#9BA3AB',
      kind: 'metal',
      roughness: 0.55,
      metalness: 0.28,
    });
    const mPlinthGlass = G.addCustomMaterial(bk, {
      color: '#3F5E74',
      kind: 'glass',
      roughness: 0.14,
      metalness: 0.25,
      nightGlow: 0.65,
    });
    const mDarkFrame = G.addCustomMaterial(bk, {
      color: '#2B3138',
      kind: 'dark_steel',
      roughness: 0.42,
      metalness: 0.42,
    });
    const mTerracotta = G.addCustomMaterial(bk, {
      color: '#D29268',
      color2: '#BD7D55',
      kind: 'windowed',
      wwr: 0.34,
      bay_width_m: 4.8,
      window_style: 'sparse_punched_rect',
      glass_hex: '#314756',
      mullion_hex: '#464D55',
      trim_hex: '#DFC5AC',
      nightGlow: 0.42,
    });
    const mTerracottaSolid = G.addCustomMaterial(bk, {
      color: '#CE8E64',
      color2: '#B87850',
      kind: 'brick',
      roughness: 0.82,
    });
    const mRearRoof = G.addCustomMaterial(bk, {
      color: '#7E848A',
      kind: 'solid',
      roughness: 0.85,
    });

    // Identify OSM circular drum (colour==='grey' or 20+ vertices) & rectilinear rear wings
    let drumPart = null;
    const rearParts = [];
    for (const pt of parts) {
      if ((pt.area || 0) < 20) continue; // skip tiny 2m2 OSM pillar artifact
      if (pt.colour === 'grey' || (pt.r && pt.r.length >= 18)) {
        drumPart = pt;
      } else {
        rearParts.push(pt);
      }
    }

    // 1) Front Brushed Silver-Grey Ribbed Zinc Drum ("The Tin Can")
    const obOuter = mainOBB(G, b);
    let dCx = obOuter.cx - 20.7;
    let dCz = obOuter.cz + 16.2;
    let dR = 18.4;
    if (drumPart && drumPart.r && drumPart.r.length >= 8) {
      const c = G.polygonCentroid(drumPart.r);
      dCx = c[0];
      dCz = c[1];
      let rSum = 0;
      for (const p of drumPart.r) rSum += Math.hypot(p[0] - dCx, p[1] - dCz);
      dR = Math.max(16.0, Math.min(19.5, rSum / drumPart.r.length));
    }

    // 1F 100% Clear Glazed Circular Plinth (0 -> 5.2m) recessed cleanly under the drum
    const rGlass = dR - 0.75;
    G.addCylinder(bk, dCx, dCz, rGlass, 0.0, 5.22, 36, {
      wallSlot: mPlinthGlass,
      roofSlot: mDarkFrame,
      skipRoof: true,
    });
    // Dark base kerb & mullion columns around 1F circular plinth
    G.addCylinder(bk, dCx, dCz, rGlass + 0.14, 0.0, 0.35, 36, {
      wallSlot: mDarkFrame,
      roofSlot: mDarkFrame,
      skipRoof: true,
    });
    G.addCylinder(bk, dCx, dCz, rGlass + 0.10, 2.75, 2.95, 36, {
      wallSlot: mDarkFrame,
      roofSlot: mDarkFrame,
      skipRoof: true,
    });
    const mullCount = 24;
    for (let i = 0; i < mullCount; i++) {
      const a = (i / mullCount) * Math.PI * 2;
      const mx = dCx + Math.cos(a) * (rGlass + 0.12);
      const mz = dCz + Math.sin(a) * (rGlass + 0.12);
      G.addCylinder(bk, mx, mz, 0.14, 0.3, 5.22, 6, {
        wallSlot: mDarkFrame,
        roofSlot: mDarkFrame,
        skipRoof: true,
      });
    }

    // Cantilevered Brushed Silver Underside Soffit Collar (5.15 -> 5.75m)
    G.addCylinder(bk, dCx, dCz, dR, 5.15, 5.75, 40, {
      wallSlot: mZincSeam,
      roofSlot: mZincDrum,
      capBottom: true,
      skipRoof: true,
    });

    // Upper COMPLETELY SOLID & WINDOWLESS Brushed Silver-Grey Ribbed Zinc Drum (5.75 -> 25.3m)
    G.addCylinder(bk, dCx, dCz, dR, 5.75, 25.3, 40, {
      wallSlot: mZincDrum,
      roofSlot: mDrumRoof,
    });

    // Crisp horizontal metallic seam bands articulating the 4-5 upper drum tiers
    const seamYs = [10.4, 15.2, 20.0, 24.9];
    for (const sy of seamYs) {
      G.addCylinder(bk, dCx, dCz, dR + 0.14, sy, sy + 0.24, 40, {
        wallSlot: mZincSeam,
        roofSlot: mZincSeam,
        capBottom: true,
      });
    }
    // Flush circular parapet rim & raised circular roof lantern
    G.addCylinder(bk, dCx, dCz, dR + 0.16, 25.22, 25.85, 40, {
      wallSlot: mZincDrum,
      roofSlot: mZincSeam,
      skipRoof: false,
    });
    // Slightly inset flat drum roof deck (recessed inside parapet via stepped inner disc)
    G.addCylinder(bk, dCx, dCz, dR - 1.2, 25.86, 26.0, 32, {
      wallSlot: mDrumRoof,
      roofSlot: mDrumRoof,
    });
    G.addCylinder(bk, dCx, dCz, 4.6, 26.0, 27.1, 20, {
      wallSlot: mDarkFrame,
      roofSlot: mPlinthGlass,
    });

    // 2) Taller Rear Warm Buff/Terracotta-Brick Rectilinear Teaching Wings (OSM parts!)
    rearParts.sort((a, c) => (c.area || 0) - (a.area || 0));
    const mainWing = rearParts[0];
    const topCore = rearParts[1];
    const mainH = 26.8;
    if (mainWing && mainWing.r && mainWing.r.length >= 3) {
      // Recessed glazed ground entrance + warm terracotta brick upper teaching block
      const insetG = safeInset(G, mainWing.r, 0.8);
      G.extrudeVolume(bk, [insetG], [], 0.0, 4.6, {
        wallSlot: mPlinthGlass,
        roofSlot: mDarkFrame,
        skipRoof: true,
      });
      G.extrudeVolume(bk, [mainWing.r], [], 4.6, mainH, {
        wallSlot: mTerracotta,
        roofSlot: mRearRoof,
        solidSlot: mTerracottaSolid,
        trimSlot: mZincSeam,
        solidShortEdges: true,
        solidEndThreshold: 14,
        parapetH: 0.75,
        capBottom: true,
      });
      // Glazed central atrium skylight strip linking rear wing to drum
      const wingOb = G.orientedFootprintBox(mainWing.r);
      const wF = makeFrame(G, wingOb);
      wF.box(bk, 0, 0, wingOb.w * 0.55, 6.4, mainH, mainH + 1.4, {
        wallSlot: mDarkFrame,
        roofSlot: mPlinthGlass,
      });
    }
    if (topCore && topCore.r && topCore.r.length >= 3) {
      // Start cleanly at mainH (inset 0.16m) so ZERO coplanar wall Z-fighting with mainWing!
      const coreR = safeInset(G, topCore.r, 0.16);
      G.extrudeVolume(bk, [coreR], [], mainH, 29.6, {
        wallSlot: mTerracottaSolid,
        roofSlot: mRearRoof,
        trimSlot: mZincSeam,
        parapetH: 0.55,
      });
    }

    return { geo: G.finalizeBuckets(bk), topY: 29.8 };
  };

  // ==========================================================================
  // 3. M08 — NANCY ROTHWELL BUILDING (MECD) — Photo-Verified #22!
  // ==========================================================================
  // Matte charcoal-black metal & dense vertical black aluminium fins (#252930)
  // over tall recessed double-height clear-glazed ground colonnade with black
  // structural columns, stepped-back terraced green/gravel roof + long open
  // BLACK STEEL SPACE-FRAME PERGOLA/CANOPY + purple UoM roof parapet sign accent!
  // ZERO giant cyan sawtooth domes!
  REG['M08'] = function (b, spec, G) {
    const bk = G.createBuckets();
    const outer = b.outers[0];
    const ob = mainOBB(G, b);
    const F = makeFrame(G, ob);

    const mCharcoalRibbon = G.addCustomMaterial(bk, {
      color: '#252930',
      color2: '#1E2228',
      kind: 'windowed',
      wwr: 0.48,
      bay_width_m: 6.0,
      window_style: 'vertical_fin_screened_ribbons',
      glass_hex: '#46647B',
      mullion_hex: '#191C22',
      trim_hex: '#20242A',
      nightGlow: 0.52,
    });
    const mBlackMetal = G.addCustomMaterial(bk, {
      color: '#22262D',
      kind: 'dark_steel',
      roughness: 0.44,
      metalness: 0.45,
    });
    const mBlackSteel = G.addCustomMaterial(bk, {
      color: '#191C22',
      kind: 'dark_steel',
      roughness: 0.38,
      metalness: 0.55,
    });
    const mGlass = G.addCustomMaterial(bk, {
      color: '#4C6E85',
      kind: 'glass',
      roughness: 0.14,
      metalness: 0.22,
      nightGlow: 0.65,
    });
    const mGreenRoof = G.addCustomMaterial(bk, {
      color: '#5B6B54',
      kind: 'green_roof',
      roughness: 0.92,
    });
    const mGravel = G.addCustomMaterial(bk, {
      color: '#6E7378',
      kind: 'solid',
      roughness: 0.88,
    });
    const mPurpleSign = G.addCustomMaterial(bk, {
      color: '#6C2F9E',
      kind: 'solid',
      roughness: 0.35,
      metalness: 0.15,
      nightGlow: 0.45,
    });

    // 1) Tall Recessed Double-Height Clear-Glazed Ground Colonnade (0 -> 7.2m)
    const gRing = safeInset(G, outer, 2.0);
    G.extrudeVolume(bk, [gRing], [], 0.0, 7.25, {
      wallSlot: mGlass,
      roofSlot: mBlackMetal,
      skipRoof: true,
    });
    // Crisp dark horizontal ground transom + perimeter black structural columns
    G.extrudeVolume(bk, [safeInset(G, outer, 1.85)], [], 3.55, 3.8, {
      wallSlot: mBlackSteel,
      roofSlot: mBlackSteel,
      skipRoof: true,
    });
    addRingColonnade(bk, G, outer, 0.0, 7.25, 6.8, 0.34, 0.65, mBlackSteel, 8.0);

    // 2) Monumental Horizontal Matte Charcoal-Black Upper Slab (7.2 -> 31.2m)
    G.extrudeVolume(bk, [outer], [], 7.2, 31.2, {
      wallSlot: mCharcoalRibbon,
      roofSlot: mGravel,
      trimSlot: mBlackMetal,
      capBottom: true,
      parapetH: 0.85,
    });

    // Horizontal dark-charcoal floor-plate shadow ledges accentuating horizontal momentum
    for (const fy of [7.2, 12.0, 16.8, 21.6, 26.4, 30.8]) {
      const ledgeR = safeInset(G, outer, -0.22);
      G.extrudeVolume(bk, [ledgeR], [], fy, fy + 0.36, {
        wallSlot: mBlackMetal,
        roofSlot: mBlackMetal,
        capBottom: true,
      });
    }

    // Dense 3D projecting vertical matte-black aluminium fins along the monumental facades!
    addRingFins(bk, G, outer, 7.4, 31.1, 3.6, 0.52, 0.16, mBlackMetal, 10.0);

    // 3) Stepped-Back Terraced Upper Roof Volume (31.2 -> 35.0m) + Sedum Green Roof Beds
    const tW = ob.w - 8.0;
    const tD = ob.d - 16.0;
    F.box(bk, 0, 0, tW, tD, 31.2, 35.0, {
      wallSlot: mCharcoalRibbon,
      roofSlot: mGreenRoof,
    });
    // Flanking sedum green-roof planter beds on the 31.2m terrace
    F.box(bk, 0, ob.d * 0.46, ob.w - 5.0, 10.0, 31.22, 31.7, {
      wallSlot: mBlackMetal,
      roofSlot: mGreenRoof,
    });
    F.box(bk, 0, -ob.d * 0.46, ob.w - 5.0, 10.0, 31.22, 31.7, {
      wallSlot: mBlackMetal,
      roofSlot: mGreenRoof,
    });
    // Linear skylight lanterns along terraced roof
    for (const offset of [-0.28, 0.0, 0.28]) {
      F.box(bk, 0, offset * tD, tW * 0.42, 16.0, 35.0, 35.9, {
        wallSlot: mBlackSteel,
        roofSlot: mGlass,
      });
    }

    // 4) Iconic Long Open BLACK STEEL SPACE-FRAME PERGOLA / CANOPY (35.0 -> 39.2m)
    const pW = Math.min(ob.w - 3.5, 36.0);
    const pD = Math.min(ob.d - 18.0, 156.0);
    F.pergola(bk, 0, 0, pW, pD, 35.0, 4.2, 5, 14, 0.42, mBlackSteel);
    // Secondary crisp upper pergola perimeter fascia rails
    F.box(bk, 0, pD * 0.5, pW, 0.45, 38.7, 39.25, { wallSlot: mBlackSteel, roofSlot: mBlackSteel });
    F.box(bk, 0, -pD * 0.5, pW, 0.45, 38.7, 39.25, { wallSlot: mBlackSteel, roofSlot: mBlackSteel });

    // 5) Crisp Purple UoM Roof Parapet Sign Accent facing Oxford Rd / Booth St East
    const sSouth = F.signX(0.47, 0.88);
    // Recall ob.w = 194.5m (along NNW-SSE) and ob.d = 43.2m (along ENE-WSW) because w >= d!
    const signLen = Math.min(18.0, ob.d * 0.45);
    F.box(bk, sSouth * (ob.w * 0.5 + 0.16), 0, 0.32, signLen, 29.2, 31.3, {
      wallSlot: mPurpleSign,
      roofSlot: mPurpleSign,
      capBottom: true,
    });
    const sWest = F.signZ(-0.88, 0.47);
    F.box(bk, sSouth * (ob.w * 0.34), sWest * (ob.d * 0.5 + 0.16), 18.0, 0.32, 29.2, 31.3, {
      wallSlot: mPurpleSign,
      roofSlot: mPurpleSign,
      capBottom: true,
    });

    return { geo: G.finalizeBuckets(bk), topY: 39.4 };
  };

  // ==========================================================================
  // 4. M09 — ENGINEERING BUILDING B & M11 — YORK STREET BUILDING
  // ==========================================================================
  REG['M09'] = function (b, spec, G) {
    const bk = G.createBuckets();
    const outer = b.outers[0];
    const ob = mainOBB(G, b);
    const F = makeFrame(G, ob);

    const mBrick = G.addCustomMaterial(bk, {
      color: '#4A3C38',
      color2: '#3B312E',
      kind: 'windowed',
      wwr: 0.28,
      bay_width_m: 6.5,
      window_style: 'sparse_punched_rect',
      glass_hex: '#3D5668',
      mullion_hex: '#22252A',
      trim_hex: '#312A28',
      nightGlow: 0.35,
    });
    const mBrickSolid = G.addCustomMaterial(bk, {
      color: '#463935',
      color2: '#372E2B',
      kind: 'brick',
      roughness: 0.88,
    });
    const mLouvre = G.addCustomMaterial(bk, {
      color: '#2A2D33',
      kind: 'ribbed_metal',
      roughness: 0.52,
      metalness: 0.42,
    });
    const mGreen = G.addCustomMaterial(bk, {
      color: '#5F6D58',
      kind: 'green_roof',
      roughness: 0.92,
    });
    const mGlass = G.addCustomMaterial(bk, {
      color: '#466478',
      kind: 'glass',
      roughness: 0.15,
      nightGlow: 0.5,
    });

    const H = b.h || 22.4;
    // Heavy dark brick lab block with solid end walls
    G.extrudeVolume(bk, [outer], [], 0.0, H, {
      wallSlot: mBrick,
      roofSlot: mGreen,
      solidSlot: mBrickSolid,
      trimSlot: mLouvre,
      solidShortEdges: true,
      solidEndThreshold: 22,
      parapetH: 0.75,
    });

    // Pronounced wide vertical dark-brick piers & horizontal structural spandrels
    addRingFins(bk, G, outer, 0.0, H + 0.65, 6.8, 0.55, 1.35, mBrickSolid, 14.0);
    for (const fy of [7.6, 15.2]) {
      G.extrudeVolume(bk, [safeInset(G, outer, -0.18)], [], fy, fy + 0.55, {
        wallSlot: mBrickSolid,
        roofSlot: mBrickSolid,
        capBottom: true,
      });
    }

    // Setback dark acoustic louvre rooftop penthouse
    F.box(bk, 0, 0, ob.w * 0.68, ob.d * 0.54, H, H + 3.2, {
      wallSlot: mLouvre,
      roofSlot: mLouvre,
    });

    // Elevated 2nd-floor glazed sky-bridge stub linking west toward M08
    const wDir = F.dirAxis(-0.88, 0.47);
    if (wDir.axis === 'z') {
      F.box(bk, 0, wDir.sign * (ob.d * 0.5 + 3.2), 6.2, 6.6, 6.8, 10.6, {
        wallSlot: mGlass,
        roofSlot: mLouvre,
        capBottom: true,
      });
    } else {
      F.box(bk, wDir.sign * (ob.w * 0.5 + 3.2), 0, 6.6, 6.2, 6.8, 10.6, {
        wallSlot: mGlass,
        roofSlot: mLouvre,
        capBottom: true,
      });
    }

    return { geo: G.finalizeBuckets(bk), topY: H + 3.4 };
  };

  REG['M11'] = function (b, spec, G) {
    const bk = G.createBuckets();
    const outer = b.outers[0];
    const ob = mainOBB(G, b);
    const F = makeFrame(G, ob);

    const mBrickSolid = G.addCustomMaterial(bk, {
      color: '#4E3E39',
      color2: '#3D312D',
      kind: 'brick',
      roughness: 0.88,
    });
    const mLouvre = G.addCustomMaterial(bk, {
      color: '#252930',
      kind: 'ribbed_metal',
      roughness: 0.48,
      metalness: 0.48,
    });
    const mSteel = G.addCustomMaterial(bk, {
      color: '#1F2329',
      kind: 'dark_steel',
      roughness: 0.42,
      metalness: 0.52,
    });
    const mGlass = G.addCustomMaterial(bk, {
      color: '#3E596E',
      kind: 'glass',
      roughness: 0.16,
      nightGlow: 0.55,
    });
    const mRoof = G.addCustomMaterial(bk, {
      color: '#63686E',
      kind: 'solid',
      roughness: 0.88,
    });

    const H = b.h || 22.4;
    // Predominantly SOLID dark industrial brick Faraday cage test hall (only ~22% WWR!)
    G.extrudeVolume(bk, [outer], [], 0.0, H, {
      wallSlot: mBrickSolid,
      roofSlot: mRoof,
      trimSlot: mSteel,
      parapetH: 0.8,
    });

    // Wide structural brick piers framing Faraday cage showcase bays
    addRingFins(bk, G, outer, 0.0, H + 0.7, 9.2, 0.45, 1.45, mBrickSolid, 16.0);

    // Oversized multi-storey Faraday Cage Showcase Viewing Bays + dark steel RF shutter boxes
    // Place on both long flanks (long axis is w ~ 74.5m, short axis d ~ 30.7m)
    const bayPositions = [-0.28, 0.0, 0.28];
    for (const sZ of [-1, 1]) {
      for (const f of bayPositions) {
        const lx = f * ob.w;
        // Projecting dark steel RF shutter frame housing
        F.box(bk, lx, sZ * (ob.d * 0.5 + 0.18), 8.2, 0.52, 2.2, 16.2, {
          wallSlot: mSteel,
          roofSlot: mSteel,
          capBottom: true,
        });
        // Tall showcase window glass proud inside frame
        F.box(bk, lx, sZ * (ob.d * 0.5 + 0.26), 7.0, 0.40, 2.8, 13.8, {
          wallSlot: mGlass,
          roofSlot: mSteel,
          skipRoof: true,
        });
        // Heavy RF steel roller-shutter drum hood above showcase window
        F.box(bk, lx, sZ * (ob.d * 0.5 + 0.35), 7.8, 0.65, 13.8, 16.0, {
          wallSlot: mLouvre,
          roofSlot: mSteel,
          capBottom: true,
        });
      }
    }

    // Dark RF acoustic louvre rooftop penthouse spanning the high-bay hall
    F.box(bk, 0, 0, ob.w * 0.72, ob.d * 0.58, H, H + 3.4, {
      wallSlot: mLouvre,
      roofSlot: mRoof,
    });

    return { geo: G.finalizeBuckets(bk), topY: H + 3.6 };
  };

  // ==========================================================================
  // 5. M69 — NATIONAL GRAPHENE INSTITUTE (NGI) — Photo-Verified #22!
  // ==========================================================================
  // Faceted corner prism of mostly SOLID glossy jet-black metal panels (#1C2026,
  // 25-30% WWR) carved cleanly by horizontal recessed window ribbons (tall
  // wraparound corner glazing at ground/1F + crisp middle/upper slots + vertical
  // atrium slot), crowned by diagonally sloping pale SILVER-GREY perforated steel
  // roof plant veil (#B8C0C8) + cylindrical silver exhaust stacks + green roof!
  REG['M69'] = function (b, spec, G) {
    const bk = G.createBuckets();
    const ob = mainOBB(G, b);
    const F = makeFrame(G, ob);

    const mBlackVeil = G.addCustomMaterial(bk, {
      color: '#1C2026',
      color2: '#15181D',
      kind: 'dark_steel',
      roughness: 0.25,
      metalness: 0.52,
    });
    const mBlackTrim = G.addCustomMaterial(bk, {
      color: '#12151A',
      kind: 'dark_steel',
      roughness: 0.30,
      metalness: 0.55,
    });
    const mGlass = G.addCustomMaterial(bk, {
      color: '#3D627C',
      kind: 'glass',
      roughness: 0.14,
      metalness: 0.28,
      nightGlow: 0.65,
    });
    const mSilverVeil = G.addCustomMaterial(bk, {
      color: '#BCC4CC',
      color2: '#A5AEB8',
      kind: 'ribbed_metal',
      roughness: 0.32,
      metalness: 0.54,
    });
    const mSilverStack = G.addCustomMaterial(bk, {
      color: '#CDD4DC',
      kind: 'metal',
      roughness: 0.28,
      metalness: 0.60,
    });
    const mGreenRoof = G.addCustomMaterial(bk, {
      color: '#637A56',
      kind: 'green_roof',
      roughness: 0.90,
    });

    const W = ob.w;
    const D = ob.d;
    const hw = W * 0.5;
    const hd = D * 0.5;
    const H = 21.6;

    // Orient cleanly: Booth Street East is NNW (-0.48, -0.88), Oxford Rd is WSW (-0.88, 0.48)
    const boothDir = F.dirAxis(-0.48, -0.88);
    const sBoothX = boothDir.axis === 'x' ? boothDir.sign : F.signX(-0.88, 0.48);
    const sBoothZ = boothDir.axis === 'z' ? boothDir.sign : F.signZ(-0.48, -0.88);

    // 1) Inner recessed clear-glazing core (slightly inset -0.45m so black veil panels sit cleanly proud!)
    F.box(bk, 0, 0, W - 0.9, D - 0.9, 0.0, H - 0.1, {
      wallSlot: mGlass,
      roofSlot: mGreenRoof,
      skipRoof: true,
    });
    // Fine dark horizontal floor plates & mullions visible inside window cutouts
    for (const fy of [4.2, 8.6, 13.0, 17.4]) {
      F.box(bk, 0, 0, W - 0.72, D - 0.72, fy, fy + 0.25, {
        wallSlot: mBlackTrim,
        roofSlot: mBlackTrim,
        skipRoof: true,
      });
    }

    // 2) Predominantly SOLID Glossy Jet-Black Stainless Steel Veil Tiers
    //    Carved cleanly by crisp horizontal recessed window bands!
    //    - Ground cleanroom showcase wraparound corner: leave 0->6.8m glazed on the Booth St corner,
    //      solid black panel bands elsewhere!
    const bands = [
      { y0: 0.0, y1: 1.0, full: true }, // crisp dark base kerb
      { y0: 6.4, y1: 10.6, full: true }, // solid black 2F-3F veil band
      { y0: 12.6, y1: 17.2, full: true }, // solid black 4F veil band
      { y0: 19.0, y1: H, full: true }, // upper solid jet-black parapet veil band
    ];
    for (const bd of bands) {
      F.box(bk, 0, 0, W, D, bd.y0, bd.y1, {
        wallSlot: mBlackVeil,
        roofSlot: mGreenRoof,
        skipRoof: bd.y1 < H - 0.05,
        capBottom: true,
      });
    }
    // Solid black ground-to-1F panels on the rear half (leaving Booth St corner showcase glazed!)
    F.box(bk, -sBoothX * hw * 0.46, 0, W * 0.54, D, 1.0, 6.4, {
      wallSlot: mBlackVeil,
      roofSlot: mBlackVeil,
      skipRoof: true,
    });
    F.box(bk, 0, -sBoothZ * hd * 0.46, W, D * 0.54, 1.0, 6.4, {
      wallSlot: mBlackVeil,
      roofSlot: mBlackVeil,
      skipRoof: true,
    });
    // Vertical solid black corner & end piers framing the middle & upper horizontal window slots
    // (leaves clean recessed horizontal ribbons + one crisp vertical atrium slot!)
    for (const [cx, cz, pw, pd] of [
      [-sBoothX * (hw - 4.5), -sBoothZ * (hd - 4.5), 9.0, 9.0],
      [-sBoothX * (hw - 4.5), sBoothZ * (hd - 3.5), 9.0, 7.0],
      [sBoothX * (hw - 3.5), -sBoothZ * (hd - 4.5), 7.0, 9.0],
    ]) {
      F.box(bk, cx, cz, pw, pd, 10.55, 12.65, { wallSlot: mBlackVeil, roofSlot: mBlackVeil, skipRoof: true });
      F.box(bk, cx, cz, pw, pd, 17.15, 19.05, { wallSlot: mBlackVeil, roofSlot: mBlackVeil, skipRoof: true });
    }
    // Crisp dark perimeter coping around green roof terrace
    F.box(bk, 0, 0, W + 0.24, D + 0.24, H - 0.25, H + 0.35, {
      wallSlot: mBlackTrim,
      roofSlot: mGreenRoof,
      capBottom: true,
    });

    // 3) ICONIC Diagonally Sloping Pale SILVER-GREY Perforated Steel Roof Plant Veil!
    //    Covers rear half of roof and rises dramatically diagonally from H up to H + 5.6m!
    const veilW = W * 0.56;
    const veilD = D * 0.86;
    const veilLx = -sBoothX * (hw - veilW * 0.5 - 1.8);
    F.slopedBox(
      bk,
      veilLx,
      0,
      veilW,
      veilD,
      H + 0.05,
      (sx, sz) => {
        const highX = sx * -sBoothX > 0 ? 1 : 0;
        const highZ = sz * sBoothZ > 0 ? 1 : 0;
        return H + 1.4 + highX * 2.8 + highZ * 1.6; // diagonal rise to ~27.4m!
      },
      { wallSlot: mSilverVeil, roofSlot: mSilverVeil }
    );

    // 4) Cylindrical Silver Cleanroom Exhaust Stacks beside the sloping veil
    const stackX = veilLx - sBoothX * (veilW * 0.22);
    for (const szOff of [-6.0, -2.0, 2.0, 6.0]) {
      F.cyl(bk, stackX, szOff, 0.72, H + 0.2, H + 6.4, 14, {
        wallSlot: mSilverStack,
        roofSlot: mBlackTrim,
      });
    }

    // 5) Glazed Rooftop Seminar Pavilion overlooking the wildflower/sedum garden terrace
    F.box(bk, sBoothX * (hw * 0.42), sBoothZ * (hd * 0.25), W * 0.26, D * 0.32, H + 0.08, H + 3.4, {
      wallSlot: mGlass,
      roofSlot: mBlackTrim,
    });

    return { geo: G.finalizeBuckets(bk), topY: H + 6.5 };
  };

  // ==========================================================================
  // 6. M12 — ALLIANCE MANCHESTER BUSINESS SCHOOL (AMBS) — Photo-Verified #22!
  // ==========================================================================
  // Front 4-storey Oxford Rd cantilevered dark-framed GLASS block (~80% glass)
  // accented with 3D vertical purple, magenta, amber & orange-red translucent
  // glass fins, interlocked with 1970s warm orange-red brick wings (35% ribbon
  // windows) and stepped 8-10F red-brick rear tower crowned by a cylindrical
  // red-brick rooftop drum!
  REG['M12'] = function (b, spec, G) {
    const bk = G.createBuckets();
    const ob = mainOBB(G, b);
    const F = makeFrame(G, ob);

    const mRedBrick = G.addCustomMaterial(bk, {
      color: '#B45A42',
      color2: '#9E4B35',
      kind: 'windowed',
      wwr: 0.36,
      bay_width_m: 5.0,
      window_style: 'horizontal_ribbon_band',
      glass_hex: '#365064',
      mullion_hex: '#282C33',
      trim_hex: '#8C4432',
      nightGlow: 0.42,
    });
    const mRedBrickSolid = G.addCustomMaterial(bk, {
      color: '#B0553E',
      color2: '#994732',
      kind: 'brick',
      roughness: 0.85,
    });
    const mGlass = G.addCustomMaterial(bk, {
      color: '#42647C',
      kind: 'glass',
      roughness: 0.14,
      metalness: 0.26,
      nightGlow: 0.65,
    });
    const mDarkFrame = G.addCustomMaterial(bk, {
      color: '#232830',
      kind: 'dark_steel',
      roughness: 0.38,
      metalness: 0.45,
    });
    const mRoof = G.addCustomMaterial(bk, {
      color: '#73777C',
      kind: 'solid',
      roughness: 0.86,
    });
    const mStoneTrim = G.addCustomMaterial(bk, {
      color: '#B8B2A8',
      kind: 'concrete',
      roughness: 0.82,
    });

    // Vibrant AMBS vertical translucent glass fin palette (purple, magenta, amber, orange-red)
    const finSlots = ['#7B3B7E', '#B82E6B', '#E09028', '#D24B30'].map((hex) =>
      G.addCustomMaterial(bk, {
        color: hex,
        kind: 'colored_fin',
        roughness: 0.18,
        metalness: 0.12,
        nightGlow: 0.32,
      })
    );

    const W = ob.w; // ~168.3m along ENE-WSW (Oxford Rd at +sOx, Hyatt at -sOx)
    const D = ob.d; // ~70.7m along NNW-SSE (Booth St West at +sNorth)
    const hw = W * 0.5;
    const hd = D * 0.5;
    const sOx = F.signX(0.88, -0.48); // toward Oxford Rd (ENE)
    const sBooth = F.signZ(-0.48, -0.88); // toward Booth St West (NNW)

    // 1) East Front 4-Storey Oxford Rd Cantilevered Glass Pavilion (~80% glass + colourful fins!)
    //    Occupies east ~32% of length (u from +0.18*W to +0.50*W) and full 68m depth
    const pavW = W * 0.31;
    const pavD = D * 0.96;
    const pavLx = sOx * (hw - pavW * 0.5);
    // Double-height recessed University Green ground retail/cafe colonnade (0 -> 6.0m)
    F.box(bk, pavLx - sOx * 0.9, 0, pavW - 2.2, pavD - 2.8, 0.0, 6.05, {
      wallSlot: mGlass,
      roofSlot: mDarkFrame,
      skipRoof: true,
    });
    F.colonnade(
      bk,
      sOx * (hw - 0.9),
      -pavD * 0.45,
      sOx * (hw - 0.9),
      pavD * 0.45,
      0.0,
      6.05,
      10,
      0.34,
      mDarkFrame,
      { segs: 8, insetEnd: 0.8 }
    );
    F.colonnade(
      bk,
      pavLx - pavW * 0.44,
      sBooth * (pavD * 0.5 - 0.9),
      pavLx + pavW * 0.44,
      sBooth * (pavD * 0.5 - 0.9),
      0.0,
      6.05,
      8,
      0.34,
      mDarkFrame,
      { segs: 8, insetEnd: 0.8 }
    );

    // Cantilevered 4F Clear Curtain-Wall Glass Box (6.0 -> 18.2m)
    F.box(bk, pavLx, 0, pavW, pavD, 6.0, 18.2, {
      wallSlot: mGlass,
      roofSlot: mRoof,
      capBottom: true,
    });
    // Crisp dark anthracite cantilevered floor spandrel bands & top overhanging roof fascia
    for (const fy of [6.0, 10.0, 14.0]) {
      F.box(bk, pavLx, 0, pavW + 0.24, pavD + 0.24, fy, fy + 0.42, {
        wallSlot: mDarkFrame,
        roofSlot: mDarkFrame,
        capBottom: true,
        skipRoof: true,
      });
    }
    F.box(bk, pavLx, 0, pavW + 0.9, pavD + 0.9, 17.85, 18.7, {
      wallSlot: mDarkFrame,
      roofSlot: mRoof,
      capBottom: true,
    });
    // Large atrium roof skylight on Oxford Rd glass pavilion
    F.box(bk, pavLx, 0, pavW * 0.52, pavD * 0.54, 18.7, 20.1, {
      wallSlot: mDarkFrame,
      roofSlot: mGlass,
    });

    // Vibrant 3D Vertical Purple, Magenta, Amber & Orange-Red Translucent Glass Fins!
    addWallFinsZ(
      bk,
      F,
      sOx * hw,
      sOx,
      -pavD * 0.46,
      pavD * 0.46,
      6.2,
      17.9,
      18,
      0.95,
      0.16,
      finSlots,
      true
    );
    addWallFinsX(
      bk,
      F,
      sBooth * (pavD * 0.5),
      sBooth,
      pavLx - pavW * 0.45,
      pavLx + pavW * 0.45,
      6.2,
      17.9,
      14,
      0.95,
      0.16,
      finSlots,
      true
    );
    addWallFinsX(
      bk,
      F,
      -sBooth * (pavD * 0.5),
      -sBooth,
      pavLx - pavW * 0.45,
      pavLx + pavW * 0.45,
      6.2,
      17.9,
      10,
      0.85,
      0.16,
      finSlots,
      true
    );

    // 2) Interlocked 1970s Warm Orange-Red Brick Mid Wings (u from -0.22*W to +0.18*W)
    const midW = W * 0.42;
    const midD = D * 0.78;
    const midLx = -sOx * (W * 0.025);
    const midLz = sBooth * (D * 0.08);
    F.box(bk, midLx, midLz, midW, midD, 0.0, 22.0, {
      wallSlot: mRedBrick,
      roofSlot: mRoof,
      solidEnds: true,
      endSlot: mRedBrickSolid,
    });
    // Crisp concrete/brick fascia cornice & brick stair core
    F.box(bk, midLx, midLz, midW + 0.35, midD + 0.35, 21.4, 22.4, {
      wallSlot: mRedBrickSolid,
      roofSlot: mRoof,
      capBottom: true,
    });
    F.box(bk, midLx - sOx * 6.0, midLz - sBooth * (midD * 0.5 + 1.8), 10.5, 4.2, 0.0, 24.4, {
      wallSlot: mRedBrickSolid,
      roofSlot: mRoof,
    });

    // 3) Stepped 8-10F Red-Brick Rear Tower (west end, -sOx) crowned by CYLINDRICAL RED-BRICK DRUM!
    const twW = W * 0.25;
    const twD = D * 0.72;
    const twLx = -sOx * (hw - twW * 0.5 - 0.8);
    const twLz = sBooth * (D * 0.10);
    F.box(bk, twLx, twLz, twW, twD, 0.0, 31.8, {
      wallSlot: mRedBrick,
      roofSlot: mRoof,
      solidEnds: true,
      endSlot: mRedBrickSolid,
    });
    // Horizontal stone/concrete trim collars on tower
    for (const ty of [14.0, 23.0, 31.4]) {
      F.box(bk, twLx, twLz, twW + 0.28, twD + 0.28, ty, ty + 0.55, {
        wallSlot: mStoneTrim,
        roofSlot: mRoof,
        capBottom: true,
        skipRoof: ty < 31.0,
      });
    }
    // Iconic Cylindrical Red-Brick Rooftop Drum crowning the rear tower!
    F.cyl(bk, twLx, twLz, 7.6, 31.85, 36.8, 28, {
      wallSlot: mRedBrickSolid,
      roofSlot: mRoof,
    });
    F.cyl(bk, twLx, twLz, 7.82, 36.55, 37.1, 28, {
      wallSlot: mStoneTrim,
      roofSlot: mRoof,
      capBottom: true,
    });

    return { geo: G.finalizeBuckets(bk), topY: 37.2 };
  };

  // ==========================================================================
  // 7. M76 — HYATT REGENCY MANCHESTER (19F Two-Tone Tower!) & M77 EXEC ED
  // ==========================================================================
  // Photo-verified #33: Dark charcoal-grey lower two-thirds (~12F) transitioning
  // to warm copper/bronze vertical slatted cladding on upper third (~6-7F) +
  // 18/19F stepped roof terrace & screened crown!
  REG['M76'] = function (b, spec, G) {
    const bk = G.createBuckets();
    const ob = mainOBB(G, b);
    const F = makeFrame(G, ob);

    const mLowerRain = G.addCustomMaterial(bk, {
      color: '#3F444B',
      color2: '#2F3339',
      kind: 'windowed',
      wwr: 0.54,
      bay_width_m: 4.0,
      window_style: 'curtain_wall_mullions',
      glass_hex: '#3F586B',
      mullion_hex: '#282C32',
      trim_hex: '#595E66',
      nightGlow: 0.55,
    });
    const mUpperBronze = G.addCustomMaterial(bk, {
      color: '#967258',
      color2: '#7D5C45',
      kind: 'windowed',
      wwr: 0.52,
      bay_width_m: 4.0,
      window_style: 'curtain_wall_mullions',
      glass_hex: '#4A5F6E',
      mullion_hex: '#6E523E',
      trim_hex: '#A88468',
      nightGlow: 0.58,
    });
    const mBronzeFin = G.addCustomMaterial(bk, {
      color: '#9F785B',
      kind: 'metal',
      roughness: 0.34,
      metalness: 0.52,
    });
    const mDarkMetal = G.addCustomMaterial(bk, {
      color: '#2F333A',
      kind: 'dark_steel',
      roughness: 0.42,
      metalness: 0.45,
    });
    const mGlass = G.addCustomMaterial(bk, {
      color: '#46647A',
      kind: 'glass',
      roughness: 0.14,
      nightGlow: 0.65,
    });
    const mRoof = G.addCustomMaterial(bk, {
      color: '#60656C',
      kind: 'solid',
      roughness: 0.85,
    });

    const W = ob.w;
    const D = ob.d;
    const H = b.h || 61.0;

    // 1) 2F Glazed & Dark-Stone Hotel Lobby Podium (0 -> 6.8m)
    F.box(bk, 0, 0, W - 0.6, D - 0.6, 0.0, 6.8, {
      wallSlot: mGlass,
      roofSlot: mDarkMetal,
      skipRoof: true,
    });
    F.box(bk, 0, 0, W + 0.3, D + 0.3, 6.45, 7.05, {
      wallSlot: mDarkMetal,
      roofSlot: mDarkMetal,
      capBottom: true,
    });
    // Entrance canopy projecting toward Booth St West
    const sNorth = F.signZ(-0.48, -0.88);
    F.box(bk, 0, sNorth * (D * 0.5 + 1.8), 14.0, 3.6, 4.4, 4.9, {
      wallSlot: mBronzeFin,
      roofSlot: mDarkMetal,
      capBottom: true,
    });

    // 2) Lower Two-Thirds 12F Dark Charcoal-Grey Shaft (7.0 -> 41.5m)
    F.box(bk, 0, 0, W, D, 7.0, 41.5, {
      wallSlot: mLowerRain,
      roofSlot: mRoof,
    });
    // Crisp projecting vertical dark-grey aluminium mullion fins on lower shaft
    addWallFinsX(bk, F, D * 0.5, 1, -W * 0.47, W * 0.47, 7.0, 41.5, 13, 0.30, 0.22, mDarkMetal, false);
    addWallFinsX(bk, F, -D * 0.5, -1, -W * 0.47, W * 0.47, 7.0, 41.5, 13, 0.30, 0.22, mDarkMetal, false);

    // Subtle metallic horizontal transition reveal between Regency (lower) & Hyatt House (upper)
    F.box(bk, 0, 0, W + 0.22, D + 0.22, 41.2, 42.0, {
      wallSlot: mDarkMetal,
      roofSlot: mDarkMetal,
      capBottom: true,
    });

    // 3) Upper Third 6-7F Warm Copper/Bronze Vertical Slatted Shaft (42.0 -> 57.6m)
    const uW = W - 1.2;
    const uD = D - 0.5;
    F.box(bk, 0, 0, uW, uD, 42.0, 57.6, {
      wallSlot: mUpperBronze,
      roofSlot: mRoof,
    });
    // Projecting warm bronze/copper vertical slats across upper third!
    addWallFinsX(bk, F, uD * 0.5, 1, -uW * 0.47, uW * 0.47, 42.0, 57.6, 17, 0.38, 0.20, mBronzeFin, true);
    addWallFinsX(bk, F, -uD * 0.5, -1, -uW * 0.47, uW * 0.47, 42.0, 57.6, 17, 0.38, 0.20, mBronzeFin, true);
    addWallFinsZ(bk, F, uW * 0.5, 1, -uD * 0.44, uD * 0.44, 42.0, 57.6, 6, 0.34, 0.20, mBronzeFin, true);
    addWallFinsZ(bk, F, -uW * 0.5, -1, -uD * 0.44, uD * 0.44, 42.0, 57.6, 6, 0.34, 0.20, mBronzeFin, true);

    // 4) 18/19F Stepped Roof Terrace & Screened Mechanical Crown (57.6 -> 62.2m)
    F.box(bk, 0, 0, uW * 0.74, uD * 0.78, 57.6, H + 1.2, {
      wallSlot: mDarkMetal,
      roofSlot: mRoof,
    });

    return { geo: G.finalizeBuckets(bk), topY: H + 1.4 };
  };

  REG['M77'] = function (b, spec, G) {
    const bk = G.createBuckets();
    const ob = mainOBB(G, b);
    const F = makeFrame(G, ob);

    const mCurtain = G.addCustomMaterial(bk, {
      color: '#5B6068',
      color2: '#7F848A',
      kind: 'windowed',
      wwr: 0.58,
      bay_width_m: 4.5,
      window_style: 'curtain_wall_mullions',
      glass_hex: '#466479',
      mullion_hex: '#31353C',
      trim_hex: '#8C7562',
      nightGlow: 0.55,
    });
    const mGlass = G.addCustomMaterial(bk, {
      color: '#48687F',
      kind: 'glass',
      roughness: 0.14,
      nightGlow: 0.65,
    });
    const mBronzeTrim = G.addCustomMaterial(bk, {
      color: '#7E6A5A',
      kind: 'metal',
      roughness: 0.38,
      metalness: 0.45,
    });
    const mLouvre = G.addCustomMaterial(bk, {
      color: '#41464D',
      kind: 'ribbed_metal',
      roughness: 0.5,
      metalness: 0.42,
    });
    const mRoof = G.addCustomMaterial(bk, {
      color: '#6C7076',
      kind: 'solid',
      roughness: 0.85,
    });

    const H = b.h || 20.7;
    // Double-height transparent glazed ground reception pavilion (0 -> 6.2m)
    F.box(bk, 0, 0, ob.w - 1.2, ob.d - 1.2, 0.0, 6.25, {
      wallSlot: mGlass,
      roofSlot: mBronzeTrim,
      skipRoof: true,
    });
    F.colonnade(bk, -ob.w * 0.46, ob.d * 0.46, ob.w * 0.46, ob.d * 0.46, 0.0, 6.25, 6, 0.28, mBronzeTrim, { segs: 8 });
    F.colonnade(bk, -ob.w * 0.46, -ob.d * 0.46, ob.w * 0.46, -ob.d * 0.46, 0.0, 6.25, 6, 0.28, mBronzeTrim, { segs: 8 });
    // Upper 3-4F modern curtain-wall & grey rainscreen executive pavilion (6.2 -> H)
    F.box(bk, 0, 0, ob.w, ob.d, 6.2, H, {
      wallSlot: mCurtain,
      roofSlot: mRoof,
      capBottom: true,
    });
    F.box(bk, 0, 0, ob.w + 0.3, ob.d + 0.3, H - 0.3, H + 0.35, {
      wallSlot: mBronzeTrim,
      roofSlot: mRoof,
      capBottom: true,
    });
    // Setback acoustic-louvre plant penthouse
    F.box(bk, 0, 0, ob.w * 0.62, ob.d * 0.56, H + 0.35, H + 2.6, {
      wallSlot: mLouvre,
      roofSlot: mRoof,
    });

    return { geo: G.finalizeBuckets(bk), topY: H + 2.8 };
  };

  // ==========================================================================
  // 8. M27 — ALAN TURING BUILDING — Photo-Verified #22!
  // ==========================================================================
  // Three cantilevered/stepped gunmetal/slate-grey metallic "finger" blocks
  // (#5C646D) with flush narrow horizontal ribbon windows over a dark charcoal
  // brick ground base, tied together across the skyline by an exposed pale
  // silver-grey skeletal steel roof pergola/lattice frame + PV solar arrays!
  REG['M27'] = function (b, spec, G) {
    const bk = G.createBuckets();
    const outers = b.outers || [];

    const mGunmetal = G.addCustomMaterial(bk, {
      color: '#5C646D',
      color2: '#4A5159',
      kind: 'windowed',
      wwr: 0.32,
      bay_width_m: 5.0,
      window_style: 'horizontal_ribbon_band',
      glass_hex: '#2B3F4E',
      mullion_hex: '#3A4047',
      trim_hex: '#717982',
      nightGlow: 0.42,
    });
    const mGunmetalSolid = G.addCustomMaterial(bk, {
      color: '#59616A',
      color2: '#484F57',
      kind: 'metal',
      roughness: 0.42,
      metalness: 0.48,
    });
    const mCharcoalBrick = G.addCustomMaterial(bk, {
      color: '#373B41',
      color2: '#2D3036',
      kind: 'brick',
      roughness: 0.88,
    });
    const mPergolaSteel = G.addCustomMaterial(bk, {
      color: '#C2C8CE',
      kind: 'metal',
      roughness: 0.32,
      metalness: 0.56,
    });
    const mGlass = G.addCustomMaterial(bk, {
      color: '#3F6078',
      kind: 'glass',
      roughness: 0.14,
      nightGlow: 0.58,
    });
    const mRoof = G.addCustomMaterial(bk, {
      color: '#6C737B',
      kind: 'solid',
      roughness: 0.85,
    });
    const mSolar = G.addCustomMaterial(bk, {
      color: '#253952',
      kind: 'metal',
      roughness: 0.22,
      metalness: 0.45,
    });

    // Main north wing (outer[0], h=18.2m) and Photon Science south wing (outer[1], h=14.6m)
    const r0 = outers[0];
    const r1 = outers[1];
    const ob0 = G.orientedFootprintBox(r0);
    const F0 = makeFrame(G, ob0);
    const sUbs = F0.signX(0.88, -0.48); // Upper Brook St direction (ENE)

    // 1) Dark Charcoal-Brick Ground Plinth Base (0 -> 4.2m) recessed slightly for cantilevered fingers!
    G.extrudeVolume(bk, [safeInset(G, r0, 1.3)], [], 0.0, 4.25, {
      wallSlot: mCharcoalBrick,
      roofSlot: mRoof,
      skipRoof: true,
    });
    if (r1) {
      G.extrudeVolume(bk, [safeInset(G, r1, 1.1)], [], 0.0, 4.25, {
        wallSlot: mCharcoalBrick,
        roofSlot: mRoof,
        skipRoof: true,
      });
    }

    // 2) Upper Gunmetal/Slate-Grey Metallic Main Wing & Photon Science Wing (4.2 -> 18.2 / 14.6m)
    G.extrudeVolume(bk, [r0], [], 4.2, 18.2, {
      wallSlot: mGunmetal,
      roofSlot: mRoof,
      solidSlot: mGunmetalSolid,
      trimSlot: mPergolaSteel,
      solidShortEdges: true,
      solidEndThreshold: 14,
      capBottom: true,
      parapetH: 0.55,
    });
    if (r1) {
      G.extrudeVolume(bk, [r1], [], 4.2, 14.8, {
        wallSlot: mGunmetal,
        roofSlot: mRoof,
        solidSlot: mGunmetalSolid,
        trimSlot: mPergolaSteel,
        solidShortEdges: true,
        solidEndThreshold: 14,
        capBottom: true,
        parapetH: 0.5,
      });
    }

    // 3) THREE Bold Cantilevered Gunmetal Metallic "Finger" Projections facing Upper Brook Street!
    //    Projecting cleanly outward by +4.8m over the dark brick ground plinth with crisp soffits
    const fingerZs = [-ob0.d * 0.34, 0.0, ob0.d * 0.34];
    for (let i = 0; i < 3; i++) {
      const fz = fingerZs[i];
      const fTop = i === 1 ? 18.2 : 17.6;
      F0.box(bk, sUbs * (ob0.w * 0.5 + 1.8), fz, 5.2, 9.4, 4.4, fTop, {
        wallSlot: mGunmetal,
        roofSlot: mRoof,
        solidEnds: false,
        capBottom: true,
      });
      // Crisp metallic fascia rim framing each cantilevered finger
      F0.box(bk, sUbs * (ob0.w * 0.5 + 4.45), fz, 0.25, 9.6, 4.35, fTop + 0.3, {
        wallSlot: mGunmetalSolid,
        roofSlot: mPergolaSteel,
        capBottom: true,
      });
    }

    // 4) Glazed Central Atrium Link bridging Main Math Block (r0) and Photon Science (r1)
    if (r1) {
      const ob1 = G.orientedFootprintBox(r1);
      const midX = (ob0.cx + ob1.cx) * 0.5;
      const midZ = (ob0.cz + ob1.cz) * 0.5;
      G.addBox(bk, midX, midZ, 52.0, 11.5, 0.0, 14.8, ob0.angDeg, {
        wallSlot: mGlass,
        roofSlot: mGlass,
      });
      // Atrium roof structural ribs
      G.addPergolaFrame(bk, midX, midZ, 52.0, 11.5, 14.8, 0.9, ob0.angDeg, 8, 2, 0.28, mPergolaSteel);
    }

    // 5) ICONIC Exposed Pale Silver-Grey Skeletal Steel Roof Pergola/Lattice Frame (18.2 -> 21.4m)!
    F0.pergola(bk, sUbs * 2.5, 0, ob0.w + 4.5, ob0.d * 0.92, 18.2, 3.2, 10, 5, 0.36, mPergolaSteel);

    // Neat rooftop PV solar panel arrays tucked cleanly below the skeletal pergola
    for (let i = 0; i < 4; i++) {
      const lx = -ob0.w * 0.32 + i * (ob0.w * 0.21);
      F0.box(bk, lx, 0, 11.0, ob0.d * 0.58, 18.25, 18.65, {
        wallSlot: mPergolaSteel,
        roofSlot: mSolar,
      });
    }

    return { geo: G.finalizeBuckets(bk), topY: 21.6 };
  };

  // ==========================================================================
  // 9. M78 — HENRY ROYCE HUB — Photo-Verified #22!
  // ==========================================================================
  // Sharp-edged 9-storey vertical BLACK-AND-WHITE "BARCODE" striped tower
  // (alternating pale silver-white composite panels #E2E5E8 & dark charcoal
  // vertical glass strips #252D38) with an undercut double-height glazed
  // corner entrance supported on white cylindrical columns + slatted plant crown!
  REG['M78'] = function (b, spec, G) {
    const bk = G.createBuckets();
    const ob = mainOBB(G, b);
    const F = makeFrame(G, ob);

    const mWhiteComp = G.addCustomMaterial(bk, {
      color: '#E5E8EC',
      color2: '#D5DAE0',
      kind: 'solid',
      roughness: 0.34,
      metalness: 0.24,
    });
    const mDarkGlassCore = G.addCustomMaterial(bk, {
      color: '#252D38',
      color2: '#1E242E',
      kind: 'windowed',
      wwr: 0.68,
      bay_width_m: 3.6,
      window_style: 'curtain_wall_mullions',
      glass_hex: '#283C4F',
      mullion_hex: '#1A1F27',
      trim_hex: '#222831',
      nightGlow: 0.55,
    });
    const mClearGlass = G.addCustomMaterial(bk, {
      color: '#466880',
      kind: 'glass',
      roughness: 0.14,
      nightGlow: 0.68,
    });
    const mDarkLouvre = G.addCustomMaterial(bk, {
      color: '#222730',
      kind: 'ribbed_metal',
      roughness: 0.45,
      metalness: 0.48,
    });
    const mRoof = G.addCustomMaterial(bk, {
      color: '#6A7077',
      kind: 'solid',
      roughness: 0.85,
    });

    const W = ob.w; // ~68.9m
    const D = ob.d; // ~29.0m
    const hw = W * 0.5;
    const hd = D * 0.5;
    const H = b.h || 46.0;
    const cutY = 8.4; // double-height undercut height
    const sCampus = F.signX(-0.87, 0.49); // WSW toward Booth St East / NGI / campus plaza

    // 1) Undercut Double-Height Glazed Entrance Corner (0 -> 8.4m) on White Cylindrical Columns!
    //    Campus-facing end (sCampus, ~36% of length) is deeply undercut by 5.2m!
    const cutLen = W * 0.36;
    const solidLen = W - cutLen;
    // Non-undercut ground/1F core
    F.box(bk, -sCampus * (hw - solidLen * 0.5), 0, solidLen, D, 0.0, cutY, {
      wallSlot: mDarkGlassCore,
      roofSlot: mDarkLouvre,
      skipRoof: true,
    });
    // Deeply recessed clear-glazed double-height corner lobby inside the undercut
    F.box(bk, sCampus * (hw - cutLen * 0.5 - 2.6), 0, cutLen - 5.2, D - 4.4, 0.0, cutY + 0.05, {
      wallSlot: mClearGlass,
      roofSlot: mDarkLouvre,
      skipRoof: true,
    });
    // Crisp white cylindrical columns supporting the cantilevered corner!
    const colX0 = sCampus * (hw - cutLen + 1.5);
    const colX1 = sCampus * (hw - 1.2);
    F.colonnade(bk, colX0, hd - 1.2, colX1, hd - 1.2, 0.0, cutY + 0.05, 4, 0.42, mWhiteComp, { segs: 12, insetEnd: 0.2 });
    F.colonnade(bk, colX0, -hd + 1.2, colX1, -hd + 1.2, 0.0, cutY + 0.05, 4, 0.42, mWhiteComp, { segs: 12, insetEnd: 0.2 });
    F.cyl(bk, colX1, 0, 0.44, 0.0, cutY + 0.05, 12, { wallSlot: mWhiteComp, roofSlot: mWhiteComp, skipRoof: true });

    // 2) Full 9-Storey Upper Tower Dark Charcoal Core (8.4 -> 41.2m)
    F.box(bk, 0, 0, W, D, cutY, 41.2, {
      wallSlot: mDarkGlassCore,
      roofSlot: mRoof,
      capBottom: true,
    });
    // Top Slatted Mechanical Plant Crown (41.2 -> 46.2m)
    F.box(bk, 0, 0, W, D, 41.2, H + 0.2, {
      wallSlot: mDarkLouvre,
      roofSlot: mRoof,
    });

    // 3) UNMISTAKABLE 3D VERTICAL BLACK-AND-WHITE "BARCODE" COMPOSITE PANELS!
    //    Deterministic variable-width pale silver-white vertical composite panels proud of dark core!
    const barcodeWidths = [1.55, 0.72, 1.95, 0.65, 1.25, 2.1, 0.85, 1.45, 0.68, 1.85, 1.15, 0.78, 1.65];
    const barcodeGaps = [1.55, 1.35, 1.75, 1.25, 1.65, 1.45, 1.85, 1.30, 1.60, 1.50, 1.40, 1.70, 1.50];
    // Long north & south elevations (along local X from -hw+1.0 to +hw-1.0)
    for (const sZ of [-1, 1]) {
      let curX = -hw + 1.2;
      let idx = 0;
      while (curX < hw - 1.2) {
        const bw = barcodeWidths[idx % barcodeWidths.length];
        const gap = barcodeGaps[idx % barcodeGaps.length];
        if (curX + bw > hw - 0.6) break;
        const cx = curX + bw * 0.5;
        const inCut = cx * sCampus > hw - cutLen;
        const yBot = inCut ? cutY : 0.0;
        F.box(bk, cx, sZ * (hd + 0.22), bw, 0.60, yBot, H + 0.45, {
          wallSlot: mWhiteComp,
          roofSlot: mWhiteComp,
          capBottom: true,
        });
        curX += bw + gap;
        idx++;
      }
    }
    // End elevations (along local Z from -hd+1.0 to +hd-1.0)
    for (const sX of [-1, 1]) {
      let curZ = -hd + 1.1;
      let idx = 2;
      const yBot = sX === sCampus ? cutY : 0.0;
      while (curZ < hd - 1.1) {
        const bd = barcodeWidths[idx % barcodeWidths.length];
        const gap = barcodeGaps[idx % barcodeGaps.length];
        if (curZ + bd > hd - 0.5) break;
        const cz = curZ + bd * 0.5;
        F.box(bk, sX * (hw + 0.22), cz, 0.60, bd, yBot, H + 0.45, {
          wallSlot: mWhiteComp,
          roofSlot: mWhiteComp,
          capBottom: true,
        });
        curZ += bd + gap;
        idx++;
      }
    }

    // Crisp pale-white coping frame tying the barcode stripes at roof parapet
    F.box(bk, 0, 0, W + 0.5, D + 0.5, H + 0.1, H + 0.52, {
      wallSlot: mWhiteComp,
      roofSlot: mRoof,
      skipRoof: true,
      capBottom: true,
    });

    return { geo: G.finalizeBuckets(bk), topY: H + 0.6 };
  };

  // ==========================================================================
  // 10. M82 — MANCHESTER AQUATICS CENTRE — Photo-Verified #22 + OSM Rhythm!
  // ==========================================================================
  // Sweeping double-curved standing-seam silver-grey metal wave roof rising to
  // a giant asymmetrical parabolic arched gridded-glass gable facing Oxford Rd,
  // flanked at the entrance by TWIN warm salmon-orange/terracotta brick vertical
  // pylons (#C86D52) + stepped horizontal entrance canopies + side buttresses!
  REG['M82'] = function (b, spec, G) {
    const bk = G.createBuckets();
    const ob = mainOBB(G, b);
    const F = makeFrame(G, ob);

    const mWaveMetal = G.addCustomMaterial(bk, {
      color: '#B0B9C3',
      color2: '#95A0AC',
      kind: 'ribbed_metal',
      roughness: 0.30,
      metalness: 0.58,
    });
    const mMetalWall = G.addCustomMaterial(bk, {
      color: '#A5AEB8',
      kind: 'metal',
      roughness: 0.42,
      metalness: 0.42,
    });
    const mSalmonPylon = G.addCustomMaterial(bk, {
      color: '#C86D52',
      color2: '#B25B42',
      kind: 'brick',
      roughness: 0.80,
    });
    const mGlassGable = G.addCustomMaterial(bk, {
      color: '#46708A',
      kind: 'glass',
      roughness: 0.14,
      metalness: 0.25,
      nightGlow: 0.65,
    });
    const mMullion = G.addCustomMaterial(bk, {
      color: '#434A54',
      kind: 'dark_steel',
      roughness: 0.42,
      metalness: 0.46,
    });
    const mConcrete = G.addCustomMaterial(bk, {
      color: '#888E94',
      kind: 'concrete',
      roughness: 0.85,
    });

    const W = ob.w; // ~104.4m along ENE-WSW (Oxford Rd at -sOx!)
    const D = ob.d; // ~57.2m along NNW-SSE
    const hw = W * 0.5;
    const hd = D * 0.5;
    const sOx = F.signX(-0.88, 0.47); // WSW toward Oxford Road!
    const sSouth = F.signZ(0.47, 0.88); // SSE side (taller main diving/50m pool apex!)

    // Asymmetrical double-curved wave roof height function!
    // u in [-1, 1] (+1 at Oxford Rd gable, -1 at rear east gable)
    // v in [-1, 1] (+1 at SSE side, -1 at NNW side)
    // Peaks asymmetrically around v = +0.18 at ~19.4m near Oxford Rd diving hall,
    // sweeps gracefully down to ~8.8m at NNW eave and ~11.2m at SSE eave!
    function waveY(uNorm, vNorm) {
      // Asymmetrical parabolic arch across width vNorm
      const vPeak = 0.16;
      const dv = (vNorm - vPeak) / (vNorm >= vPeak ? 1 - vPeak : 1 + vPeak);
      const arch = Math.max(0, 1 - dv * dv);
      // Longitudinal gentle double wave along uNorm (rising dramatically at Oxford Rd +1!)
      const longBoost = 1.0 + 0.18 * uNorm + 0.08 * Math.sin((uNorm + 0.3) * Math.PI);
      const baseEave = vNorm >= vPeak ? 10.6 : 7.8;
      return baseEave + arch * 8.4 * longBoost;
    }

    // 1) Solid Lower Pool-Hall Flank Walls (0 -> exact roof eave height along both sides!)
    const segU = 24;
    const segV = 16;
    const uOver = 1.4; // crisp roof eave overhang at ends
    const vOver = 1.0; // crisp side eave overhang

    // Build smooth side walls following the exact longitudinal wave curve (ZERO gaps or poking boxes!)
    for (const sV of [-1, 1]) {
      const lz = sSouth * sV * (hd - 0.6);
      for (let i = 0; i < segU; i++) {
        const u0 = -1 + (2 * i) / segU;
        const u1 = -1 + (2 * (i + 1)) / segU;
        const lx0 = sOx * u0 * (hw - 0.6);
        const lx1 = sOx * u1 * (hw - 0.6);
        const y0 = waveY(u0, sV);
        const y1 = waveY(u1, sV);
        const midPlinth = 3.8;
        const outW = F.pt(0, sSouth * sV * (hd + 5));
        const inW = F.pt(0, 0);
        const nx = outW[0] - inW[0], nz = outW[1] - inW[1];
        // Concrete base plinth (0 -> 3.8m)
        pushQuadOut(bk, G, mConcrete, F.pt3(lx0, 0, lz), F.pt3(lx1, 0, lz), F.pt3(lx1, midPlinth, lz), F.pt3(lx0, midPlinth, lz), nx, 0, nz);
        // Solid pale-grey metal flank wall up to exact curved wave eave
        pushQuadOut(bk, G, mMetalWall, F.pt3(lx0, midPlinth, lz), F.pt3(lx1, midPlinth, lz), F.pt3(lx1, y1, lz), F.pt3(lx0, y0, lz), nx, 0, nz);
      }
    }

    // 2) Giant Asymmetrical Parabolic Arched Gridded-Glass Gables (Oxford Rd +1 & Rear -1!)
    for (const uEnd of [-1, 1]) {
      const lx = sOx * uEnd * (hw - 0.8);
      const outW = F.pt(sOx * uEnd * (hw + 5), 0);
      const inW = F.pt(0, 0);
      const nx = outW[0] - inW[0], nz = outW[1] - inW[1];
      for (let j = 0; j < segV; j++) {
        const v0 = -1 + (2 * j) / segV;
        const v1 = -1 + (2 * (j + 1)) / segV;
        const lz0 = sSouth * v0 * (hd - 0.6);
        const lz1 = sSouth * v1 * (hd - 0.6);
        const y0 = waveY(uEnd, v0);
        const y1 = waveY(uEnd, v1);
        pushQuadOut(bk, G, mGlassGable, F.pt3(lx, 0, lz0), F.pt3(lx, 0, lz1), F.pt3(lx, y1, lz1), F.pt3(lx, y0, lz0), nx, 0, nz);
        // Vertical 3D curtain-wall mullion ribs framing the parabolic glass gable!
        if (j % 2 === 0 && j > 0) {
          F.box(bk, lx + sOx * uEnd * 0.16, lz0, 0.36, 0.22, 0.0, y0 - 0.15, {
            wallSlot: mMullion,
            roofSlot: mMullion,
            skipRoof: true,
          });
        }
      }
      // Horizontal dark-steel transoms spanning the parabolic glass gable
      for (const ty of [4.2, 8.4, 12.6, 15.8]) {
        // Compute exact span of vNorm where waveY(uEnd, v) >= ty + 0.4
        let vMin = 1, vMax = -1;
        for (let j = 0; j <= segV; j++) {
          const v = -1 + (2 * j) / segV;
          if (waveY(uEnd, v) >= ty + 0.3) {
            if (v < vMin) vMin = v;
            if (v > vMax) vMax = v;
          }
        }
        if (vMax > vMin + 0.05) {
          const z0 = sSouth * vMin * (hd - 0.8);
          const z1 = sSouth * vMax * (hd - 0.8);
          F.box(bk, lx + sOx * uEnd * 0.18, (z0 + z1) * 0.5, 0.32, Math.abs(z1 - z0), ty, ty + 0.26, {
            wallSlot: mMullion,
            roofSlot: mMullion,
            capBottom: true,
          });
        }
      }
    }

    // 3) SWEEPING DOUBLE-CURVED STANDING-SEAM SILVER-GREY METAL WAVE ROOF SHELL!
    //    With real 0.55m shell thickness (upper metal surface, underside soffit, and edge fascias!)
    const roofThick = 0.55;
    for (let i = 0; i < segU; i++) {
      const u0 = -1 + (2 * i) / segU;
      const u1 = -1 + (2 * (i + 1)) / segU;
      const lx0 = sOx * u0 * (hw + uOver);
      const lx1 = sOx * u1 * (hw + uOver);
      for (let j = 0; j < segV; j++) {
        const v0 = -1 + (2 * j) / segV;
        const v1 = -1 + (2 * (j + 1)) / segV;
        const lz0 = sSouth * v0 * (hd + vOver);
        const lz1 = sSouth * v1 * (hd + vOver);
        const y00 = waveY(u0, v0), y10 = waveY(u1, v0);
        const y11 = waveY(u1, v1), y01 = waveY(u0, v1);
        const t00 = F.pt3(lx0, y00 + roofThick, lz0);
        const t10 = F.pt3(lx1, y10 + roofThick, lz0);
        const t11 = F.pt3(lx1, y11 + roofThick, lz1);
        const t01 = F.pt3(lx0, y01 + roofThick, lz1);
        // Top silver standing-seam surface
        pushQuadOut(bk, G, mWaveMetal, t00, t10, t11, t01, 0, 1, 0);
        // Underside overhang soffit
        const b00 = F.pt3(lx0, y00, lz0);
        const b10 = F.pt3(lx1, y10, lz0);
        const b11 = F.pt3(lx1, y11, lz1);
        const b01 = F.pt3(lx0, y01, lz1);
        pushQuadOut(bk, G, mMullion, b00, b01, b11, b10, 0, -1, 0);
        // Perimeter shell edge trim
        if (i === 0) pushQuadOut(bk, G, mMullion, b00, b01, t01, t00, -sOx * F.ux, 0, -sOx * F.uz);
        if (i === segU - 1) pushQuadOut(bk, G, mMullion, b10, b11, t11, t10, sOx * F.ux, 0, sOx * F.uz);
        if (j === 0) pushQuadOut(bk, G, mMullion, b00, b10, t10, t00, -sSouth * F.vx, 0, -sSouth * F.vz);
        if (j === segV - 1) pushQuadOut(bk, G, mMullion, b01, b11, t11, t01, sSouth * F.vx, 0, sSouth * F.vz);
      }
    }

    // 4) TWIN WARM SALMON-ORANGE / TERRACOTTA BRICK VERTICAL PYLONS flanking Oxford Rd Entrance!
    for (const pz of [-sSouth * 13.5, sSouth * 14.5]) {
      F.box(bk, sOx * (hw + 1.2), pz, 3.8, 3.2, 0.0, 16.2, {
        wallSlot: mSalmonPylon,
        roofSlot: mMullion,
      });
      // Crisp horizontal recessed shadow reveals on brick pylons
      for (const py of [5.0, 10.0, 15.6]) {
        F.box(bk, sOx * (hw + 1.2), pz, 4.05, 3.45, py, py + 0.35, {
          wallSlot: mConcrete,
          roofSlot: mConcrete,
          capBottom: true,
        });
      }
    }

    // 5) 3 Stepped Horizontal Oxford Rd Entrance Canopy Blades (matching OSM parts 30..32!)
    for (const cy of [3.8, 6.3, 8.8]) {
      F.box(bk, sOx * (hw + 1.4), sSouth * 0.5, 3.2, 24.0, cy, cy + 0.45, {
        wallSlot: mMetalWall,
        roofSlot: mWaveMetal,
        capBottom: true,
      });
    }

    // 6) Rhythmic External Structural Side Buttresses along SSE Flank (OSM parts 4..29 rhythm!)
    const buttCount = 7;
    for (let i = 0; i < buttCount; i++) {
      const u = -0.82 + (1.64 * i) / (buttCount - 1);
      const lx = sOx * u * hw;
      const yTop = waveY(u, 1.0) + 0.3;
      F.box(bk, lx, sSouth * (hd + 1.4), 2.2, 3.2, 0.0, yTop, {
        wallSlot: mConcrete,
        roofSlot: mWaveMetal,
      });
    }

    return { geo: G.finalizeBuckets(bk), topY: 20.4 };
  };

  // ==========================================================================
  // 11. M81 — RENOLD BUILDING (Grade II 1962 Modernist Icon!) — Photo-Verified #22!
  // ==========================================================================
  // Smooth off-white/pale-grey precast concrete 8-storey gridded slab with
  // wide SOLID WINDOWLESS white end walls, faceted zigzag acoustic flank,
  // full-height glass corner stairwell shaft, sitting on a wide blank 1-2F
  // elevated concrete piloti podium (exact 3 OSM parts!), crowned by its
  // signature concave/curved butterfly concrete shell roof ("bow-tie" profile)!
  REG['M81'] = function (b, spec, G) {
    const bk = G.createBuckets();
    const parts = b.osm_parts || [];

    const mConcreteGrid = G.addCustomMaterial(bk, {
      color: '#E4E1D9',
      color2: '#D2CEC4',
      kind: 'windowed',
      wwr: 0.36,
      bay_width_m: 5.2,
      window_style: 'zigzag_concrete_bays',
      glass_hex: '#364F61',
      mullion_hex: '#3A3E44',
      trim_hex: '#F0EDE6',
      nightGlow: 0.46,
    });
    const mWhiteSolid = G.addCustomMaterial(bk, {
      color: '#E6E3DB',
      color2: '#D6D2C8',
      kind: 'concrete',
      roughness: 0.72,
    });
    const mConcreteTrim = G.addCustomMaterial(bk, {
      color: '#ECE9E2',
      kind: 'concrete',
      roughness: 0.68,
    });
    const mGlass = G.addCustomMaterial(bk, {
      color: '#3D5C72',
      kind: 'glass',
      roughness: 0.14,
      nightGlow: 0.62,
    });
    const mDarkFrame = G.addCustomMaterial(bk, {
      color: '#2F343B',
      kind: 'dark_steel',
      roughness: 0.42,
    });
    const mRoof = G.addCustomMaterial(bk, {
      color: '#CCC8BF',
      kind: 'concrete',
      roughness: 0.80,
    });

    // Identify OSM parts: tower (h > 15), wide piloti podium (area > 1500), entry wing
    let towerPart = null;
    let podiumPart = null;
    let entryPart = null;
    for (const pt of parts) {
      if (pt.h > 15) towerPart = pt;
      else if ((pt.area || 0) > 1000) podiumPart = pt;
      else if ((pt.area || 0) > 20) entryPart = pt;
    }

    const podRing = (podiumPart && podiumPart.r) || b.outers[0];
    const podOb = G.orientedFootprintBox(podRing);
    const pF = makeFrame(G, podOb);

    // 1) Open Piloti Undercroft (0 -> 3.8m) supporting the elevated blank concrete podium!
    const podY0 = 3.8;
    const podY1 = 8.4;
    // Recessed glazed entrance lobby core deep inside the piloti undercroft
    G.extrudeVolume(bk, [safeInset(G, podRing, 8.0)], [], 0.0, podY0 + 0.1, {
      wallSlot: mGlass,
      roofSlot: mDarkFrame,
      skipRoof: true,
    });
    // Crisp open white concrete piloti stilts marching around the entire podium perimeter
    addRingColonnade(bk, G, podRing, 0.0, podY0 + 0.08, 6.2, 0.36, 1.4, mWhiteSolid, 7.0);

    // 2) Wide BLANK Off-White Horizontal Concrete Podium (3.8 -> 8.4m, ZERO windows on blank band!)
    G.extrudeVolume(bk, [podRing], [], podY0, podY1, {
      wallSlot: mWhiteSolid,
      roofSlot: mRoof,
      trimSlot: mConcreteTrim,
      capBottom: true,
      parapetH: 0.45,
    });
    if (entryPart && entryPart.r) {
      const eRing = safeInset(G, entryPart.r, 0.12);
      G.extrudeVolume(bk, [eRing], [], podY0, podY1, {
        wallSlot: mWhiteSolid,
        roofSlot: mRoof,
        capBottom: true,
      });
      addRingColonnade(bk, G, eRing, 0.0, podY0 + 0.08, 4.5, 0.32, 0.8, mWhiteSolid, 4.0);
    }

    // 3) Slender 7-Storey Off-White Precast Concrete Slab Tower (8.4 -> 28.6m)
    const towOb = towerPart && towerPart.r ? G.orientedFootprintBox(towerPart.r) : {
      cx: podOb.cx + 10.0,
      cz: podOb.cz + 10.0,
      w: 48.0,
      d: 18.5,
      angDeg: podOb.angDeg,
    };
    // Renold tower is a crisp elongated slab (~48m x 19m) — keep exact OSM footprint width & slender depth
    const tW = Math.max(42.0, towOb.w);
    const tD = Math.min(20.5, Math.max(16.0, towOb.d * 0.72));
    const tF = makeFrame(G, { cx: towOb.cx, cz: towOb.cz, w: tW, d: tD, angDeg: towOb.angDeg });

    const tY0 = podY1;
    const tY1 = 28.6;
    // Main 7-storey concrete gridded slab with WIDE SOLID WINDOWLESS WHITE END WALLS!
    tF.box(bk, 0, 0, tW, tD, tY0, tY1, {
      wallSlot: mConcreteGrid,
      roofSlot: mRoof,
      solidEnds: true,
      endSlot: mWhiteSolid,
      skipRoof: true,
    });
    // Wide solid windowless white concrete end piers wrapping corners
    for (const sX of [-1, 1]) {
      tF.box(bk, sX * (tW * 0.5 - 1.6), 0, 3.4, tD + 0.3, tY0, tY1, {
        wallSlot: mWhiteSolid,
        roofSlot: mRoof,
        skipRoof: true,
      });
    }
    // Crisp horizontal white concrete floor-slab bands along the 7-bay front facade
    for (let fl = 1; fl <= 6; fl++) {
      const fy = tY0 + fl * ((tY1 - tY0) / 7);
      tF.box(bk, 0, 0, tW - 6.0, tD + 0.24, fy, fy + 0.34, {
        wallSlot: mConcreteTrim,
        roofSlot: mConcreteTrim,
        capBottom: true,
        skipRoof: true,
      });
    }

    // Signature Faceted 3D Zigzag Acoustic Bays along one long facade!
    const zigSide = 1;
    const zigCount = 7;
    const zigSpan = tW - 9.0;
    const bayW = zigSpan / zigCount;
    for (let i = 0; i < zigCount; i++) {
      const x0 = -zigSpan * 0.5 + i * bayW;
      const xMid = x0 + bayW * 0.5;
      const x1 = x0 + bayW;
      const zBase = zigSide * (tD * 0.5);
      const zPeak = zigSide * (tD * 0.5 + 1.45);
      const pA0 = tF.pt3(x0, tY0, zBase), pA1 = tF.pt3(x0, tY1, zBase);
      const pM0 = tF.pt3(xMid, tY0, zPeak), pM1 = tF.pt3(xMid, tY1, zPeak);
      const pB0 = tF.pt3(x1, tY0, zBase), pB1 = tF.pt3(x1, tY1, zBase);
      const outDir = tF.pt(0, zigSide * 5);
      const orig = tF.pt(0, 0);
      const nx = outDir[0] - orig[0], nz = outDir[1] - orig[1];
      // Alternating solid white angled facet & glazed angled facet!
      pushQuadOut(bk, G, mWhiteSolid, pA0, pM0, pM1, pA1, nx, 0, nz);
      pushQuadOut(bk, G, mGlass, pM0, pB0, pB1, pM1, nx, 0, nz);
    }

    // Full-Height All-Glass Corner Stairwell Shaft (0 -> 29.2m) projecting at end corner!
    tF.box(bk, -tW * 0.5 - 2.1, -tD * 0.28, 4.4, 5.2, 0.0, tY1 + 0.8, {
      wallSlot: mGlass,
      roofSlot: mConcreteTrim,
    });
    for (let fl = 1; fl <= 8; fl++) {
      const sy = fl * 3.5;
      if (sy < tY1) {
        tF.box(bk, -tW * 0.5 - 2.1, -tD * 0.28, 4.55, 5.35, sy, sy + 0.22, {
          wallSlot: mDarkFrame,
          roofSlot: mDarkFrame,
          skipRoof: true,
        });
      }
    }

    // 4) SIGNATURE CONCAVE CURVED BUTTERFLY CONCRETE SHELL ROOF ("Bow-Tie" Profile)!
    G.addButterflyRoof(bk, towOb.cx, towOb.cz, tW + 1.6, tD + 1.8, tY1 + 0.4, tY1 + 3.2, towOb.angDeg, mConcreteTrim, mWhiteSolid);

    return { geo: G.finalizeBuckets(bk), topY: tY1 + 3.4 };
  };

  // ==========================================================================
  // 12. M20 — KILBURN BUILDING — Photo-Verified #22 + 6 OSM Parts!
  // ==========================================================================
  // Elongated 4-storey Brutalist block of closely spaced 3D vertical rust-red /
  // terracotta brick fins (#9C4D3B) with narrow recessed vertical slit windows
  // (26% WWR), topped by a heavy overhanging dark charcoal-black fascia cornice,
  // plus the projecting white-framed 2nd-floor picture-window box on Oxford Rd!
  REG['M20'] = function (b, spec, G) {
    const bk = G.createBuckets();
    const parts = b.osm_parts || [];
    const ob = mainOBB(G, b);
    const F = makeFrame(G, ob);

    const mBrickSlit = G.addCustomMaterial(bk, {
      color: '#9C4D3B',
      color2: '#823D2E',
      kind: 'windowed',
      wwr: 0.26,
      bay_width_m: 3.4,
      window_style: 'tall_vertical_slits',
      glass_hex: '#222E36',
      mullion_hex: '#2A2E33',
      trim_hex: '#8C4332',
      nightGlow: 0.42,
    });
    const mBrickFin = G.addCustomMaterial(bk, {
      color: '#9C4D3B',
      color2: '#853F2F',
      kind: 'brick',
      roughness: 0.86,
    });
    const mBlackFascia = G.addCustomMaterial(bk, {
      color: '#24282E',
      kind: 'dark_steel',
      roughness: 0.48,
      metalness: 0.35,
    });
    const mWhiteFrame = G.addCustomMaterial(bk, {
      color: '#ECEAE4',
      kind: 'concrete',
      roughness: 0.65,
    });
    const mGlass = G.addCustomMaterial(bk, {
      color: '#344F63',
      kind: 'glass',
      roughness: 0.14,
      nightGlow: 0.65,
    });
    const mRoofGrey = G.addCustomMaterial(bk, {
      color: '#7A7976',
      kind: 'solid',
      roughness: 0.88,
    });
    const mRoofRed = G.addCustomMaterial(bk, {
      color: '#8D493A',
      kind: 'solid',
      roughness: 0.88,
    });

    // Layer OSM parts cleanly with ZERO vertical coplanar Z-fighting:
    // Base tier: part[0] (west 8.1m), part[1] (east 8.1m)
    // Upper tier stacked cleanly at y0=8.1m: part[2] (4F 15.2m), part[3] (2.5F 10.6m)
    // Lower piazza/skylight wings: part[4] & part[5] (inset cleanly)
    const baseParts = parts.filter((p) => Math.abs((p.h || 0) - 8.1) < 0.5 && (p.area || 0) > 1000);
    const upperParts = parts.filter((p) => (p.h || 0) >= 8.9);

    if (baseParts.length >= 1) {
      for (const bp of baseParts) {
        G.extrudeVolume(bk, [bp.r], [], 0.0, 8.2, {
          wallSlot: mBrickSlit,
          roofSlot: mRoofGrey,
          solidSlot: mBrickFin,
          solidShortEdges: true,
          solidEndThreshold: 12,
        });
        // Closely spaced 3D vertical rust-red brick fins ("CPU heatsink" rhythm!)
        addRingFins(bk, G, bp.r, 0.8, 7.6, 2.2, 0.55, 0.36, mBrickFin, 12.0);
        // Heavy overhanging dark charcoal-black fascia cornice!
        const fascR = safeInset(G, bp.r, -0.42);
        G.extrudeVolume(bk, [fascR], [], 7.55, 8.75, {
          wallSlot: mBlackFascia,
          roofSlot: mRoofGrey,
          capBottom: true,
          skipRoof: true,
        });
      }
      for (const up of upperParts) {
        const topH = up.h > 12 ? 15.2 : 10.8;
        const upR = safeInset(G, up.r, 0.14);
        G.extrudeVolume(bk, [upR], [], 8.22, topH, {
          wallSlot: mBrickSlit,
          roofSlot: mRoofRed,
          solidSlot: mBrickFin,
          solidShortEdges: true,
          solidEndThreshold: 10,
        });
        addRingFins(bk, G, upR, 8.75, topH - 0.5, 2.2, 0.52, 0.36, mBrickFin, 10.0);
        // Heavy overhanging dark charcoal-black top fascia cornice crowning 4F block!
        const fascUp = safeInset(G, upR, -0.45);
        G.extrudeVolume(bk, [fascUp], [], topH - 0.95, topH + 0.45, {
          wallSlot: mBlackFascia,
          roofSlot: mRoofRed,
          capBottom: true,
        });
      }
    } else {
      G.extrudeVolume(bk, [b.outers[0]], [], 0.0, 14.5, {
        wallSlot: mBrickSlit,
        roofSlot: mRoofGrey,
      });
      addRingFins(bk, G, b.outers[0], 0.8, 13.4, 2.2, 0.55, 0.36, mBrickFin, 12.0);
      G.extrudeVolume(bk, [safeInset(G, b.outers[0], -0.45)], [], 13.3, 14.8, {
        wallSlot: mBlackFascia,
        roofSlot: mRoofGrey,
        capBottom: true,
      });
    }

    // ICONIC Projecting White-Framed 2nd-Floor Picture-Window Box facing Oxford Road (WSW)!
    const oxDir = F.dirAxis(-0.88, 0.48);
    if (oxDir.axis === 'x') {
      const wx = oxDir.sign * (ob.w * 0.5 + 1.15);
      // Outer crisp white picture-frame shell
      F.box(bk, wx, 2.0, 2.6, 13.6, 4.4, 8.2, {
        wallSlot: mWhiteFrame,
        roofSlot: mBlackFascia,
        capBottom: true,
      });
      // Recessed panoramic glass inset inside the white frame face
      F.box(bk, wx + oxDir.sign * 1.18, 2.0, 0.35, 11.8, 5.05, 7.55, {
        wallSlot: mGlass,
        roofSlot: mWhiteFrame,
        skipRoof: true,
      });
    } else {
      const wz = oxDir.sign * (ob.d * 0.5 + 1.15);
      F.box(bk, 2.0, wz, 13.6, 2.6, 4.4, 8.2, {
        wallSlot: mWhiteFrame,
        roofSlot: mBlackFascia,
        capBottom: true,
      });
      F.box(bk, 2.0, wz + oxDir.sign * 1.18, 11.8, 0.35, 5.05, 7.55, {
        wallSlot: mGlass,
        roofSlot: mWhiteFrame,
        skipRoof: true,
      });
    }

    return { geo: G.finalizeBuckets(bk), topY: 16.0 };
  };

  // ==========================================================================
  // 13. M59 — STOPFORD BUILDING — Photo-Verified #28!
  // ==========================================================================
  // Monumental dark reddish-brown brick 4F upper hollow-courtyard slab with
  // full-height narrow recessed vertical window slots (23% WWR) between wide
  // solid brick piers, raised on a pale white/grey concrete ground-floor
  // colonnade, crowned by a continuous pale white/grey vertical-ribbed roof
  // fascia/plant band!
  REG['M59'] = function (b, spec, G) {
    const bk = G.createBuckets();
    const outer = b.outers[0];
    const inners = b.inners || [];
    const ob = mainOBB(G, b);
    const F = makeFrame(G, ob);

    const mDarkBrick = G.addCustomMaterial(bk, {
      color: '#7E4538',
      color2: '#69372C',
      kind: 'windowed',
      wwr: 0.23,
      bay_width_m: 4.8,
      window_style: 'tall_vertical_slits',
      glass_hex: '#283640',
      mullion_hex: '#34383D',
      trim_hex: '#6B392E',
      nightGlow: 0.38,
    });
    const mBrickSolid = G.addCustomMaterial(bk, {
      color: '#7B4236',
      color2: '#66352A',
      kind: 'brick',
      roughness: 0.88,
    });
    const mPaleConcrete = G.addCustomMaterial(bk, {
      color: '#DFDCD5',
      color2: '#CCC8BF',
      kind: 'concrete',
      roughness: 0.72,
    });
    const mRibbedFrieze = G.addCustomMaterial(bk, {
      color: '#DDD9D1',
      color2: '#C5C1B8',
      kind: 'ribbed_metal',
      roughness: 0.70,
      metalness: 0.08,
    });
    const mGlass = G.addCustomMaterial(bk, {
      color: '#344B5C',
      kind: 'glass',
      roughness: 0.16,
      nightGlow: 0.55,
    });
    const mRoof = G.addCustomMaterial(bk, {
      color: '#BDBAB2',
      kind: 'solid',
      roughness: 0.88,
    });

    const H = b.h || 25.4;
    const colTop = 4.8;
    const brickTop = 21.8;

    // 1) Pale White/Grey Concrete Ground-Floor Colonnade (0 -> 4.8m)
    const gOuter = safeInset(G, outer, 2.2);
    const gInners = inners.map((r) => safeInset(G, r, -1.2));
    G.extrudeVolume(bk, [gOuter], gInners, 0.0, colTop + 0.05, {
      wallSlot: mGlass,
      roofSlot: mPaleConcrete,
      skipRoof: true,
    });
    // Pale concrete perimeter colonnade columns marching around entire 185m x 116m footprint!
    addRingColonnade(bk, G, outer, 0.0, colTop + 0.08, 6.4, 0.42, 0.75, mPaleConcrete, 8.0);
    // Crisp pale concrete soffit transfer beam supporting upper brick block
    G.extrudeVolume(bk, [outer], inners, colTop - 0.15, colTop + 0.65, {
      wallSlot: mPaleConcrete,
      roofSlot: mPaleConcrete,
      capBottom: true,
      skipRoof: true,
    });

    // 2) Monumental Dark Reddish-Brown Brick 4F Upper Slab (5.4 -> 21.8m)
    G.extrudeVolume(bk, [outer], inners, colTop + 0.6, brickTop, {
      wallSlot: mDarkBrick,
      roofSlot: mRoof,
      solidSlot: mBrickSolid,
      solidShortEdges: true,
      solidEndThreshold: 14,
      skipRoof: true,
    });
    // Wide solid brick vertical piers separating full-height narrow recessed window slots!
    addRingFins(bk, G, outer, colTop + 0.6, brickTop, 5.2, 0.55, 1.45, mBrickSolid, 14.0);

    // 3) Continuous Pale White/Grey Vertical-Ribbed Roof Fascia / Plant Band (21.8 -> 25.4m)!
    const friezeOut = safeInset(G, outer, -0.35);
    const friezeIn = inners.map((r) => safeInset(G, r, 0.35));
    G.extrudeVolume(bk, [friezeOut], friezeIn, brickTop, H, {
      wallSlot: mRibbedFrieze,
      roofSlot: mRoof,
      capBottom: true,
      parapetH: 0.45,
    });
    // Antony Holloway sculptural vertical precast concrete ribs on roof frieze
    addRingFins(bk, G, friezeOut, brickTop + 0.15, H + 0.4, 2.8, 0.28, 0.24, mPaleConcrete, 14.0);

    // 4) Biomedical Rooftop HVAC Plant Housings & Fume Flues cleanly distributed on roof wings
    for (const [fx, fz, pw, pd] of [
      [-0.28, -0.26, 26, 12],
      [0.24, -0.26, 28, 12],
      [0.26, 0.22, 24, 14],
    ]) {
      F.box(bk, fx * ob.w, fz * ob.d, pw, pd, H + 0.05, H + 2.8, {
        wallSlot: mPaleConcrete,
        roofSlot: mRoof,
      });
    }

    return { geo: G.finalizeBuckets(bk), topY: H + 3.0 };
  };

  // ==========================================================================
  // 14. M35 — SCHUSTER BUILDING — Photo-Verified #28 + 10 OSM Parts!
  // ==========================================================================
  // Intersecting reddish-brown brick end-pier slabs with oxidized verdigris
  // pale-green copper cladding (#7BA899) on cornice/mullions/spandrels +
  // projecting front WINDOWLESS OCTAGONAL BLIND BRICK DRUM (0-5% WWR) capped
  // by a low faceted pyramidal verdigris-green copper roof + rooftop sculpture!
  REG['M35'] = function (b, spec, G) {
    const bk = G.createBuckets();
    const parts = b.osm_parts || [];

    const mRibbon = G.addCustomMaterial(bk, {
      color: '#84483A',
      color2: '#7BA899',
      kind: 'windowed',
      wwr: 0.52,
      bay_width_m: 4.8,
      window_style: 'horizontal_ribbon_band',
      glass_hex: '#2B3E4D',
      mullion_hex: '#6E9A8B',
      trim_hex: '#7BA899',
      nightGlow: 0.42,
    });
    const mBrickSolid = G.addCustomMaterial(bk, {
      color: '#864739',
      color2: '#713B2E',
      kind: 'brick',
      roughness: 0.86,
    });
    const mVerdigris = G.addCustomMaterial(bk, {
      color: '#7BA899',
      color2: '#648F80',
      kind: 'copper',
      roughness: 0.46,
      metalness: 0.36,
    });
    const mRoof = G.addCustomMaterial(bk, {
      color: '#767D7C',
      kind: 'solid',
      roughness: 0.85,
    });
    const mGlass = G.addCustomMaterial(bk, {
      color: '#46687E',
      kind: 'glass',
      roughness: 0.15,
      nightGlow: 0.55,
    });
    const mSculpture = G.addCustomMaterial(bk, {
      color: '#C2C8CC',
      kind: 'metal',
      roughness: 0.3,
      metalness: 0.65,
    });

    // Separate the 10 OSM parts cleanly by role to prevent Z-fighting:
    // - part[5]: hipped octagonal drum (area ~303, roof_shape==='hipped')
    // - low podiums (h <= 6): part[1], part[3]
    // - main tall slabs: part[0] (23.4m), part[2] (28.8m)
    // - upper stacked penthouses: part[4] (26.1m on part[0]), part[6,7,8] (29.7-30.6m on part[2])
    // - cylindrical stair shaft: part[9] (area ~9, h=25.2m)
    for (const pt of parts) {
      if (!pt.r || pt.r.length < 3) continue;
      if (pt.roof_shape === 'hipped' || (pt.area > 240 && pt.area < 360 && pt.h < 7)) {
        // ICONIC PROJECTING FRONT WINDOWLESS OCTAGONAL BLIND BRICK DRUM!
        const c = G.polygonCentroid(pt.r);
        let rSum = 0;
        for (const p of pt.r) rSum += Math.hypot(p[0] - c[0], p[1] - c[1]);
        const rad = Math.max(8.5, Math.min(10.8, rSum / pt.r.length));
        // 0% windows — completely SOLID blind reddish-brown brick octagonal drum!
        G.addOctagonalTower(bk, c[0], c[1], rad, 0.0, 8.2, mBrickSolid, mVerdigris, {
          angOffsetDeg: 22.5,
          cornice: true,
          trimSlot: mVerdigris,
          sides: 8,
        });
        // Low faceted 8-sided pyramidal oxidized verdigris pale-green copper roof!
        G.addPyramidalRoof(bk, c[0], c[1], rad * 2.02, rad * 2.02, 8.2, 11.4, 22.5, mVerdigris, {
          overhang: 0.45,
          sides: 8,
        });
        // Michael Piper slender metallic rooftop abstract sculpture finial
        G.addCylinder(bk, c[0], c[1], 0.28, 11.2, 13.8, 8, {
          wallSlot: mSculpture,
          roofSlot: mSculpture,
        });
      } else if ((pt.area || 0) < 20) {
        // Cylindrical stair shaft part[9]
        const c = G.polygonCentroid(pt.r);
        G.addCylinder(bk, c[0], c[1], 2.0, 0.0, pt.h || 25.0, 14, {
          wallSlot: mBrickSolid,
          roofSlot: mVerdigris,
        });
      } else if ((pt.h || 0) <= 6.5) {
        // Low 1.5F podium wings + glazed Schuster Annexe frontage
        G.extrudeVolume(bk, [pt.r], [], 0.0, 5.6, {
          wallSlot: pt.area > 800 ? mGlass : mRibbon,
          roofSlot: mRoof,
          solidSlot: mBrickSolid,
          trimSlot: mVerdigris,
          parapetH: 0.45,
        });
      } else if ((pt.h || 0) <= 24.5) {
        // Main east 6.5F slab (part[0])
        G.extrudeVolume(bk, [pt.r], [], 0.0, 23.4, {
          wallSlot: mRibbon,
          roofSlot: mRoof,
          solidSlot: mBrickSolid,
          trimSlot: mVerdigris,
          solidShortEdges: true,
          solidEndThreshold: 23,
        });
        // Verdigris copper cornice & upper fascia band!
        G.extrudeVolume(bk, [safeInset(G, pt.r, -0.28)], [], 22.2, 23.85, {
          wallSlot: mVerdigris,
          roofSlot: mRoof,
          capBottom: true,
        });
      } else if ((pt.area || 0) > 600) {
        // Main north 8F slab (part[2])
        G.extrudeVolume(bk, [pt.r], [], 0.0, 28.8, {
          wallSlot: mRibbon,
          roofSlot: mRoof,
          solidSlot: mBrickSolid,
          trimSlot: mVerdigris,
          solidShortEdges: true,
          solidEndThreshold: 17,
        });
        // Verdigris copper cornice & roof fascia band!
        G.extrudeVolume(bk, [safeInset(G, pt.r, -0.28)], [], 27.5, 29.25, {
          wallSlot: mVerdigris,
          roofSlot: mRoof,
          capBottom: true,
        });
      } else {
        // Stacked upper penthouses (part[4] on part[0], part[6,7,8] on part[2]) — start at roof!
        const y0 = pt.h < 27.5 ? 23.8 : 29.2;
        const y1 = Math.max(y0 + 1.8, pt.h + 0.6);
        G.extrudeVolume(bk, [safeInset(G, pt.r, 0.16)], [], y0, y1, {
          wallSlot: mVerdigris,
          roofSlot: mRoof,
        });
      }
    }

    return { geo: G.finalizeBuckets(bk), topY: 31.6 };
  };

  // ==========================================================================
  // 15. M36 — MAIN LIBRARY — Photo-Verified #28!
  // ==========================================================================
  // Clustered stepping vertical warm red-brown brick towers/slabs (28% WWR)
  // with wide BLIND brick tower faces separated by deep full-height vertical
  // recessed glazing slits, plus 1937 Portland-stone-base south wing, glazed
  // penthouse box, and Muriel Stott brown pyramidal courtyard hall!
  REG['M36'] = function (b, spec, G) {
    const bk = G.createBuckets();
    const outer = b.outers[0];
    const inners = b.inners || [];
    const parts = b.osm_parts || [];
    const ob = mainOBB(G, b);
    const F = makeFrame(G, ob);

    const mBrickWin = G.addCustomMaterial(bk, {
      color: '#935240',
      color2: '#7D4334',
      kind: 'windowed',
      wwr: 0.28,
      bay_width_m: 5.4,
      window_style: 'tall_vertical_slits',
      glass_hex: '#283844',
      mullion_hex: '#383431',
      trim_hex: '#D4CDC1',
      nightGlow: 0.42,
    });
    const mBrickBlind = G.addCustomMaterial(bk, {
      color: '#91503E',
      color2: '#7B4233',
      kind: 'brick',
      roughness: 0.86,
    });
    const mPortlandStone = G.addCustomMaterial(bk, {
      color: '#D8D1C4',
      color2: '#C5BDB0',
      kind: 'stone',
      roughness: 0.74,
    });
    const mGlass = G.addCustomMaterial(bk, {
      color: '#3F6076',
      kind: 'glass',
      roughness: 0.15,
      nightGlow: 0.62,
    });
    const mDarkFrame = G.addCustomMaterial(bk, {
      color: '#2B3036',
      kind: 'dark_steel',
      roughness: 0.42,
    });
    const mRoof = G.addCustomMaterial(bk, {
      color: '#7B7875',
      kind: 'solid',
      roughness: 0.88,
    });
    const mMurielRoof = G.addCustomMaterial(bk, {
      color: '#6E4D3B',
      kind: 'terracotta_tile',
      roughness: 0.78,
    });

    const baseH = 17.6;
    // 1) Main hollow double-courtyard library quadrangle (0 -> 17.6m)
    G.extrudeVolume(bk, [outer], inners, 0.0, baseH, {
      wallSlot: mBrickWin,
      roofSlot: mRoof,
      solidSlot: mBrickBlind,
      trimSlot: mPortlandStone,
      solidShortEdges: true,
      solidEndThreshold: 12,
      parapetH: 0.6,
    });

    // 2) Clustered Stepping Vertical BLIND Red-Brown Brick Towers separated by deep vertical glass slits!
    //    ob.w ~ 113.5m (NNW-SSE), ob.d ~ 75.0m (ENE-WSW)
    const sNorth = F.signX(-0.44, -0.90); // Burlington St north front
    // North & side stepping vertical blind brick tower bays (rising cleanly to 20.5 - 23.0m!)
    const towerClusters = [
      { lx: sNorth * (ob.w * 0.34), lz: -ob.d * 0.36, tw: 13.5, td: 13.5, h: 22.8 },
      { lx: sNorth * (ob.w * 0.14), lz: -ob.d * 0.38, tw: 12.0, td: 12.5, h: 21.4 },
      { lx: sNorth * (ob.w * 0.34), lz: ob.d * 0.36, tw: 13.5, td: 13.0, h: 22.2 },
      { lx: sNorth * (ob.w * 0.08), lz: ob.d * 0.38, tw: 12.5, td: 12.0, h: 20.8 },
      { lx: sNorth * (ob.w * 0.38), lz: 0.0, tw: 11.0, td: 14.0, h: 21.8 },
    ];
    for (const tc of towerClusters) {
      F.box(bk, tc.lx, tc.lz, tc.tw, tc.td, baseH - 0.1, tc.h, {
        wallSlot: mBrickBlind,
        roofSlot: mRoof,
      });
      // Deep full-height vertical recessed glazing slit right beside each blind brick tower!
      F.box(bk, tc.lx - sNorth * (tc.tw * 0.5 + 1.1), tc.lz, 2.0, tc.td - 1.4, 2.0, tc.h - 1.2, {
        wallSlot: mGlass,
        roofSlot: mDarkFrame,
      });
    }

    // 3) 1937 Portland-Stone-Base South Wing (south end -sNorth)
    const southLx = -sNorth * (ob.w * 0.43);
    F.box(bk, southLx, 0, 15.0, ob.d * 0.72, 0.0, 4.6, {
      wallSlot: mPortlandStone,
      roofSlot: mPortlandStone,
      skipRoof: true,
    });
    F.box(bk, southLx, 0, 15.6, ob.d * 0.73, baseH - 0.4, baseH + 0.55, {
      wallSlot: mPortlandStone,
      roofSlot: mRoof,
      capBottom: true,
    });

    // 4) Contemporary Glazed Ground Entrance Foyer on Burlington St + Glazed Rooftop Penthouse Box
    F.box(bk, sNorth * (ob.w * 0.5 + 1.6), 0, 4.2, 18.0, 0.0, 5.2, {
      wallSlot: mGlass,
      roofSlot: mDarkFrame,
    });
    F.box(bk, sNorth * (ob.w * 0.22), 0, 22.0, 16.0, baseH, 21.4, {
      wallSlot: mGlass,
      roofSlot: mDarkFrame,
    });

    // 5) 1978 Muriel Stott Centre (OSM part[0]) — Red-Brick Courtyard Hall + Brown Pyramidal Roof!
    const msPart = parts[0];
    if (msPart && msPart.r && msPart.r.length >= 4) {
      const c = G.polygonCentroid(msPart.r);
      const msOb = G.orientedFootprintBox(msPart.r);
      G.extrudeVolume(bk, [msPart.r], [], 0.0, 4.2, {
        wallSlot: mBrickBlind,
        roofSlot: mMurielRoof,
        skipRoof: true,
      });
      G.addPyramidalRoof(bk, c[0], c[1], msOb.w, msOb.d, 4.2, 10.6, msOb.angDeg, mMurielRoof, {
        overhang: 0.4,
        sides: 4,
      });
    }

    return { geo: G.finalizeBuckets(bk), topY: 23.0 };
  };

  // ==========================================================================
  // 16. M51 — MICHAEL SMITH BUILDING — Photo-Verified #28!
  // ==========================================================================
  // Crisp rectangular terracotta/orange-red brick "picture-frame" perimeter
  // enclosing a flush light-silver/grey composite metal cladding grid with 4F
  // continuous horizontal strip windows + dark charcoal setback plant level!
  REG['M51'] = function (b, spec, G) {
    const bk = G.createBuckets();
    const outer = b.outers[0];
    const inners = b.inners || [];
    const ob = mainOBB(G, b);
    const F = makeFrame(G, ob);

    const mSilverGrid = G.addCustomMaterial(bk, {
      color: '#C6CCD2',
      color2: '#B0B8C0',
      kind: 'windowed',
      wwr: 0.45,
      bay_width_m: 4.8,
      window_style: 'horizontal_ribbon_band',
      glass_hex: '#2F485A',
      mullion_hex: '#464E56',
      trim_hex: '#D4D9DE',
      nightGlow: 0.45,
    });
    const mTerracottaFrame = G.addCustomMaterial(bk, {
      color: '#B85D43',
      color2: '#9E4C35',
      kind: 'brick',
      roughness: 0.82,
    });
    const mDarkPlant = G.addCustomMaterial(bk, {
      color: '#3B4148',
      kind: 'ribbed_metal',
      roughness: 0.48,
      metalness: 0.45,
    });
    const mStack = G.addCustomMaterial(bk, {
      color: '#C2C8CE',
      kind: 'metal',
      roughness: 0.30,
      metalness: 0.60,
    });
    const mRoof = G.addCustomMaterial(bk, {
      color: '#50565E',
      kind: 'solid',
      roughness: 0.86,
    });

    const H = b.h || 18.2;

    // 1) Main 4F Hollow Courtyard Quadrangle in Light-Silver Anodised Composite Grid (0 -> 18.2m)
    G.extrudeVolume(bk, [outer], inners, 0.0, H, {
      wallSlot: mSilverGrid,
      roofSlot: mRoof,
      trimSlot: mTerracottaFrame,
    });

    // 2) CRISP TERRACOTTA / ORANGE-RED BRICK "PICTURE-FRAME" PERIMETER!
    //    Bottom terracotta plinth bar (0 -> 2.1m) + top terracotta cornice frame bar (16.7 -> 18.6m)
    const frameOut = safeInset(G, outer, -0.32);
    const frameIn = inners.map((r) => safeInset(G, r, 0.25));
    G.extrudeVolume(bk, [frameOut], frameIn, 0.0, 2.1, {
      wallSlot: mTerracottaFrame,
      roofSlot: mTerracottaFrame,
      skipRoof: true,
    });
    G.extrudeVolume(bk, [frameOut], frameIn, H - 1.45, H + 0.45, {
      wallSlot: mTerracottaFrame,
      roofSlot: mRoof,
      capBottom: true,
    });
    // Bold vertical terracotta brick corner & picture-frame side piers (proud +0.35m, ZERO Z-fighting!)
    const hw = ob.w * 0.5;
    const hd = ob.d * 0.5;
    for (const sX of [-1, 1]) {
      for (const sZ of [-1, 1]) {
        F.box(bk, sX * (hw - 2.6), sZ * (hd - 2.6), 6.0, 6.0, 0.0, H + 0.46, {
          wallSlot: mTerracottaFrame,
          roofSlot: mTerracottaFrame,
        });
      }
    }
    // Mid-facade terracotta vertical frame mullions dividing each facade into crisp framed silver panels
    for (const sZ of [-1, 1]) {
      F.box(bk, 0, sZ * (hd - 0.1), 4.8, 1.2, 0.0, H + 0.46, {
        wallSlot: mTerracottaFrame,
        roofSlot: mTerracottaFrame,
      });
    }
    for (const sX of [-1, 1]) {
      F.box(bk, sX * (hw - 0.1), 0, 1.2, 4.8, 0.0, H + 0.46, {
        wallSlot: mTerracottaFrame,
        roofSlot: mTerracottaFrame,
      });
    }

    // 3) Dark Charcoal Setback Rooftop Plant Level (18.4 -> 21.8m) + Stainless Fume Flues
    for (const [lx, lz, pw, pd] of [
      [-hw * 0.55, 0, 15.0, ob.d * 0.58],
      [hw * 0.55, 0, 15.0, ob.d * 0.58],
      [0, -hd * 0.62, ob.w * 0.42, 13.0],
      [0, hd * 0.62, ob.w * 0.42, 13.0],
    ]) {
      F.box(bk, lx, lz, pw, pd, H + 0.45, H + 3.4, {
        wallSlot: mDarkPlant,
        roofSlot: mRoof,
      });
    }
    // Grouped stainless fume-hood stacks
    for (let i = -2; i <= 2; i++) {
      F.cyl(bk, hw * 0.55, i * 6.5, 0.42, H + 3.4, H + 5.6, 8, {
        wallSlot: mStack,
        roofSlot: mDarkPlant,
      });
    }

    return { geo: G.finalizeBuckets(bk), topY: H + 5.8 };
  };

  // ==========================================================================
  // 17. M05 — MASDAR BUILDING (GEIC) — Photo-Verified #33!
  // ==========================================================================
  // Deeply cantilevered dark charcoal-grey 3rd floor (15-20% low ribbon, mostly
  // solid upper box) supported by angled WHITE cylindrical V-struts over an
  // 80-90% glass 2nd-floor curtain wall & silver/dark banded ground floor!
  REG['M05'] = function (b, spec, G) {
    const bk = G.createBuckets();
    const outer = b.outers[0];
    const ob = mainOBB(G, b);
    const F = makeFrame(G, ob);

    const mUpperCharcoal = G.addCustomMaterial(bk, {
      color: '#2B3037',
      color2: '#22262C',
      kind: 'windowed',
      wwr: 0.18,
      bay_width_m: 6.4,
      window_style: 'horizontal_ribbon_band',
      glass_hex: '#3E5C72',
      mullion_hex: '#1D2127',
      trim_hex: '#252930',
      nightGlow: 0.35,
    });
    const mCharcoalSolid = G.addCustomMaterial(bk, {
      color: '#2A2F36',
      kind: 'dark_steel',
      roughness: 0.40,
      metalness: 0.46,
    });
    const mGlass = G.addCustomMaterial(bk, {
      color: '#4B6F88',
      kind: 'glass',
      roughness: 0.14,
      metalness: 0.25,
      nightGlow: 0.68,
    });
    const mSilverBand = G.addCustomMaterial(bk, {
      color: '#A5ACB4',
      kind: 'metal',
      roughness: 0.36,
      metalness: 0.45,
    });
    const mWhiteStrut = G.addCustomMaterial(bk, {
      color: '#ECEFF2',
      kind: 'metal',
      roughness: 0.32,
      metalness: 0.35,
    });
    const mRoof = G.addCustomMaterial(bk, {
      color: '#636970',
      kind: 'solid',
      roughness: 0.85,
    });

    const H = b.h || 16.4;
    // 1) Ground Floor (0 -> 4.8m): Inset silver/dark banded industrial lab plinth
    const gRing = safeInset(G, outer, 2.2);
    G.extrudeVolume(bk, [gRing], [], 0.0, 4.8, {
      wallSlot: mSilverBand,
      roofSlot: mCharcoalSolid,
      skipRoof: true,
    });
    G.extrudeVolume(bk, [safeInset(G, outer, 2.05)], [], 0.0, 1.4, {
      wallSlot: mCharcoalSolid,
      roofSlot: mCharcoalSolid,
      skipRoof: true,
    });

    // 2) 2nd Floor (4.8 -> 10.6m): 85% Clear Curtain-Wall Glass Showcase Level!
    const f2Ring = safeInset(G, outer, 2.2);
    G.extrudeVolume(bk, [f2Ring], [], 4.8, 10.65, {
      wallSlot: mGlass,
      roofSlot: mCharcoalSolid,
      skipRoof: true,
    });
    addRingFins(bk, G, f2Ring, 4.8, 10.6, 4.4, 0.14, 0.14, mCharcoalSolid, 8.0);

    // 3) Deeply Cantilevered Dark Charcoal-Grey 3rd Floor Box (10.6 -> 16.4m)!
    G.extrudeVolume(bk, [outer], [], 10.6, H, {
      wallSlot: mUpperCharcoal,
      roofSlot: mRoof,
      solidSlot: mCharcoalSolid,
      solidShortEdges: true,
      solidEndThreshold: 14,
      capBottom: true,
      parapetH: 0.65,
    });

    // 4) Iconic ANGLED WHITE CYLINDRICAL V-STRUTS supporting the deep 3F cantilever!
    const strutPairs = 6;
    const sSouth = F.signZ(0.35, 0.94); // Mancunian Way frontage!
    const zBot = sSouth * (ob.d * 0.5 - 2.4);
    const zTop = sSouth * (ob.d * 0.5 - 0.55);
    for (let i = 0; i < strutPairs; i++) {
      const lx = -ob.w * 0.40 + (ob.w * 0.80 * i) / (strutPairs - 1);
      const basePt = F.pt3(lx, 0.0, zBot);
      const topL = F.pt3(lx - 2.6, 10.65, zTop);
      const topR = F.pt3(lx + 2.6, 10.65, zTop);
      addStrut3D(bk, G, mWhiteStrut, basePt, topL, 0.24, 8);
      addStrut3D(bk, G, mWhiteStrut, basePt, topR, 0.24, 8);
    }

    // Rooftop cleanroom plant enclosure & silver exhaust stacks
    F.box(bk, 0, -sSouth * 4.0, ob.w * 0.48, ob.d * 0.42, H, H + 2.8, {
      wallSlot: mCharcoalSolid,
      roofSlot: mRoof,
    });
    for (const sx of [-10, -4, 2, 8]) {
      F.cyl(bk, sx, -sSouth * 4.0, 0.52, H + 2.8, H + 5.2, 10, {
        wallSlot: mWhiteStrut,
        roofSlot: mCharcoalSolid,
      });
    }

    return { geo: G.finalizeBuckets(bk), topY: H + 5.4 };
  };

  // ==========================================================================
  // 18. M03 — JOHN GARSIDE BUILDING (MIB) — Split Limestone + Copper Wing!
  // ==========================================================================
  REG['M03'] = function (b, spec, G) {
    const bk = G.createBuckets();
    const ob = mainOBB(G, b);
    const F = makeFrame(G, ob);

    const mLimestone = G.addCustomMaterial(bk, {
      color: '#D2C8B6',
      color2: '#BFB4A0',
      kind: 'windowed',
      wwr: 0.40,
      bay_width_m: 4.8,
      window_style: 'electrophoretic_band_slits',
      glass_hex: '#466378',
      mullion_hex: '#3A4046',
      trim_hex: '#DFD6C5',
      nightGlow: 0.45,
    });
    const mLimestoneSolid = G.addCustomMaterial(bk, {
      color: '#D0C6B4',
      kind: 'stone',
      roughness: 0.78,
    });
    const mCopperLab = G.addCustomMaterial(bk, {
      color: '#6C5242',
      color2: '#5B6D62',
      kind: 'windowed',
      wwr: 0.30,
      bay_width_m: 5.2,
      window_style: 'electrophoretic_band_slits',
      glass_hex: '#3B5669',
      mullion_hex: '#363C42',
      trim_hex: '#574337',
      nightGlow: 0.38,
    });
    const mCopperSolid = G.addCustomMaterial(bk, {
      color: '#694F3F',
      color2: '#566A60',
      kind: 'copper',
      roughness: 0.52,
      metalness: 0.40,
    });
    const mGlass = G.addCustomMaterial(bk, {
      color: '#48687E',
      kind: 'glass',
      roughness: 0.15,
      nightGlow: 0.62,
    });
    const mLouvre = G.addCustomMaterial(bk, {
      color: '#5C646B',
      kind: 'ribbed_metal',
      roughness: 0.48,
      metalness: 0.45,
    });
    const mRoof = G.addCustomMaterial(bk, {
      color: '#6E7377',
      kind: 'solid',
      roughness: 0.85,
    });

    // ob.w ~ 92.1m (NNW-SSE along Princess St), ob.d ~ 57.6m (ENE-WSW)
    const sPrincess = F.signZ(-0.85, 0.53); // WSW toward Princess St!
    const wingH = 22.4;
    const totalH = b.h || 26.7;

    // 1) Street-facing Pale Buff Limestone Office Wing (Princess St side, ~44% of depth)
    const offD = ob.d * 0.40;
    const offLz = sPrincess * (ob.d * 0.5 - offD * 0.5);
    F.box(bk, 0, offLz, ob.w * 0.90, offD, 0.0, wingH, {
      wallSlot: mLimestone,
      roofSlot: mRoof,
      solidEnds: true,
      endSlot: mLimestoneSolid,
    });

    // 2) Full-Height Central Glazed Atrium Slot separating Limestone Office & Copper Lab Wings!
    const atrD = ob.d * 0.16;
    F.box(bk, 0, 0, ob.w * 0.82, atrD, 0.0, wingH + 1.4, {
      wallSlot: mGlass,
      roofSlot: mGlass,
    });

    // 3) Rear Patinated Bronze-Brown / Weathered Copper Laboratory Wing (~44% of depth)
    const labD = ob.d * 0.42;
    const labLz = -sPrincess * (ob.d * 0.5 - labD * 0.5);
    F.box(bk, 0, labLz, ob.w * 0.88, labD, 0.0, wingH, {
      wallSlot: mCopperLab,
      roofSlot: mRoof,
      solidEnds: true,
      endSlot: mCopperSolid,
    });

    // 4) Recessed 6th-Floor Metallic Louvered Plant Penthouse crowning the Copper Lab Wing!
    F.box(bk, 0, labLz, ob.w * 0.74, labD * 0.76, wingH, totalH, {
      wallSlot: mLouvre,
      roofSlot: mRoof,
    });

    return { geo: G.finalizeBuckets(bk), topY: totalH + 0.3 };
  };

  // ==========================================================================
  // 19. M39 — SIMON BUILDING (16 OSM Parts + Verdigris Copper Cladding & Caps!)
  // ==========================================================================
  // Photo-verified #33: 7F red-brown brick horizontal strip windows + sheer
  // blank red-brick end walls + pale mint/sea-green oxidized copper sheet-metal
  // roof fascia, gabled roof caps & rooftop penthouses (#95BEB3)!
  REG['M39'] = function (b, spec, G) {
    const bk = G.createBuckets();
    const parts = b.osm_parts || [];

    const mBrickRibbon = G.addCustomMaterial(bk, {
      color: '#935242',
      color2: '#7D4436',
      kind: 'windowed',
      wwr: 0.40,
      bay_width_m: 4.6,
      window_style: 'horizontal_ribbon_band',
      glass_hex: '#2B3E4C',
      mullion_hex: '#4A5258',
      trim_hex: '#B8B6AF',
      nightGlow: 0.42,
    });
    const mBrickBlank = G.addCustomMaterial(bk, {
      color: '#8E4E3E',
      color2: '#794133',
      kind: 'brick',
      roughness: 0.86,
    });
    const mVerdigris = G.addCustomMaterial(bk, {
      color: '#8CBAB0',
      color2: '#74A59A',
      kind: 'copper',
      roughness: 0.44,
      metalness: 0.36,
    });
    const mRoof = G.addCustomMaterial(bk, {
      color: '#7D8484',
      kind: 'solid',
      roughness: 0.86,
    });

    // Sort parts from lowest to highest, skipping tiny < 8m2 artifacts
    // Note: clamp OSM part[2]'s typo rh=22.4 to clean 2.6m shallow verdigris gable!
    const valid = parts.filter((p) => p.r && p.r.length >= 3 && (p.area || 0) >= 15);
    for (const pt of valid) {
      const hRaw = pt.h || 12.0;
      const isGabled = pt.roof_shape === 'gabled';
      // Offset small stacked rooftop boxes (parts 5, 6, 7, 8) to start cleanly above lower roofs
      let y0 = 0.0;
      let y1 = hRaw;
      let ring = pt.r;
      if (pt.area < 240 && hRaw >= 12.5) {
        y0 = hRaw > 25 ? 24.4 : 12.4;
        y1 = Math.max(y0 + 2.2, hRaw);
        ring = safeInset(G, pt.r, 0.14);
      } else if (pt.area < 80 && hRaw <= 7.0) {
        y0 = 5.4;
        y1 = 6.6;
        ring = safeInset(G, pt.r, 0.10);
      }
      const wallSlot = y0 > 12 ? mVerdigris : hRaw <= 6.5 ? mBrickBlank : mBrickRibbon;
      G.extrudeVolume(bk, [ring], [], y0, y1, {
        wallSlot,
        roofSlot: isGabled ? mVerdigris : mRoof,
        solidSlot: mBrickBlank,
        trimSlot: mVerdigris,
        solidShortEdges: true,
        solidEndThreshold: 19,
        skipRoof: isGabled,
        parapetH: isGabled ? 0 : 0.45,
      });
      // Verdigris copper fascia band on major wings
      if (y0 === 0 && hRaw >= 10.5) {
        G.extrudeVolume(bk, [safeInset(G, ring, -0.22)], [], y1 - 0.95, y1 + 0.25, {
          wallSlot: mVerdigris,
          roofSlot: mVerdigris,
          capBottom: true,
          skipRoof: isGabled,
        });
      }
      // Clean shallow verdigris copper gabled roof cap (clamping OSM rh typo cleanly!)
      if (isGabled) {
        const pob = G.orientedFootprintBox(ring);
        const ridgeH = Math.min(2.8, Math.max(1.4, pob.d * 0.13));
        G.addGabledRoof(bk, pob.cx, pob.cz, pob.w, pob.d, y1, y1 + ridgeH, pob.angDeg, mVerdigris, mVerdigris, {
          overhang: 0.35,
          ridgeAxis: 'w',
        });
      }
    }

    return { geo: G.finalizeBuckets(bk), topY: 29.2 };
  };

  // ==========================================================================
  // 20. M56 — AQA ("THE OCTAGON") — Octagonal Red-Brick + Olive Pyramidal Roof!
  // ==========================================================================
  REG['M56'] = function (b, spec, G) {
    const bk = G.createBuckets();
    const outer = b.outers[0];
    const octPart = (b.osm_parts || [])[0];

    const mBrickConc = G.addCustomMaterial(bk, {
      color: '#9C5442',
      color2: '#874636',
      kind: 'windowed',
      wwr: 0.32,
      bay_width_m: 4.6,
      window_style: 'horizontal_ribbon_concrete',
      glass_hex: '#304452',
      mullion_hex: '#454A50',
      trim_hex: '#D2CCC0',
      nightGlow: 0.42,
    });
    const mConcrete = G.addCustomMaterial(bk, {
      color: '#D2CCC0',
      kind: 'concrete',
      roughness: 0.74,
    });
    const mOliveRoof = G.addCustomMaterial(bk, {
      color: '#6B7352',
      color2: '#5B6244',
      kind: 'copper',
      roughness: 0.56,
      metalness: 0.24,
    });
    const mFlatRoof = G.addCustomMaterial(bk, {
      color: '#76797B',
      kind: 'solid',
      roughness: 0.88,
    });

    // 1) Lower 3F 1960s Brick & Concrete Perimeter Office Wings (0 -> 10.6m)
    G.extrudeVolume(bk, [outer], [], 0.0, 10.6, {
      wallSlot: mBrickConc,
      roofSlot: mFlatRoof,
      trimSlot: mConcrete,
      parapetH: 0.55,
      plinthH: 1.2,
    });

    // 2) Iconic Central 8-Sided Octagonal Drum (OSM w/1341616764, 10.6 -> 16.4m) + OLIVE Pyramidal Roof!
    let oCx = b.cx, oCz = b.cy, oR = 15.2;
    if (octPart && octPart.r && octPart.r.length >= 6) {
      const c = G.polygonCentroid(octPart.r);
      oCx = c[0];
      oCz = c[1];
      let rSum = 0;
      for (const p of octPart.r) rSum += Math.hypot(p[0] - oCx, p[1] - oCz);
      oR = Math.max(12.5, Math.min(16.2, rSum / octPart.r.length));
    }
    G.addOctagonalTower(bk, oCx, oCz, oR, 10.6, 16.4, mBrickConc, mOliveRoof, {
      angOffsetDeg: 22.5,
      cornice: true,
      trimSlot: mConcrete,
      sides: 8,
    });
    // Unmistakable 8-faceted pointed OLIVE-GREEN pyramidal roof (16.4 -> 23.0m)!
    G.addPyramidalRoof(bk, oCx, oCz, oR * 2.04, oR * 2.04, 16.4, 23.0, 22.5, mOliveRoof, {
      overhang: 0.55,
      sides: 8,
    });
    // Rooftop glazed lantern finial at apex
    G.addCylinder(bk, oCx, oCz, 1.4, 22.2, 23.8, 8, {
      wallSlot: mConcrete,
      roofSlot: mOliveRoof,
    });

    return { geo: G.finalizeBuckets(bk), topY: 23.9 };
  };

  // ==========================================================================
  // 21. M53 — AVILA HOUSE (1960 Sawtooth North-Light Roof!)
  // ==========================================================================
  REG['M53'] = function (b, spec, G) {
    const bk = G.createBuckets();
    const outer = b.outers[0];
    const ob = mainOBB(G, b);
    const F = makeFrame(G, ob);

    const mBrickMod = G.addCustomMaterial(bk, {
      color: '#9B5845',
      color2: '#864938',
      kind: 'windowed',
      wwr: 0.32,
      bay_width_m: 4.5,
      window_style: 'industrial_northlight_ribbon',
      glass_hex: '#314554',
      mullion_hex: '#464C52',
      trim_hex: '#CBC6BC',
      nightGlow: 0.42,
    });
    const mConcrete = G.addCustomMaterial(bk, {
      color: '#CBC6BC',
      kind: 'concrete',
      roughness: 0.76,
    });
    const mSawRoof = G.addCustomMaterial(bk, {
      color: '#5B626A',
      kind: 'ribbed_metal',
      roughness: 0.54,
      metalness: 0.36,
    });
    const mGlass = G.addCustomMaterial(bk, {
      color: '#46687E',
      kind: 'glass',
      roughness: 0.14,
      nightGlow: 0.62,
    });

    const eaveY = 10.2;
    const peakY = 13.4;

    // 1) 3-Storey Modernist Concrete & Exposed Warm Brick Body (0 -> 10.2m)
    G.extrudeVolume(bk, [outer], [], 0.0, eaveY, {
      wallSlot: mBrickMod,
      roofSlot: mSawRoof,
      trimSlot: mConcrete,
      solidSlot: mConcrete,
      solidShortEdges: true,
      solidEndThreshold: 12,
      corniceH: 0.42,
    });

    // 2) Signature 4-Bay North-Light SAWTOOTH ROOF Crown (10.2 -> 13.4m)!
    const sNorth = F.signX(-0.57, -0.82);
    const bays = 4;
    const spanW = ob.w * 0.90;
    const spanD = ob.d * 0.84;
    const bayW = spanW / bays;
    for (let i = 0; i < bays; i++) {
      const lx0 = -spanW * 0.5 + i * bayW;
      const lx1 = lx0 + bayW;
      // Peak sits near the north face (sNorth) of each sawtooth bay!
      const lxPeak = sNorth > 0 ? lx1 - bayW * 0.15 : lx0 + bayW * 0.15;
      const z0 = -spanD * 0.5;
      const z1 = spanD * 0.5;
      const pLow0 = F.pt3(sNorth > 0 ? lx0 : lx1, eaveY, z0);
      const pLow1 = F.pt3(sNorth > 0 ? lx0 : lx1, eaveY, z1);
      const pHigh0 = F.pt3(lxPeak, peakY, z0);
      const pHigh1 = F.pt3(lxPeak, peakY, z1);
      const pGlz0 = F.pt3(sNorth > 0 ? lx1 : lx0, eaveY, z0);
      const pGlz1 = F.pt3(sNorth > 0 ? lx1 : lx0, eaveY, z1);

      // Sloped dark-grey metal back pitch
      pushQuadOut(bk, G, mSawRoof, pLow0, pLow1, pHigh1, pHigh0, 0, 1, 0);
      // Steep north-facing glazed clerestory slope
      const nx = sNorth * F.ux, nz = sNorth * F.uz;
      pushQuadOut(bk, G, mGlass, pGlz0, pGlz1, pHigh1, pHigh0, nx, 0.25, nz);
      // Solid concrete end triangles closing each sawtooth ridge cleanly!
      pushTriOut(bk, G, mConcrete, pLow0, pGlz0, pHigh0, -F.vx, 0, -F.vz);
      pushTriOut(bk, G, mConcrete, pLow1, pGlz1, pHigh1, F.vx, 0, F.vz);
    }

    return { geo: G.finalizeBuckets(bk), topY: peakY + 0.2 };
  };

  // ==========================================================================
  // 22. M55 — AV HILL BUILDING (Blue-Grey Zinc + Central Skylight Atrium!)
  // ==========================================================================
  REG['M55'] = function (b, spec, G) {
    const bk = G.createBuckets();
    const outer = b.outers[0];
    const ob = mainOBB(G, b);
    const F = makeFrame(G, ob);

    const mZinc = G.addCustomMaterial(bk, {
      color: '#6F7982',
      color2: '#5D6770',
      kind: 'windowed',
      wwr: 0.38,
      bay_width_m: 4.8,
      window_style: 'curtain_wall_mullions',
      glass_hex: '#2D4657',
      mullion_hex: '#3C444C',
      trim_hex: '#B5BCC2',
      nightGlow: 0.45,
    });
    const mZincSolid = G.addCustomMaterial(bk, {
      color: '#6C7680',
      kind: 'metal',
      roughness: 0.42,
      metalness: 0.45,
    });
    const mTrim = G.addCustomMaterial(bk, {
      color: '#B5BCC2',
      kind: 'metal',
      roughness: 0.35,
      metalness: 0.50,
    });
    const mGlass = G.addCustomMaterial(bk, {
      color: '#466A82',
      kind: 'glass',
      roughness: 0.14,
      nightGlow: 0.62,
    });
    const mRoof = G.addCustomMaterial(bk, {
      color: '#7A8188',
      kind: 'solid',
      roughness: 0.85,
    });

    const H = b.h || 22.4;
    // Recessed glazed ground lobby + 5F pre-weathered blue-grey zinc lab envelope
    G.extrudeVolume(bk, [outer], [], 0.0, H, {
      wallSlot: mZinc,
      roofSlot: mRoof,
      solidSlot: mZincSolid,
      trimSlot: mTrim,
      glassSlot: mGlass,
      solidShortEdges: true,
      solidEndThreshold: 14,
      recessedGroundH: 4.2,
      recessDepth: 1.0,
      parapetH: 0.65,
    });

    // Prominent Central Raised Glazed Atrium Skylight Lantern (H -> H + 2.8m)
    F.box(bk, 0, 0, ob.w * 0.52, ob.d * 0.30, H, H + 2.4, {
      wallSlot: mTrim,
      roofSlot: mGlass,
    });
    F.pergola(bk, 0, 0, ob.w * 0.52, ob.d * 0.30, H + 2.4, 0.45, 7, 2, 0.22, mTrim);

    // Flanking louvered biomedical plant enclosures
    F.box(bk, -ob.w * 0.34, 0, ob.w * 0.18, ob.d * 0.52, H, H + 2.2, {
      wallSlot: mZincSolid,
      roofSlot: mRoof,
    });
    F.box(bk, ob.w * 0.34, 0, ob.w * 0.18, ob.d * 0.52, H, H + 2.2, {
      wallSlot: mZincSolid,
      roofSlot: mRoof,
    });

    // Enclosed 3F glazed steel sky-bridge stub extending west toward Stopford/Michael Smith
    const sWest = F.signZ(-0.84, 0.54);
    F.box(bk, 0, sWest * (ob.d * 0.5 + 3.4), 5.6, 7.0, 9.6, 13.4, {
      wallSlot: mGlass,
      roofSlot: mTrim,
      capBottom: true,
    });

    return { geo: G.finalizeBuckets(bk), topY: H + 3.0 };
  };

  // ==========================================================================
  // 23. M65 — CORE TECHNOLOGY FACILITY (White Rainscreen + Red Brick + Green Glass Skillion!)
  // ==========================================================================
  REG['M65'] = function (b, spec, G) {
    const bk = G.createBuckets();
    const outer = b.outers[0];
    const parts = b.osm_parts || [];
    const ob = mainOBB(G, b);
    const F = makeFrame(G, ob);

    const mWhitePanel = G.addCustomMaterial(bk, {
      color: '#DCE0E3',
      color2: '#C7CDD2',
      kind: 'windowed',
      wwr: 0.42,
      bay_width_m: 5.0,
      window_style: 'curtain_wall_mullions',
      glass_hex: '#36685B',
      mullion_hex: '#4A5258',
      trim_hex: '#C4C9CE',
      nightGlow: 0.45,
    });
    const mRedBrick = G.addCustomMaterial(bk, {
      color: '#A34C3B',
      color2: '#8B3E30',
      kind: 'windowed',
      wwr: 0.28,
      bay_width_m: 5.0,
      window_style: 'sparse_punched_rect',
      glass_hex: '#344B5A',
      mullion_hex: '#464C52',
      nightGlow: 0.35,
    });
    const mGreenGlass = G.addCustomMaterial(bk, {
      color: '#34896B',
      kind: 'glass',
      roughness: 0.14,
      metalness: 0.22,
      nightGlow: 0.65,
    });
    const mTrim = G.addCustomMaterial(bk, {
      color: '#B6BDC4',
      kind: 'metal',
      roughness: 0.38,
      metalness: 0.45,
    });
    const mRoof = G.addCustomMaterial(bk, {
      color: '#828890',
      kind: 'solid',
      roughness: 0.85,
    });

    const mainH = 22.0;
    // 1) Main 4F+plant Crisp White/Silver Biotech Hub (0 -> 22.0m)
    G.extrudeVolume(bk, [outer], [], 0.0, mainH, {
      wallSlot: mWhitePanel,
      roofSlot: mRoof,
      trimSlot: mTrim,
      glassSlot: mGreenGlass,
      recessedGroundH: 4.5,
      recessDepth: 1.0,
      parapetH: 0.6,
    });

    // Screened biotech HVAC plant penthouse on main roof
    F.box(bk, -ob.w * 0.12, -ob.d * 0.08, ob.w * 0.48, ob.d * 0.46, mainH, mainH + 4.4, {
      wallSlot: mTrim,
      roofSlot: mRoof,
    });

    // 2) Red-Brick Eastern Laboratory Wing (OSM part[0], colour=red, material=brick)
    //    Proud slightly outward by -0.14m inset? No, outset 0.14m so cleanly visible without Z-fighting!
    for (const pt of parts) {
      if (!pt.r || pt.r.length < 3) continue;
      if (pt.colour === 'red' || pt.material === 'brick') {
        const brickR = safeInset(G, pt.r, -0.15);
        G.extrudeVolume(bk, [brickR], [], 0.0, 25.4, {
          wallSlot: mRedBrick,
          roofSlot: mRoof,
          trimSlot: mTrim,
          parapetH: 0.55,
        });
      } else if (pt.colour === 'green' || pt.roof_shape === 'skillion') {
        // 3) Signature Projecting 1-Storey GREEN-TINTED GLASS SKILLION-ROOFED ATRIUM POD!
        const pob = G.orientedFootprintBox(pt.r);
        G.addBox(bk, pob.cx, pob.cz, pob.w, pob.d, 0.0, 5.2, pob.angDeg, {
          wallSlot: mGreenGlass,
          roofSlot: mGreenGlass,
          skipRoof: true,
        });
        G.addSkillionRoof(bk, pob.cx, pob.cz, pob.w + 0.5, pob.d + 0.5, 5.2, 8.2, pob.angDeg, mGreenGlass, mGreenGlass, {
          overhang: 0.35,
          slopeDir: '-z',
        });
      }
    }

    return { geo: G.finalizeBuckets(bk), topY: 26.8 };
  };

  // ==========================================================================
  // 24. M58 — THE ACADEMY (4 Exact OSM Parts: Red Brick + Turquoise + White Boxes!)
  // ==========================================================================
  REG['M58'] = function (b, spec, G) {
    const bk = G.createBuckets();
    const parts = b.osm_parts || [];

    const mRedBrick = G.addCustomMaterial(bk, {
      color: '#A34C3B',
      color2: '#8B3E2F',
      kind: 'brick',
      roughness: 0.86,
    });
    const mTurquoise = G.addCustomMaterial(bk, {
      color: '#469A9C',
      color2: '#398486',
      kind: 'ribbed_metal',
      roughness: 0.42,
      metalness: 0.32,
    });
    const mSilverBack = G.addCustomMaterial(bk, {
      color: '#C2C7CC',
      color2: '#ACB2B8',
      kind: 'ribbed_metal',
      roughness: 0.44,
      metalness: 0.34,
    });
    const mGlassFoyer = G.addCustomMaterial(bk, {
      color: '#3B5C72',
      kind: 'glass',
      roughness: 0.14,
      nightGlow: 0.68,
    });
    const mWhiteRoof = G.addCustomMaterial(bk, {
      color: '#DFE3E7',
      kind: 'solid',
      roughness: 0.80,
    });
    const mTrim = G.addCustomMaterial(bk, {
      color: '#3B4248',
      kind: 'dark_steel',
      roughness: 0.45,
    });

    // Base concert hall plinth across outer footprint (0 -> 4.6m, solid acoustic red brick)
    G.extrudeVolume(bk, [b.outers[0]], [], 0.0, 4.6, {
      wallSlot: mRedBrick,
      roofSlot: mWhiteRoof,
      trimSlot: mTrim,
      parapetH: 0.4,
    });

    // Render every distinctive OSM acoustic venue volume cleanly above 4.6m (or inset slightly to avoid Z-fighting!)
    for (const pt of parts) {
      if (!pt.r || pt.r.length < 3) continue;
      if (pt.colour === 'turquoise') {
        const r = safeInset(G, pt.r, 0.14);
        G.extrudeVolume(bk, [r], [], 4.6, 15.2, {
          wallSlot: mTurquoise,
          roofSlot: mWhiteRoof,
          trimSlot: mTrim,
          parapetH: 0.55,
        });
      } else if (pt.colour === '#bbbbbb') {
        const r = safeInset(G, pt.r, 0.14);
        G.extrudeVolume(bk, [r], [], 4.6, 15.0, {
          wallSlot: mSilverBack,
          roofSlot: mWhiteRoof,
          trimSlot: mTrim,
          parapetH: 0.55,
        });
      } else if (pt.material === 'glass') {
        const r = safeInset(G, pt.r, -0.15);
        G.extrudeVolume(bk, [r], [], 0.0, 11.4, {
          wallSlot: mGlassFoyer,
          roofSlot: mTrim,
          trimSlot: mTrim,
          parapetH: 0.35,
        });
      }
    }

    return { geo: G.finalizeBuckets(bk), topY: 15.8 };
  };

  // ==========================================================================
  // 25. M84 — ARMITAGE SPORTS CENTRE & M06 — SUGDEN SPORTS CENTRE
  // ==========================================================================
  // 85%-SOLID windowless large-span sports halls + external steel exoskeleton
  // frame (M84) / dark metal fascia (M06) + localized glazed entrance lobby!
  REG['M84'] = function (b, spec, G) {
    const bk = G.createBuckets();
    const ob = mainOBB(G, b);
    const F = makeFrame(G, ob);

    const mBrickSolid = G.addCustomMaterial(bk, {
      color: '#9C5543',
      color2: '#874636',
      kind: 'brick',
      roughness: 0.86,
    });
    const mMetalClad = G.addCustomMaterial(bk, {
      color: '#7C858E',
      color2: '#6B747D',
      kind: 'ribbed_metal',
      roughness: 0.44,
      metalness: 0.42,
    });
    const mSteelExo = G.addCustomMaterial(bk, {
      color: '#C2C9D0',
      kind: 'metal',
      roughness: 0.34,
      metalness: 0.55,
    });
    const mGlass = G.addCustomMaterial(bk, {
      color: '#436378',
      kind: 'glass',
      roughness: 0.14,
      nightGlow: 0.62,
    });
    const mRoof = G.addCustomMaterial(bk, {
      color: '#69727B',
      kind: 'ribbed_metal',
      roughness: 0.58,
      metalness: 0.30,
    });

    const H = b.h || 14.5;
    const W = ob.w;
    const D = ob.d;
    const hw = W * 0.5;
    const hd = D * 0.5;

    // 1) Main 85%-SOLID Double Sports Hall Box (~78% of depth):
    //    Lower half SOLID red-brown brick (0 -> 6.8m), upper half SOLID profiled grey metal (6.8 -> H)
    const hallD = D * 0.78;
    const hallLz = -D * 0.11;
    F.box(bk, 0, hallLz, W, hallD, 0.0, 6.8, {
      wallSlot: mBrickSolid,
      roofSlot: mRoof,
      skipRoof: true,
    });
    F.box(bk, 0, hallLz, W, hallD, 6.8, H, {
      wallSlot: mMetalClad,
      roofSlot: mRoof,
    });
    // High narrow clerestory strip slit near roof on sides
    F.box(bk, 0, hallLz, W + 0.16, hallD - 3.0, H - 2.2, H - 1.1, {
      wallSlot: mGlass,
      roofSlot: mSteelExo,
      skipRoof: true,
    });

    // 2) EXPRESSED EXTERNAL STRUCTURAL STEEL EXOSKELETON FRAME (Portal Columns + Overhead Roof Trusses!)
    const portals = 6;
    for (let i = 0; i < portals; i++) {
      const lx = -hw + 2.5 + ((W - 5.0) * i) / (portals - 1);
      // Pair of proud external steel portal columns flanking the sports hall
      F.box(bk, lx, hallLz - hallD * 0.5 - 0.45, 0.55, 0.85, 0.0, H + 1.35, {
        wallSlot: mSteelExo,
        roofSlot: mSteelExo,
      });
      F.box(bk, lx, hallLz + hallD * 0.5 + 0.45, 0.55, 0.85, 0.0, H + 1.35, {
        wallSlot: mSteelExo,
        roofSlot: mSteelExo,
      });
      // Overhead external steel portal roof-truss beam spanning clean across the roof!
      F.box(bk, lx, hallLz, 0.48, hallD + 1.8, H + 0.35, H + 1.35, {
        wallSlot: mSteelExo,
        roofSlot: mSteelExo,
        capBottom: true,
      });
    }

    // 3) Localized Glazed Reception & Split-Level Gym Wing facing Moseley Road (0 -> 9.2m)
    const lobD = D * 0.22;
    const lobLz = hd - lobD * 0.5;
    F.box(bk, 0, lobLz, W * 0.84, lobD, 0.0, 9.2, {
      wallSlot: mGlass,
      roofSlot: mRoof,
    });
    F.box(bk, 0, lobLz, W * 0.86, lobD + 0.4, 8.75, 9.55, {
      wallSlot: mSteelExo,
      roofSlot: mRoof,
      capBottom: true,
    });

    return { geo: G.finalizeBuckets(bk), topY: H + 1.5 };
  };

  REG['M06'] = function (b, spec, G) {
    const bk = G.createBuckets();
    const outer = b.outers[0];
    const ob = mainOBB(G, b);
    const F = makeFrame(G, ob);

    const mBrickSolid = G.addCustomMaterial(bk, {
      color: '#9E5544',
      color2: '#894737',
      kind: 'brick',
      roughness: 0.86,
    });
    const mDarkFascia = G.addCustomMaterial(bk, {
      color: '#434C56',
      color2: '#353D46',
      kind: 'ribbed_metal',
      roughness: 0.46,
      metalness: 0.42,
    });
    const mGlass = G.addCustomMaterial(bk, {
      color: '#3F5D72',
      kind: 'glass',
      roughness: 0.14,
      nightGlow: 0.62,
    });
    const mRoof = G.addCustomMaterial(bk, {
      color: '#73787E',
      kind: 'solid',
      roughness: 0.86,
    });

    const H = b.h || 18.5;
    const fasciaY = H - 3.0;
    // 1) Overwhelmingly SOLID 85% Windowless Warm Red-Brown Brick Sports Hall (0 -> 15.5m)
    G.extrudeVolume(bk, [outer], [], 0.0, fasciaY, {
      wallSlot: mBrickSolid,
      roofSlot: mRoof,
      skipRoof: true,
    });
    // Rhythmic vertical brick structural pilasters breaking up the monumental blank walls
    addRingFins(bk, G, outer, 0.0, fasciaY, 8.2, 0.42, 0.85, mBrickSolid, 14.0);

    // 2) Deep Dark Blue-Grey Metal Upper Roof Fascia Band (15.5 -> 18.5m)
    G.extrudeVolume(bk, [safeInset(G, outer, -0.32)], [], fasciaY, H, {
      wallSlot: mDarkFascia,
      roofSlot: mRoof,
      capBottom: true,
      parapetH: 0.45,
    });

    // 3) Recessed Clear-Glazed Entrance Foyer & Fitness Window Bay on Grosvenor St (NNW / SSE frontage)
    const sGros = F.signX(0.46, 0.89);
    F.box(bk, sGros * (ob.w * 0.5 + 0.5), 0, 2.2, 26.0, 0.0, 8.2, {
      wallSlot: mGlass,
      roofSlot: mDarkFascia,
    });
    F.box(bk, sGros * (ob.w * 0.5 + 1.1), 0, 3.6, 27.0, 7.9, 8.6, {
      wallSlot: mDarkFascia,
      roofSlot: mDarkFascia,
      capBottom: true,
    });

    // Rooftop air-handling units
    F.box(bk, 0, 0, ob.w * 0.38, ob.d * 0.24, H, H + 2.2, {
      wallSlot: mDarkFascia,
      roofSlot: mRoof,
    });

    return { geo: G.finalizeBuckets(bk), topY: H + 2.4 };
  };

  // ==========================================================================
  // 26. FF03 — UNSWORTH PARK RESIDENCES (9 Exact OSM Parts — Taylor Maxwell Cream Brick!)
  // ==========================================================================
  REG['FF03'] = function (b, spec, G) {
    const bk = G.createBuckets();
    const parts = b.osm_parts || [];

    const mCreamBrick = G.addCustomMaterial(bk, {
      color: '#D8CCB5',
      color2: '#C5B79E',
      kind: 'windowed',
      wwr: 0.36,
      bay_width_m: 4.2,
      window_style: 'contemporary_anthracite_punched',
      glass_hex: '#364D5E',
      mullion_hex: '#2C3138',
      trim_hex: '#3A3F46',
      nightGlow: 0.52,
    });
    const mCreamSolid = G.addCustomMaterial(bk, {
      color: '#D6C9B2',
      color2: '#C4B59B',
      kind: 'brick',
      roughness: 0.80,
    });
    const mAnthracite = G.addCustomMaterial(bk, {
      color: '#343940',
      kind: 'dark_steel',
      roughness: 0.44,
      metalness: 0.40,
    });
    const mGlass = G.addCustomMaterial(bk, {
      color: '#46687E',
      kind: 'glass',
      roughness: 0.14,
      nightGlow: 0.65,
    });
    const mRoof = G.addCustomMaterial(bk, {
      color: '#626870',
      kind: 'solid',
      roughness: 0.88,
    });

    let maxY = 18.0;
    const ringsToBuild = parts.length > 0 ? parts : (b.outers || []).map((r, i) => ({
      r,
      h: i === 0 ? 20.4 : 14.0,
      name: i === 0 ? 'Tawny' : 'Block',
    }));

    for (const pt of ringsToBuild) {
      if (!pt.r || pt.r.length < 3) continue;
      const isMeadow = (pt.name || '').indexOf('Meadow') >= 0 || (pt.h || 14) < 5.0;
      if (isMeadow) {
        // The Meadow 1F glazed communal amenity hub cleanly tucked at base
        G.extrudeVolume(bk, [pt.r], [], 0.0, 4.4, {
          wallSlot: mGlass,
          roofSlot: mRoof,
          trimSlot: mAnthracite,
          parapetH: 0.4,
        });
        continue;
      }
      const isTawny = (pt.name || '') === 'Tawny' || (pt.h || 0) >= 19.0;
      const H = isTawny ? 20.6 : 14.2;
      if (H > maxY) maxY = H;
      G.extrudeVolume(bk, [pt.r], [], 0.0, H, {
        wallSlot: mCreamBrick,
        roofSlot: mRoof,
        solidSlot: mCreamSolid,
        trimSlot: mAnthracite,
        solidShortEdges: true,
        solidEndThreshold: 11,
        parapetH: 0.55,
      });
      // Crisp dark anthracite coping rim & double-stacked soldier course accent band
      G.extrudeVolume(bk, [safeInset(G, pt.r, -0.14)], [], H + 0.35, H + 0.65, {
        wallSlot: mAnthracite,
        roofSlot: mRoof,
        capBottom: true,
        skipRoof: true,
      });
      // Vertical dark anthracite reveal pilasters accentuating modern courtyard facades
      addRingFins(bk, G, pt.r, 0.4, H, 8.8, 0.22, 0.32, mAnthracite, 12.0);
    }

    return { geo: G.finalizeBuckets(bk), topY: maxY + 0.8 };
  };

  // ==========================================================================
  // 27–33. BONUS 7 PHOTO-VERIFIED MID-CAMPUS MODERN LANDMARKS (Board #33!)
  // ==========================================================================

  // M17 — ARTHUR LEWIS BUILDING: 4F red-orange brick/terracotta grid split by
  // full-height teal-glass central atrium + setback 5F glazed penthouse under
  // deep overhanging bright-white roof fascia!
  REG['M17'] = function (b, spec, G) {
    const bk = G.createBuckets();
    const outer = b.outers[0];
    const ob = mainOBB(G, b);
    const F = makeFrame(G, ob);

    const mBrickGrid = G.addCustomMaterial(bk, {
      color: '#B65B40',
      color2: '#9E4B33',
      kind: 'windowed',
      wwr: 0.40,
      bay_width_m: 4.8,
      window_style: 'horizontal_ribbon_band',
      glass_hex: '#366972',
      mullion_hex: '#384048',
      trim_hex: '#ECEEEB',
      nightGlow: 0.45,
    });
    const mTealGlass = G.addCustomMaterial(bk, {
      color: '#347A82',
      kind: 'glass',
      roughness: 0.14,
      nightGlow: 0.65,
    });
    const mWhiteFascia = G.addCustomMaterial(bk, {
      color: '#ECEEEB',
      kind: 'metal',
      roughness: 0.32,
      metalness: 0.24,
    });
    const mDarkFrame = G.addCustomMaterial(bk, {
      color: '#363C44',
      kind: 'dark_steel',
      roughness: 0.42,
    });
    const mRoof = G.addCustomMaterial(bk, {
      color: '#7A7F85',
      kind: 'solid',
      roughness: 0.85,
    });

    const mainH = 14.2;
    G.extrudeVolume(bk, [outer], [], 0.0, mainH, {
      wallSlot: mBrickGrid,
      roofSlot: mRoof,
      trimSlot: mWhiteFascia,
      glassSlot: mTealGlass,
      recessedGroundH: 3.6,
      recessDepth: 0.9,
    });
    // Full-height teal-glass central atrium splitting the red-orange brick mass!
    F.box(bk, 0, 0, 12.5, ob.d + 0.5, 0.0, mainH + 0.3, {
      wallSlot: mTealGlass,
      roofSlot: mTealGlass,
    });
    // Setback 5F glazed penthouse (14.2 -> 17.8m)
    F.box(bk, 0, 0, ob.w * 0.72, ob.d * 0.64, mainH, 17.8, {
      wallSlot: mTealGlass,
      roofSlot: mRoof,
    });
    // Deep overhanging bright-white floating roof fascia canopy!
    F.box(bk, 0, 0, ob.w * 0.84, ob.d * 0.78, 17.6, 18.6, {
      wallSlot: mWhiteFascia,
      roofSlot: mRoof,
      capBottom: true,
    });
    F.box(bk, 0, 0, ob.w * 0.34, 6.0, 18.6, 19.3, {
      wallSlot: mDarkFrame,
      roofSlot: mTealGlass,
    });

    return { geo: G.finalizeBuckets(bk), topY: 19.4 };
  };

  // M33 — WILLIAMSON BUILDING (8 OSM Parts): 4-5F red-brown brick ribbon
  // windows + sheer solid windowless red-brick end wall w/ gold medallion +
  // full-height pale mint-green glazed stair slot!
  REG['M33'] = function (b, spec, G) {
    const bk = G.createBuckets();
    const parts = b.osm_parts || [];
    const ob = mainOBB(G, b);
    const F = makeFrame(G, ob);

    const mBrickWin = G.addCustomMaterial(bk, {
      color: '#944E3D',
      color2: '#7E4132',
      kind: 'windowed',
      wwr: 0.42,
      bay_width_m: 4.6,
      window_style: 'horizontal_ribbon_band',
      glass_hex: '#2C414E',
      mullion_hex: '#464E54',
      nightGlow: 0.42,
    });
    const mBrickBlank = G.addCustomMaterial(bk, {
      color: '#904B3A',
      color2: '#7A3E2F',
      kind: 'brick',
      roughness: 0.86,
    });
    const mMintGlass = G.addCustomMaterial(bk, {
      color: '#88B6AA',
      kind: 'glass',
      roughness: 0.16,
      nightGlow: 0.58,
    });
    const mGoldPlaque = G.addCustomMaterial(bk, {
      color: '#D4AC4E',
      kind: 'metal',
      roughness: 0.28,
      metalness: 0.72,
    });
    const mRoof = G.addCustomMaterial(bk, {
      color: '#73787D',
      kind: 'solid',
      roughness: 0.86,
    });

    for (const pt of parts) {
      if (!pt.r || pt.r.length < 3 || (pt.area || 0) < 20) continue;
      let y0 = 0.0;
      const y1 = pt.h || 14.0;
      let ring = pt.r;
      if (pt.area < 280 && y1 > 22) {
        y0 = 21.6;
        ring = safeInset(G, pt.r, 0.14);
      }
      const isGabled = pt.roof_shape === 'gabled' && y0 === 0;
      G.extrudeVolume(bk, [ring], [], y0, y1, {
        wallSlot: y0 > 0 ? mBrickBlank : mBrickWin,
        roofSlot: mRoof,
        solidSlot: mBrickBlank,
        solidShortEdges: true,
        solidEndThreshold: 19,
        skipRoof: isGabled,
        parapetH: isGabled ? 0 : 0.45,
      });
      if (isGabled) {
        const pob = G.orientedFootprintBox(ring);
        G.addGabledRoof(bk, pob.cx, pob.cz, pob.w, pob.d, y1, y1 + 1.8, pob.angDeg, mRoof, mBrickBlank, {
          overhang: 0.25,
          ridgeAxis: 'w',
        });
      }
    }
    // Full-height pale mint-green glazed stairwell slot + gold circular medallion on sheer blank end wall!
    const sOx = F.signZ(-0.88, 0.48);
    F.box(bk, -ob.w * 0.18, sOx * (ob.d * 0.42), 5.2, 6.4, 0.0, 21.8, {
      wallSlot: mMintGlass,
      roofSlot: mRoof,
    });
    // Subtle circular gold plaque accent on the sheer west blank brick end wall
    const plaquePt = F.pt3(-ob.w * 0.42, 11.5, sOx * (ob.d * 0.46));
    G.addBox(bk, plaquePt[0], plaquePt[2], 2.2, 0.25, 10.4, 12.6, ob.angDeg, {
      wallSlot: mGoldPlaque,
      roofSlot: mGoldPlaque,
    });

    return { geo: G.finalizeBuckets(bk), topY: 23.6 };
  };

  // M34 — ROSCOE BUILDING (8 OSM Parts): Crisp white concrete structural grid
  // (60% dark-framed modular windows) raised on recessed dark ground colonnade!
  REG['M34'] = function (b, spec, G) {
    const bk = G.createBuckets();
    const parts = b.osm_parts || [];

    const mWhiteGrid = G.addCustomMaterial(bk, {
      color: '#EAE8E2',
      color2: '#D8D5CE',
      kind: 'windowed',
      wwr: 0.60,
      bay_width_m: 4.4,
      window_style: 'curtain_wall_mullions',
      glass_hex: '#2A3B48',
      mullion_hex: '#2F343B',
      trim_hex: '#F2F0EA',
      nightGlow: 0.52,
    });
    const mWhiteConc = G.addCustomMaterial(bk, {
      color: '#EBE9E3',
      kind: 'concrete',
      roughness: 0.70,
    });
    const mDarkCol = G.addCustomMaterial(bk, {
      color: '#2B3038',
      kind: 'dark_steel',
      roughness: 0.45,
    });
    const mGlass = G.addCustomMaterial(bk, {
      color: '#344B5C',
      kind: 'glass',
      roughness: 0.15,
      nightGlow: 0.60,
    });
    const mRoof = G.addCustomMaterial(bk, {
      color: '#7A7D80',
      kind: 'solid',
      roughness: 0.86,
    });

    for (const pt of parts) {
      if (!pt.r || pt.r.length < 3 || (pt.area || 0) < 20) continue;
      if ((pt.area || 0) > 650 && (pt.h || 0) >= 15) {
        // Main 4F white concrete structural grid raised on recessed dark ground colonnade!
        const gR = safeInset(G, pt.r, 1.5);
        G.extrudeVolume(bk, [gR], [], 0.0, 4.25, {
          wallSlot: mGlass,
          roofSlot: mDarkCol,
          skipRoof: true,
        });
        addRingColonnade(bk, G, pt.r, 0.0, 4.25, 5.2, 0.30, 0.55, mWhiteConc, 6.0);
        G.extrudeVolume(bk, [pt.r], [], 4.2, 16.8, {
          wallSlot: mWhiteGrid,
          roofSlot: mRoof,
          trimSlot: mWhiteConc,
          capBottom: true,
          parapetH: 0.55,
        });
        // Crisp expressed white concrete vertical grid fins & horizontal floor ledges
        addRingFins(bk, G, pt.r, 4.2, 16.8, 4.4, 0.32, 0.28, mWhiteConc, 8.0);
        for (const fy of [4.2, 8.4, 12.6, 16.6]) {
          G.extrudeVolume(bk, [safeInset(G, pt.r, -0.22)], [], fy, fy + 0.35, {
            wallSlot: mWhiteConc,
            roofSlot: mWhiteConc,
            capBottom: true,
            skipRoof: fy < 16.0,
          });
        }
      } else if ((pt.h || 0) <= 6.5) {
        G.extrudeVolume(bk, [pt.r], [], 0.0, Math.max(4.4, pt.h), {
          wallSlot: mWhiteConc,
          roofSlot: mRoof,
          parapetH: 0.35,
        });
      } else {
        // Rooftop stair/lift towers started cleanly above roof
        const y0 = pt.h > 16.5 ? 16.8 : 0.0;
        const r = y0 > 0 ? safeInset(G, pt.r, 0.14) : pt.r;
        G.extrudeVolume(bk, [r], [], y0, Math.max(y0 + 2.0, pt.h), {
          wallSlot: mWhiteConc,
          roofSlot: mRoof,
        });
      }
    }

    return { geo: G.finalizeBuckets(bk), topY: 19.2 };
  };

  // M41 — CHEMISTRY BUILDING: 8F warm red-brown brick horizontal strip windows
  // + sheer blank red-brick end walls + pale mint/sea-green sheet-metal rooftop
  // penthouses (#9BC2B6) + bright-red vertical exhaust riser stack + stepped 4F wing!
  REG['M41'] = function (b, spec, G) {
    const bk = G.createBuckets();
    const outer = b.outers[0];
    const ob = mainOBB(G, b);
    const F = makeFrame(G, ob);

    const mBrickWin = G.addCustomMaterial(bk, {
      color: '#954E3E',
      color2: '#7F4032',
      kind: 'windowed',
      wwr: 0.44,
      bay_width_m: 4.8,
      window_style: 'horizontal_ribbon_band',
      glass_hex: '#2B3E4C',
      mullion_hex: '#464E54',
      trim_hex: '#9BC2B6',
      nightGlow: 0.42,
    });
    const mBrickBlank = G.addCustomMaterial(bk, {
      color: '#914B3B',
      color2: '#7C3E30',
      kind: 'brick',
      roughness: 0.86,
    });
    const mMintPlant = G.addCustomMaterial(bk, {
      color: '#9BC2B6',
      color2: '#82ADA0',
      kind: 'copper',
      roughness: 0.42,
      metalness: 0.34,
    });
    const mRedStack = G.addCustomMaterial(bk, {
      color: '#C63B2D',
      kind: 'metal',
      roughness: 0.38,
      metalness: 0.30,
    });
    const mRoof = G.addCustomMaterial(bk, {
      color: '#7A7F84',
      kind: 'solid',
      roughness: 0.86,
    });

    // Lower 4F lab podium across full footprint (0 -> 15.6m)
    G.extrudeVolume(bk, [outer], [], 0.0, 15.6, {
      wallSlot: mBrickWin,
      roofSlot: mRoof,
      solidSlot: mBrickBlank,
      solidShortEdges: true,
      solidEndThreshold: 22,
      parapetH: 0.55,
    });
    // Tall 8F Chemistry main slab rising cleanly along the primary spine (15.6 -> 32.0m)
    const slabW = ob.w * 0.82;
    const slabD = ob.d * 0.36;
    F.box(bk, 0, -ob.d * 0.14, slabW, slabD, 15.6, 32.0, {
      wallSlot: mBrickWin,
      roofSlot: mRoof,
      solidEnds: true,
      endSlot: mBrickBlank,
    });
    // Mint/sea-green sheet-metal roof fascia & rooftop penthouses (#9BC2B6)!
    F.box(bk, 0, -ob.d * 0.14, slabW + 0.45, slabD + 0.45, 31.2, 32.5, {
      wallSlot: mMintPlant,
      roofSlot: mRoof,
      capBottom: true,
    });
    F.box(bk, 0, -ob.d * 0.14, slabW * 0.62, slabD * 0.58, 32.5, 35.8, {
      wallSlot: mMintPlant,
      roofSlot: mRoof,
    });
    // Signature Bright-Red Vertical Exhaust Riser Stack rising cleanly up the flank!
    F.box(bk, slabW * 0.34, -ob.d * 0.14 + slabD * 0.5 + 1.1, 2.4, 2.2, 0.0, 36.8, {
      wallSlot: mRedStack,
      roofSlot: mRedStack,
    });

    return { geo: G.finalizeBuckets(bk), topY: 37.0 };
  };

  // M57 — ELLEN WILKINSON BUILDING: Tall 7F light beige-grey concrete grid slab
  // paired with a low 2F dark charcoal-grey textured concrete podium!
  REG['M57'] = function (b, spec, G) {
    const bk = G.createBuckets();
    const outer = b.outers[0];
    const ob = mainOBB(G, b);
    const F = makeFrame(G, ob);

    const mBeigeGrid = G.addCustomMaterial(bk, {
      color: '#CFCAC0',
      color2: '#BCB6AB',
      kind: 'windowed',
      wwr: 0.48,
      bay_width_m: 4.4,
      window_style: 'horizontal_ribbon_concrete',
      glass_hex: '#2E4352',
      mullion_hex: '#464C52',
      trim_hex: '#DCD8CF',
      nightGlow: 0.46,
    });
    const mBeigeSolid = G.addCustomMaterial(bk, {
      color: '#CCC7BD',
      kind: 'concrete',
      roughness: 0.76,
    });
    const mDarkPodium = G.addCustomMaterial(bk, {
      color: '#46494E',
      color2: '#373A3F',
      kind: 'concrete',
      roughness: 0.88,
    });
    const mRoof = G.addCustomMaterial(bk, {
      color: '#7A7D80',
      kind: 'solid',
      roughness: 0.86,
    });

    // Low 2F Dark Charcoal-Grey Textured Concrete Podium with sculpted relief ribs (0 -> 8.0m)
    G.extrudeVolume(bk, [outer], [], 0.0, 8.0, {
      wallSlot: mDarkPodium,
      roofSlot: mRoof,
      parapetH: 0.45,
    });
    addRingFins(bk, G, outer, 0.5, 7.8, 4.2, 0.28, 0.45, mDarkPodium, 12.0);

    // Tall 7F Light Beige-Grey Concrete Grid Slab rising cleanly above podium (8.0 -> 26.8m)
    F.box(bk, 0, -ob.d * 0.14, ob.w * 0.72, ob.d * 0.34, 8.0, 26.8, {
      wallSlot: mBeigeGrid,
      roofSlot: mRoof,
      solidEnds: true,
      endSlot: mBeigeSolid,
    });
    F.box(bk, 0, -ob.d * 0.14, ob.w * 0.48, ob.d * 0.24, 26.8, 29.2, {
      wallSlot: mBeigeSolid,
      roofSlot: mRoof,
    });

    return { geo: G.finalizeBuckets(bk), topY: 29.4 };
  };

  // M71 — JEAN McFARLANE BUILDING (2 OSM Parts): 7F warm sandy-tan/buff brick
  // (#C8B392) split by deep full-height vertical glazed slots + solid tan-brick end piers!
  REG['M71'] = function (b, spec, G) {
    const bk = G.createBuckets();
    const parts = b.osm_parts || [];
    const ob = mainOBB(G, b);
    const F = makeFrame(G, ob);

    const mTanBrick = G.addCustomMaterial(bk, {
      color: '#C8B392',
      color2: '#B59E7D',
      kind: 'windowed',
      wwr: 0.36,
      bay_width_m: 4.8,
      window_style: 'tall_vertical_slits',
      glass_hex: '#364F62',
      mullion_hex: '#464F59',
      trim_hex: '#D6C4A6',
      nightGlow: 0.46,
    });
    const mTanSolid = G.addCustomMaterial(bk, {
      color: '#C6B08E',
      color2: '#B29B79',
      kind: 'brick',
      roughness: 0.80,
    });
    const mGlass = G.addCustomMaterial(bk, {
      color: '#3D5F76',
      kind: 'glass',
      roughness: 0.15,
      nightGlow: 0.60,
    });
    const mRoof = G.addCustomMaterial(bk, {
      color: '#757B80',
      kind: 'solid',
      roughness: 0.86,
    });

    const H = b.h || 24.6;
    const basePart = parts[0];
    const topPart = parts[1];
    G.extrudeVolume(bk, [(basePart && basePart.r) || b.outers[0]], [], 0.0, 22.0, {
      wallSlot: mTanBrick,
      roofSlot: mRoof,
      solidSlot: mTanSolid,
      trimSlot: mTanSolid,
      solidShortEdges: true,
      solidEndThreshold: 14,
      parapetH: 0.55,
    });
    if (topPart && topPart.r) {
      G.extrudeVolume(bk, [safeInset(G, topPart.r, 0.15)], [], 22.0, 25.8, {
        wallSlot: mTanSolid,
        roofSlot: mRoof,
      });
    }
    // Deep full-height vertical glazed slots carving the sandy-tan brick volume
    for (const sZ of [-1, 1]) {
      F.box(bk, 0, sZ * (ob.d * 0.5 - 0.1), 4.6, 1.2, 0.0, 22.2, {
        wallSlot: mGlass,
        roofSlot: mTanSolid,
      });
    }

    return { geo: G.finalizeBuckets(bk), topY: 26.0 };
  };

  // M72 — GEORGE KENYON BUILDING: Slender 15F dark charcoal-grey metal front
  // (#3B4048, 34% vertical windows) paired with windowless solid warm tan-brick side flank!
  REG['M72'] = function (b, spec, G) {
    const bk = G.createBuckets();
    const ob = mainOBB(G, b);
    const F = makeFrame(G, ob);

    const mCharcoalFront = G.addCustomMaterial(bk, {
      color: '#3B4048',
      color2: '#2E333A',
      kind: 'windowed',
      wwr: 0.34,
      bay_width_m: 4.2,
      window_style: 'tall_vertical_slits',
      glass_hex: '#365266',
      mullion_hex: '#262A30',
      trim_hex: '#525862',
      nightGlow: 0.52,
    });
    const mTanBrickSolid = G.addCustomMaterial(bk, {
      color: '#C4A882',
      color2: '#B0946E',
      kind: 'brick',
      roughness: 0.82,
    });
    const mDarkMetal = G.addCustomMaterial(bk, {
      color: '#32373E',
      kind: 'dark_steel',
      roughness: 0.44,
      metalness: 0.45,
    });
    const mRoof = G.addCustomMaterial(bk, {
      color: '#646970',
      kind: 'solid',
      roughness: 0.86,
    });

    const H = b.h || 48.0;
    // Lower podium base (0 -> 7.2m) across full footprint
    G.extrudeVolume(bk, [b.outers[0]], [], 0.0, 7.2, {
      wallSlot: mDarkMetal,
      roofSlot: mRoof,
      parapetH: 0.4,
    });
    // Slender 15-Storey Tower: dark charcoal-grey metal front & windowless solid warm tan-brick side flanks!
    const tW = ob.w * 0.72;
    const tD = ob.d * 0.66;
    F.box(bk, 0, 0, tW, tD, 7.2, H, {
      wallSlot: mCharcoalFront,
      roofSlot: mRoof,
      solidEnds: true,
      endSlot: mTanBrickSolid,
    });
    // Crisp solid warm tan-brick vertical flank wing wrapping end face proudly (+0.25m)
    for (const sX of [-1, 1]) {
      F.box(bk, sX * (tW * 0.5 - 1.2), 0, 2.8, tD + 0.35, 7.2, H + 0.5, {
        wallSlot: mTanBrickSolid,
        roofSlot: mRoof,
      });
    }
    // Screened rooftop plant crown
    F.box(bk, 0, 0, tW * 0.64, tD * 0.64, H, H + 3.2, {
      wallSlot: mDarkMetal,
      roofSlot: mRoof,
    });

    return { geo: G.finalizeBuckets(bk), topY: H + 3.4 };
  };
})();
