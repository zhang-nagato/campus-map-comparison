/* ==========================================================================
   University of Manchester 3D Map — Heritage, Gothic & Historic Landmarks
   Photo-accurate multi-part 3D models registered on window.UOM_HERITAGE_MODELS
   using window.UOM_GEO (strict real-photo proportions, low WWR, zero Z-fighting).
   ========================================================================== */
(function () {
  'use strict';

  const REG = (window.UOM_HERITAGE_MODELS = window.UOM_HERITAGE_MODELS || {});

  function makeFrame(G, ob) {
    const o = G.localToWorld(ob.cx, ob.cz, ob.angDeg, 0, 0, 0);
    const px = G.localToWorld(ob.cx, ob.cz, ob.angDeg, 1, 0, 0);
    const pz = G.localToWorld(ob.cx, ob.cz, ob.angDeg, 0, 0, 1);
    const ux = px[0] - o[0], uz = px[2] - o[2];
    const vx = pz[0] - o[0], vz = pz[2] - o[2];
    return {
      cx: ob.cx, cz: ob.cz, w: ob.w, d: ob.d, ang: ob.angDeg,
      ux, uz, vx, vz,
      pt(lx, lz) { return [ob.cx + lx * ux + lz * vx, ob.cz + lx * uz + lz * vz]; },
      pt3(lx, y, lz) { return [ob.cx + lx * ux + lz * vx, y, ob.cz + lx * uz + lz * vz]; },
      toLocal(wx, wz) {
        const dx = wx - ob.cx, dz = wz - ob.cz;
        return [dx * ux + dz * uz, dx * vx + dz * vz];
      },
      signX(dx, dz) { return ux * dx + uz * dz >= 0 ? 1 : -1; },
      signZ(dx, dz) { return vx * dx + vz * dz >= 0 ? 1 : -1; },
      box(bk, lx, lz, bw, bd, y0, y1, opts) {
        if (bw <= 0.05 || bd <= 0.05 || y1 <= y0 + 0.01) return;
        const p = this.pt(lx, lz);
        G.addBox(bk, p[0], p[1], bw, bd, y0, y1, ob.angDeg, opts || {});
      },
      cyl(bk, lx, lz, r, y0, y1, segs, opts) {
        if (r <= 0.02 || y1 <= y0 + 0.01) return;
        const p = this.pt(lx, lz);
        G.addCylinder(bk, p[0], p[1], r, y0, y1, segs || 12, opts || {});
      },
      gable(bk, lx, lz, bw, bd, yBase, yPeak, rSlot, gSlot, opts) {
        const p = this.pt(lx, lz);
        G.addGabledRoof(bk, p[0], p[1], bw, bd, yBase, yPeak, ob.angDeg, rSlot, gSlot, opts || {});
      },
      hip(bk, lx, lz, bw, bd, yBase, yPeak, hipRatio, rSlot, opts) {
        const p = this.pt(lx, lz);
        G.addHippedRoof(bk, p[0], p[1], bw, bd, yBase, yPeak, ob.angDeg, hipRatio, rSlot, opts || {});
      },
      pyr(bk, lx, lz, bw, bd, yBase, yPeak, rSlot, opts) {
        const p = this.pt(lx, lz);
        G.addPyramidalRoof(bk, p[0], p[1], bw, bd, yBase, yPeak, ob.angDeg, rSlot, opts || {});
      },
      cone(bk, lx, lz, r, y0, y1, sides, rSlot, opts) {
        const p = this.pt(lx, lz);
        G.addConeSpire(bk, p[0], p[1], r, y0, y1, sides || 8, rSlot, opts || {});
      },
      oct(bk, lx, lz, r, y0, y1, wSlot, rSlot, opts) {
        const p = this.pt(lx, lz);
        G.addOctagonalTower(bk, p[0], p[1], r, y0, y1, wSlot, rSlot, opts || {});
      },
      colonnade(bk, lx0, lz0, lx1, lz1, y0, y1, count, radius, slot, opts) {
        const a = this.pt(lx0, lz0), b = this.pt(lx1, lz1);
        G.addColonnade(bk, a[0], a[1], b[0], b[1], y0, y1, count, radius, slot, opts || {});
      },
      buttresses(bk, lx, lz, bw, bd, y0, y1, count, slot, opts) {
        const p = this.pt(lx, lz);
        G.addButtresses(bk, p[0], p[1], bw, bd, y0, y1, ob.angDeg, count, slot, opts || {});
      },
    };
  }

  function addCrossGableRoof(G, bk, ring, yBase, yPeak, roofSlot, gableSlot, opts) {
    G.addPolygonPitchedRoof(bk, ring, yBase, yPeak, roofSlot, gableSlot, opts || { overhang: 0.25 });
  }

  // ==========================================================================
  // 1. M54 — HOLY NAME CHURCH (User's #1 explicit reference photo!)
  // ==========================================================================
  // Verified from Wikimedia Commons photo + 4 real OSM building:part polygons:
  // - Warm buff-ochre coursed sandstone lower block (82% solid masonry, sparse lancets!)
  // - Steep dark charcoal-grey Welsh slate nave roof + low pent side aisles + transepts
  // - Oxford Rd West Front: recessed pointed Gothic portal + steep triangular entrance gable
  //   + ONLY 2+2 tall paired lancet windows above (NO 4-storey office grid!)
  // - Front-left 5-sided baptistery chapel w/ steep slate roof & gilded IHS finial
  // - Front-left corner stair turret with tall conical dark-slate cap
  // - 1928 darker weathered grey-brown OCTAGONAL crossing tower rising to ~41m with
  //   FLAT crenellated parapet + 8 slender crocketed corner pinnacles + giant belfry arch
  //   & 12-spoke rose window (ABSOLUTELY NO pointy cone spire!)
  REG['M54'] = function (b, spec, G) {
    const bk = G.createBuckets();
    const ob = G.orientedFootprintBox(b.outers[0]);
    const F = makeFrame(G, ob);

    const ochreStone = G.addCustomMaterial(bk, { kind: 'stone', color: '#BCA67E', color2: '#A8916A', roughness: 0.88 });
    const darkTowerStone = G.addCustomMaterial(bk, { kind: 'stone', color: '#847A6C', color2: '#736A5D', roughness: 0.89 });
    const trimStone = G.addCustomMaterial(bk, { kind: 'stone', color: '#CEBC98', color2: '#BDA884', roughness: 0.85 });
    const darkSlate = G.addCustomMaterial(bk, { kind: 'slate', color: '#393E46', color2: '#2F343B', roughness: 0.84 });
    const stainedGlass = G.addCustomMaterial(bk, { kind: 'glass', color: '#2F3D4B', roughness: 0.22, metalness: 0.14, nightGlow: '#D99E4E' });
    const darkTimber = G.addCustomMaterial(bk, { kind: 'solid', color: '#3E2E24', roughness: 0.85 });
    const goldFinial = G.addCustomMaterial(bk, { kind: 'copper', color: '#C8A44E', roughness: 0.38, metalness: 0.65 });

    // Oxford Road is SW (-X direction along ob.angDeg ~ -33 deg; check sign toward (-20, 420))
    const sOx = F.signX(-20 - ob.cx, 420 - ob.cz); // points toward Oxford Road front!
    const sLeft = F.signZ(0 - ob.cx, 370 - ob.cz); // front-left (NW side facing university)

    // 1. Low Solid Sandstone Side-Aisle & Side-Chapel Perimeter Base (0 -> 9.2m, 85% SOLID!)
    G.extrudeVolume(bk, b.outers, b.inners, 0, 9.2, {
      wallSlot: ochreStone, roofSlot: darkSlate, trimSlot: trimStone, solidSlot: ochreStone,
      solidShortEdges: true, solidEndThreshold: 120, plinthH: 1.4, parapetH: 0.45,
      uvTileW: 16, uvTileH: 10,
    });

    // Locate real OSM nave / transept / tower / baptistery parts if present
    const parts = b.osm_parts || [];
    const navePart = parts.find(p => p.wid === '1341591486');
    const towerPart = parts.find(p => p.wid === '1341138714');
    const transPart = parts.find(p => p.wid === '1343601065');
    const chapPart = parts.find(p => p.wid === '1341138715');

    // 2. Tall Clerestory Nave (9.0 -> 18.0m) + Steep Dark Charcoal-Grey Slate Gabled Roof (18.0 -> 27.2m)
    const naveOB = navePart ? G.orientedFootprintBox(navePart.r) : { cx: ob.cx - sOx * 2, cz: ob.cz, w: 39.5, d: 13.4, angDeg: ob.angDeg };
    const nW = Math.max(36, naveOB.w);
    const nD = Math.max(13.2, naveOB.d);
    G.addBox(bk, naveOB.cx, naveOB.cz, nW, nD, 8.8, 18.2, naveOB.angDeg, {
      wallSlot: G.WALL, endSlot: ochreStone, solidEnds: true, skipRoof: true, uvTileW: 16.5, uvTileH: 10.5,
    });
    // Steep dark slate pitched nave roof covering full nave cleanly
    G.addGabledRoof(bk, naveOB.cx, naveOB.cz, nW + 0.4, nD + 0.5, 18.0, 27.6, naveOB.angDeg, darkSlate, ochreStone, { overhang: 0.35 });
    // Stepped stone nave buttresses with pinnacles along both clerestory sides
    G.addButtresses(bk, naveOB.cx, naveOB.cz, nW - 2, nD, 0, 18.2, naveOB.angDeg, 6, trimStone, { side: 'both', depth: 1.15, width: 0.85, stepped: true, pinnacleH: 2.2 });
    // Lower pent-roof side aisle slopes flanking the nave
    const nF = makeFrame(G, { cx: naveOB.cx, cz: naveOB.cz, w: nW, d: nD, angDeg: naveOB.angDeg });
    for (const side of [-1, 1]) {
      const pA = nF.pt(0, side * (nD * 0.5 + 3.4));
      G.addSkillionRoof(bk, pA[0], pA[1], nW - 4, 6.8, 8.8, 12.6, naveOB.angDeg, darkSlate, ochreStone, {
        overhang: 0.2, slopeDir: side > 0 ? '-z' : '+z',
      });
    }
    // Slender open octagonal stone flèche / lantern turret further back along nave ridge
    const flPos = nF.pt(-sOx * 11.5, 0);
    G.addOctagonalTower(bk, flPos[0], flPos[1], 1.35, 25.5, 31.8, trimStone, darkSlate, { spireH: 5.2, cornice: true, trimSlot: trimStone });

    // 3. North & South Transepts (gabled dark-slate cross wings)
    if (transPart) {
      const tOB = G.orientedFootprintBox(transPart.r);
      G.addBox(bk, tOB.cx, tOB.cz, tOB.w, tOB.d, 8.8, 17.4, tOB.angDeg, {
        wallSlot: ochreStone, endSlot: ochreStone, skipRoof: true,
      });
      G.addGabledRoof(bk, tOB.cx, tOB.cz, tOB.w + 0.3, tOB.d + 0.4, 17.2, 24.8, tOB.angDeg, darkSlate, ochreStone, { overhang: 0.3, ridgeAxis: 'd' });
    }

    // 4. Oxford Road Square Sandstone Westworks Block + Pointed Portal Gable + ONLY 2+2 Paired Lancets!
    const wfX = sOx * (ob.w * 0.5 - 7.0);
    const wfPos = F.pt(wfX, 0);
    const wfW = 13.5, wfD = 18.8;
    // Solid sandstone westworks lower block (0 -> 20.4m)
    F.box(bk, wfX, 0, wfW, wfD, 0, 20.4, { wallSlot: ochreStone, endSlot: ochreStone, roofSlot: darkSlate });
    // Westworks corner buttresses + crocketed right pinnacle
    F.buttresses(bk, wfX, 0, wfW, wfD, 0, 20.8, 2, trimStone, { side: 'both', depth: 1.0, width: 0.9, stepped: true, pinnacleH: 3.4 });
    // Deep recessed pointed portal + steep projecting triangular entrance gable on Oxford Road front
    const portalX = wfX + sOx * (wfW * 0.5 + 1.15);
    F.box(bk, portalX, 0, 2.5, 7.6, 0, 7.6, { wallSlot: trimStone, endSlot: trimStone, skipRoof: true });
    F.gable(bk, portalX, 0, 2.8, 7.8, 7.5, 13.0, darkSlate, trimStone, { overhang: 0.25, ridgeAxis: 'w' });
    // Twin dark timber church doors inside pointed recess
    F.box(bk, portalX + sOx * 1.12, 0, 0.35, 3.6, 0.6, 5.4, { wallSlot: darkTimber, endSlot: darkTimber, roofSlot: darkTimber });
    // ONLY 2+2 tall paired lancet windows on the middle stage above the portal (exact photo count!)
    const frontFaceX = wfX + sOx * (wfW * 0.5 + 0.16);
    for (const pairOff of [-3.6, 3.6]) {
      for (const lanOff of [-1.05, 1.05]) {
        F.box(bk, frontFaceX, pairOff + lanOff, 0.36, 1.35, 11.8, 17.6, { wallSlot: stainedGlass, endSlot: stainedGlass, roofSlot: trimStone });
      }
      // Subtle central pier between pairs
      F.box(bk, frontFaceX + sOx * 0.12, pairOff, 0.42, 0.45, 11.4, 18.2, { wallSlot: trimStone, endSlot: trimStone, roofSlot: trimStone });
    }
    // Central buttress dividing the 2+2 lancet pairs
    F.box(bk, frontFaceX + sOx * 0.28, 0, 0.75, 0.95, 10.5, 20.6, { wallSlot: trimStone, endSlot: trimStone, roofSlot: trimStone });
    // Stone cornice band + blind arcade frieze below tower transition
    F.box(bk, wfX, 0, wfW + 0.45, wfD + 0.45, 19.8, 20.65, { wallSlot: trimStone, endSlot: trimStone, roofSlot: trimStone });

    // 5. Front-Left Conical Slate-Capped Stair Turret + 5-Sided Polygonal Baptistery Chapel (Exact photo silhouette!)
    const turPos = F.pt(wfX + sOx * 4.8, sLeft * (wfD * 0.5 + 0.4));
    G.addOctagonalTower(bk, turPos[0], turPos[1], 2.3, 0, 22.2, ochreStone, darkSlate, { spireH: 6.2, cornice: true, trimSlot: trimStone });
    const bapPos = chapPart ? [G.orientedFootprintBox(chapPart.r).cx, G.orientedFootprintBox(chapPart.r).cz]
      : F.pt(wfX + sOx * 7.5, sLeft * (wfD * 0.5 + 5.2));
    G.addOctagonalTower(bk, bapPos[0], bapPos[1], 4.2, 0, 10.2, ochreStone, darkSlate, { sides: 5, spireH: 5.6, cornice: true, trimSlot: trimStone });
    // Gilded IHS sunburst finial atop the 5-sided baptistery roof
    G.addCylinder(bk, bapPos[0], bapPos[1], 0.22, 15.6, 17.6, 6, { wallSlot: goldFinial, roofSlot: goldFinial });

    // 6. Iconic 1928 Darker Weathered Grey-Brown OCTAGONAL Crossing/Belfry Tower (~41.5m!)
    // Exact photo traits: darker sandstone (#847A6C), stepped octagonal buttresses, giant belfry arch +
    // 12-spoke rose window on front face, FLAT crenellated parapet + 8 slender crocketed corner pinnacles (NO spire!)
    const twPos = towerPart ? [G.orientedFootprintBox(towerPart.r).cx, G.orientedFootprintBox(towerPart.r).cz] : wfPos;
    const twRad = 6.9;
    // Lower square-to-octagon broached transition plinth (19.5 -> 24.5m)
    G.addBox(bk, twPos[0], twPos[1], twRad * 1.85, twRad * 1.85, 19.2, 24.4, ob.angDeg, {
      wallSlot: darkTowerStone, endSlot: darkTowerStone, roofSlot: darkSlate,
    });
    // Main tall 1928 Octagonal Belfry Stage (24.0 -> 38.8m) with FLAT crenellated parapet & 8 tall corner pinnacles (up to 43.2m!)
    G.addOctagonalTower(bk, twPos[0], twPos[1], twRad, 24.0, 38.8, darkTowerStone, darkSlate, {
      angOffsetDeg: 22.5 + ob.angDeg,
      crenellated: true,
      merlonH: 1.25,
      pinnacles: true,
      pinnacleH: 4.4,
      pinnacleSlot: trimStone,
      spireH: 0, // Strictly FLAT parapet + 8 pinnacles, NO pointy spire!
      cornice: true,
      trimSlot: trimStone,
    });
    // Giant front belfry lancets + circular 12-spoke rose window recessed on the 4 cardinal octagonal faces
    for (let k = 0; k < 4; k++) {
      const a = (ob.angDeg + k * 90) * G.DEG;
      const fx = twPos[0] + Math.cos(a) * (twRad * 0.93);
      const fz = twPos[1] + Math.sin(a) * (twRad * 0.93);
      const faceAng = ob.angDeg + k * 90 + 90;
      // Twin dark belfry lancet openings + circular rose head
      G.addBox(bk, fx, fz, 3.6, 0.45, 26.8, 34.4, faceAng, { wallSlot: stainedGlass, endSlot: stainedGlass, roofSlot: darkTowerStone });
      G.addBox(bk, fx, fz, 0.55, 0.58, 26.6, 35.2, faceAng, { wallSlot: trimStone, endSlot: trimStone, roofSlot: trimStone });
      G.addBox(bk, fx, fz, 3.2, 0.48, 34.2, 36.8, faceAng, { wallSlot: stainedGlass, endSlot: stainedGlass, roofSlot: trimStone });
    }

    return { geo: G.finalizeBuckets(bk), topY: 43.5 };
  };

  // ==========================================================================
  // 2. OLD QUADRANGLE ENSEMBLE (User's #2 photo Alamy P4TPR7 + Street.png / Quad.png!)
  //    Golden-buff Darley Dale sandstone + WARM TERRACOTTA-RED clay tile pitched roofs
  //    + grey slate/lead skirts & conical turret spirelets!
  // ==========================================================================
  function makeOldQuadMaterials(G, bk) {
    return {
      terraRoof: G.addCustomMaterial(bk, { kind: 'terracotta_tile', color: '#B5573B', color2: '#9E482E', roughness: 0.80 }),
      greyLead: G.addCustomMaterial(bk, { kind: 'slate', color: '#6E7A85', color2: '#5B6670', roughness: 0.68, metalness: 0.14 }),
      sandSolid: G.addCustomMaterial(bk, { kind: 'stone', color: '#C6B092', color2: '#B59E7F', roughness: 0.86 }),
      sandTrim: G.addCustomMaterial(bk, { kind: 'stone', color: '#D7C5AA', color2: '#C5B092', roughness: 0.82 }),
      archDark: G.addCustomMaterial(bk, { kind: 'solid', color: '#2F2C29', roughness: 0.92 }),
      ridgeGlass: G.addCustomMaterial(bk, { kind: 'glass', color: '#5F7F96', roughness: 0.18, metalness: 0.22, nightGlow: '#E8C584' }),
      clockDial: G.addCustomMaterial(bk, { kind: 'clock_face', color: '#F2EBD9', nightGlow: '#FFE6A8' }),
    };
  }

  // M32 — WHITWORTH BUILDING (7-tier square Tower w/ NO clock on Oxford Rd,
  //       two-tone grey-skirt/terracotta-red spire + 4 grey corner spirelets + Queen's Arch!)
  REG['M32'] = function (b, spec, G) {
    const bk = G.createBuckets();
    const M = makeOldQuadMaterials(G, bk);
    const ob = G.orientedFootprintBox(b.outers[0]);
    const F = makeFrame(G, ob);
    const eaveH = 15.6;

    // 1. Main 3-storey Golden-Buff Darley Dale Sandstone Wing (skip flat roof!)
    G.extrudeVolume(bk, b.outers, b.inners, 0, eaveH, {
      wallSlot: G.WALL, roofSlot: M.terraRoof, trimSlot: M.sandTrim, solidSlot: M.sandSolid,
      solidShortEdges: true, solidEndThreshold: 14, plinthH: 1.2, corniceH: 0.55, skipRoof: true,
      uvTileW: 15.6, uvTileH: 11.4,
    });
    // Full-coverage steep warm TERRACOTTA-RED clay tile pitched roof + central ridge skylight (matches Quad.png!)
    addCrossGableRoof(G, bk, b.outers[0], eaveH - 0.1, eaveH + 7.2, M.terraRoof, M.sandSolid, { overhang: 0.28 });
    F.gable(bk, -4.5, 0, ob.w * 0.72, Math.min(18.5, ob.d * 0.78), eaveH, eaveH + 7.4, M.terraRoof, M.sandSolid, { overhang: 0.3 });
    // Central blue-grey glazed skylight ridge (exact Quad.png / Street.png feature!)
    F.gable(bk, -7.0, 0, ob.w * 0.52, 4.6, eaveH + 5.8, eaveH + 8.3, M.ridgeGlass, M.greyLead, { overhang: 0.1 });
    // 6 stepped pinnacled Gothic buttresses along the Oxford Rd frontage
    const sOx = F.signZ(-100 - ob.cx, 275 - ob.cz);
    F.buttresses(bk, -5.0, 0, ob.w * 0.72, ob.d, 0, eaveH + 0.6, 6, M.sandTrim, {
      side: sOx > 0 ? '+z' : '-z', depth: 0.85, width: 0.65, stepped: true, pinnacleH: 2.4,
    });
    G.addDormers(bk, ob.cx, ob.cz, ob.w * 0.68, Math.min(18.5, ob.d * 0.78), eaveH, eaveH + 7.4, ob.angDeg, 5, M.greyLead, M.sandTrim, {
      style: 'gabled', width: 1.5, height: 1.7, side: sOx > 0 ? '+z' : '-z', glassSlot: M.ridgeGlass,
    });

    // 2. ICONIC 7-TIER SQUARE WHITWORTH TOWER (at SE front corner facing Oxford Road: (-141.2, 258.7))
    // CRITICAL PHOTO FACT: NO CLOCK FACE ON WHITWORTH TOWER!
    // Crowned by two-tone grey-slate lower skirt + terracotta-red tiled upper pyramidal spire + 4 grey conical corner spirelets!
    const tCx = -141.2, tCz = 258.7, tAng = -27.5;
    const tW = 11.4, tD = 11.6;
    // Lower tower masonry shaft (0 -> 33.4m) with vertical gothic bays & stone stringcourses
    G.addBox(bk, tCx, tCz, tW, tD, 0, 33.4, tAng, {
      wallSlot: G.WALL, endSlot: G.WALL, roofSlot: M.greyLead, skipRoof: true, uvTileW: 11.4, uvTileH: 14.5,
    });
    // Heavy carved horizontal stone belt courses dividing the 7 tower tiers
    for (const ty of [6.8, 12.2, 17.6, 22.8, 28.0, 32.8]) {
      G.addBox(bk, tCx, tCz, tW + 0.45, tD + 0.45, ty, ty + 0.55, tAng, {
        wallSlot: M.sandTrim, endSlot: M.sandTrim, roofSlot: M.sandTrim,
      });
    }
    // Recessed pointed Gothic entrance archway at Tier 1 ground front
    const tf = makeFrame(G, { cx: tCx, cz: tCz, w: tW, d: tD, angDeg: tAng });
    const tFront = tf.signZ(-115 - tCx, 275 - tCz);
    tf.box(bk, 0, tFront * (tD * 0.5 + 0.08), 4.6, 0.5, 0, 5.4, { wallSlot: M.archDark, endSlot: M.archDark, roofSlot: M.sandTrim });
    // Two-tone Pyramidal Spire: cool blue-grey slate/lead lower skirt (33.4 -> 36.4m)
    G.addConeSpire(bk, tCx, tCz, tW * 0.72, 33.4, 36.6, 4, M.greyLead, { rTop: tW * 0.54, angOffsetDeg: 45 + tAng, capTop: true });
    // Steep TERRACOTTA-RED tiled upper truncated pyramidal spire (36.5 -> 43.2m)
    G.addConeSpire(bk, tCx, tCz, tW * 0.55, 36.5, 43.2, 4, M.terraRoof, { rTop: 1.6, angOffsetDeg: 45 + tAng, capTop: true });
    // Grey lead cresting cap + finial at apex (43.2 -> 45.4m)
    G.addConeSpire(bk, tCx, tCz, 1.75, 43.1, 44.6, 4, M.greyLead, { rTop: 0.25, angOffsetDeg: 45 + tAng, capTop: true });
    G.addCylinder(bk, tCx, tCz, 0.14, 44.4, 46.2, 6, { wallSlot: M.greyLead, roofSlot: M.greyLead });
    // 4 Octagonal Corner Turrets with cool grey-slate conical spirelets (exact Alamy & Street.png detail!)
    for (const sx of [-1, 1]) {
      for (const sz of [-1, 1]) {
        const cp = tf.pt(sx * (tW * 0.5 - 0.1), sz * (tD * 0.5 - 0.1));
        G.addOctagonalTower(bk, cp[0], cp[1], 1.45, 0, 34.4, M.sandTrim, M.greyLead, { spireH: 4.8, cornice: true, trimSlot: M.sandTrim });
      }
    }

    // 3. QUEEN'S ARCH GATEHOUSE LINK (between Whitworth Tower & Whitworth Hall, (-134.8, 270.4))
    const qaX = -134.8, qaZ = 270.4;
    const qaf = makeFrame(G, { cx: qaX, cz: qaZ, w: 12.6, d: 13.5, angDeg: tAng });
    // Stone gatehouse bridge above the carriageway arch (5.8 -> 13.8m) + piers flanking the dark vaulted arch
    qaf.box(bk, 0, 0, 12.6, 13.5, 5.6, 13.8, { wallSlot: M.sandSolid, endSlot: M.sandSolid, skipRoof: true });
    qaf.box(bk, -4.4, 0, 3.8, 13.5, 0, 5.8, { wallSlot: M.sandTrim, endSlot: M.sandTrim, skipRoof: true });
    qaf.box(bk, 4.4, 0, 3.8, 13.5, 0, 5.8, { wallSlot: M.sandTrim, endSlot: M.sandTrim, skipRoof: true });
    // Dark carriageway void beneath Queen's Arch
    qaf.box(bk, 0, 0, 4.9, 12.4, 0, 5.6, { wallSlot: M.archDark, endSlot: M.archDark, roofSlot: M.archDark });
    // Steep triangular front gable with 3 tall lancets + terracotta roof
    qaf.gable(bk, 0, 0, 12.8, 13.8, 13.6, 19.8, M.terraRoof, M.sandTrim, { overhang: 0.25, ridgeAxis: 'd' });
    // Twin octagonal turret piers flanking Queen's Arch with conical grey caps
    for (const sx of [-1, 1]) {
      const qp = qaf.pt(sx * 4.9, tFront * 6.4);
      G.addOctagonalTower(bk, qp[0], qp[1], 1.15, 0, 14.5, M.sandTrim, M.greyLead, { spireH: 3.4, cornice: false });
    }

    return { geo: G.finalizeBuckets(bk), topY: 46.5 };
  };

  // M31 — WHITWORTH HALL (Double-height ceremonial Gothic hall, pinnacled buttresses,
  //       steep warm terracotta-red pitched roof + twin grey-lead octagonal corner turrets!)
  REG['M31'] = function (b, spec, G) {
    const bk = G.createBuckets();
    const M = makeOldQuadMaterials(G, bk);
    const ob = G.orientedFootprintBox(b.outers[0]);
    const F = makeFrame(G, ob);
    const eaveH = 16.5;

    G.extrudeVolume(bk, b.outers, b.inners, 0, eaveH, {
      wallSlot: G.WALL, roofSlot: M.terraRoof, trimSlot: M.sandTrim, solidSlot: M.sandSolid,
      solidShortEdges: true, solidEndThreshold: 14, plinthH: 1.3, corniceH: 0.6, skipRoof: true,
      uvTileW: 16.8, uvTileH: 16.5, // Tall double-height lancet bays!
    });
    // Full-coverage steep terracotta-red clay tile pitched roof
    addCrossGableRoof(G, bk, b.outers[0], eaveH - 0.1, eaveH + 9.4, M.terraRoof, M.sandSolid, { overhang: 0.3 });
    F.gable(bk, 0, 0, ob.w * 0.94, Math.min(18.5, ob.d * 0.80), eaveH, eaveH + 9.6, M.terraRoof, M.sandSolid, { overhang: 0.32 });
    // Stepped pinnacled Gothic stone buttresses along Oxford Road & courtyard flanks
    F.buttresses(bk, 0, 0, ob.w * 0.88, Math.min(19.0, ob.d * 0.85), 0, eaveH + 0.8, 5, M.sandTrim, {
      side: 'both', depth: 0.95, width: 0.75, stepped: true, pinnacleH: 2.8,
    });
    // Small triangular grey-trimmed roof dormers (Alamy & Street.png detail!)
    G.addDormers(bk, ob.cx, ob.cz, ob.w * 0.78, Math.min(18.5, ob.d * 0.80), eaveH, eaveH + 9.6, ob.angDeg, 3, M.greyLead, M.sandTrim, {
      style: 'gabled', width: 1.6, height: 1.6, side: 'both', glassSlot: M.ridgeGlass,
    });
    // Twin iconic octagonal grey-lead-capped corner turrets at the SE Oxford Rd / Burlington St end!
    const sSE = F.signX(-105 - ob.cx, 315 - ob.cz);
    for (const sz of [-1, 1]) {
      const tp = F.pt(sSE * (ob.w * 0.44), sz * (ob.d * 0.34));
      G.addOctagonalTower(bk, tp[0], tp[1], 2.55, 0, 23.2, M.sandTrim, M.greyLead, { spireH: 6.4, cornice: true, trimSlot: M.sandTrim });
    }

    return { geo: G.finalizeBuckets(bk), topY: 30.2 };
  };

  // M29 — JOHN OWENS BUILDING (Old Quad West Range — terracotta pitched roofs + courtyard CLOCK gable!)
  REG['M29'] = function (b, spec, G) {
    const bk = G.createBuckets();
    const M = makeOldQuadMaterials(G, bk);
    const ob = G.orientedFootprintBox(b.outers[0]);
    const F = makeFrame(G, ob);
    const eaveH = 15.4;

    G.extrudeVolume(bk, b.outers, b.inners, 0, eaveH, {
      wallSlot: G.WALL, roofSlot: M.terraRoof, trimSlot: M.sandTrim, solidSlot: M.sandSolid,
      solidShortEdges: true, solidEndThreshold: 12, plinthH: 1.2, corniceH: 0.55, skipRoof: true,
      uvTileW: 15.2, uvTileH: 11.4,
    });
    // Full-coverage terracotta pitched roof over complex U/E polygon + articulated main & return wing gables
    addCrossGableRoof(G, bk, b.outers[0], eaveH - 0.1, eaveH + 6.4, M.terraRoof, M.sandSolid, { overhang: 0.25 });
    G.addGabledRoof(bk, -202, 299, 86, 14.5, eaveH, eaveH + 6.6, 63, M.terraRoof, M.sandSolid, { overhang: 0.28 });
    G.addGabledRoof(bk, -225, 267, 34, 12.2, eaveH, eaveH + 6.0, -27, M.terraRoof, M.sandSolid, { overhang: 0.28 });
    G.addGabledRoof(bk, -177, 336, 24, 11.5, eaveH, eaveH + 5.8, -27, M.terraRoof, M.sandSolid, { overhang: 0.28 });
    // Courtyard-facing Central Clock Gable (THIS is where the real Old Quadrangle clock sits — see Quad.png!)
    const sQuad = F.signZ(-165 - ob.cx, 285 - ob.cz);
    const cg = F.pt(0, sQuad * 5.2);
    G.addBox(bk, cg[0], cg[1], 11.5, 8.5, 0, eaveH + 2.2, ob.angDeg, { wallSlot: M.sandTrim, endSlot: M.sandTrim, skipRoof: true });
    G.addGabledRoof(bk, cg[0], cg[1], 11.8, 9.0, eaveH + 2.1, eaveH + 8.0, ob.angDeg, M.terraRoof, M.sandTrim, { overhang: 0.25, ridgeAxis: 'd' });
    // Circular illuminated courtyard clock face on the gable facing Old Quad!
    const cf = F.pt(0, sQuad * 9.7);
    G.addBox(bk, cf[0], cf[1], 2.5, 0.45, eaveH + 3.0, eaveH + 5.5, ob.angDeg, { wallSlot: M.clockDial, endSlot: M.clockDial, roofSlot: M.sandTrim });
    // Gothic stone ridge fleche + stone chimney stacks
    G.addOctagonalTower(bk, -202, 299, 1.3, eaveH + 5.8, eaveH + 10.2, M.sandTrim, M.greyLead, { spireH: 3.8, cornice: false });
    G.addChimneys(bk, -202, 299, 76, 12, eaveH + 5.5, 4, 63, M.sandSolid, M.sandTrim, { h: 3.6 });

    return { geo: G.finalizeBuckets(bk), topY: eaveH + 14.2 };
  };

  // M30 — BEYER BUILDING & M38 — CHRISTIE BUILDING (Old Quad North & South Ranges)
  function buildOldQuadRange(b, spec, G, eaveH, peakAdd) {
    const bk = G.createBuckets();
    const M = makeOldQuadMaterials(G, bk);
    const ob = G.orientedFootprintBox(b.outers[0]);
    G.extrudeVolume(bk, b.outers, b.inners, 0, eaveH, {
      wallSlot: G.WALL, roofSlot: M.terraRoof, trimSlot: M.sandTrim, solidSlot: M.sandSolid,
      solidShortEdges: true, solidEndThreshold: 12, plinthH: 1.1, corniceH: 0.5, skipRoof: true,
      uvTileW: 15.0, uvTileH: 11.4,
    });
    addCrossGableRoof(G, bk, b.outers[0], eaveH - 0.1, eaveH + peakAdd, M.terraRoof, M.sandSolid, { overhang: 0.28 });
    G.addGabledRoof(bk, ob.cx, ob.cz, ob.w * 0.92, Math.min(16.5, ob.d * 0.78), eaveH, eaveH + peakAdd + 0.3, ob.angDeg, M.terraRoof, M.sandSolid, { overhang: 0.3 });
    G.addDormers(bk, ob.cx, ob.cz, ob.w * 0.74, Math.min(16.5, ob.d * 0.78), eaveH, eaveH + peakAdd + 0.3, ob.angDeg, 3, M.terraRoof, M.sandTrim, { style: 'gabled', glassSlot: M.ridgeGlass });
    G.addChimneys(bk, ob.cx, ob.cz, ob.w * 0.72, 10, eaveH + peakAdd - 1.2, 3, ob.angDeg, M.sandSolid, M.sandTrim, { h: 3.4 });
    return { geo: G.finalizeBuckets(bk), topY: eaveH + peakAdd + 2.5 };
  }
  REG['M30'] = (b, spec, G) => buildOldQuadRange(b, spec, G, 15.2, 6.2);
  REG['M38'] = (b, spec, G) => buildOldQuadRange(b, spec, G, 14.5, 5.8);

  // M25 — MANCHESTER MUSEUM (Photo-verified #28: Waterhouse Gothic sandstone + steep dark slate
  //       main hall w/ fleche + twin-turreted central tower + terracotta flanking bays + 1927
  //       Portland-stone/brick Cafe Muse NW wing + Purcell 2023 emerald green-glazed terracotta wing!)
  REG['M25'] = function (b, spec, G) {
    const bk = G.createBuckets();
    const M = makeOldQuadMaterials(G, bk);
    const darkSlate = G.addCustomMaterial(bk, { kind: 'slate', color: '#414750', color2: '#353A42', roughness: 0.84 });
    const emeraldTerra = G.addCustomMaterial(bk, { kind: 'brick', color: '#3E7058', color2: '#315C47', roughness: 0.38, metalness: 0.10 });
    const creamStone = G.addCustomMaterial(bk, { kind: 'stone', color: '#E3DAC6', color2: '#D5CBB5', roughness: 0.82 });
    const ob = G.orientedFootprintBox(b.outers[0]);
    const F = makeFrame(G, ob);
    const eaveH = 16.0;

    G.extrudeVolume(bk, b.outers, b.inners, 0, eaveH, {
      wallSlot: G.WALL, roofSlot: darkSlate, trimSlot: M.sandTrim, solidSlot: M.sandSolid,
      solidShortEdges: true, solidEndThreshold: 12, plinthH: 1.2, corniceH: 0.55, skipRoof: true,
      uvTileW: 15.0, uvTileH: 12.0,
    });
    // Full-coverage dark-grey slate pitched roof over main Gothic hall + terracotta flanking SE section
    addCrossGableRoof(G, bk, b.outers[0], eaveH - 0.1, eaveH + 6.5, darkSlate, M.sandSolid, { overhang: 0.25 });
    const sSE = F.signX(-165 - ob.cx, 215 - ob.cz);
    // Main hall dark slate steep gable + central fleche spirelet
    F.gable(bk, -sSE * 6, 0, ob.w * 0.52, Math.min(18.5, ob.d * 0.78), eaveH, eaveH + 7.2, darkSlate, M.sandSolid, { overhang: 0.3 });
    const fl = F.pt(-sSE * 6, 0);
    G.addOctagonalTower(bk, fl[0], fl[1], 1.4, eaveH + 6.4, eaveH + 11.0, M.sandTrim, darkSlate, { spireH: 4.2, cornice: false });
    // SE terracotta-roofed Gothic bays joining Whitworth Building
    F.gable(bk, sSE * (ob.w * 0.30), 0, ob.w * 0.34, Math.min(18.0, ob.d * 0.76), eaveH, eaveH + 6.8, M.terraRoof, M.sandSolid, { overhang: 0.28 });
    // Central twin-turreted Gothic tower facing Oxford Rd
    const sOx = F.signZ(-140 - ob.cx, 195 - ob.cz);
    const twP = F.pt(sSE * 6.5, sOx * (ob.d * 0.22));
    G.addBox(bk, twP[0], twP[1], 11.0, 10.5, 0, 22.8, ob.angDeg, { wallSlot: G.WALL, endSlot: M.sandSolid, skipRoof: true });
    G.addGabledRoof(bk, twP[0], twP[1], 11.4, 10.8, 22.6, 27.2, ob.angDeg, darkSlate, M.sandTrim, { overhang: 0.25 });
    for (const sx of [-4.8, 4.8]) {
      const p2 = F.pt(sSE * 6.5 + sx, sOx * (ob.d * 0.44));
      G.addOctagonalTower(bk, p2[0], p2[1], 1.45, 0, 23.2, M.sandTrim, M.greyLead, { spireH: 4.5, cornice: true, trimSlot: M.sandTrim });
    }
    // 1927 NW Cream Portland-Stone Cafe Muse corner extension
    const nwP = F.pt(-sSE * (ob.w * 0.40), sOx * 1.5);
    G.addBox(bk, nwP[0], nwP[1], 15.0, 17.5, 0, 14.8, ob.angDeg, { wallSlot: creamStone, endSlot: creamStone, roofSlot: darkSlate });
    // Purcell 2023 EMERALD GREEN-GLAZED TERRACOTTA Courtyard Wing (#3E7058) projecting cleanly into SW courtyard!
    G.addBox(bk, -189.2, 211.0, 22.0, 11.2, 0, 12.2, 61.1, {
      wallSlot: emeraldTerra, endSlot: emeraldTerra, roofSlot: M.greyLead,
    });
    G.addBox(bk, -189.2, 211.0, 22.4, 11.6, 11.8, 12.6, 61.1, { wallSlot: M.sandTrim, endSlot: M.sandTrim, roofSlot: M.sandTrim });
    G.addGabledRoof(bk, -189.2, 211.0, 14.0, 5.2, 12.4, 14.4, 61.1, M.ridgeGlass, M.greyLead, { overhang: 0.1 });

    return { geo: G.finalizeBuckets(bk), topY: 28.0 };
  };

  // ==========================================================================
  // 3. M80 — SACKVILLE STREET BUILDING (Photo-verified #22: Edwardian Baroque
  //    red-orange Accrington brick + buff terracotta + steep dark Welsh slate roofs
  //    + gabled brick dormers + pale-green copper cupola/Godlee Observatory + stepped square tower!)
  // ==========================================================================
  REG['M80'] = function (b, spec, G) {
    const bk = G.createBuckets();
    const ob = G.orientedFootprintBox(b.outers[0]);
    const F = makeFrame(G, ob);
    const eaveH = 22.0;

    const redBrick = G.addCustomMaterial(bk, { kind: 'brick', color: '#A84836', color2: '#923C2C', roughness: 0.86 });
    const terracotta = G.addCustomMaterial(bk, { kind: 'stone', color: '#DEC398', color2: '#CAAE82', roughness: 0.80 });
    const welshSlate = G.addCustomMaterial(bk, { kind: 'slate', color: '#3E4752', color2: '#333B45', roughness: 0.82 });
    const copperPatina = G.addCustomMaterial(bk, { kind: 'copper', color: '#5F9E88', color2: '#4E8773', roughness: 0.48, metalness: 0.42 });

    // Main 4-storey courtyard palace body (with clean terracotta plinth & cornice bands)
    G.extrudeVolume(bk, b.outers, b.inners, 0, eaveH, {
      wallSlot: G.WALL, roofSlot: welshSlate, trimSlot: terracotta, solidSlot: redBrick,
      solidShortEdges: false, plinthH: 3.2, corniceH: 0.85, skipRoof: true,
      uvTileW: 15.0, uvTileH: 13.5,
    });
    // Full-coverage dark Welsh slate pitched roofs across all wings (perimeter courtyard form)
    const wingD = 20.5;
    F.gable(bk, 0, -ob.d * 0.5 + wingD * 0.52, ob.w * 0.96, wingD, eaveH, eaveH + 6.8, welshSlate, redBrick, { overhang: 0.35 });
    F.gable(bk, 0, ob.d * 0.5 - wingD * 0.52, ob.w * 0.96, wingD, eaveH, eaveH + 6.8, welshSlate, redBrick, { overhang: 0.35 });
    F.gable(bk, -ob.w * 0.5 + wingD * 0.52, 0, wingD, ob.d * 0.90, eaveH, eaveH + 6.6, welshSlate, redBrick, { overhang: 0.35, ridgeAxis: 'd' });
    F.gable(bk, ob.w * 0.5 - wingD * 0.52, 0, wingD, ob.d * 0.90, eaveH, eaveH + 6.6, welshSlate, redBrick, { overhang: 0.35, ridgeAxis: 'd' });
    // Central recessed glass atrium/courtyard infill
    F.box(bk, 0, 0, ob.w - wingD * 2.05, ob.d - wingD * 2.05, 0, 14.5, { wallSlot: redBrick, endSlot: redBrick, roofSlot: welshSlate });

    // Gabled red-brick dormers along the grand Sackville Street & Whitworth Street elevations
    G.addDormers(bk, F.pt(0, -ob.d * 0.5 + wingD * 0.52)[0], F.pt(0, -ob.d * 0.5 + wingD * 0.52)[1], ob.w * 0.78, wingD, eaveH, eaveH + 6.8, ob.angDeg, 6, welshSlate, redBrick, { style: 'gabled', width: 3.0, height: 2.8, side: 'both' });
    G.addDormers(bk, F.pt(0, ob.d * 0.5 - wingD * 0.52)[0], F.pt(0, ob.d * 0.5 - wingD * 0.52)[1], ob.w * 0.78, wingD, eaveH, eaveH + 6.8, ob.angDeg, 6, welshSlate, redBrick, { style: 'gabled', width: 3.0, height: 2.8, side: 'both' });

    // Dominant flat-capped stepped square corner tower (Sackville St / Granby Row SW corner)
    const swT = F.pt(-ob.w * 0.44, ob.d * 0.41);
    G.addBox(bk, swT[0], swT[1], 14.5, 14.5, 0, 32.5, ob.angDeg, { wallSlot: G.WALL, endSlot: G.WALL, roofSlot: terracotta });
    G.addBox(bk, swT[0], swT[1], 15.2, 15.2, 31.8, 33.2, ob.angDeg, { wallSlot: terracotta, endSlot: terracotta, roofSlot: terracotta });
    G.addBox(bk, swT[0], swT[1], 10.6, 10.6, 33.2, 36.8, ob.angDeg, { wallSlot: terracotta, endSlot: terracotta, roofSlot: welshSlate });

    // Iconic Pale-Green Weathered Copper Cupola & Godlee Observatory Dome!
    const godlee = F.pt(-ob.w * 0.42, -ob.d * 0.40);
    G.addBox(bk, godlee[0], godlee[1], 13.0, 13.0, 0, 29.0, ob.angDeg, { wallSlot: G.WALL, endSlot: G.WALL, roofSlot: terracotta });
    G.addOctagonalTower(bk, godlee[0], godlee[1], 5.2, 29.0, 32.5, terracotta, copperPatina, { cornice: true, trimSlot: terracotta });
    G.addDome(bk, godlee[0], godlee[1], 5.0, 5.0, 32.4, 5.8, 16, 8, copperPatina, ob.angDeg);

    // East corner pavilion bays + central Sackville Street pedimented terracotta entrance arch
    for (const sz of [-1, 1]) {
      const ep = F.pt(ob.w * 0.43, sz * ob.d * 0.40);
      G.addBox(bk, ep[0], ep[1], 12.8, 12.8, 0, 27.5, ob.angDeg, { wallSlot: G.WALL, endSlot: G.WALL, skipRoof: true });
      G.addHippedRoof(bk, ep[0], ep[1], 13.2, 13.2, 27.4, 32.8, ob.angDeg, 0.28, welshSlate);
    }
    const entP = F.pt(0, -ob.d * 0.5 - 0.8);
    G.addBox(bk, entP[0], entP[1], 16.0, 3.2, 0, 24.5, ob.angDeg, { wallSlot: terracotta, endSlot: terracotta, skipRoof: true });
    G.addGabledRoof(bk, entP[0], entP[1], 16.4, 3.8, 24.4, 30.2, ob.angDeg, welshSlate, terracotta, { overhang: 0.25, ridgeAxis: 'd' });

    return { geo: G.finalizeBuckets(bk), topY: 38.6 };
  };

  // ==========================================================================
  // 4. M83 — JOHN RYLANDS RESEARCH INSTITUTE AND LIBRARY (Deansgate)
  //    Photo-verified #28: Dark reddish-brown/plum Penrith sandstone Gothic cathedral
  //    library (30% tracery), steep dark-grey slate nave roof w/ skylights, tall
  //    asymmetrical square tower & crenellated octagonal corner turrets (4 OSM parts!)
  // ==========================================================================
  REG['M83'] = function (b, spec, G) {
    const bk = G.createBuckets();
    const ob = G.orientedFootprintBox(b.outers[0]);
    const F = makeFrame(G, ob);
    const eaveH = 18.2;

    const plumSand = G.addCustomMaterial(bk, { kind: 'stone', color: '#8A4B3E', color2: '#753D32', roughness: 0.88 });
    const plumTrim = G.addCustomMaterial(bk, { kind: 'stone', color: '#9D5D4E', color2: '#894E41', roughness: 0.85 });
    const darkSlate = G.addCustomMaterial(bk, { kind: 'slate', color: '#3E454D', color2: '#333940', roughness: 0.82 });
    const skyGlass = G.addCustomMaterial(bk, { kind: 'glass', color: '#617C90', roughness: 0.20, metalness: 0.18, nightGlow: '#E8BC72' });

    // Main buttressed Gothic library nave
    G.extrudeVolume(bk, b.outers, b.inners, 0, eaveH, {
      wallSlot: G.WALL, roofSlot: darkSlate, trimSlot: plumTrim, solidSlot: plumSand,
      solidShortEdges: true, solidEndThreshold: 18, plinthH: 1.8, parapetH: 0.8, skipRoof: true,
      uvTileW: 18.0, uvTileH: 14.0,
    });
    // Steep dark-grey slate pitched nave roof + twin skylight strips
    F.gable(bk, 0, 0, ob.w * 0.96, ob.d * 0.90, eaveH, eaveH + 8.8, darkSlate, plumSand, { overhang: 0.3 });
    F.gable(bk, -4.0, 0, ob.w * 0.56, 4.2, eaveH + 6.8, eaveH + 9.4, skyGlass, plumTrim, { overhang: 0.1 });
    F.buttresses(bk, 0, 0, ob.w * 0.86, ob.d, 0, eaveH + 1.2, 6, plumTrim, { side: 'both', depth: 1.0, width: 0.8, stepped: true, pinnacleH: 2.6 });

    // Exact 4 Deansgate front sandstone lantern towers & corner turrets from rylands.osm parts!
    const parts = b.osm_parts || [];
    if (parts.length >= 2) {
      parts.forEach((p, idx) => {
        const pob = G.orientedFootprintBox(p.r);
        const isMain = p.h >= 20;
        const th = isMain ? (idx === 0 ? 31.8 : 27.6) : 22.8;
        G.addOctagonalTower(bk, pob.cx, pob.cz, Math.max(pob.w, pob.d) * 0.52, 0, th, isMain ? G.WALL : plumSand, darkSlate, {
          sides: isMain ? 4 : 8, angOffsetDeg: (isMain ? 45 : 22.5) + ob.angDeg,
          crenellated: true, merlonH: 1.15, pinnacles: true, pinnacleH: isMain ? 3.2 : 2.2, pinnacleSlot: plumTrim,
          spireH: 0, cornice: true, trimSlot: plumTrim,
        });
      });
    } else {
      const sDeans = F.signX(-1115 - ob.cx, -1370 - ob.cz);
      for (const sz of [-1, 1]) {
        const tp = F.pt(sDeans * (ob.w * 0.36), sz * (ob.d * 0.38));
        G.addOctagonalTower(bk, tp[0], tp[1], 4.2, 0, sz > 0 ? 31.5 : 27.5, plumSand, darkSlate, {
          sides: 4, angOffsetDeg: 45 + ob.angDeg, crenellated: true, pinnacles: true, pinnacleH: 3.0, pinnacleSlot: plumTrim, trimSlot: plumTrim,
        });
      }
    }
    return { geo: G.finalizeBuckets(bk), topY: 35.2 };
  };

  // ==========================================================================
  // 5. M47 — SAMUEL ALEXANDER BUILDING (Photo-verified #28: Symmetrical red-brown
  //    brick wings over pale Portland stone rusticated base, projecting pedimented
  //    6-column pale-stone Roman Doric temple portico, stone parapet, tall brick chimneys!)
  // ==========================================================================
  REG['M47'] = function (b, spec, G) {
    const bk = G.createBuckets();
    const ob = G.orientedFootprintBox(b.outers[0]);
    const F = makeFrame(G, ob);
    const eaveH = 15.8;

    const portland = G.addCustomMaterial(bk, { kind: 'stone', color: '#E5DFD0', color2: '#D8D1C0', roughness: 0.80 });
    const redBrick = G.addCustomMaterial(bk, { kind: 'brick', color: '#9D4F3E', color2: '#894334', roughness: 0.86 });
    const welshSlate = G.addCustomMaterial(bk, { kind: 'slate', color: '#464D56', roughness: 0.84 });
    const atriumGlass = G.addCustomMaterial(bk, { kind: 'glass', color: '#617F94', roughness: 0.16, metalness: 0.22, nightGlow: '#F0CC88' });

    // Rusticated pale Portland-stone ground floor (0 -> 4.4m)
    G.extrudeVolume(bk, b.outers, b.inners, 0, 4.4, {
      wallSlot: portland, roofSlot: portland, trimSlot: portland, solidSlot: portland,
      skipRoof: true, uvTileW: 14, uvTileH: 8,
    });
    // Upper red-brown brick classical wings (4.4 -> 15.8m) behind continuous pale stone parapet!
    G.extrudeVolume(bk, b.outers, b.inners, 4.4, eaveH, {
      wallSlot: G.WALL, roofSlot: welshSlate, trimSlot: portland, solidSlot: redBrick,
      solidShortEdges: true, solidEndThreshold: 14, corniceH: 0.75, parapetH: 1.0,
      uvTileW: 15.0, uvTileH: 11.4,
    });
    // Projecting North Central Pedimented Portland-Stone Roman Doric Temple Portico (facing Lime Grove / North!)
    const sNorth = F.signZ(-130 - ob.cx, 385 - ob.cz);
    const pZ = sNorth * (ob.d * 0.5 + 1.8);
    // Stone steps & stylobate
    F.box(bk, 0, pZ, 22.0, 5.2, 0, 1.4, { wallSlot: portland, endSlot: portland, roofSlot: portland });
    // 6 tall classical Portland-stone Roman Doric columns
    F.colonnade(bk, -9.2, pZ + sNorth * 1.4, 9.2, pZ + sNorth * 1.4, 1.4, 13.4, 6, 0.58, portland, { segs: 12, insetEnd: 0 });
    // Classical entablature & triangular temple pediment
    F.box(bk, 0, pZ, 22.6, 5.6, 13.4, 15.8, { wallSlot: portland, endSlot: portland, skipRoof: true });
    F.gable(bk, 0, pZ, 22.8, 5.8, 15.7, 19.8, welshSlate, portland, { overhang: 0.22, ridgeAxis: 'd' });

    // Projecting Portland-stone corner end pavilions + tall red-brick chimney stacks (exact photo!)
    for (const sx of [-1, 1]) {
      F.box(bk, sx * (ob.w * 0.44), sNorth * (ob.d * 0.44), 12.5, 11.5, 0, eaveH + 0.9, { wallSlot: portland, endSlot: portland, roofSlot: welshSlate });
    }
    G.addChimneys(bk, ob.cx, ob.cz, ob.w * 0.78, ob.d * 0.72, eaveH + 0.6, 6, ob.angDeg, redBrick, portland, { h: 4.0, w: 1.6, d: 1.1 });

    // Contemporary glazed South Atrium skylight covering rear courtyard
    const sAtrium = F.pt(0, -sNorth * 16.0);
    G.addGabledRoof(bk, sAtrium[0], sAtrium[1], 32.0, 18.0, 11.5, 14.5, ob.angDeg, atriumGlass, portland, { overhang: 0.1 });

    return { geo: G.finalizeBuckets(bk), topY: 20.5 };
  };

  // ==========================================================================
  // 6. M64 — THE WHITWORTH ART GALLERY (Photo-verified #28: Victorian ornate
  //    red-brick & terracotta Oxford Rd front w/ steep dark-grey slate pitched/pyramidal
  //    roofs, octagonal turrets & white cupola + MUMA 2015 almost-windowless dark red-brown
  //    Flemish-bond brick gallery box + black-steel floor-to-ceiling glass park pavilions!)
  // ==========================================================================
  REG['M64'] = function (b, spec, G) {
    const bk = G.createBuckets();
    const ob = G.orientedFootprintBox(b.outers[0]);
    const F = makeFrame(G, ob);

    const vicBrick = G.addCustomMaterial(bk, { kind: 'brick', color: '#9C4535', color2: '#873A2C', roughness: 0.85 });
    const mumaBrick = G.addCustomMaterial(bk, { kind: 'brick', color: '#7D3B2E', color2: '#6B3025', roughness: 0.88 });
    const terraTrim = G.addCustomMaterial(bk, { kind: 'stone', color: '#BC5B45', color2: '#A84E3A', roughness: 0.82 });
    const darkSlate = G.addCustomMaterial(bk, { kind: 'slate', color: '#424850', color2: '#373C44', roughness: 0.84 });
    const whiteCupola = G.addCustomMaterial(bk, { kind: 'stucco', color: '#F1EFEA', roughness: 0.72 });
    const mumaGlass = G.addCustomMaterial(bk, { kind: 'glass', color: '#455F73', roughness: 0.14, metalness: 0.28, nightGlow: '#F0CF90' });
    const blackSteel = G.addCustomMaterial(bk, { kind: 'dark_steel', color: '#272C33', roughness: 0.42, metalness: 0.65 });

    // Oxford Road is West (smaller X ~ 70); Whitworth Park is East (larger X ~ 179)!
    const sPark = F.signX(180 - ob.cx, 875 - ob.cz);
    const eaveH = 12.2;

    // 1. West Victorian Oxford Road Wing (approx west 55% of footprint)
    const vicX = -sPark * (ob.w * 0.22);
    const vicW = ob.w * 0.56;
    const vicD = ob.d * 0.90;
    F.box(bk, vicX, 0, vicW, vicD, 0, eaveH, { wallSlot: G.WALL, endSlot: vicBrick, skipRoof: true, uvTileW: 15, uvTileH: 10 });
    // Steep dark-grey slate pitched roofs + twin rear brick gables + central white cupola!
    F.gable(bk, vicX - sPark * (vicW * 0.26), 0, vicW * 0.44, vicD, eaveH, eaveH + 5.8, darkSlate, vicBrick, { overhang: 0.3, ridgeAxis: 'd' });
    F.gable(bk, vicX + sPark * (vicW * 0.20), -vicD * 0.24, vicW * 0.52, vicD * 0.44, eaveH, eaveH + 5.2, darkSlate, vicBrick, { overhang: 0.28 });
    F.gable(bk, vicX + sPark * (vicW * 0.20), vicD * 0.24, vicW * 0.52, vicD * 0.44, eaveH, eaveH + 5.2, darkSlate, vicBrick, { overhang: 0.28 });
    // Central white classical cupola crowning Oxford Rd front roof
    const cupP = F.pt(vicX - sPark * (vicW * 0.26), 0);
    G.addOctagonalTower(bk, cupP[0], cupP[1], 2.2, eaveH + 4.8, eaveH + 8.8, whiteCupola, darkSlate, { spireH: 2.8, cornice: true, trimSlot: whiteCupola });
    // Corner octagonal brick turrets + curved stone-pillared entrance portico on Oxford Road!
    for (const sz of [-1, 1]) {
      const tp = F.pt(vicX - sPark * (vicW * 0.46), sz * (vicD * 0.46));
      G.addOctagonalTower(bk, tp[0], tp[1], 2.6, 0, eaveH + 2.5, vicBrick, darkSlate, { spireH: 5.2, cornice: true, trimSlot: terraTrim });
    }
    const entX = vicX - sPark * (vicW * 0.5 + 1.8);
    F.box(bk, entX, 0, 3.6, 12.0, 4.4, 5.4, { wallSlot: whiteCupola, endSlot: whiteCupola, roofSlot: darkSlate });
    F.colonnade(bk, entX - sPark * 1.2, -5.0, entX - sPark * 1.2, 5.0, 0, 4.5, 4, 0.38, whiteCupola);

    // 2. MUMA 2015 Park Extensions (East side protruding into Whitworth Park!)
    // (a) Almost windowless dark red-brown Flemish-bond brick north Landscape Gallery wing (0-5% WWR -> SOLID!)
    const mumaX = sPark * (ob.w * 0.28);
    F.box(bk, mumaX, -ob.d * 0.23, ob.w * 0.44, ob.d * 0.36, 0, 9.6, { wallSlot: mumaBrick, endSlot: mumaBrick, roofSlot: blackSteel });
    F.box(bk, mumaX, -ob.d * 0.23, ob.w * 0.44 + 0.25, ob.d * 0.36 + 0.25, 9.3, 9.9, { wallSlot: blackSteel, endSlot: blackSteel, roofSlot: blackSteel });
    // (b) Black-steel full-height floor-to-ceiling GLASS Promenade & Café Pavilion (85% glass!) over low red-brick plinth
    F.box(bk, mumaX + sPark * 2.5, ob.d * 0.20, ob.w * 0.46, ob.d * 0.34, 0, 1.3, { wallSlot: mumaBrick, endSlot: mumaBrick, skipRoof: true });
    F.box(bk, mumaX + sPark * 2.5, ob.d * 0.20, ob.w * 0.46, ob.d * 0.34, 1.3, 8.8, { wallSlot: mumaGlass, endSlot: mumaGlass, roofSlot: blackSteel });
    // Distinctive dark vertical metal fin fascia crowning the MUMA promenade pavilion
    F.box(bk, mumaX + sPark * 2.5, ob.d * 0.20, ob.w * 0.46 + 0.4, ob.d * 0.34 + 0.4, 8.4, 9.5, { wallSlot: blackSteel, endSlot: blackSteel, roofSlot: blackSteel });
    // Glazed linking gallery bridge between the two MUMA wings
    F.box(bk, mumaX - sPark * 6.0, 0, 14.0, ob.d * 0.24, 0, 8.0, { wallSlot: mumaGlass, endSlot: mumaGlass, roofSlot: blackSteel });

    return { geo: G.finalizeBuckets(bk), topY: eaveH + 11.8 };
  };

  // ==========================================================================
  // 7. M62 — WHITWORTH PARK RESIDENCES ("TOBLERONES")
  //    Photo-verified #28 (Dilworth House): 7 ultra-steep 55-60 deg dark charcoal-black
  //    A-frame triangular prism blocks descending nearly to ground with warm red-brown brick
  //    triangular gable ends (12-15% WWR) + projecting dark-framed box dormers!
  //    Outer[8] (Thorncliffe House along Oxford Rd) is a 2F red-brick block!
  // ==========================================================================
  REG['M62'] = function (b, spec, G) {
    const bk = G.createBuckets();
    const darkRoof = G.addCustomMaterial(bk, { kind: 'slate', color: '#2D3138', color2: '#23272D', roughness: 0.85 });
    const gableBrick = G.addCustomMaterial(bk, { kind: 'brick', color: '#9D5640', color2: '#8B4A36', roughness: 0.87 });
    const dormFrame = G.addCustomMaterial(bk, { kind: 'dark_steel', color: '#393E46', roughness: 0.55 });
    const dormGlass = G.addCustomMaterial(bk, { kind: 'glass', color: '#455A6B', roughness: 0.18, nightGlow: '#F2C97D' });

    b.outers.forEach((ring, idx) => {
      const ob = G.orientedFootprintBox(ring);
      if (ob.w < 10 && ob.d < 10) {
        // Small utility/hub kiosk (outer[6])
        G.extrudeVolume(bk, [ring], [], 0, 5.2, { wallSlot: gableBrick, roofSlot: darkRoof, parapetH: 0.35 });
        return;
      }
      if (idx === 8) {
        // Thorncliffe House (2-storey red-brick block fronting Oxford Rd)
        G.extrudeVolume(bk, [ring], [], 0, 7.2, {
          wallSlot: G.WALL, roofSlot: darkRoof, solidSlot: gableBrick, solidShortEdges: true,
          skipRoof: true, uvTileW: 14, uvTileH: 7.2,
        });
        G.addHippedRoof(bk, ob.cx, ob.cz, ob.w * 0.96, ob.d * 0.94, 7.1, 10.6, ob.angDeg, 0.18, darkRoof);
        return;
      }
      // Iconic "Toblerone" steep A-frame triangular prism!
      // Low brick ground plinth (0 -> 2.0m), then ultra-steep ~56-deg dark charcoal A-frame roof rising to 13.8m!
      const eaveY = 2.0;
      const peakY = 13.8;
      G.addBox(bk, ob.cx, ob.cz, ob.w * 0.94, ob.d * 0.78, 0, eaveY, ob.angDeg, {
        wallSlot: gableBrick, endSlot: gableBrick, skipRoof: true,
      });
      G.addGabledRoof(bk, ob.cx, ob.cz, ob.w * 0.96, ob.d * 0.82, eaveY, peakY, ob.angDeg, darkRoof, gableBrick, { overhang: 0.25 });
      // Narrow vertical end-gable window slits (matching Dilworth House photo's ~12% gable WWR!)
      const tf = makeFrame(G, ob);
      for (const sx of [-1, 1]) {
        tf.box(bk, sx * (ob.w * 0.48 + 0.08), 0, 0.26, 2.2, 2.6, 8.8, { wallSlot: dormGlass, endSlot: dormGlass, roofSlot: dormFrame });
      }
      // Paired projecting dark-framed box dormers along both steep roof slopes!
      const dCount = Math.max(3, Math.round(ob.w / 10.5));
      G.addDormers(bk, ob.cx, ob.cz, ob.w * 0.84, ob.d * 0.82, eaveY, peakY, ob.angDeg, dCount, darkRoof, dormFrame, {
        style: 'box', width: 2.2, height: 2.1, side: 'both', glassSlot: dormGlass,
      });
    });

    return { geo: G.finalizeBuckets(bk), topY: 14.5 };
  };

  // ==========================================================================
  // 8. M28 — COUPLAND BUILDING 3 (1874-94 Alfred & Paul Waterhouse Old Medical School)
  //    Pale buff brick + sandstone + steep terracotta-red tiled pitched roofs!
  // ==========================================================================
  REG['M28'] = function (b, spec, G) {
    const bk = G.createBuckets();
    const M = makeOldQuadMaterials(G, bk);
    const buffBrick = G.addCustomMaterial(bk, { kind: 'brick', color: '#CBB692', color2: '#BCA680', roughness: 0.87 });
    const eaveH = 14.2;

    G.extrudeVolume(bk, b.outers, b.inners, 0, eaveH, {
      wallSlot: G.WALL, roofSlot: M.terraRoof, trimSlot: M.sandTrim, solidSlot: buffBrick,
      solidShortEdges: true, solidEndThreshold: 14, plinthH: 1.2, corniceH: 0.5, skipRoof: true,
      uvTileW: 15.0, uvTileH: 11.4,
    });
    for (const ring of b.outers) {
      addCrossGableRoof(G, bk, ring, eaveH - 0.1, eaveH + 5.6, M.terraRoof, buffBrick, { overhang: 0.26 });
    }
    const ob = G.orientedFootprintBox(b.outers[0]);
    G.addChimneys(bk, ob.cx, ob.cz, ob.w * 0.7, ob.d * 0.6, eaveH + 4.2, 5, ob.angDeg, buffBrick, M.sandTrim, { h: 3.5 });
    return { geo: G.finalizeBuckets(bk), topY: eaveH + 7.2 };
  };

  // ==========================================================================
  // 9. M07 — ODDFELLOWS HALL (Grade II 1915 Cream-White Glazed Burmantofts Terracotta
  //    + Fluted Ionic Colonnade + Slate Roof + Domed Corner Pavilion!)
  // ==========================================================================
  REG['M07'] = function (b, spec, G) {
    const bk = G.createBuckets();
    const ob = G.orientedFootprintBox(b.outers[0]);
    const F = makeFrame(G, ob);
    const eaveH = 11.4;

    const faience = G.addCustomMaterial(bk, { kind: 'stone', color: '#EFE9D9', color2: '#E3DBC8', roughness: 0.48, metalness: 0.06 });
    const darkSlate = G.addCustomMaterial(bk, { kind: 'slate', color: '#454C55', roughness: 0.82 });
    const copperDome = G.addCustomMaterial(bk, { kind: 'copper', color: '#5A9480', roughness: 0.48, metalness: 0.42 });

    G.extrudeVolume(bk, b.outers, b.inners, 0, eaveH, {
      wallSlot: G.WALL, roofSlot: darkSlate, trimSlot: faience, solidSlot: faience,
      plinthH: 3.4, corniceH: 0.7, skipRoof: true, uvTileW: 13.5, uvTileH: 9.5,
    });
    F.hip(bk, 0, 0, ob.w * 0.94, ob.d * 0.92, eaveH, eaveH + 4.4, 0.25, darkSlate);
    // Corner pavilion tower + domed cupola
    const cp = F.pt(-ob.w * 0.38, ob.d * 0.36);
    G.addOctagonalTower(bk, cp[0], cp[1], 4.2, 0, eaveH + 2.8, faience, copperDome, { cornice: true, trimSlot: faience });
    G.addDome(bk, cp[0], cp[1], 4.0, 4.0, eaveH + 2.7, 4.2, 16, 8, copperDome, ob.angDeg);
    // Fluted front Ionic columns
    F.colonnade(bk, -ob.w * 0.28, ob.d * 0.5 + 0.5, ob.w * 0.28, ob.d * 0.5 + 0.5, 3.2, eaveH - 0.6, 5, 0.42, faience);
    return { geo: G.finalizeBuckets(bk), topY: eaveH + 7.2 };
  };

  // ==========================================================================
  // 10. M19 WATERLOO PLACE, M22 DENTAL HOSPITAL, M23 MARTIN HARRIS, M46 STEPHEN JOSEPH,
  //     M52 VAUGHAN HOUSE, M63 GROVE HOUSE, M49 WILLIAM KAY
  // ==========================================================================
  REG['M19'] = function (b, spec, G) {
    // 1830-32 Grade II Georgian red-brick townhouse terrace (7 bays) + Welsh slate pitched roof + chimneys
    const bk = G.createBuckets();
    const ob = G.orientedFootprintBox(b.outers[0]);
    const brick = G.addCustomMaterial(bk, { kind: 'brick', color: '#9D4F3E', color2: '#8B4333', roughness: 0.87 });
    const slate = G.addCustomMaterial(bk, { kind: 'slate', color: '#454C54', roughness: 0.84 });
    const stone = G.addCustomMaterial(bk, { kind: 'stone', color: '#E2DAC9', roughness: 0.82 });
    const eaveH = 11.8;
    G.extrudeVolume(bk, b.outers, b.inners, 0, eaveH, {
      wallSlot: G.WALL, roofSlot: slate, trimSlot: stone, solidSlot: brick, solidShortEdges: true,
      plinthH: 1.0, corniceH: 0.45, skipRoof: true, uvTileW: 12.6, uvTileH: 9.6,
    });
    G.addGabledRoof(bk, ob.cx, ob.cz, ob.w, ob.d, eaveH, eaveH + 4.4, ob.angDeg, slate, brick, { overhang: 0.25 });
    G.addDormers(bk, ob.cx, ob.cz, ob.w * 0.86, ob.d, eaveH, eaveH + 4.4, ob.angDeg, 6, slate, stone, { style: 'gabled', width: 1.4, height: 1.4 });
    G.addChimneys(bk, ob.cx, ob.cz, ob.w * 0.82, ob.d * 0.6, eaveH + 3.4, 5, ob.angDeg, brick, stone, { h: 3.2 });
    return { geo: G.finalizeBuckets(bk), topY: eaveH + 5.8 };
  };

  REG['M22'] = function (b, spec, G) {
    // Photo-verified #33: 1939-40 Hubert Worthington Streamline Moderne warm red-brown brick
    // + pale cream Portland stone base & continuous horizontal floor bands + rounded corner!
    const bk = G.createBuckets();
    const ob = G.orientedFootprintBox(b.outers[0]);
    const brick = G.addCustomMaterial(bk, { kind: 'brick', color: '#9C503C', color2: '#8A4432', roughness: 0.85 });
    const cream = G.addCustomMaterial(bk, { kind: 'stone', color: '#EAE4D3', color2: '#DDD5C2', roughness: 0.80 });
    const roofM = G.addCustomMaterial(bk, { kind: 'concrete', color: '#8C8B84', roughness: 0.90 });
    const glassM = G.addCustomMaterial(bk, { kind: 'glass', color: '#557084', roughness: 0.18, nightGlow: '#F0CC88' });
    const h = 17.6;

    G.extrudeVolume(bk, b.outers, b.inners, 0, h, {
      wallSlot: G.WALL, roofSlot: roofM, trimSlot: cream, solidSlot: brick,
      plinthH: 3.2, parapetH: 0.85, corniceH: 0.5, uvTileW: 14.4, uvTileH: 13.0,
    });
    // Horizontal cream stone stringcourse bands at each floor line (offset outward cleanly)
    const outRing = G.insetPolygon(b.outers[0], -0.14);
    for (const fy of [7.2, 11.4, 15.6]) {
      G.extrudeVolume(bk, [outRing], [], fy, fy + 0.42, { wallSlot: cream, roofSlot: cream, skipRoof: true });
    }
    // Recessed rooftop glazed clinical annex
    G.addBox(bk, ob.cx, ob.cz, ob.w * 0.42, ob.d * 0.34, h, h + 3.2, ob.angDeg, { wallSlot: glassM, endSlot: glassM, roofSlot: roofM });
    return { geo: G.finalizeBuckets(bk), topY: h + 3.4 };
  };

  REG['M23'] = function (b, spec, G) {
    // 1901/1909 Edwardian red-brick wings + 2003 standing-seam zinc central concert hall infill
    const bk = G.createBuckets();
    const ob = G.orientedFootprintBox(b.outers[0]);
    const F = makeFrame(G, ob);
    const brick = G.addCustomMaterial(bk, { kind: 'brick', color: '#A34D3C', color2: '#8D4031', roughness: 0.86 });
    const slate = G.addCustomMaterial(bk, { kind: 'slate', color: '#454C55', roughness: 0.83 });
    const zinc = G.addCustomMaterial(bk, { kind: 'ribbed_metal', color: '#7D8790', color2: '#6A737C', roughness: 0.46, metalness: 0.55 });
    const stone = G.addCustomMaterial(bk, { kind: 'stone', color: '#E0D5C0', roughness: 0.82 });
    const eaveH = 12.6;

    G.extrudeVolume(bk, b.outers, b.inners, 0, eaveH, {
      wallSlot: G.WALL, roofSlot: slate, trimSlot: stone, solidSlot: brick,
      solidShortEdges: true, plinthH: 1.2, skipRoof: true, uvTileW: 14.4, uvTileH: 10.5,
    });
    // Flanking Edwardian red-brick pitched wings
    F.gable(bk, -ob.w * 0.34, 0, ob.w * 0.32, ob.d * 0.90, eaveH, eaveH + 5.2, slate, brick, { overhang: 0.25, ridgeAxis: 'd' });
    F.gable(bk, ob.w * 0.34, 0, ob.w * 0.32, ob.d * 0.90, eaveH, eaveH + 5.2, slate, brick, { overhang: 0.25, ridgeAxis: 'd' });
    // Central 2003 curved standing-seam zinc Cosmo Rodewald concert hall rising cleanly above wings!
    F.box(bk, 0, 0, ob.w * 0.42, ob.d * 0.72, eaveH - 0.5, eaveH + 4.8, { wallSlot: zinc, endSlot: zinc, skipRoof: true });
    G.addCurvedWaveRoof(bk, ob.cx, ob.cz, ob.w * 0.44, ob.d * 0.74, eaveH + 4.6, 2.4, ob.angDeg, zinc, zinc, { segs: 12 });
    return { geo: G.finalizeBuckets(bk), topY: eaveH + 7.2 };
  };

  REG['M46'] = function (b, spec, G) {
    // 1895 Neo-Gothic red-brick former German Protestant Church w/ steep Welsh slate pitched roof & rose window!
    const bk = G.createBuckets();
    const ob = G.orientedFootprintBox(b.outers[0]);
    const brick = G.addCustomMaterial(bk, { kind: 'brick', color: '#9E4C3B', color2: '#894031', roughness: 0.87 });
    const stone = G.addCustomMaterial(bk, { kind: 'stone', color: '#DCD2BE', roughness: 0.84 });
    const slate = G.addCustomMaterial(bk, { kind: 'slate', color: '#3E444D', roughness: 0.84 });
    const eaveH = 7.4;
    G.extrudeVolume(bk, b.outers, b.inners, 0, eaveH, {
      wallSlot: G.WALL, roofSlot: slate, trimSlot: stone, solidSlot: brick,
      solidShortEdges: true, skipRoof: true, uvTileW: 12.0, uvTileH: 7.4,
    });
    G.addGabledRoof(bk, ob.cx, ob.cz, ob.w + 0.3, ob.d + 0.3, eaveH, eaveH + 5.4, ob.angDeg, slate, brick, { overhang: 0.28 });
    G.addButtresses(bk, ob.cx, ob.cz, ob.w * 0.86, ob.d, 0, eaveH, 4, stone, { side: 'both', depth: 0.55, width: 0.45 });
    return { geo: G.finalizeBuckets(bk), topY: eaveH + 5.6 };
  };

  REG['M52'] = function (b, spec, G) {
    // 1875 Victorian Gothic red-brick presbytery using its 5 real OSM gabled parts!
    const bk = G.createBuckets();
    G.buildOsmPartsDefault(bk, b, spec, { clampMaxRoofH: 5.5 });
    return { geo: G.finalizeBuckets(bk) };
  };

  function buildRegencyStuccoVilla(b, spec, G, eaveH, peakAdd) {
    const bk = G.createBuckets();
    const ob = G.orientedFootprintBox(b.outers[0]);
    const stucco = G.addCustomMaterial(bk, { kind: 'stucco', color: '#EAE3D3', color2: '#DDD5C4', roughness: 0.78 });
    const slate = G.addCustomMaterial(bk, { kind: 'slate', color: '#454C55', roughness: 0.84 });
    G.extrudeVolume(bk, b.outers, b.inners, 0, eaveH, {
      wallSlot: G.WALL, roofSlot: slate, trimSlot: stucco, solidSlot: stucco,
      plinthH: 1.0, corniceH: 0.5, skipRoof: true, uvTileW: 13.0, uvTileH: 9.8,
    });
    addCrossGableRoof(G, bk, b.outers[0], eaveH - 0.1, eaveH + peakAdd, slate, stucco, { overhang: 0.3 });
    G.addHippedRoof(bk, ob.cx, ob.cz, ob.w * 0.92, ob.d * 0.88, eaveH, eaveH + peakAdd + 0.2, ob.angDeg, 0.25, slate);
    G.addChimneys(bk, ob.cx, ob.cz, ob.w * 0.65, ob.d * 0.5, eaveH + peakAdd - 0.8, 3, ob.angDeg, stucco, stucco, { h: 2.8 });
    return { geo: G.finalizeBuckets(bk), topY: eaveH + peakAdd + 2.2 };
  }
  REG['M63'] = (b, spec, G) => buildRegencyStuccoVilla(b, spec, G, 10.6, 3.8);
  REG['M49'] = (b, spec, G) => buildRegencyStuccoVilla(b, spec, G, 10.2, 3.6);

  // ==========================================================================
  // 11. ENCLAVE HERITAGE LANDMARKS (Victoria Park & Fallowfield!)
  // ==========================================================================
  // VP01 — HULME HALL (Photo-verified #28: Arts & Crafts red brick + green Westmorland
  //        slate pitched roofs + dormers + chimneys + Outer[0] 1968 windowless circular dark-brick Chapel!)
  REG['VP01'] = function (b, spec, G) {
    const bk = G.createBuckets();
    const redBrick = G.addCustomMaterial(bk, { kind: 'brick', color: '#9D4E3B', color2: '#894231', roughness: 0.87 });
    const darkChapelBrick = G.addCustomMaterial(bk, { kind: 'brick', color: '#4E3A35', color2: '#3F2F2A', roughness: 0.90 });
    const greenSlate = G.addCustomMaterial(bk, { kind: 'slate', color: '#58695D', color2: '#4A5A4F', roughness: 0.83 });
    const stoneTrim = G.addCustomMaterial(bk, { kind: 'stone', color: '#DCCFB6', roughness: 0.82 });
    const copperCap = G.addCustomMaterial(bk, { kind: 'copper', color: '#5E927E', roughness: 0.50, metalness: 0.42 });

    b.outers.forEach((ring, idx) => {
      const ob = G.orientedFootprintBox(ring);
      if (idx === 0) {
        // 1968 J.R.G. Seward monolithic blank dark engineering-brick circular Chapel!
        G.extrudeVolume(bk, [ring], [], 0, 9.8, {
          wallSlot: darkChapelBrick, roofSlot: copperCap, solidSlot: darkChapelBrick,
          solidShortEdges: true, solidEndThreshold: 100, parapetH: 0.45,
        });
        G.addConeSpire(bk, ob.cx, ob.cz, Math.min(ob.w, ob.d) * 0.46, 9.8, 12.6, 18, copperCap);
        return;
      }
      const eaveH = ob.w > 60 ? 10.2 : 9.4;
      G.extrudeVolume(bk, [ring], [], 0, eaveH, {
        wallSlot: G.WALL, roofSlot: greenSlate, trimSlot: stoneTrim, solidSlot: redBrick,
        solidShortEdges: true, solidEndThreshold: 12, plinthH: 0.9, skipRoof: true, uvTileW: 13.5, uvTileH: 9.2,
      });
      addCrossGableRoof(G, bk, ring, eaveH - 0.1, eaveH + 4.4, greenSlate, redBrick, { overhang: 0.28 });
      if (ob.w > 22) {
        G.addChimneys(bk, ob.cx, ob.cz, ob.w * 0.65, ob.d * 0.5, eaveH + 3.2, 3, ob.angDeg, redBrick, stoneTrim, { h: 3.0 });
      }
    });
    return { geo: G.finalizeBuckets(bk), topY: 16.5 };
  };

  // VP02 — DALTON-ELLIS HALL (11 real OSM named gabled/hipped/pyramidal/flat wings!)
  REG['VP02'] = function (b, spec, G) {
    const bk = G.createBuckets();
    G.buildOsmPartsDefault(bk, b, spec, { clampMaxRoofH: 4.8 });
    return { geo: G.finalizeBuckets(bk) };
  };

  // VP03 — SAINT ANSELM HALL (White-painted stucco Kent House + red-brick wings + 1961 Octagonal Chapel!)
  REG['VP03'] = function (b, spec, G) {
    const bk = G.createBuckets();
    const ob = G.orientedFootprintBox(b.outers[0]);
    const F = makeFrame(G, ob);
    const whiteStucco = G.addCustomMaterial(bk, { kind: 'stucco', color: '#ECE6DA', color2: '#DFD8C8', roughness: 0.78 });
    const redBrick = G.addCustomMaterial(bk, { kind: 'brick', color: '#9D4F3E', color2: '#894334', roughness: 0.87 });
    const slate = G.addCustomMaterial(bk, { kind: 'slate', color: '#454C55', roughness: 0.84 });
    const eaveH = 9.8;

    G.extrudeVolume(bk, b.outers, b.inners, 0, eaveH, {
      wallSlot: G.WALL, roofSlot: slate, trimSlot: whiteStucco, solidSlot: redBrick,
      solidShortEdges: true, skipRoof: true, uvTileW: 13.5, uvTileH: 9.5,
    });
    addCrossGableRoof(G, bk, b.outers[0], eaveH - 0.1, eaveH + 4.2, slate, redBrick, { overhang: 0.28 });
    // Historic c.1840 white-stucco Kent House villa core
    F.box(bk, -ob.w * 0.24, 0, 22.0, 17.0, 0, 11.2, { wallSlot: whiteStucco, endSlot: whiteStucco, skipRoof: true });
    F.hip(bk, -ob.w * 0.24, 0, 22.4, 17.4, 11.1, 14.8, 0.26, slate);
    // 1961 Octagonal Chapel with clerestory band
    const ch = F.pt(ob.w * 0.34, ob.d * 0.26);
    G.addOctagonalTower(bk, ch[0], ch[1], 6.4, 0, 8.8, redBrick, slate, { spireH: 4.2, cornice: true, trimSlot: whiteStucco });
    return { geo: G.finalizeBuckets(bk), topY: 15.2 };
  };

  // FF01 — ASHBURNE HALL (Photo-verified #28: Edwardian red-brown brick Queen Anne quad
  //        + steep dark slate roofs w/ dormers & chimneys + Behrens Regency cream-stucco Ionic villa!)
  REG['FF01'] = function (b, spec, G) {
    const bk = G.createBuckets();
    const redBrick = G.addCustomMaterial(bk, { kind: 'brick', color: '#9B4A38', color2: '#873E2E', roughness: 0.86 });
    const creamStucco = G.addCustomMaterial(bk, { kind: 'stucco', color: '#ECE5D5', color2: '#DFD7C4', roughness: 0.78 });
    const slate = G.addCustomMaterial(bk, { kind: 'slate', color: '#424952', roughness: 0.84 });
    const stoneTrim = G.addCustomMaterial(bk, { kind: 'stone', color: '#E3DAC6', roughness: 0.82 });

    b.outers.forEach((ring, idx) => {
      const ob = G.orientedFootprintBox(ring);
      const isBehrens = idx === 1;
      const eaveH = isBehrens ? 10.2 : 10.6;
      G.extrudeVolume(bk, [ring], [], 0, eaveH, {
        wallSlot: isBehrens ? creamStucco : G.WALL, roofSlot: slate,
        trimSlot: stoneTrim, solidSlot: isBehrens ? creamStucco : redBrick,
        solidShortEdges: true, plinthH: 1.0, corniceH: 0.45, skipRoof: true, uvTileW: 13.5, uvTileH: 10.2,
      });
      addCrossGableRoof(G, bk, ring, eaveH - 0.1, eaveH + 4.6, slate, isBehrens ? creamStucco : redBrick, { overhang: 0.28 });
      G.addChimneys(bk, ob.cx, ob.cz, ob.w * 0.72, ob.d * 0.45, eaveH + 3.4, isBehrens ? 3 : 6, ob.angDeg, isBehrens ? creamStucco : redBrick, stoneTrim, { h: 3.4 });
    });
    return { geo: G.finalizeBuckets(bk), topY: 16.5 };
  };

  // FF08 — FIRS PAVILION (1900 J.W. Beaumont "Magpie" half-timbered red-clay-tile clubhouse + octagonal clock cupola!)
  REG['FF08'] = function (b, spec, G) {
    const bk = G.createBuckets();
    const ob = G.orientedFootprintBox(b.outers[0]);
    const F = makeFrame(G, ob);
    const redBrick = G.addCustomMaterial(bk, { kind: 'brick', color: '#A64D3A', color2: '#904030', roughness: 0.86 });
    const magpiePlaster = G.addCustomMaterial(bk, { kind: 'stucco', color: '#F0EAD8', color2: '#3B3027', roughness: 0.80 });
    const redTile = G.addCustomMaterial(bk, { kind: 'terracotta_tile', color: '#A44F39', color2: '#8E412D', roughness: 0.80 });
    const clockFace = G.addCustomMaterial(bk, { kind: 'clock_face', color: '#F6EFE0', nightGlow: '#FFE4A0' });

    // Ground floor red brick + veranda (0 -> 3.6m), upper half-timbered cream plaster (3.6 -> 6.8m)
    G.extrudeVolume(bk, b.outers, b.inners, 0, 3.6, { wallSlot: redBrick, roofSlot: redBrick, skipRoof: true });
    G.extrudeVolume(bk, b.outers, b.inners, 3.6, 6.8, { wallSlot: magpiePlaster, roofSlot: redTile, solidSlot: magpiePlaster, skipRoof: true });
    F.gable(bk, 0, 0, ob.w * 0.96, ob.d * 0.94, 6.7, 10.6, redTile, magpiePlaster, { overhang: 0.35 });
    // Central octagonal clock cupola (exact 1900 Magpie Pavilion landmark!)
    G.addOctagonalTower(bk, ob.cx, ob.cz, 2.2, 9.8, 13.4, magpiePlaster, redTile, { spireH: 2.8, cornice: true, trimSlot: magpiePlaster });
    G.addBox(bk, ob.cx, ob.cz + 2.15, 1.5, 0.3, 11.0, 12.5, ob.angDeg, { wallSlot: clockFace, endSlot: clockFace, roofSlot: magpiePlaster });
    return { geo: G.finalizeBuckets(bk), topY: 16.4 };
  };

  // FF09 — FIRS BOTANICAL GREENHOUSES (Real transparent pitched glass research greenhouses on brick dwarf walls!)
  REG['FF09'] = function (b, spec, G) {
    const bk = G.createBuckets();
    const dwarfBrick = G.addCustomMaterial(bk, { kind: 'brick', color: '#9E5340', roughness: 0.87 });
    const clearGlass = G.addCustomMaterial(bk, { kind: 'glass', color: '#9CC4D6', roughness: 0.12, metalness: 0.15, opacity: 0.82, transparent: true, nightGlow: '#C8E8B8' });
    const whiteFrame = G.addCustomMaterial(bk, { kind: 'metal', color: '#E8ECEF', roughness: 0.45, metalness: 0.35 });

    for (const ring of b.outers) {
      const ob = G.orientedFootprintBox(ring);
      G.addBox(bk, ob.cx, ob.cz, ob.w, ob.d, 0, 1.4, ob.angDeg, { wallSlot: dwarfBrick, endSlot: dwarfBrick, skipRoof: true });
      G.addBox(bk, ob.cx, ob.cz, ob.w, ob.d, 1.4, 3.8, ob.angDeg, { wallSlot: clearGlass, endSlot: clearGlass, skipRoof: true });
      G.addGabledRoof(bk, ob.cx, ob.cz, ob.w + 0.15, ob.d + 0.15, 3.75, 6.6, ob.angDeg, clearGlass, whiteFrame, { overhang: 0.1 });
    }
    return { geo: G.finalizeBuckets(bk), topY: 6.8 };
  };
})();
