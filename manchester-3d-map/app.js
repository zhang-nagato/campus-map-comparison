/* ==========================================================================
   The University of Manchester · 3D Interactive Campus Map
   Three.js WebGL Architectural Engine + CampusReel-style Frosted Glass UI
   ========================================================================== */
(function () {
  'use strict';

  const DEG = Math.PI / 180;
  const RAD = 180 / Math.PI;

  const CAT_META = {
    '教学': { en: 'Academic', color: '#2E5E99' },
    '科研': { en: 'Research', color: '#1D7E76' },
    '文博': { en: 'Libraries & Culture', color: '#764F9A' },
    '生活': { en: 'Student Life & Halls', color: '#D8932F' },
    '行政': { en: 'Admin & Services', color: '#C45A3B' },
    '体育': { en: 'Sports & Rec', color: '#5E8F43' },
    '医疗': { en: 'Medicine & Health', color: '#BA4472' },
  };
  const CAT_ORDER = ['教学', '科研', '文博', '生活', '行政', '体育', '医疗'];

  // Iconic campus landmarks that display subtle floating map labels when zoomed in
  const KEY_LANDMARK_IDS = new Set([
    'M08', 'M12', 'M18', 'M20', 'M25', 'M27', 'M29', 'M31', 'M32',
    'M35', 'M36', 'M41', 'M43', 'M47', 'M48', 'M51', 'M54', 'M59',
    'M62', 'M64', 'M69', 'M76', 'M78', 'M80', 'M81', 'M82', 'M83', 'M84',
    'VP01', 'VP02', 'FF01', 'FF03'
  ]);

  let DATA = null;
  let BLD_BY_ID = {};
  let GRAPH_ADJ = [];

  // Application State
  const state = {
    theme: 'day',
    tab: 'places', // 'places' | 'transit' | 'directions'
    selectedId: null,
    hoveredId: null,
    activeCategory: 'ALL',
    activeZone: 'oxford',
    searchQuery: '',
    showBoundaries: true,
    showUtilities: true,
    showParking: false,
    zoningColors: false,
    showTransit: true,
    transitFilter: 'running', // 'running' | 'all'
    transitEnabled: { '147': true, '142': true, '43': true, '50': true, 'FB1': true },
    orbiting: false,
    // Directions state
    dirFromId: null,
    dirToId: null,
    dirMode: 'walk', // 'walk' | 'drive'
    dirPicking: false,
    activeRoute: null, // { pts: [[x,y],...], distM, walkMin, driveMin }
    // Camera state (MapLibre-equivalent params)
    cam: { x: -115, z: 245, zoom: 16.65, bearing: 18, pitch: 56 },
    targetCam: { x: -115, z: 245, zoom: 16.65, bearing: 18, pitch: 56 },
    dragging: false,
    dragMode: 'pan',
    dragMoved: false,
    lastPtr: { x: 0, y: 0 },
  };

  // Three.js Globals
  let renderer, scene, camera, sunLight, hemiLight, fillLight;
  let maxAniso = 8;
  let dayEnvMap = null;
  let nightEnvMap = null;
  let turfTexDay = null;
  let turfTexNight = null;
  let _dragCam = null;
  let _zoomCam = null;
  let dragCamStart = null;
  let dragGroundStart = null;
  const activePointers = new Map();
  let pinchState = null;

  // Constant Light-Space Basis for Rock-Solid Texel-Snapped Shadows (ZERO Shadow Swimming!)
  const SHADOW_MAP_SIZE = 2048;
  const SUN_DIR = new THREE.Vector3(-0.85, 1.25, 0.72).normalize();
  const LIGHT_RIGHT = new THREE.Vector3().crossVectors(new THREE.Vector3(0, 1, 0), SUN_DIR).normalize();
  const LIGHT_UP = new THREE.Vector3().crossVectors(SUN_DIR, LIGHT_RIGHT).normalize();
  const SHADOW_SPAN_BUCKETS = [280, 420, 640, 960, 1440, 2100];
  let currentShadowSpan = 420;
  const _sunCenter = new THREE.Vector3();
  const _snappedTarget = new THREE.Vector3();

  let buildingMeshes = [];
  let buildingMeshMap = {};
  let haloMesh = null;
  let boundaryGroup = null;
  let transitGroup = null;
  let busVehicles = [];
  let parkingMesh = null;
  let parkingHighlightMat = null;
  let parkingBaseMat = null;
  let routeGroup = null;
  let routeDashMat = null;
  let worldGroundMesh = null;
  let campusTurfMesh = null;
  let contextBldsMesh = null;
  let archMatCache = {};
  let zoningMatCache = {};
  let facadeTextures = {};
  // Pre-allocated highlight caches (ZERO material cloning or shader recompilation on hover/select!)
  const highlightMatCache = new Map();
  const highlightArrayCache = new Map();
  // Theme-reactive ground/road/transit materials dimmed cleanly in Night Mode
  const themeMaterials = [];
  function registerThemeMat(mat, dayColor, nightColor, dayOpacity = null, nightOpacity = null) {
    themeMaterials.push({ mat, dayColor, nightColor, dayOpacity, nightOpacity });
    return mat;
  }

  let raycaster = new THREE.Raycaster();
  let _planeRaycaster = new THREE.Raycaster();
  let pointerNDC = new THREE.Vector2(-9, -9);
  const _planeNDC = new THREE.Vector2();

  // Projected DOM elements
  const overlayLayer = document.getElementById('overlay-layer');
  let selPinEl = null;
  let hoverPillEl = null;
  let routeStartEl = null;
  let routeEndEl = null;
  let busFlagEls = [];
  let utilPinEls = [];
  let parkingPinEls = [];
  let streetLblEls = [];
  let landmarkLblEls = [];

  // --------------------------------------------------------------------------
  // Loader Helper
  // --------------------------------------------------------------------------
  function setLoader(pct, msg) {
    const bar = document.getElementById('loader-bar');
    const st = document.getElementById('loader-status');
    if (bar) bar.style.width = pct + '%';
    if (st) st.textContent = pct + '% · ' + msg;
  }

  function showToast(msg) {
    const el = document.getElementById('toast');
    if (!el) return;
    el.textContent = msg;
    el.classList.add('is-visible');
    clearTimeout(el._t);
    el._t = setTimeout(() => el.classList.remove('is-visible'), 2300);
  }

  // --------------------------------------------------------------------------
  // Coordinate & Camera Helpers (Exact WGS84 <-> Local Metric)
  // --------------------------------------------------------------------------
  const DIST_SCALE = 48000000; // Calibrated to MapLibre zoom at 53.47°N: z=17.4 -> ~278m, z=16.65 -> ~467m, z=13.75 -> ~3490m
  function zoomToDist(z) {
    return DIST_SCALE / Math.pow(2, z);
  }
  function distToZoom(d) {
    return Math.log2(DIST_SCALE / Math.max(45, d));
  }
  function mToLL(x, z) {
    return {
      lon: DATA.meta.lon0 + x / DATA.meta.kx,
      lat: DATA.meta.lat0 - z / DATA.meta.ky,
    };
  }
  function llToM(lon, lat) {
    return {
      x: (lon - DATA.meta.lon0) * DATA.meta.kx,
      z: (DATA.meta.lat0 - lat) * DATA.meta.ky,
    };
  }
  function clampTarget(c) {
    const b = DATA.meta.bounds_m;
    c.x = Math.max(b[0] + 60, Math.min(b[2] - 60, c.x));
    c.z = Math.max(b[1] + 60, Math.min(b[3] - 60, c.z));
    c.zoom = Math.max(13.2, Math.min(18.6, c.zoom));
    c.pitch = Math.max(0, Math.min(66, c.pitch));
  }

  function configureCameraFromState(camObj, c, aspect) {
    const dist = zoomToDist(c.zoom);
    const bRad = c.bearing * DEG;
    const pRad = Math.max(0.001, c.pitch) * DEG;
    const horiz = dist * Math.sin(pRad);
    const vert = Math.max(18, dist * Math.cos(pRad));

    // Dynamically tighten depth buffer range (~200:1 near/far ratio instead of 3600:1) to eliminate Z-fighting!
    const newNear = Math.max(4, dist * 0.04);
    const newFar = Math.max(4500, dist * 8);
    let projDirty = false;
    if (aspect && Math.abs(camObj.aspect - aspect) > 1e-4) {
      camObj.aspect = aspect;
      projDirty = true;
    }
    if (Math.abs(camObj.near - newNear) > 0.25 || Math.abs(camObj.far - newFar) > 10) {
      camObj.near = newNear;
      camObj.far = newFar;
      projDirty = true;
    }
    if (projDirty) camObj.updateProjectionMatrix();

    camObj.position.set(
      c.x - Math.sin(bRad) * horiz,
      vert,
      c.z + Math.cos(bRad) * horiz
    );
    // Mathematically gimbal-lock-free camera.up across 0° (pure 2D) to 66° (3D)!
    camObj.up.set(Math.sin(bRad), 0, -Math.cos(bRad));
    camObj.lookAt(c.x, 0, c.z);
    camObj.updateMatrixWorld(true);
    return dist;
  }

  // Exact ray-plane intersection with ground plane Y = 0 (with safe horizon clamp so grazing angles never explode)
  function rayPlaneHit(clientX, clientY, camObj, maxRange) {
    const rect = renderer.domElement.getBoundingClientRect();
    if (rect.width <= 0 || rect.height <= 0) return null;
    _planeNDC.x = ((clientX - rect.left) / rect.width) * 2 - 1;
    _planeNDC.y = -((clientY - rect.top) / rect.height) * 2 + 1;
    _planeRaycaster.setFromCamera(_planeNDC, camObj);
    const orig = _planeRaycaster.ray.origin;
    const dir = _planeRaycaster.ray.direction;
    // Clamp grazing rays at least ~3.7° below horizon so intersection distance stays bounded
    const safeDy = Math.min(dir.y, -0.065);
    let t = -orig.y / safeDy;
    const cap = maxRange || 9000;
    if (!Number.isFinite(t) || t < 0.1) t = cap;
    else if (t > cap) t = cap;
    return {
      x: orig.x + dir.x * t,
      z: orig.z + dir.z * t,
    };
  }

  function updateCameraTransform() {
    const c = state.cam;
    const dist = configureCameraFromState(camera, c);

    // Rock-solid texel-snapped directional shadow frustum (ZERO shadow swimming / strobing!)
    if (sunLight) {
      const desiredSpan = Math.max(240, Math.min(2100, dist * 0.95));
      // Hysteresis across discrete span buckets so shadow map resolution never oscillates while damping
      if (desiredSpan > currentShadowSpan * 1.18 || desiredSpan < currentShadowSpan * 0.62) {
        let chosen = SHADOW_SPAN_BUCKETS[SHADOW_SPAN_BUCKETS.length - 1];
        for (const b of SHADOW_SPAN_BUCKETS) {
          if (b >= desiredSpan * 0.92) {
            chosen = b;
            break;
          }
        }
        currentShadowSpan = chosen;
      }

      const span = currentShadowSpan;
      const texelSize = (2 * span) / SHADOW_MAP_SIZE;

      // Project viewport ground center into light-space orthonormal frame and snap to exact texel increments
      _sunCenter.set(c.x, 0, c.z);
      const uSnap = Math.round(_sunCenter.dot(LIGHT_RIGHT) / texelSize) * texelSize;
      const vSnap = Math.round(_sunCenter.dot(LIGHT_UP) / texelSize) * texelSize;
      const wVal = _sunCenter.dot(SUN_DIR);

      _snappedTarget
        .copy(LIGHT_RIGHT).multiplyScalar(uSnap)
        .addScaledVector(LIGHT_UP, vSnap)
        .addScaledVector(SUN_DIR, wVal);

      const sunDist = span * 2.2;
      sunLight.target.position.copy(_snappedTarget);
      sunLight.position.copy(_snappedTarget).addScaledVector(SUN_DIR, sunDist);
      sunLight.target.updateMatrixWorld();

      sunLight.shadow.bias = -0.0004;
      sunLight.shadow.normalBias = Math.max(0.35, Math.min(0.85, texelSize * 0.7));
      sunLight.shadow.radius = 2.5;

      const sc = sunLight.shadow.camera;
      if (Math.abs(sc.right - span) > 1) {
        sc.left = -span;
        sc.right = span;
        sc.top = span;
        sc.bottom = -span;
        sc.near = Math.max(20, span * 0.15);
        sc.far = span * 4.8;
        sc.updateProjectionMatrix();
      }
    }
  }

  function flyTo(opts) {
    state.orbiting = false;
    updateOrbitBtnUI();
    if (opts.x !== undefined) state.targetCam.x = opts.x;
    if (opts.z !== undefined) state.targetCam.z = opts.z;
    if (opts.zoom !== undefined) state.targetCam.zoom = opts.zoom;
    if (opts.bearing !== undefined) state.targetCam.bearing = opts.bearing;
    if (opts.pitch !== undefined) state.targetCam.pitch = opts.pitch;
    clampTarget(state.targetCam);
    syncControlsUI();
    scheduleHashSync();
  }

  let hashTimer = null;
  function scheduleHashSync() {
    clearTimeout(hashTimer);
    hashTimer = setTimeout(() => {
      const ll = mToLL(state.cam.x, state.cam.z);
      const bNorm = (((state.cam.bearing % 360) + 540) % 360) - 180;
      const hash = `#c=${state.cam.zoom.toFixed(2)}/${ll.lat.toFixed(5)}/${ll.lon.toFixed(5)}/${Math.round(bNorm)}/${Math.round(state.cam.pitch)}`;
      const qs = state.selectedId ? `?b=${state.selectedId}` : '';
      try {
        history.replaceState(null, '', window.location.pathname + qs + hash);
      } catch (e) {
        // file:// security fallback
        window.location.hash = hash;
      }
    }, 260);
  }

  function parseInitialHash() {
    const h = window.location.hash || '';
    const m = h.match(/c=([0-9.]+)\/([\-0-9.]+)\/([\-0-9.]+)\/([\-0-9.]+)\/([0-9.]+)/);
    if (m) {
      const pt = llToM(parseFloat(m[3]), parseFloat(m[2]));
      state.cam.zoom = state.targetCam.zoom = parseFloat(m[1]);
      state.cam.x = state.targetCam.x = pt.x;
      state.cam.z = state.targetCam.z = pt.z;
      state.cam.bearing = state.targetCam.bearing = parseFloat(m[4]);
      state.cam.pitch = state.targetCam.pitch = parseFloat(m[5]);
      clampTarget(state.cam);
      clampTarget(state.targetCam);
    }
  }

  // --------------------------------------------------------------------------
  // Procedural Textures & Studio Sky PMREM Environment Map
  // --------------------------------------------------------------------------
  function configureTexture(tex, isSRGB = true) {
    tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
    tex.generateMipmaps = true;
    tex.minFilter = THREE.LinearMipmapLinearFilter;
    tex.magFilter = THREE.LinearFilter;
    tex.anisotropy = maxAniso;
    if (isSRGB && THREE.SRGBColorSpace) tex.colorSpace = THREE.SRGBColorSpace;
    return tex;
  }

  function createStudioEnvMap(isNight) {
    const W = 512, H = 256;
    const cv = document.createElement('canvas');
    cv.width = W; cv.height = H;
    const ctx = cv.getContext('2d');

    const grad = ctx.createLinearGradient(0, 0, 0, H);
    if (!isNight) {
      // Bright architectural studio sky + warm horizon haze + warm sandstone/grass ground bounce
      grad.addColorStop(0.00, '#6ba6df');
      grad.addColorStop(0.26, '#a9cceb');
      grad.addColorStop(0.46, '#e5eef4');
      grad.addColorStop(0.50, '#f8f2e6');
      grad.addColorStop(0.55, '#d7cfc0');
      grad.addColorStop(0.75, '#bfb7a6');
      grad.addColorStop(1.00, '#968f80');
    } else {
      // Crisp twilight night sky + subtle urban horizon glow
      grad.addColorStop(0.00, '#0d1526');
      grad.addColorStop(0.32, '#1c2b48');
      grad.addColorStop(0.49, '#39384a');
      grad.addColorStop(0.53, '#262733');
      grad.addColorStop(1.00, '#141720');
    }
    ctx.fillStyle = grad;
    ctx.fillRect(0, 0, W, H);

    // Directional sky sun/moon softbox highlight so glass & metallic facades catch natural sheen
    const sunX = W * 0.24, sunY = H * 0.28;
    const sunGrad = ctx.createRadialGradient(sunX, sunY, 4, sunX, sunY, 92);
    if (!isNight) {
      sunGrad.addColorStop(0.0, 'rgba(255, 250, 232, 0.95)');
      sunGrad.addColorStop(0.35, 'rgba(255, 244, 214, 0.42)');
      sunGrad.addColorStop(1.0, 'rgba(255, 244, 214, 0.0)');
    } else {
      sunGrad.addColorStop(0.0, 'rgba(176, 206, 255, 0.55)');
      sunGrad.addColorStop(0.4, 'rgba(128, 162, 224, 0.18)');
      sunGrad.addColorStop(1.0, 'rgba(128, 162, 224, 0.0)');
    }
    ctx.fillStyle = sunGrad;
    ctx.fillRect(0, 0, W, H);

    // Secondary cool sky fill lobe opposite the sun for crisp architectural specular contrast
    const fillX = W * 0.74, fillY = H * 0.36;
    const fillGrad = ctx.createRadialGradient(fillX, fillY, 6, fillX, fillY, 110);
    fillGrad.addColorStop(0.0, isNight ? 'rgba(92, 118, 168, 0.22)' : 'rgba(220, 238, 255, 0.45)');
    fillGrad.addColorStop(1.0, 'rgba(220, 238, 255, 0.0)');
    ctx.fillStyle = fillGrad;
    ctx.fillRect(0, 0, W, H);

    const eqTex = new THREE.CanvasTexture(cv);
    eqTex.mapping = THREE.EquirectangularReflectionMapping;
    if (THREE.SRGBColorSpace) eqTex.colorSpace = THREE.SRGBColorSpace;

    const pmrem = new THREE.PMREMGenerator(renderer);
    pmrem.compileEquirectangularShader();
    const envRT = pmrem.fromEquirectangular(eqTex);
    eqTex.dispose();
    pmrem.dispose();
    return envRT.texture;
  }

  function makeMowedTurfTexture(isNight) {
    const size = 512;
    const cv = document.createElement('canvas');
    cv.width = cv.height = size;
    const ctx = cv.getContext('2d');

    ctx.fillStyle = isNight ? '#2b3a26' : '#9ab271';
    ctx.fillRect(0, 0, size, size);

    // Subtle diagonal mowing stripes (exact Rice CampusReel signature!)
    ctx.save();
    ctx.translate(size / 2, size / 2);
    ctx.rotate(-35 * DEG);
    const stripeW = 32;
    for (let x = -size * 1.4; x < size * 1.4; x += stripeW * 2) {
      ctx.fillStyle = isNight ? 'rgba(255,255,255,0.025)' : 'rgba(255,255,255,0.065)';
      ctx.fillRect(x, -size * 1.4, stripeW, size * 2.8);
      ctx.fillStyle = isNight ? 'rgba(0,0,0,0.08)' : 'rgba(65,92,42,0.045)';
      ctx.fillRect(x + stripeW, -size * 1.4, stripeW, size * 2.8);
    }
    ctx.restore();

    // Subtle natural organic grain
    const img = ctx.getImageData(0, 0, size, size);
    const d = img.data;
    let seed = 1337;
    for (let i = 0; i < d.length; i += 4) {
      seed = (seed * 1664525 + 1013904223) >>> 0;
      const n = ((seed >>> 24) - 128) * 0.04;
      d[i] = Math.max(0, Math.min(255, d[i] + n));
      d[i + 1] = Math.max(0, Math.min(255, d[i + 1] + n));
      d[i + 2] = Math.max(0, Math.min(255, d[i + 2] + n));
    }
    ctx.putImageData(img, 0, 0);

    const tex = configureTexture(new THREE.CanvasTexture(cv), true);
    return tex;
  }

  function makeFacadeTextures(arch) {
    // Creates a crisp 256x256 tile representing 16m wide × 4 floors tall (exact real-meter UV scaling!)
    const W = 256, H = 256;
    const cv = document.createElement('canvas');
    cv.width = W; cv.height = H;
    const ctx = cv.getContext('2d');

    const emCv = document.createElement('canvas');
    emCv.width = W; emCv.height = H;
    const ectx = emCv.getContext('2d');
    ectx.fillStyle = '#000000';
    ectx.fillRect(0, 0, W, H);

    const palettes = {
      victorian_gothic:   { wall: '#d7c099', trim: '#e7d7b8', win: '#3d4c5c', mullion: '#c8b087', cols: 6, rows: 4, arched: true },
      edwardian_redbrick: { wall: '#b86850', trim: '#e5d8c3', win: '#364654', mullion: '#ece3d5', cols: 6, rows: 4, arched: false },
      neoclassical_stone: { wall: '#dfd6c6', trim: '#ece6da', win: '#3d4e5e', mullion: '#e8e2d5', cols: 6, rows: 4, arched: false },
      modern_glass:       { wall: '#8fa3b4', trim: '#d5dde4', win: '#4c6980', mullion: '#cfd7de', cols: 8, rows: 4, glass: true },
      modern_stone_glass: { wall: '#d9c9b1', trim: '#ebe2d4', win: '#476175', mullion: '#e4dac9', cols: 7, rows: 4, glass: true },
      modern_terracotta:  { wall: '#c77f5b', trim: '#dfd0c2', win: '#3f5669', mullion: '#d6c4b4', cols: 6, rows: 4, ribbon: true },
      modern_bronze:      { wall: '#c4a472', trim: '#e5d3b3', win: '#486073', mullion: '#d7bd92', cols: 8, rows: 4, glass: true },
      graphene_dark:      { wall: '#2d343e', trim: '#4a5564', win: '#5a7d96', mullion: '#3a4350', cols: 8, rows: 4, hex: true },
      modern_tower:       { wall: '#b6bec7', trim: '#dde2e8', win: '#4e687e', mullion: '#d6dce3', cols: 8, rows: 4, glass: true },
      modern_brick:       { wall: '#c0876a', trim: '#e0d5c8', win: '#3d4f5e', mullion: '#d9cec0', cols: 6, rows: 4, arched: false },
      modern_drum:        { wall: '#bcc4cc', trim: '#e2e6ea', win: '#4b657a', mullion: '#d2d8de', cols: 8, rows: 4, ribbon: true },
      midcentury_brick:   { wall: '#ba9274', trim: '#dcd2c4', win: '#3d4c59', mullion: '#cfc4b4', cols: 6, rows: 4, ribbon: true },
      midcentury_stone:   { wall: '#d2cbc0', trim: '#e5e0d7', win: '#435565', mullion: '#dad4ca', cols: 6, rows: 4, ribbon: true },
      sports_civic:       { wall: '#dad7d0', trim: '#eceae4', win: '#526f85', mullion: '#e2e0da', cols: 5, rows: 2, ribbon: true },
      sports_wave:        { wall: '#d8dce0', trim: '#eef1f4', win: '#4e7590', mullion: '#dde2e6', cols: 6, rows: 2, glass: true },
    };

    const p = palettes[arch] || palettes.midcentury_brick;
    ctx.fillStyle = p.wall;
    ctx.fillRect(0, 0, W, H);

    // Subtle stone/brick horizontal courses
    ctx.fillStyle = 'rgba(0,0,0,0.035)';
    for (let y = 0; y < H; y += 8) {
      ctx.fillRect(0, y, W, 1);
    }

    const rowH = H / p.rows;
    const colW = W / p.cols;
    let seed = arch.split('').reduce((a, c) => a * 31 + c.charCodeAt(0), 7);
    const rand = () => { seed = (seed * 1664525 + 1013904223) >>> 0; return (seed >>> 16) / 65536; };

    for (let r = 0; r < p.rows; r++) {
      const y0 = r * rowH;
      // Floor cornice / spandrel trim
      ctx.fillStyle = p.trim;
      ctx.fillRect(0, y0, W, p.glass ? 9 : 6);
      ctx.fillStyle = 'rgba(0,0,0,0.08)';
      ctx.fillRect(0, y0 + (p.glass ? 9 : 6), W, 1.5);

      for (let c = 0; c < p.cols; c++) {
        const x0 = c * colW;
        const padX = p.glass ? 3 : (p.ribbon ? 2 : 7);
        const padTop = p.glass ? 12 : 13;
        const padBot = p.glass ? 4 : 10;
        const wx = x0 + padX;
        const wy = y0 + padTop;
        const ww = colW - padX * 2;
        const wh = rowH - padTop - padBot;

        // Window glass gradient
        const grad = ctx.createLinearGradient(wx, wy, wx, wy + wh);
        grad.addColorStop(0, p.win);
        grad.addColorStop(1, '#263440');
        ctx.fillStyle = grad;

        if (p.arched) {
          ctx.beginPath();
          ctx.moveTo(wx, wy + wh);
          ctx.lineTo(wx, wy + ww * 0.45);
          ctx.quadraticCurveTo(wx + ww / 2, wy - 4, wx + ww, wy + ww * 0.45);
          ctx.lineTo(wx + ww, wy + wh);
          ctx.closePath();
          ctx.fill();
        } else {
          ctx.fillRect(wx, wy, ww, wh);
        }

        // Subtle sky reflection glint
        ctx.fillStyle = 'rgba(220,238,255,0.14)';
        ctx.fillRect(wx + 2, wy + 2, ww * 0.42, wh * 0.35);

        // Mullion crossbars
        ctx.fillStyle = p.mullion;
        if (!p.ribbon) {
          ctx.fillRect(wx + ww * 0.5 - 0.8, wy + 2, 1.6, wh - 2);
        }
        ctx.fillRect(wx, wy + wh * 0.48, ww, 1.4);

        // Nighttime warm lit windows (~38% probability)
        if (rand() < 0.38) {
          ectx.fillStyle = rand() < 0.5 ? '#ffdf9e' : '#ffecc4';
          ectx.fillRect(wx + 1, wy + 2, ww - 2, wh - 3);
        }
      }
    }

    // Special National Graphene Institute subtle hex mesh overlay
    if (p.hex) {
      ctx.strokeStyle = 'rgba(180,205,225,0.22)';
      ctx.lineWidth = 1.2;
      const rad = 11;
      for (let row = 0; row < 16; row++) {
        for (let col = 0; col < 14; col++) {
          const cx = col * rad * 1.75 + (row % 2) * rad * 0.875;
          const cy = row * rad * 1.5;
          ctx.beginPath();
          for (let k = 0; k < 6; k++) {
            const a = k * Math.PI / 3;
            const px = cx + Math.cos(a) * rad * 0.85;
            const py = cy + Math.sin(a) * rad * 0.85;
            if (k === 0) ctx.moveTo(px, py); else ctx.lineTo(px, py);
          }
          ctx.closePath();
          ctx.stroke();
        }
      }
    }

    const mapTex = configureTexture(new THREE.CanvasTexture(cv), true);
    const emTex = configureTexture(new THREE.CanvasTexture(emCv), true);

    return { map: mapTex, emissiveMap: emTex };
  }

  function getRoofColor(arch) {
    const map = {
      victorian_gothic:   '#596370',
      edwardian_redbrick: '#b3573c',
      neoclassical_stone: '#6e7680',
      modern_glass:       '#cfd4d9',
      modern_stone_glass: '#d6d0c5',
      modern_terracotta:  '#c8c4bc',
      modern_bronze:      '#bfb6a4',
      graphene_dark:      '#3d454f',
      modern_tower:       '#c8ced4',
      modern_brick:       '#8f604e',
      modern_drum:        '#bfc6cd',
      midcentury_brick:   '#bfb8ae',
      midcentury_stone:   '#c7c3bc',
      sports_civic:       '#d1d5d9',
      sports_wave:        '#c6d0d8',
    };
    return map[arch] || '#c7c2b9';
  }

  function getArchMaterials(bOrArch) {
    if (window.UOM_ARCH && typeof window.UOM_ARCH.getArchMaterials === 'function' && typeof bOrArch === 'object' && bOrArch) {
      const res = window.UOM_ARCH.getArchMaterials(bOrArch);
      return Array.isArray(res) ? res : [res];
    }
    const arch = typeof bOrArch === 'string' ? bOrArch : (bOrArch && bOrArch.arch) || 'midcentury_brick';
    if (archMatCache[arch]) return archMatCache[arch];
    const tex = facadeTextures[arch] || (facadeTextures[arch] = makeFacadeTextures(arch));
    const wallMat = new THREE.MeshStandardMaterial({
      map: tex.map,
      emissive: new THREE.Color('#ffda99'),
      emissiveMap: tex.emissiveMap,
      emissiveIntensity: state.theme === 'night' ? 0.85 : 0.0,
      roughness: arch.includes('glass') || arch === 'modern_tower' ? 0.32 : 0.78,
      metalness: arch === 'graphene_dark' || arch === 'modern_drum' ? 0.28 : 0.06,
    });
    const roofMat = new THREE.MeshStandardMaterial({
      color: new THREE.Color(getRoofColor(arch)),
      roughness: 0.82,
      metalness: 0.05,
      polygonOffset: true,
      polygonOffsetFactor: -0.5,
      polygonOffsetUnits: -0.5,
    });
    const pair = [wallMat, roofMat];
    archMatCache[arch] = pair;
    return pair;
  }

  function getZoningMaterials(cat, count = 2) {
    const hex = (CAT_META[cat] && CAT_META[cat].color) || '#6b7280';
    if (window.UOM_ARCH && typeof window.UOM_ARCH.getZoningMaterials === 'function') {
      const zm = window.UOM_ARCH.getZoningMaterials(cat, hex, count);
      if (Array.isArray(zm) && zm.length >= count) return zm;
    }
    const key = `${cat}_${count}`;
    if (zoningMatCache[key]) return zoningMatCache[key];
    let basePair = zoningMatCache[`${cat}_base`];
    if (!basePair) {
      const base = new THREE.Color(hex);
      const roofCol = base.clone().lerp(new THREE.Color('#ffffff'), 0.22);
      const wallMat = new THREE.MeshStandardMaterial({
        color: base,
        roughness: 0.62,
        metalness: 0.05,
      });
      const roofMat = new THREE.MeshStandardMaterial({
        color: roofCol,
        roughness: 0.72,
        metalness: 0.04,
      });
      basePair = [wallMat, roofMat];
      zoningMatCache[`${cat}_base`] = basePair;
    }
    const arr = [];
    for (let i = 0; i < count; i++) arr.push(i % 2 === 0 ? basePair[0] : basePair[1]);
    zoningMatCache[key] = arr;
    return arr;
  }

  // --------------------------------------------------------------------------
  // Geometry Builders (Real-Meter UV Extrusion, Pitched Roofs, Ribbons, Polygons)
  // --------------------------------------------------------------------------
  function ensureCCW(ring) {
    let area = 0;
    for (let i = 0; i < ring.length; i++) {
      const [x1, y1] = ring[i];
      const [x2, y2] = ring[(i + 1) % ring.length];
      area += x1 * y2 - x2 * y1;
    }
    return area < 0 ? ring.slice().reverse() : ring.slice();
  }

  function buildFlatPolyGeometry(polys, yLevel, uvScale = 36) {
    const pos = [];
    const norm = [];
    const uv = [];
    for (const item of polys) {
      const outer = ensureCCW(item.outer || item);
      if (outer.length < 3) continue;
      const holes = (item.holes || []).map(h => ensureCCW(h).reverse()).filter(h => h.length >= 3);
      const contour = outer.map(p => new THREE.Vector2(p[0], p[1]));
      const holeVecs = holes.map(h => h.map(p => new THREE.Vector2(p[0], p[1])));
      const allPts = [...outer];
      holes.forEach(h => allPts.push(...h));
      let tris;
      try {
        tris = THREE.ShapeUtils.triangulateShape(contour, holeVecs);
      } catch (e) {
        continue;
      }
      for (const [a, b, c] of tris) {
        const pa = allPts[a], pb = allPts[b], pc = allPts[c];
        // Winding for +Y up when mapping (x, yLevel, z) with CCW in (x, z): (a, c, b) faces +Y!
        pos.push(pa[0], yLevel, pa[1], pc[0], yLevel, pc[1], pb[0], yLevel, pb[1]);
        norm.push(0, 1, 0, 0, 1, 0, 0, 1, 0);
        uv.push(pa[0] / uvScale, pa[1] / uvScale, pc[0] / uvScale, pc[1] / uvScale, pb[0] / uvScale, pb[1] / uvScale);
      }
    }
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
    geo.setAttribute('normal', new THREE.Float32BufferAttribute(norm, 3));
    geo.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
    return geo;
  }

  function buildRibbonGeometry(lines, width, yLevel, offset = 0) {
    const pos = [];
    const norm = [];
    const uv = [];
    const hw = width * 0.5;
    for (const line of lines) {
      if (line.length < 2) continue;
      let accDist = 0;
      for (let i = 0; i < line.length - 1; i++) {
        const [x1, z1] = line[i];
        const [x2, z2] = line[i + 1];
        const dx = x2 - x1, dz = z2 - z1;
        const len = Math.hypot(dx, dz);
        if (len < 0.2) continue;
        const nx = -dz / len, nz = dx / len;
        const ox = nx * offset, oz = nz * offset;

        const ax = x1 + ox + nx * hw, az = z1 + oz + nz * hw;
        const bx = x1 + ox - nx * hw, bz = z1 + oz - nz * hw;
        const cx = x2 + ox - nx * hw, cz = z2 + oz - nz * hw;
        const dxp = x2 + ox + nx * hw, dzp = z2 + oz + nz * hw;

        const u0 = accDist / 14;
        const u1 = (accDist + len) / 14;
        accDist += len;

        // Two triangles facing +Y upward: (a, c, b) and (a, d, c)
        pos.push(ax, yLevel, az, cx, yLevel, cz, bx, yLevel, bz);
        pos.push(ax, yLevel, az, dxp, yLevel, dzp, cx, yLevel, cz);
        for (let k = 0; k < 6; k++) norm.push(0, 1, 0);
        uv.push(u0, 0, u1, 1, u0, 1, u0, 0, u1, 0, u1, 1);
      }
    }
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
    geo.setAttribute('normal', new THREE.Float32BufferAttribute(norm, 3));
    geo.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
    return geo;
  }

  // Push a sharp-edged quad (a,b,c,d CCW viewed from outside) into buffer arrays
  function pushQuad(arr, a, b, c, d, uvA, uvB, uvC, uvD) {
    const ux = b[0] - a[0], uy = b[1] - a[1], uz = b[2] - a[2];
    const vx = c[0] - a[0], vy = c[1] - a[1], vz = c[2] - a[2];
    let nx = uy * vz - uz * vy;
    let ny = uz * vx - ux * vz;
    let nz = ux * vy - uy * vx;
    const nl = Math.hypot(nx, ny, nz) || 1;
    nx /= nl; ny /= nl; nz /= nl;

    arr.pos.push(
      a[0], a[1], a[2], b[0], b[1], b[2], c[0], c[1], c[2],
      a[0], a[1], a[2], c[0], c[1], c[2], d[0], d[1], d[2]
    );
    for (let i = 0; i < 6; i++) arr.norm.push(nx, ny, nz);
    arr.uv.push(
      uvA[0], uvA[1], uvB[0], uvB[1], uvC[0], uvC[1],
      uvA[0], uvA[1], uvC[0], uvC[1], uvD[0], uvD[1]
    );
  }

  function pushTri(arr, a, b, c) {
    const ux = b[0] - a[0], uy = b[1] - a[1], uz = b[2] - a[2];
    const vx = c[0] - a[0], vy = c[1] - a[1], vz = c[2] - a[2];
    let nx = uy * vz - uz * vy;
    let ny = uz * vx - ux * vz;
    let nz = ux * vy - uy * vx;
    const nl = Math.hypot(nx, ny, nz) || 1;
    nx /= nl; ny /= nl; nz /= nl;
    arr.pos.push(a[0], a[1], a[2], b[0], b[1], b[2], c[0], c[1], c[2]);
    for (let i = 0; i < 3; i++) arr.norm.push(nx, ny, nz);
    arr.uv.push(0, 0, 1, 0, 0.5, 1);
  }

  function addBoxToBuffers(wallArr, roofArr, cx, cz, w, d, y0, y1, angDeg = 0, floorH = 3.8) {
    const rad = angDeg * DEG;
    const ca = Math.cos(rad), sa = Math.sin(rad);
    const hw = w * 0.5, hd = d * 0.5;
    const corners = [[-hw, -hd], [hw, -hd], [hw, hd], [-hw, hd]].map(([lx, lz]) => [
      cx + lx * ca - lz * sa,
      cz + lx * sa + lz * ca,
    ]);
    const vScale = (y1 - y0) / (floorH * 4);
    for (let i = 0; i < 4; i++) {
      const p1 = corners[i];
      const p2 = corners[(i + 1) % 4];
      const seg = Math.hypot(p2[0] - p1[0], p2[1] - p1[1]);
      const u1 = seg / 16;
      pushQuad(
        wallArr,
        [p2[0], y0, p2[1]], [p1[0], y0, p1[1]],
        [p1[0], y1, p1[1]], [p2[0], y1, p2[1]],
        [0, 0], [u1, 0], [u1, vScale], [0, vScale]
      );
    }
    // Roof cap facing +Y
    pushQuad(
      roofArr,
      [corners[0][0], y1, corners[0][1]],
      [corners[3][0], y1, corners[3][1]],
      [corners[2][0], y1, corners[2][1]],
      [corners[1][0], y1, corners[1][1]],
      [0, 0], [0, 1], [1, 1], [1, 0]
    );
  }

  function addPitchedRoof(roofArr, cx, cz, w, d, yBase, yPeak, angDeg = 0, hip = 0.18) {
    const rad = angDeg * DEG;
    const ca = Math.cos(rad), sa = Math.sin(rad);
    const pos = (lx, ly, lz) => [cx + lx * ca - lz * sa, ly, cz + lx * sa + lz * ca];
    const hw = w * 0.5, hd = d * 0.5;
    const hInset = Math.min(hw * 0.72, Math.max(0.5, w * hip));
    const c0 = pos(-hw, yBase, -hd);
    const c1 = pos(hw, yBase, -hd);
    const c2 = pos(hw, yBase, hd);
    const c3 = pos(-hw, yBase, hd);
    const r0 = pos(-hw + hInset, yPeak, 0);
    const r1 = pos(hw - hInset, yPeak, 0);

    // 4 sloped roof planes (outward normals)
    pushQuad(roofArr, c0, r0, r1, c1, [0, 0], [0, 1], [1, 1], [1, 0]);
    pushQuad(roofArr, c2, r1, r0, c3, [0, 0], [0, 1], [1, 1], [1, 0]);
    pushTri(roofArr, c1, r1, c2);
    pushTri(roofArr, c3, r0, c0);
  }

  function addSpire(roofArr, cx, cz, r, y0, y1, sides = 8) {
    const tip = [cx, y1, cz];
    for (let i = 0; i < sides; i++) {
      const a1 = (i / sides) * Math.PI * 2;
      const a2 = ((i + 1) / sides) * Math.PI * 2;
      pushTri(
        roofArr,
        [cx + Math.cos(a2) * r, y0, cz + Math.sin(a2) * r],
        [cx + Math.cos(a1) * r, y0, cz + Math.sin(a1) * r],
        tip
      );
    }
  }

  function addCylinder(wallArr, roofArr, cx, cz, r, y0, y1, segs = 24, floorH = 3.8) {
    const vScale = (y1 - y0) / (floorH * 4);
    const circ = 2 * Math.PI * r;
    const topCenter = [cx, y1, cz];
    for (let i = 0; i < segs; i++) {
      const a1 = (i / segs) * Math.PI * 2;
      const a2 = ((i + 1) / segs) * Math.PI * 2;
      const x1 = cx + Math.cos(a1) * r, z1 = cz + Math.sin(a1) * r;
      const x2 = cx + Math.cos(a2) * r, z2 = cz + Math.sin(a2) * r;
      const u0 = (i / segs) * (circ / 16);
      const u1 = ((i + 1) / segs) * (circ / 16);
      pushQuad(
        wallArr,
        [x2, y0, z2], [x1, y0, z1], [x1, y1, z1], [x2, y1, z2],
        [u0, 0], [u1, 0], [u1, vScale], [u0, vScale]
      );
      pushTri(roofArr, [x2, y1, z2], [x1, y1, z1], topCenter);
    }
  }

  function orientedFootprintBox(ring) {
    // Simple principal-axis OBB via covariance of polygon vertices
    let mx = 0, mz = 0;
    for (const [x, z] of ring) { mx += x; mz += z; }
    mx /= ring.length; mz /= ring.length;
    let sxx = 0, szz = 0, sxz = 0;
    for (const [x, z] of ring) {
      const dx = x - mx, dz = z - mz;
      sxx += dx * dx; szz += dz * dz; sxz += dx * dz;
    }
    const ang = 0.5 * Math.atan2(2 * sxz, sxx - szz);
    const ca = Math.cos(-ang), sa = Math.sin(-ang);
    let minU = 1e9, maxU = -1e9, minV = 1e9, maxV = -1e9;
    for (const [x, z] of ring) {
      const dx = x - mx, dz = z - mz;
      const u = dx * ca - dz * sa;
      const v = dx * sa + dz * ca;
      if (u < minU) minU = u; if (u > maxU) maxU = u;
      if (v < minV) minV = v; if (v > maxV) maxV = v;
    }
    const w = maxU - minU, d = maxV - minV;
    const cu = (minU + maxU) * 0.5, cv = (minV + maxV) * 0.5;
    const ca2 = Math.cos(ang), sa2 = Math.sin(ang);
    const cx = mx + cu * ca2 - cv * sa2;
    const cz = mz + cu * sa2 + cv * ca2;
    return { cx, cz, w, d, angDeg: ang * RAD };
  }

  // Explicit eave heights for iconic spired/towered landmarks so towers & spires rise dramatically above the main roofline!
  const LANDMARK_EAVE_H = {
    M18: 20.5, // University Place podium (cylindrical drum rises to 31m)
    M25: 18.5, // Manchester Museum
    M29: 17.5, // John Owens Building (steep Gothic roofs to 24m)
    M30: 17.0, // Beyer Building
    M31: 17.5, // Whitworth Hall (steep Gothic roof to 27m + twin turrets to 34.5m)
    M32: 19.5, // Whitworth Building (iconic Gothic Clocktower rises to 46.5m!)
    M38: 16.0, // Christie Building
    M54: 15.0, // Holy Name Church (Gothic nave + 44m spire!)
    M80: 24.0, // Sackville Street Palace (pitched roofs + 4 corner towers to 39.5m)
    M83: 19.5, // John Rylands Library (pitched roof + twin sandstone towers to 35m)
  };

  function buildArchitecturalBuildingGeometry(b) {
    const wallArr = { pos: [], norm: [], uv: [] };
    const roofArr = { pos: [], norm: [], uv: [] };
    const totalH = b.h || 14;
    const h = LANDMARK_EAVE_H[b.id] || totalH;
    const floors = Math.max(1, b.floors || Math.round(h / 3.8));
    const floorH = h / floors;
    const vScale = floors / 4.0; // Each texture tile = 4 floors tall!

    // Extrude every outer ring (+ assign matching inner holes)
    const inners = (b.inners || []).map(r => ensureCCW(r).reverse());
    const usedHoles = new Set();

    for (const rawOuter of b.outers) {
      const outer = ensureCCW(rawOuter);
      if (outer.length < 3) continue;

      // Find inner holes whose first point lies inside this outer ring's bbox
      let ox0 = 1e9, oz0 = 1e9, ox1 = -1e9, oz1 = -1e9;
      for (const [x, z] of outer) {
        if (x < ox0) ox0 = x; if (x > ox1) ox1 = x;
        if (z < oz0) oz0 = z; if (z > oz1) oz1 = z;
      }
      const myHoles = [];
      inners.forEach((hr, idx) => {
        if (usedHoles.has(idx) || hr.length < 3) return;
        const [hx, hz] = hr[0];
        if (hx >= ox0 && hx <= ox1 && hz >= oz0 && hz <= oz1) {
          myHoles.push(hr);
          usedHoles.add(idx);
        }
      });

      // Outer walls (CCW in (x, z): segment p1->p2 has outward normal pointing left? Wait:
      // In (X East, Z South), CCW mathematically has x1*z2 - x2*z1 > 0.
      // Let's test a unit square (0,0)->(1,0)->(1,1)->(0,1):
      // edge (0,0)->(1,0): p2-p1 = (+1, 0, 0). Quad (p2,0)->(p1,0)->(p1,h)->(p2,h):
      // u = p1-p2 = (-1,0,0), v = (0,h,0) -> u x v = (0, 0, -h) = OUTWARD (-Z)! Verified!
      const extrudeRing = (ring) => {
        let acc = 0;
        for (let i = 0; i < ring.length; i++) {
          const p1 = ring[i];
          const p2 = ring[(i + 1) % ring.length];
          const seg = Math.hypot(p2[0] - p1[0], p2[1] - p1[1]);
          if (seg < 0.15) continue;
          const u0 = acc / 16.0;
          const u1 = (acc + seg) / 16.0;
          acc += seg;
          pushQuad(
            wallArr,
            [p2[0], 0, p2[1]], [p1[0], 0, p1[1]],
            [p1[0], h, p1[1]], [p2[0], h, p2[1]],
            [u0, 0], [u1, 0], [u1, vScale], [u0, vScale]
          );
          // Crisp non-coplanar roof parapet coping band (offset outward +0.08m so it NEVER Z-fights with outer walls!)
          const dxE = p2[0] - p1[0], dzE = p2[1] - p1[1];
          const nxO = dzE / seg, nzO = -dxE / seg; // outward normal in CCW (x,z)
          const cop = 0.08;
          const c1x = p1[0] + nxO * cop, c1z = p1[1] + nzO * cop;
          const c2x = p2[0] + nxO * cop, c2z = p2[1] + nzO * cop;
          pushQuad(
            roofArr,
            [c2x, h - 0.06, c2z], [c1x, h - 0.06, c1z],
            [c1x, h + 0.48, c1z], [c2x, h + 0.48, c2z],
            [0, 0], [1, 0], [1, 0.1], [0, 0.1]
          );
          // Coping top lip bridging cleanly back to wall line
          pushQuad(
            roofArr,
            [c2x, h + 0.48, c2z], [c1x, h + 0.48, c1z],
            [p1[0], h + 0.48, p1[1]], [p2[0], h + 0.48, p2[1]],
            [0, 0], [1, 0], [1, 0.1], [0, 0.1]
          );
        }
      };

      extrudeRing(outer);
      for (const hr of myHoles) extrudeRing(hr);

      // Roof polygon triangulation cleanly seated at y = h + 0.04 (below coping rim, zero coplanarity with walls)
      const contour = outer.map(p => new THREE.Vector2(p[0], p[1]));
      const holeVecs = myHoles.map(hr => hr.map(p => new THREE.Vector2(p[0], p[1])));
      const allPts = [...outer];
      myHoles.forEach(hr => allPts.push(...hr));
      let tris = [];
      try {
        tris = THREE.ShapeUtils.triangulateShape(contour, holeVecs);
      } catch (e) {}
      for (const [ia, ib, ic] of tris) {
        const pa = allPts[ia], pb = allPts[ib], pc = allPts[ic];
        roofArr.pos.push(pa[0], h + 0.04, pa[1], pc[0], h + 0.04, pc[1], pb[0], h + 0.04, pb[1]);
        roofArr.norm.push(0, 1, 0, 0, 1, 0, 0, 1, 0);
        roofArr.uv.push(pa[0] / 24, pa[1] / 24, pc[0] / 24, pc[1] / 24, pb[0] / 24, pb[1] / 24);
      }

      // Automatic pitched terracotta/slate roofs for historic Victorian/Edwardian/Neoclassical buildings!
      if ((b.arch === 'victorian_gothic' || b.arch === 'edwardian_redbrick' || b.arch === 'neoclassical_stone') &&
          !['whitworth_tower', 'whitworth_hall', 'john_owens_gables', 'sackville_palace', 'holy_name_spire', 'rylands_gothic'].includes(b.special)) {
        const ob = orientedFootprintBox(outer);
        if (ob.w > 8 && ob.d > 7 && myHoles.length === 0) {
          const rw = ob.w * 0.86;
          const rd = Math.min(22, ob.d * 0.72);
          addPitchedRoof(roofArr, ob.cx, ob.cz, rw, rd, h + 0.3, h + Math.min(7.5, Math.max(3.2, rd * 0.34)), ob.angDeg, 0.16);
        }
      } else if (!b.special && b.val > 1400 && floors >= 3) {
        // Subtle modern rooftop mechanical penthouse / skylight deck
        const ob = orientedFootprintBox(outer);
        if (ob.w > 18 && ob.d > 14 && myHoles.length === 0) {
          addBoxToBuffers(roofArr, roofArr, ob.cx, ob.cz, Math.min(18, ob.w * 0.36), Math.min(11, ob.d * 0.32), h + 0.3, h + 2.4, ob.angDeg, 3.0);
        }
      }
    }

    // Bespoke Hero Landmark Architectural Crowns (Authentic University of Manchester skyline!)
    switch (b.special) {
      case 'whitworth_tower': {
        // M32 Whitworth Building: Iconic 44m Gothic Clocktower + 4 corner pinnacles
        addPitchedRoof(roofArr, -153, 248.5, 50, 16, h, h + 7.2, 62, 0.12);
        addBoxToBuffers(wallArr, roofArr, -141.2, 258.7, 11.2, 11.6, h - 4, 34.5, -27, 4.0);
        addPitchedRoof(roofArr, -141.2, 258.7, 11.8, 12.2, 34.5, 43.8, -27, 0.48);
        addSpire(roofArr, -141.2, 258.7, 0.9, 43.2, 46.5, 6);
        for (const [px, pz] of [[-146.5, 256.8], [-138.6, 251.6], [-134.1, 260.3], [-143.9, 265.5]]) {
          addBoxToBuffers(wallArr, roofArr, px, pz, 1.6, 1.6, 30, 36.2, -27, 4.0);
          addSpire(roofArr, px, pz, 1.15, 36.2, 39.8, 4);
        }
        break;
      }
      case 'whitworth_hall': {
        // M31 Whitworth Hall: Steep Gothic ceremonial roof + twin turrets
        addPitchedRoof(roofArr, -124.3, 296.1, 47, 18.5, h, h + 9.2, 62, 0.08);
        for (const [tx, tz] of [[-108.0, 309.0], [-121.8, 316.0]]) {
          addBoxToBuffers(wallArr, roofArr, tx, tz, 5.4, 5.4, h - 2, 27.5, -27, 4.0);
          addSpire(roofArr, tx, tz, 3.6, 27.5, 34.5, 6);
        }
        break;
      }
      case 'john_owens_gables': {
        // M29 John Owens Building (Old Quadrangle west range)
        addPitchedRoof(roofArr, -202, 299, 86, 13.5, h, h + 6.4, 63, 0.08);
        addPitchedRoof(roofArr, -226, 267, 33, 11.5, h, h + 5.8, -27, 0.1);
        addPitchedRoof(roofArr, -177, 337, 22, 10.5, h, h + 5.6, -27, 0.1);
        break;
      }
      case 'sackville_palace': {
        // M80 Sackville Street Building: 1902 Grand Red-Terracotta Palace + 4 corner towers
        addPitchedRoof(roofArr, -211.3, -916.8, 112, 18, h, h + 6.5, -21, 0.09);
        addPitchedRoof(roofArr, -187.0, -856.0, 110, 18, h, h + 6.5, -21, 0.09);
        for (const [tx, tz] of [[-258, -900], [-162, -936], [-145, -877], [-239, -843]]) {
          addBoxToBuffers(wallArr, roofArr, tx, tz, 12.2, 12.2, h - 2, 32.5, -21, 4.0);
          addSpire(roofArr, tx, tz, 7.2, 32.5, 39.5, 8);
        }
        break;
      }
      case 'uni_place_drum': {
        // M18 University Place: Iconic cylindrical drum ("The Tin Can") rising cleanly above podium
        addCylinder(wallArr, roofArr, -144.6, 144.1, 16.8, 0, Math.max(totalH, 30.5), 28, 4.2);
        break;
      }
      case 'mecd_skylights': {
        // M08 Nancy Rothwell Building: 3 angled rooftop glass lantern skylights
        for (const [sx, sz] of [[-227, -262], [-202, -213], [-179, -170]]) {
          addBoxToBuffers(wallArr, roofArr, sx, sz, 25, 22, h + 0.3, h + 2.8, -28, 3.0);
        }
        break;
      }
      case 'holy_name_spire': {
        // M54 Holy Name Church: Gothic nave roof + soaring spire
        addPitchedRoof(roofArr, 30, 398, 48, 20, h, h + 9.5, -34, 0.08);
        addBoxToBuffers(wallArr, roofArr, 10.4, 406.0, 11.0, 11.0, h - 2, 29.0, -33, 4.0);
        addSpire(roofArr, 10.4, 406.0, 6.4, 29.0, 44.0, 8);
        break;
      }
      case 'rylands_gothic': {
        // M83 John Rylands Research Institute and Library (Deansgate): pitched roof + twin towers
        const ob = orientedFootprintBox(b.outers[0]);
        addPitchedRoof(roofArr, ob.cx, ob.cz, ob.w * 0.86, Math.min(20, ob.d * 0.65), h, h + 8.0, ob.angDeg, 0.1);
        const rad = ob.angDeg * DEG;
        for (const side of [-1, 1]) {
          const tx = ob.cx + side * ob.w * 0.30 * Math.cos(rad);
          const tz = ob.cz + side * ob.w * 0.30 * Math.sin(rad);
          addBoxToBuffers(wallArr, roofArr, tx, tz, 7.6, 7.6, h - 2, 28.5, ob.angDeg, 4.0);
          addSpire(roofArr, tx, tz, 4.8, 28.5, 34.5, 4);
        }
        break;
      }
      case 'aquatics_wave': {
        // M82 Manchester Aquatics Centre: dramatic curved wave roof arch
        const ob = orientedFootprintBox(b.outers[0]);
        addPitchedRoof(roofArr, ob.cx, ob.cz, ob.w * 0.92, ob.d * 0.86, h, h + 5.8, ob.angDeg, 0.06);
        break;
      }
      default:
        break;
    }

    // Merge wallArr (group 0) and roofArr (group 1) into a single dual-material BufferGeometry
    const wVerts = wallArr.pos.length / 3;
    const rVerts = roofArr.pos.length / 3;
    const geo = new THREE.BufferGeometry();
    const pos = new Float32Array(wallArr.pos.length + roofArr.pos.length);
    const norm = new Float32Array(wallArr.norm.length + roofArr.norm.length);
    const uv = new Float32Array(wallArr.uv.length + roofArr.uv.length);

    pos.set(wallArr.pos, 0);
    pos.set(roofArr.pos, wallArr.pos.length);
    norm.set(wallArr.norm, 0);
    norm.set(roofArr.norm, wallArr.norm.length);
    uv.set(wallArr.uv, 0);
    uv.set(roofArr.uv, wallArr.uv.length);

    geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    geo.setAttribute('normal', new THREE.BufferAttribute(norm, 3));
    geo.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
    geo.addGroup(0, wVerts, 0);
    geo.addGroup(wVerts, rVerts, 1);
    geo.computeBoundingSphere();
    return geo;
  }

  function buildContextBuildingsMesh(contextBlds) {
    const wallArr = { pos: [], norm: [], uv: [] };
    const roofArr = { pos: [], norm: [], uv: [] };

    for (const cb of contextBlds) {
      const outer = ensureCCW(cb.r);
      if (outer.length < 3) continue;
      const h = cb.h || 10;
      for (let i = 0; i < outer.length; i++) {
        const p1 = outer[i];
        const p2 = outer[(i + 1) % outer.length];
        if (Math.hypot(p2[0] - p1[0], p2[1] - p1[1]) < 0.3) continue;
        pushQuad(wallArr, [p2[0], 0, p2[1]], [p1[0], 0, p1[1]], [p1[0], h, p1[1]], [p2[0], h, p2[1]], [0, 0], [1, 0], [1, 1], [0, 1]);
      }
      const contour = outer.map(p => new THREE.Vector2(p[0], p[1]));
      let tris = [];
      try { tris = THREE.ShapeUtils.triangulateShape(contour, []); } catch (e) {}
      for (const [ia, ib, ic] of tris) {
        const pa = outer[ia], pb = outer[ib], pc = outer[ic];
        roofArr.pos.push(pa[0], h, pa[1], pc[0], h, pc[1], pb[0], h, pb[1]);
        roofArr.norm.push(0, 1, 0, 0, 1, 0, 0, 1, 0);
        roofArr.uv.push(0, 0, 1, 0, 0, 1);
      }
    }

    const wVerts = wallArr.pos.length / 3;
    const rVerts = roofArr.pos.length / 3;
    const geo = new THREE.BufferGeometry();
    const pos = new Float32Array(wallArr.pos.length + roofArr.pos.length);
    const norm = new Float32Array(wallArr.norm.length + roofArr.norm.length);
    pos.set(wallArr.pos, 0); pos.set(roofArr.pos, wallArr.pos.length);
    norm.set(wallArr.norm, 0); norm.set(roofArr.norm, wallArr.norm.length);
    geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    geo.setAttribute('normal', new THREE.BufferAttribute(norm, 3));
    geo.addGroup(0, wVerts, 0);
    geo.addGroup(wVerts, rVerts, 1);

    const wallMat = new THREE.MeshStandardMaterial({ color: '#ddd8ce', roughness: 0.88, metalness: 0.02 });
    const roofMat = new THREE.MeshStandardMaterial({ color: '#cfc9be', roughness: 0.92, metalness: 0.02 });
    const mesh = new THREE.Mesh(geo, [wallMat, roofMat]);
    mesh.castShadow = true;
    mesh.receiveShadow = true;
    return mesh;
  }

  // Stylized Multi-Lobe Matte Tree Canopy Geometry (Matching Rice's fluffy trees!)
  function buildFluffyCrownGeometry() {
    const lobes = [
      { x: 0, y: 1.0, z: 0, r: 0.88, sy: 0.86 },
      { x: 0.42, y: 0.82, z: 0.28, r: 0.62, sy: 0.84 },
      { x: -0.40, y: 0.84, z: 0.22, r: 0.60, sy: 0.86 },
      { x: 0.05, y: 0.80, z: -0.44, r: 0.62, sy: 0.82 },
      { x: 0.02, y: 1.44, z: 0.04, r: 0.56, sy: 0.80 },
    ];
    const pos = [], norm = [];
    for (const lb of lobes) {
      const g = new THREE.IcosahedronGeometry(lb.r, 1);
      const nonIdx = g.index ? g.toNonIndexed() : g;
      const p = nonIdx.attributes.position;
      const n = nonIdx.attributes.normal;
      for (let i = 0; i < p.count; i++) {
        pos.push(p.getX(i) + lb.x, p.getY(i) * lb.sy + lb.y, p.getZ(i) + lb.z);
        norm.push(n.getX(i), n.getY(i), n.getZ(i));
      }
    }
    const merged = new THREE.BufferGeometry();
    merged.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
    merged.setAttribute('normal', new THREE.Float32BufferAttribute(norm, 3));
    return merged;
  }

  function buildInstancedTrees(trees) {
    const count = trees.length;
    const trunkGeo = new THREE.CylinderGeometry(0.18, 0.30, 2.8, 6);
    trunkGeo.translate(0, 1.4, 0);
    const trunkMat = new THREE.MeshStandardMaterial({ color: '#7a634d', roughness: 0.95 });
    const trunkInst = new THREE.InstancedMesh(trunkGeo, trunkMat, count);
    trunkInst.castShadow = true;

    const crownGeo = buildFluffyCrownGeometry();
    const crownMat = new THREE.MeshStandardMaterial({ color: '#ffffff', roughness: 0.88, metalness: 0.0 });
    const crownInst = new THREE.InstancedMesh(crownGeo, crownMat, count);
    crownInst.castShadow = true;
    crownInst.receiveShadow = true;

    const palette = [
      new THREE.Color('#7ea454'),
      new THREE.Color('#8eb362'),
      new THREE.Color('#6f9446'),
      new THREE.Color('#9bbc72'),
    ];
    const dummy = new THREE.Object3D();

    for (let i = 0; i < count; i++) {
      const [x, z, r, variant] = trees[i];
      const sc = r * 0.92;
      const yaw = ((i * 73) % 360) * DEG;

      dummy.position.set(x, 0.1, z);
      dummy.rotation.set(0, yaw, 0);
      dummy.scale.set(sc * 0.36, sc * 0.44, sc * 0.36);
      dummy.updateMatrix();
      trunkInst.setMatrixAt(i, dummy.matrix);

      dummy.position.set(x, sc * 0.68, z);
      dummy.rotation.set(0, yaw, 0);
      dummy.scale.set(sc, sc * (0.94 + (variant % 3) * 0.11), sc);
      dummy.updateMatrix();
      crownInst.setMatrixAt(i, dummy.matrix);
      crownInst.setColorAt(i, palette[variant % palette.length]);
    }
    trunkInst.instanceMatrix.needsUpdate = true;
    crownInst.instanceMatrix.needsUpdate = true;
    if (crownInst.instanceColor) crownInst.instanceColor.needsUpdate = true;

    scene.add(trunkInst);
    scene.add(crownInst);
  }

  // --------------------------------------------------------------------------
  // Boundary Overlay, Transit Ribbons, & Animated 3D Shuttle Buses
  // --------------------------------------------------------------------------
  function buildBoundaryLines() {
    boundaryGroup = new THREE.Group();

    const addOutline = (ring, color, width, y, dashed) => {
      if (!ring || ring.length < 3) return;
      const closed = [...ring, ring[0]];
      if (!dashed) {
        const geo = buildRibbonGeometry([closed], width, y, 0);
        const mat = new THREE.MeshBasicMaterial({
          color, transparent: true, opacity: 0.82, depthWrite: false,
          polygonOffset: true, polygonOffsetFactor: -11, polygonOffsetUnits: -11,
        });
        const m = new THREE.Mesh(geo, mat);
        m.renderOrder = 14;
        boundaryGroup.add(m);
      } else {
        // Dashed architectural boundary segments
        const dashSegs = [];
        for (let i = 0; i < closed.length - 1; i++) {
          const [x1, z1] = closed[i], [x2, z2] = closed[i + 1];
          const len = Math.hypot(x2 - x1, z2 - z1);
          const step = 18;
          for (let d = 0; d < len; d += step) {
            const t0 = d / len;
            const t1 = Math.min(1, (d + step * 0.56) / len);
            dashSegs.push([
              [x1 + (x2 - x1) * t0, z1 + (z2 - z1) * t0],
              [x1 + (x2 - x1) * t1, z1 + (z2 - z1) * t1],
            ]);
          }
        }
        const geo = buildRibbonGeometry(dashSegs, width, y, 0);
        const mat = new THREE.MeshBasicMaterial({
          color, transparent: true, opacity: 0.78, depthWrite: false,
          polygonOffset: true, polygonOffsetFactor: -11.5, polygonOffsetUnits: -11.5,
        });
        const m = new THREE.Mesh(geo, mat);
        m.renderOrder = 14;
        boundaryGroup.add(m);
      }
    };

    const B = DATA.boundaries;
    // Active 2026 UoM Measured Boundaries (Crisp Manchester Purple)
    addOutline(B.uom_2026_active.outer, '#660099', 2.8, 0.68, false);
    addOutline(B.vp_hulme.outer, '#660099', 2.6, 0.68, false);
    addOutline(B.vp_dalton.outer, '#660099', 2.6, 0.68, false);
    addOutline(B.vp_anselm.outer, '#660099', 2.6, 0.68, false);
    addOutline(B.vp_brook.outer, '#660099', 2.4, 0.68, false);
    addOutline(B.fallowfield.outer, '#660099', 3.0, 0.68, false);
    addOutline(B.deansgate.outer, '#660099', 2.2, 0.68, false);

    // Sister Innovation District (8.0 ha former UMIST North) — Distinct Dashed Lavender-Amber Line
    addOutline(B.sister_2026.outer, '#9333ea', 2.6, 0.72, true);

    scene.add(boundaryGroup);
  }

  function buildTransitRoutes() {
    transitGroup = new THREE.Group();
    busVehicles = [];

    const busBodyGeo = new THREE.BoxGeometry(2.6, 2.7, 7.4);
    const busWinGeo = new THREE.BoxGeometry(2.66, 0.9, 6.2);
    const busWinMat = new THREE.MeshStandardMaterial({ color: '#1e293b', roughness: 0.25 });

    for (const tr of DATA.transit) {
      const rGroup = new THREE.Group();
      rGroup.userData.routeId = tr.id;

      // Narrow parallel transit ribbons (offsets scaled x0.8 -> -3.2 / 0 / +3.2 so 2.7m halos NEVER collide!)
      // BOTH haloMat & ribMat have transparent: true so Three.js strictly respects renderOrder 10 < 11!
      const laneOffset = (tr.offset || 0) * 0.8;
      const haloGeo = buildRibbonGeometry([tr.path], 2.7, 0.56, laneOffset);
      const haloMat = registerThemeMat(
        new THREE.MeshBasicMaterial({
          color: '#ffffff', transparent: true, opacity: 0.85, depthWrite: false,
          polygonOffset: true, polygonOffsetFactor: -8, polygonOffsetUnits: -8,
        }),
        '#ffffff', '#1e293b', 0.85, 0.45
      );
      const haloM = new THREE.Mesh(haloGeo, haloMat);
      haloM.renderOrder = 10;
      rGroup.add(haloM);

      // Vivid colored transit ribbon cleanly centered on top of its casing halo
      const ribGeo = buildRibbonGeometry([tr.path], 2.0, 0.60, laneOffset);
      const ribMat = registerThemeMat(
        new THREE.MeshBasicMaterial({
          color: tr.color, transparent: true, opacity: 0.96, depthWrite: false,
          polygonOffset: true, polygonOffsetFactor: -9, polygonOffsetUnits: -9,
        }),
        tr.color, tr.color, 0.96, 0.84
      );
      const ribM = new THREE.Mesh(ribGeo, ribMat);
      ribM.renderOrder = 11;
      rGroup.add(ribM);

      // Precompute polyline cumulative length for smooth miniature 3D shuttle animation
      const pts = tr.path;
      const cum = [0];
      for (let i = 1; i < pts.length; i++) {
        cum.push(cum[i - 1] + Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]));
      }
      const totalLen = cum[cum.length - 1] || 1;

      if (tr.running) {
        const busMat = new THREE.MeshStandardMaterial({ color: tr.color, roughness: 0.42 });
        const numBuses = tr.id === '142' ? 3 : 2;
        for (let bIdx = 0; bIdx < numBuses; bIdx++) {
          const bus = new THREE.Group();
          const body = new THREE.Mesh(busBodyGeo, busMat);
          body.position.y = 1.6;
          body.castShadow = true;
          const win = new THREE.Mesh(busWinGeo, busWinMat);
          win.position.y = 2.05;
          bus.add(body, win);
          rGroup.add(bus);
          busVehicles.push({
            mesh: bus,
            routeId: tr.id,
            pts,
            cum,
            totalLen,
            offset: laneOffset,
            t: bIdx / numBuses,
            speed: tr.id === '142' ? 0.0085 : 0.011,
          });
        }
      }

      transitGroup.add(rGroup);
    }
    scene.add(transitGroup);
  }

  function updateTransitVisibility() {
    if (!transitGroup) return;
    transitGroup.visible = state.showTransit;
    for (const child of transitGroup.children) {
      child.visible = !!state.transitEnabled[child.userData.routeId];
    }
  }

  function animateBuses(dt) {
    if (!state.showTransit) return;
    for (const bv of busVehicles) {
      if (!state.transitEnabled[bv.routeId]) continue;
      bv.t = (bv.t + dt * bv.speed) % 1;
      const targetD = bv.t * bv.totalLen;
      let seg = 0;
      while (seg < bv.cum.length - 2 && bv.cum[seg + 1] < targetD) seg++;
      const d0 = bv.cum[seg], d1 = bv.cum[seg + 1];
      const f = (targetD - d0) / Math.max(0.001, d1 - d0);
      const p0 = bv.pts[seg], p1 = bv.pts[seg + 1];
      const dx = p1[0] - p0[0], dz = p1[1] - p0[1];
      const len = Math.hypot(dx, dz) || 1;
      const nx = -dz / len, nz = dx / len;
      const x = p0[0] + dx * f + nx * bv.offset;
      const z = p0[1] + dz * f + nz * bv.offset;
      bv.mesh.position.set(x, 0.25, z);
      bv.mesh.rotation.y = Math.atan2(dx, dz);
    }
  }

  // --------------------------------------------------------------------------
  // Scene Initialization
  // --------------------------------------------------------------------------
  function initScene() {
    const canvas = document.getElementById('webgl-canvas');
    renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance', logarithmicDepthBuffer: false });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    renderer.setSize(window.innerWidth, window.innerHeight);
    renderer.shadowMap.enabled = true;
    renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 1.04;
    if (THREE.SRGBColorSpace) renderer.outputColorSpace = THREE.SRGBColorSpace;
    maxAniso = Math.max(4, renderer.capabilities.getMaxAnisotropy());

    scene = new THREE.Scene();
    scene.background = new THREE.Color('#ede9df');
    scene.fog = new THREE.Fog('#ede9df', 3000, 9200);

    // Procedural Studio Sky + Warm Ground PMREM Environment Map (natural specular reflections on glass/metal!)
    dayEnvMap = createStudioEnvMap(false);
    nightEnvMap = createStudioEnvMap(true);
    scene.environment = dayEnvMap;

    camera = new THREE.PerspectiveCamera(40, window.innerWidth / window.innerHeight, 10, 5000);
    _dragCam = new THREE.PerspectiveCamera(40, window.innerWidth / window.innerHeight, 10, 5000);
    _zoomCam = new THREE.PerspectiveCamera(40, window.innerWidth / window.innerHeight, 10, 5000);

    // Initialize bespoke architectural PBR module (materials_and_arch.js) if present
    if (window.UOM_ARCH && typeof window.UOM_ARCH.init === 'function') {
      window.UOM_ARCH.init(renderer, { scene, maxAnisotropy: maxAniso, isNight: state.theme === 'night' });
    }

    // Warm sunlit architectural diorama lighting
    hemiLight = new THREE.HemisphereLight('#f2f7ff', '#c9bfa8', 0.82);
    scene.add(hemiLight);

    sunLight = new THREE.DirectionalLight('#fff6e5', 1.18);
    sunLight.castShadow = true;
    sunLight.shadow.mapSize.set(SHADOW_MAP_SIZE, SHADOW_MAP_SIZE);
    sunLight.shadow.camera.near = 40;
    sunLight.shadow.camera.far = 2200;
    sunLight.shadow.bias = -0.0004;
    sunLight.shadow.normalBias = 0.35;
    sunLight.shadow.radius = 2.5;
    scene.add(sunLight);
    scene.add(sunLight.target);

    fillLight = new THREE.DirectionalLight('#d7e6f7', 0.32);
    fillLight.position.set(500, 320, -450);
    scene.add(fillLight);

    // 1. Base Warm Parchment Ground Plane
    const worldGeo = new THREE.PlaneGeometry(14000, 14000);
    worldGeo.rotateX(-Math.PI / 2);
    worldGroundMesh = new THREE.Mesh(
      worldGeo,
      new THREE.MeshStandardMaterial({ color: '#ece8de', roughness: 0.96, metalness: 0.0 })
    );
    worldGroundMesh.position.set(100, 0, 500);
    worldGroundMesh.receiveShadow = true;
    scene.add(worldGroundMesh);

    // 2. Contextual Parks (soft sage olive, polygonOffset prevents Z-fighting with base plane)
    if (DATA.ground.parks.length) {
      const parkGeo = buildFlatPolyGeometry(DATA.ground.parks, 0.06, 40);
      const parkMat = registerThemeMat(
        new THREE.MeshStandardMaterial({
          color: '#a7bc84', roughness: 0.94,
          polygonOffset: true, polygonOffsetFactor: -0.5, polygonOffsetUnits: -0.5,
        }),
        '#a7bc84', '#243322'
      );
      const parkMesh = new THREE.Mesh(parkGeo, parkMat);
      parkMesh.receiveShadow = true;
      parkMesh.renderOrder = 1;
      scene.add(parkMesh);
    }

    // 3. Measured Campus Turf (Diagonal Mowed Grass strictly inside measured UoM boundaries!)
    turfTexDay = makeMowedTurfTexture(false);
    turfTexNight = makeMowedTurfTexture(true);
    const turfPolys = [
      DATA.boundaries.main_oxford,
      DATA.boundaries.main_whitworth,
      DATA.boundaries.main_sackville,
      DATA.boundaries.vp_hulme,
      DATA.boundaries.vp_dalton,
      DATA.boundaries.vp_anselm,
      DATA.boundaries.vp_brook,
      DATA.boundaries.fallowfield,
      DATA.boundaries.deansgate,
    ];
    const turfGeo = buildFlatPolyGeometry(turfPolys, 0.12, 36);
    campusTurfMesh = new THREE.Mesh(
      turfGeo,
      new THREE.MeshStandardMaterial({
        map: turfTexDay, roughness: 0.92, metalness: 0.0,
        polygonOffset: true, polygonOffsetFactor: -1, polygonOffsetUnits: -1,
      })
    );
    campusTurfMesh.receiveShadow = true;
    campusTurfMesh.renderOrder = 2;
    scene.add(campusTurfMesh);

    // Subtle distinct tint on Sister Innovation District (8.0 ha) so boundary transition reads cleanly
    const sisGeo = buildFlatPolyGeometry([DATA.boundaries.sister_2026], 0.15, 36);
    const sisMat = registerThemeMat(
      new THREE.MeshStandardMaterial({
        color: '#b4baa3', roughness: 0.93, transparent: true, opacity: 0.45, depthWrite: false,
        polygonOffset: true, polygonOffsetFactor: -1.5, polygonOffsetUnits: -1.5,
      }),
      '#b4baa3', '#2b323d', 0.45, 0.35
    );
    const sisMesh = new THREE.Mesh(sisGeo, sisMat);
    sisMesh.receiveShadow = true;
    sisMesh.renderOrder = 3;
    scene.add(sisMesh);

    // 4. Sports Pitches (Soccer / Hockey / Tennis Courts in Fallowfield & Main Campus)
    const soccerPolys = [], astroPolys = [], courtPolys = [];
    for (const p of DATA.ground.pitches) {
      const sp = (p.sport || '').toLowerCase();
      if (sp.includes('tennis') || sp.includes('netball') || sp.includes('basketball')) courtPolys.push(p.r);
      else if (sp.includes('hockey')) astroPolys.push(p.r);
      else soccerPolys.push(p.r);
    }
    const addPitchBatch = (polys, col, nightCol, y, po) => {
      if (!polys.length) return;
      const pMat = registerThemeMat(
        new THREE.MeshStandardMaterial({
          color: col, roughness: 0.9,
          polygonOffset: true, polygonOffsetFactor: po, polygonOffsetUnits: po,
        }),
        col, nightCol
      );
      const m = new THREE.Mesh(buildFlatPolyGeometry(polys, y, 20), pMat);
      m.receiveShadow = true;
      m.renderOrder = 5;
      scene.add(m);
      // Crisp white pitch outline stripes (dimmed cleanly in Night Mode)
      const outlines = polys.map(r => [...r, r[0]]);
      const oMat = registerThemeMat(
        new THREE.MeshBasicMaterial({
          color: '#f5f5ef', transparent: true, opacity: 0.92, depthWrite: false,
          polygonOffset: true, polygonOffsetFactor: po - 1, polygonOffsetUnits: po - 1,
        }),
        '#f5f5ef', '#475569', 0.92, 0.50
      );
      const om = new THREE.Mesh(buildRibbonGeometry(outlines, 0.45, y + 0.04), oMat);
      om.renderOrder = 6;
      scene.add(om);
    };
    addPitchBatch(soccerPolys, '#7ea859', '#253b22', 0.21, -2.5);
    addPitchBatch(astroPolys, '#539484', '#1d3b38', 0.22, -2.6);
    addPitchBatch(courtPolys, '#be7f62', '#3f2e28', 0.23, -2.7);

    // 5. Waterways (Rochdale Canal, River Medlock, River Irwell)
    const waterMat = registerThemeMat(
      new THREE.MeshStandardMaterial({
        color: '#94bfd4', roughness: 0.24, metalness: 0.14,
        polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2,
      }),
      '#94bfd4', '#1d3648'
    );
    if (DATA.ground.water.length) {
      const wm = new THREE.Mesh(buildFlatPolyGeometry(DATA.ground.water, 0.18, 30), waterMat);
      wm.renderOrder = 4;
      scene.add(wm);
    }
    if (DATA.ground.roads.canal && DATA.ground.roads.canal.length) {
      const cm = new THREE.Mesh(buildRibbonGeometry(DATA.ground.roads.canal, 8.5, 0.18), waterMat);
      cm.renderOrder = 4;
      scene.add(cm);
    }

    // 6. Surface Parking Lots
    parkingBaseMat = registerThemeMat(
      new THREE.MeshStandardMaterial({
        color: '#a8a59e', roughness: 0.92,
        polygonOffset: true, polygonOffsetFactor: -3, polygonOffsetUnits: -3,
      }),
      '#a8a59e', '#262d3a'
    );
    parkingHighlightMat = new THREE.MeshStandardMaterial({
      color: '#eab308', roughness: 0.65, emissive: '#ca8a04', emissiveIntensity: 0.22,
      polygonOffset: true, polygonOffsetFactor: -3, polygonOffsetUnits: -3,
    });
    if (DATA.ground.parking.length) {
      parkingMesh = new THREE.Mesh(
        buildFlatPolyGeometry(DATA.ground.parking.map(p => p.r), 0.26, 24),
        parkingBaseMat
      );
      parkingMesh.receiveShadow = true;
      parkingMesh.renderOrder = 6;
      scene.add(parkingMesh);
    }

    // 7. Roads, Stone Curbs, Campus Cream Footpaths & Rail Viaducts (strictly separated Y + polygonOffset + Night Mode palette)
    const R = DATA.ground.roads;
    const addRoadLayer = (lines, width, y, color, nightColor, po, ro) => {
      if (!lines || !lines.length) return;
      const rMat = registerThemeMat(
        new THREE.MeshStandardMaterial({
          color, roughness: 0.92, metalness: 0.0,
          polygonOffset: true, polygonOffsetFactor: po, polygonOffsetUnits: po,
        }),
        color, nightColor
      );
      const m = new THREE.Mesh(buildRibbonGeometry(lines, width, y), rMat);
      m.receiveShadow = true;
      m.renderOrder = ro;
      scene.add(m);
    };
    // Pale stone curbs under arterial & secondary roads
    addRoadLayer(R.arterial, 14.0, 0.29, '#dcd7cd', '#343c4d', -4.0, 7);
    addRoadLayer(R.secondary, 9.8, 0.31, '#e2ddd4', '#313949', -4.2, 7);
    // Warm grey asphalt carriageways (dimmed to crisp charcoal-slate at night)
    addRoadLayer(R.local, 5.4, 0.33, '#aba8a0', '#2e3545', -4.5, 8);
    addRoadLayer(R.secondary, 7.6, 0.36, '#96938d', '#2a3140', -5.0, 8);
    addRoadLayer(R.arterial, 11.4, 0.39, '#8a8782', '#252c3b', -5.5, 8);
    // Warm sandstone-cream pedestrian walkways slicing across lawns (muted slate at night)
    addRoadLayer(R.footpath, 2.7, 0.43, '#ece7db', '#3e4656', -6.0, 9);
    // Rail viaduct ballast & twin tracks
    addRoadLayer(R.rail, 5.6, 0.47, '#8c8984', '#242a36', -6.5, 9);
    addRoadLayer(R.rail, 1.4, 0.51, '#64686e', '#384152', -7.0, 10);

    // 8. Measured Boundary Outlines
    buildBoundaryLines();

    // 9. Transit Routes & Animated Buses
    buildTransitRoutes();

    // 10. Contextual Off-Campus City Buildings (Zero-overlap deduplicated OSM footprints)
    contextBldsMesh = buildContextBuildingsMesh(DATA.context_buildings);
    scene.add(contextBldsMesh);

    // 11. 98 Interactive Architectural UoM Buildings (Delegates to window.UOM_ARCH if present!)
    const useArchGeo = window.UOM_ARCH && typeof window.UOM_ARCH.buildArchitecturalBuildingGeometry === 'function';
    const hasTopY = window.UOM_ARCH && typeof window.UOM_ARCH.getBuildingTopY === 'function';
    for (const b of DATA.buildings) {
      const geo = useArchGeo
        ? window.UOM_ARCH.buildArchitecturalBuildingGeometry(b)
        : buildArchitecturalBuildingGeometry(b);
      if (!geo.boundingBox) geo.computeBoundingBox();
      const mats = getArchMaterials(b);
      b._matCount = mats.length;
      b._topY = hasTopY
        ? window.UOM_ARCH.getBuildingTopY(b)
        : (geo.boundingBox ? Math.max(b.h, geo.boundingBox.max.y) : b.h);
      const mesh = new THREE.Mesh(geo, mats);
      mesh.castShadow = true;
      mesh.receiveShadow = true;
      mesh.userData = { id: b.id, building: b };
      scene.add(mesh);
      buildingMeshes.push(mesh);
      buildingMeshMap[b.id] = mesh;
      // Pre-warm cached Day & Night hover/select variants once at startup (ZERO runtime cloning!)
      getHighlightMaterials(mats, 'hover', false);
      getHighlightMaterials(mats, 'select', false);
      getHighlightMaterials(mats, 'hover', true);
      getHighlightMaterials(mats, 'select', true);
    }

    // 12. 1,750 Stylized 3D Instanced Trees
    buildInstancedTrees(DATA.trees);

    // 13. Selection Glowing Footprint Aura Mesh
    haloMesh = new THREE.Mesh(
      new THREE.RingGeometry(0.85, 1.15, 36),
      new THREE.MeshBasicMaterial({
        color: '#5b1f82', side: THREE.DoubleSide, transparent: true, opacity: 0.42, depthWrite: false,
        polygonOffset: true, polygonOffsetFactor: -10, polygonOffsetUnits: -10,
      })
    );
    haloMesh.rotation.x = -Math.PI / 2;
    haloMesh.renderOrder = 13;
    haloMesh.visible = false;
    scene.add(haloMesh);

    // 14. Active Route Group
    routeGroup = new THREE.Group();
    scene.add(routeGroup);

    buildProjectedOverlays();
  }

  // --------------------------------------------------------------------------
  // Projected 2D Map Pins, Labels, & Bus Flags
  // --------------------------------------------------------------------------
  function buildProjectedOverlays() {
    overlayLayer.innerHTML = '';

    // Hover pill (.hlbl)
    hoverPillEl = document.createElement('div');
    hoverPillEl.className = 'hlbl';
    hoverPillEl.innerHTML = '<span class="hlbl-dot"></span><span class="hlbl-txt"></span>';
    overlayLayer.appendChild(hoverPillEl);

    // Selected building teardrop pin (.selpin)
    selPinEl = document.createElement('div');
    selPinEl.className = 'selpin';
    selPinEl.style.display = 'none';
    selPinEl.innerHTML = `
      <svg class="selpin-svg" viewBox="0 0 44 50" fill="none">
        <path d="M22 48C22 48 40 31.8 40 19C40 9.06 31.94 1 22 1C12.06 1 4 9.06 4 19C4 31.8 22 48 22 48Z" fill="var(--accent)" stroke="#ffffff" stroke-width="2.8"/>
        <circle cx="22" cy="19" r="7.5" fill="#ffffff"/>
        <circle cx="22" cy="19" r="3.6" fill="var(--accent)"/>
      </svg>
      <div class="selpin-lbl"></div>`;
    overlayLayer.appendChild(selPinEl);

    // Route START / END markers
    routeStartEl = document.createElement('div');
    routeStartEl.className = 'route-start-pin';
    routeStartEl.style.display = 'none';
    routeStartEl.innerHTML = '<div class="route-start-pill">START</div><div class="route-start-dot"></div>';
    overlayLayer.appendChild(routeStartEl);

    routeEndEl = document.createElement('div');
    routeEndEl.className = 'route-end-pin';
    routeEndEl.style.display = 'none';
    overlayLayer.appendChild(routeEndEl);

    // Street & District Labels
    streetLblEls = DATA.street_labels.map(item => {
      const el = document.createElement('div');
      el.className = 'street-lbl ' + item.kind;
      el.textContent = item.text;
      overlayLayer.appendChild(el);
      return { el, x: item.x, y: 1.5, z: item.y, kind: item.kind };
    });

    // Iconic Building Micro-Labels
    landmarkLblEls = DATA.buildings
      .filter(b => KEY_LANDMARK_IDS.has(b.id))
      .map(b => {
        const el = document.createElement('button');
        el.className = 'landmark-lbl';
        el.textContent = b.name.replace('Building', 'Bldg').replace('Alliance Manchester Business School', 'Alliance MBS').replace('John Rylands Research Institute and Library', 'John Rylands Library').replace('Alan Gilbert Learning Commons', 'Alan Gilbert LC');
        el.title = `${b.name} (${b.name_cn})`;
        el.addEventListener('click', (e) => {
          e.stopPropagation();
          handleBuildingClick(b.id);
        });
        overlayLayer.appendChild(el);
        return { el, id: b.id, x: b.cx, y: (b._topY || b.h) + 2.5, z: b.cy };
      });

    // Bus Stop Lollipop Flags (Matching Rice's circular bus stop flags on stems)
    busFlagEls = [];
    for (const tr of DATA.transit) {
      for (const st of tr.stops) {
        const el = document.createElement('div');
        el.className = 'bus-flag';
        el.title = `${tr.code} · ${st.name}`;
        el.innerHTML = `<div class="bus-flag-head" style="background:${tr.color}">${tr.code}</div><div class="bus-flag-stem"></div>`;
        el.addEventListener('click', (e) => {
          e.stopPropagation();
          flyTo({ x: st.x, z: st.y, zoom: Math.max(state.cam.zoom, 17.2) });
          showToast(`Bus ${tr.code} Stop · ${st.name}`);
        });
        overlayLayer.appendChild(el);
        busFlagEls.push({ el, routeId: tr.id, x: st.x, y: 1.2, z: st.y });
      }
    }

    // Utility Circular Badges (Accessible / SafePoint / Entrance / Rail Station)
    const utilIcons = {
      accessible: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><circle cx="12" cy="4.5" r="2"/><path d="M12 8.5v5h4.5l1.5 5M9.5 13a4.5 4.5 0 1 0 5.3 4.4"/></svg>',
      safepoint: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><path d="M22 16.92v3a2 2 0 0 1-2.18 2A19.8 19.8 0 0 1 3.09 5.18 2 2 0 0 1 5.06 3h3a2 2 0 0 1 2 1.72c.13.96.36 1.9.7 2.81a2 2 0 0 1-.45 2.11L9.09 10.9a16 16 0 0 0 4 4l1.26-1.22a2 2 0 0 1 2.11-.45c.91.34 1.85.57 2.81.7A2 2 0 0 1 22 16.92z"/></svg>',
      entrance: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4"><path d="M12 5v14M5 12l7-7 7 7"/></svg>',
      station: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1"><rect x="6" y="3" width="12" height="14" rx="3"/><path d="M6 11h12M9 21l2-4M15 21l-2-4"/></svg>',
    };
    utilPinEls = DATA.utilities.map(u => {
      const el = document.createElement('div');
      el.className = 'util-pin ' + u.type;
      el.title = u.name;
      el.innerHTML = utilIcons[u.type] || '';
      el.addEventListener('click', (e) => {
        e.stopPropagation();
        flyTo({ x: u.x, z: u.y, zoom: Math.max(state.cam.zoom, 17.3) });
        showToast(u.name);
      });
      overlayLayer.appendChild(el);
      return { el, type: u.type, x: u.x, y: 2.0, z: u.y };
    });

    // Top 22 Largest Parking Lot 'P' Badges (visible when Parking Highlight is toggled ON)
    const topParking = DATA.ground.parking
      .slice()
      .sort((a, b) => (b.area || 0) - (a.area || 0))
      .slice(0, 22);
    parkingPinEls = topParking.map(pk => {
      const el = document.createElement('div');
      el.className = 'util-pin parking';
      el.textContent = 'P';
      el.title = pk.name;
      el.addEventListener('click', (e) => {
        e.stopPropagation();
        flyTo({ x: pk.cx, z: pk.cy, zoom: 17.2 });
        showToast(`Car Park · ${pk.name}`);
      });
      overlayLayer.appendChild(el);
      return { el, x: pk.cx, y: 1.5, z: pk.cy };
    });
  }

  const _projV = new THREE.Vector3();
  function projectToScreen(x, y, z, W, H) {
    _projV.set(x, y, z).project(camera);
    if (_projV.z > 1) return null;
    const sx = (_projV.x * 0.5 + 0.5) * W;
    const sy = (-_projV.y * 0.5 + 0.5) * H;
    if (sx < -80 || sx > W + 80 || sy < -80 || sy > H + 80) return null;
    return { x: sx, y: sy };
  }

  function updateProjectedOverlays() {
    const W = window.innerWidth, H = window.innerHeight;
    const z = state.cam.zoom;
    const sidebarOpen = !document.getElementById('ui-shell').classList.contains('is-collapsed') && W > 900;
    const cardOpen = document.getElementById('pc-card').classList.contains('is-open');
    const leftPad = sidebarOpen ? 412 : 24;
    const rightPad = W - 84;

    const inBlockedUI = (x, y) => {
      if (x < leftPad || x > rightPad || y < 22 || y > H - 24) return true;
      if (cardOpen && x > W - 446 && y < 485) return true; // Keep clear of floating detail card
      if (x > W - 365 && y > H - 86) return true;          // Keep clear of bottom-right scale & attribution
      return false;
    };

    // Shared screen-space collision box registry (higher-priority pins reserve space first!)
    const placedBoxes = [];
    const tryPlace = (x, y, halfW, halfH) => {
      if (inBlockedUI(x, y)) return false;
      for (const b of placedBoxes) {
        if (Math.abs(x - b.x) < (halfW + b.hw) && Math.abs(y - b.y) < (halfH + b.hh)) return false;
      }
      placedBoxes.push({ x, y, hw: halfW, hh: halfH });
      return true;
    };

    // 1. Selected Building Pin (Highest priority)
    if (state.selectedId && BLD_BY_ID[state.selectedId]) {
      const b = BLD_BY_ID[state.selectedId];
      const pinY = (b._topY || b.h) + 4.5;
      const p = projectToScreen(b.cx, pinY, b.cy, W, H);
      if (p) {
        selPinEl.style.display = 'flex';
        selPinEl.style.transform = `translate(${p.x.toFixed(1)}px, ${p.y.toFixed(1)}px) translate(-50%, -100%)`;
        placedBoxes.push({ x: p.x, y: p.y - 26, hw: 76, hh: 34 });
      } else {
        selPinEl.style.display = 'none';
      }
    } else {
      selPinEl.style.display = 'none';
    }

    // 2. Active Route START & END Markers (High priority)
    if (state.activeRoute && state.activeRoute.pts.length >= 2) {
      const pts = state.activeRoute.pts;
      const pStart = projectToScreen(pts[0][0], 1.5, pts[0][1], W, H);
      const pEnd = projectToScreen(pts[pts.length - 1][0], 1.5, pts[pts.length - 1][1], W, H);
      if (pStart) {
        routeStartEl.style.display = 'flex';
        routeStartEl.style.transform = `translate(${pStart.x.toFixed(1)}px, ${pStart.y.toFixed(1)}px) translate(-50%, -100%)`;
        placedBoxes.push({ x: pStart.x, y: pStart.y - 16, hw: 38, hh: 20 });
      } else routeStartEl.style.display = 'none';

      if (pEnd) {
        routeEndEl.style.display = 'flex';
        routeEndEl.style.transform = `translate(${pEnd.x.toFixed(1)}px, ${pEnd.y.toFixed(1)}px) translate(-50%, -50%)`;
        placedBoxes.push({ x: pEnd.x, y: pEnd.y, hw: 20, hh: 20 });
      } else routeEndEl.style.display = 'none';
    } else {
      routeStartEl.style.display = 'none';
      routeEndEl.style.display = 'none';
    }

    // 3. Hovered Building Pill (.hlbl)
    if (state.hoveredId && state.hoveredId !== state.selectedId && BLD_BY_ID[state.hoveredId]) {
      const b = BLD_BY_ID[state.hoveredId];
      const p = projectToScreen(b.cx, (b._topY || b.h) + 3, b.cy, W, H);
      if (p) {
        hoverPillEl.classList.add('is-visible');
        hoverPillEl.querySelector('.hlbl-txt').textContent = `${b.name} · ${b.name_cn}`;
        hoverPillEl.style.transform = `translate(${p.x.toFixed(1)}px, ${p.y.toFixed(1)}px) translate(-50%, calc(-100% - 10px))`;
      } else {
        hoverPillEl.classList.remove('is-visible');
      }
    } else {
      hoverPillEl.classList.remove('is-visible');
    }

    // 4. Landmark Micro-Labels (Clean collision-free building callouts)
    const showLm = z >= 15.9;
    for (const lm of landmarkLblEls) {
      if (!showLm || lm.id === state.selectedId) {
        lm.el.style.display = 'none';
        continue;
      }
      const p = projectToScreen(lm.x, lm.y, lm.z, W, H);
      if (!p || !tryPlace(p.x, p.y - 10, 62, 13)) {
        lm.el.style.display = 'none';
      } else {
        lm.el.style.display = 'block';
        lm.el.style.transform = `translate(${p.x.toFixed(1)}px, ${p.y.toFixed(1)}px) translate(-50%, -100%)`;
      }
    }

    // 5. Bus Stop Flags (Never collide with landmarks or scale bar!)
    const showFlags = state.showTransit && z >= 15.1;
    for (const f of busFlagEls) {
      if (!showFlags || !state.transitEnabled[f.routeId]) {
        f.el.style.display = 'none';
        continue;
      }
      const p = projectToScreen(f.x, f.y, f.z, W, H);
      if (p && tryPlace(p.x, p.y - 16, 20, 18)) {
        f.el.style.display = 'flex';
        f.el.style.transform = `translate(${p.x.toFixed(1)}px, ${p.y.toFixed(1)}px) translate(-50%, -100%)`;
      } else {
        f.el.style.display = 'none';
      }
    }

    // 6. Street & District Labels
    for (const sl of streetLblEls) {
      const visible = (sl.kind === 'district' && z >= 13.7) || (sl.kind !== 'district' && z >= 15.2);
      if (!visible) { sl.el.style.display = 'none'; continue; }
      const p = projectToScreen(sl.x, sl.y, sl.z, W, H);
      const hw = sl.kind === 'district' ? 76 : 48;
      if (p && tryPlace(p.x, p.y, hw, 14)) {
        sl.el.style.display = 'block';
        sl.el.style.transform = `translate(${p.x.toFixed(1)}px, ${p.y.toFixed(1)}px) translate(-50%, -50%)`;
      } else {
        sl.el.style.display = 'none';
      }
    }

    // 7. Utility Pins (Accessible / SafePoint / Entrance / Station)
    const showUtils = state.showUtilities && z >= 15.4;
    for (const u of utilPinEls) {
      if (!showUtils) { u.el.style.display = 'none'; continue; }
      const p = projectToScreen(u.x, u.y, u.z, W, H);
      if (p && tryPlace(p.x, p.y, 15, 15)) {
        u.el.style.display = 'flex';
        u.el.style.transform = `translate(${p.x.toFixed(1)}px, ${p.y.toFixed(1)}px) translate(-50%, -50%)`;
      } else {
        u.el.style.display = 'none';
      }
    }

    // 8. Parking P Pins
    const showPk = state.showParking && z >= 14.8;
    for (const pk of parkingPinEls) {
      if (!showPk) { pk.el.style.display = 'none'; continue; }
      const p = projectToScreen(pk.x, pk.y, pk.z, W, H);
      if (p && tryPlace(p.x, p.y, 14, 14)) {
        pk.el.style.display = 'flex';
        pk.el.style.transform = `translate(${p.x.toFixed(1)}px, ${p.y.toFixed(1)}px) translate(-50%, -50%)`;
      } else {
        pk.el.style.display = 'none';
      }
    }

    // 9. Update Dynamic Metric Scale Bar
    updateScaleBar();
  }

  function updateScaleBar() {
    const W = window.innerWidth, H = window.innerHeight;
    const p1 = projectToScreen(state.cam.x, 0, state.cam.z, W, H);
    const p2 = projectToScreen(state.cam.x + 100 * Math.cos(state.cam.bearing * DEG), 0, state.cam.z + 100 * Math.sin(state.cam.bearing * DEG), W, H);
    if (!p1 || !p2) return;
    const pxPer100m = Math.hypot(p2.x - p1.x, p2.y - p1.y);
    if (pxPer100m < 1) return;
    const steps = [25, 50, 100, 200, 500, 1000];
    let chosen = 100;
    for (const s of steps) {
      const px = (s / 100) * pxPer100m;
      if (px >= 54 && px <= 125) { chosen = s; break; }
      if (px < 54) chosen = s;
    }
    const barPx = Math.max(44, Math.min(130, (chosen / 100) * pxPer100m));
    const lbl = document.getElementById('scale-text');
    const bar = document.getElementById('scale-bar-line');
    if (lbl) lbl.textContent = chosen >= 1000 ? '1 km' : `${chosen} m`;
    if (bar) bar.style.width = `${Math.round(barPx)}px`;
  }

  // --------------------------------------------------------------------------
  // Building Material Highlighting & Selection State (Zero-Clone Cached Pool!)
  // Subtle architectural sheen that NEVER washes out real brick/sandstone/NGI/night windows!
  // --------------------------------------------------------------------------
  const _selNightTint = new THREE.Color('#d8c8ff');
  const _hovNightTint = new THREE.Color('#fde68a');

  function getHighlightVariant(baseMat, mode, isNight) {
    const key = `${baseMat.uuid}:${mode}:${isNight ? 'n' : 'd'}`;
    let m = highlightMatCache.get(key);
    if (!m) {
      m = baseMat.clone();
      // At night, preserve emissiveMap so lit office windows & clock dials stay crisp and glowing!
      // During day, clear emissiveMap so subtle highlight lifts facade + roof uniformly.
      if (!isNight && 'emissiveMap' in m) {
        m.emissiveMap = null;
      }
      highlightMatCache.set(key, m);
    }
    if ('envMapIntensity' in m && 'envMapIntensity' in baseMat) {
      m.envMapIntensity = baseMat.envMapIntensity;
    }
    if (isNight && baseMat.emissiveMap) {
      // Preserve authentic warm windows & clock dials; gently boost glow & soften masonry lift
      if (m.color && baseMat.color) {
        m.color.copy(baseMat.color).lerp(mode === 'select' ? _selNightTint : _hovNightTint, mode === 'select' ? 0.12 : 0.08);
      }
      if (m.emissive && baseMat.emissive) {
        m.emissive.copy(baseMat.emissive);
        const baseInt = baseMat.emissiveIntensity || 0.85;
        m.emissiveIntensity = Math.min(1.45, baseInt * (mode === 'select' ? 1.20 : 1.10));
      }
    } else if (m.emissive) {
      if (mode === 'select') {
        // Whisper-subtle architectural rim sheen (3D pulse ring + pin already mark selection clearly)
        m.emissive.set(isNight ? '#8b5cf6' : '#6478d8');
        m.emissiveIntensity = isNight ? 0.07 : 0.08;
      } else {
        m.emissive.set('#d4a84f');
        m.emissiveIntensity = isNight ? 0.055 : 0.065;
      }
    }
    return m;
  }

  function getHighlightMaterials(baseMats, mode, isNight) {
    const arr = Array.isArray(baseMats) ? baseMats : [baseMats];
    const key = `${mode}:${isNight ? 'n' : 'd'}:${arr.map(m => m.uuid).join(',')}`;
    let cachedArr = highlightArrayCache.get(key);
    if (!cachedArr) {
      cachedArr = arr.map(m => getHighlightVariant(m, mode, isNight));
      highlightArrayCache.set(key, cachedArr);
    } else {
      for (let i = 0; i < arr.length; i++) {
        getHighlightVariant(arr[i], mode, isNight);
      }
    }
    return cachedArr;
  }

  function refreshBuildingMaterials() {
    const isNight = state.theme === 'night';
    for (const arch in archMatCache) {
      archMatCache[arch][0].emissiveIntensity = isNight ? 0.85 : 0.0;
    }
    for (const b of DATA.buildings) {
      const mesh = buildingMeshMap[b.id];
      if (!mesh) continue;
      const baseMats = state.zoningColors
        ? getZoningMaterials(b.cat, b._matCount || 2)
        : getArchMaterials(b);
      let targetMats = baseMats;
      if (b.id === state.selectedId) {
        targetMats = getHighlightMaterials(baseMats, 'select', isNight);
      } else if (b.id === state.hoveredId) {
        targetMats = getHighlightMaterials(baseMats, 'hover', isNight);
      }
      if (mesh.material !== targetMats) {
        mesh.material = targetMats;
      }
    }
  }

  function selectBuilding(id, shouldFly = true) {
    const b = BLD_BY_ID[id];
    if (!b) return;
    state.selectedId = id;
    refreshBuildingMaterials();

    // Position glowing footprint halo
    const rad = Math.max(16, Math.sqrt(Math.max(400, b.val || 1000)) * 0.72);
    haloMesh.position.set(b.cx, 0.64, b.cy);
    haloMesh.scale.set(rad, rad, 1);
    haloMesh.visible = true;

    // Update teardrop pin text
    selPinEl.querySelector('.selpin-lbl').textContent = b.name;

    // Render detail card (.pc-card)
    renderDetailCard(b);

    // Highlight sidebar directory row
    document.querySelectorAll('.dir-row').forEach(el => {
      el.classList.toggle('is-selected', el.dataset.id === id);
    });
    const activeRow = document.querySelector(`.dir-row[data-id="${id}"]`);
    if (activeRow) activeRow.scrollIntoView({ block: 'nearest', behavior: 'smooth' });

    if (shouldFly) {
      const targetZ = Math.max(16.95, Math.min(17.65, 17.55 - Math.log2(Math.max(1, rad / 20)) * 0.35));
      flyTo({ x: b.cx, z: b.cy, zoom: targetZ });
    }
    scheduleHashSync();
  }

  function clearSelection() {
    state.selectedId = null;
    state.orbiting = false;
    updateOrbitBtnUI();
    haloMesh.visible = false;
    document.getElementById('pc-card').classList.remove('is-open');
    document.querySelectorAll('.dir-row.is-selected').forEach(el => el.classList.remove('is-selected'));
    refreshBuildingMaterials();
    scheduleHashSync();
  }

  function handleBuildingClick(id) {
    if (state.dirPicking) {
      state.dirFromId = id;
      state.dirPicking = false;
      document.getElementById('map-root').classList.remove('is-picking');
      renderDirectionsPanel();
      computeAndDrawRoute();
      return;
    }
    selectBuilding(id, true);
  }

  // --------------------------------------------------------------------------
  // Procedural Architectural Facade SVG Banner for Building Detail Card
  // --------------------------------------------------------------------------
  function makeBannerSVG(b) {
    const isNight = state.theme === 'night';
    const catCol = (CAT_META[b.cat] && CAT_META[b.cat].color) || '#5b1f82';
    const skyTop = isNight ? '#1b2236' : '#dce8f4';
    const skyBot = isNight ? '#2a324a' : '#f4eee2';
    const turfCol = isNight ? '#2c3d27' : '#96ae6d';

    const styleColors = {
      victorian_gothic:   ['#d6be96', '#56616e', '#e8d9bc'],
      edwardian_redbrick: ['#b5634b', '#8d4330', '#e6d8c3'],
      neoclassical_stone: ['#ded5c5', '#68717a', '#eee8dc'],
      modern_glass:       ['#628099', '#cbd2d9', '#dbe4ec'],
      modern_stone_glass: ['#d6c5ab', '#526f85', '#ede4d5'],
      modern_terracotta:  ['#c57d5a', '#486073', '#e5d4c5'],
      modern_bronze:      ['#c2a06b', '#4d6478', '#eadbc0'],
      graphene_dark:      ['#2d343e', '#587c96', '#4a5564'],
      modern_tower:       ['#7b94a8', '#d2d8de', '#e8edf2'],
      sports_wave:        ['#d7dce0', '#547b96', '#eef2f5'],
    };
    const [wall, roof, trim] = styleColors[b.arch] || ['#bd9475', '#6e757d', '#e0d6c8'];
    const floors = Math.max(2, Math.min(9, b.floors || 4));
    const bh = Math.min(82, 34 + floors * 7);
    const by = 112 - bh;
    const isGothic = b.arch === 'victorian_gothic' || b.arch === 'edwardian_redbrick';

    let windows = '';
    const rows = Math.min(6, floors);
    const cols = 8;
    const rw = (196 - 16) / cols;
    const rh = (bh - 14) / rows;
    for (let r = 0; r < rows; r++) {
      for (let c = 0; c < cols; c++) {
        const wx = 82 + c * rw;
        const wy = by + 8 + r * rh;
        const lit = isNight && ((r * 7 + c * 3) % 3 === 0);
        windows += `<rect x="${wx.toFixed(1)}" y="${wy.toFixed(1)}" width="${(rw - 6).toFixed(1)}" height="${Math.max(4, rh - 5).toFixed(1)}" rx="${isGothic ? 3 : 1}" fill="${lit ? '#ffdf9e' : '#314454'}" opacity="${lit ? 0.95 : 0.82}"/>`;
      }
    }

    const roofSvg = isGothic
      ? `<polygon points="68,${by} 172,${by - 20} 276,${by}" fill="${roof}"/>
         <polygon points="154,${by - 14} 172,${by - 36} 190,${by - 14}" fill="${wall}" stroke="${trim}" stroke-width="1"/>
         <polygon points="164,${by - 34} 172,${by - 50} 180,${by - 34}" fill="${roof}"/>`
      : b.special === 'uni_place_drum'
      ? `<rect x="115" y="${by - 12}" width="114" height="${bh + 12}" rx="18" fill="${wall}" stroke="${trim}" stroke-width="2"/>`
      : `<rect x="70" y="${by - 5}" width="204" height="6" rx="2" fill="${trim}"/>`;

    return `<svg class="pc-banner-svg" viewBox="0 0 344 138" preserveAspectRatio="xMidYMid slice">
      <defs>
        <linearGradient id="bsky" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stop-color="${skyTop}"/>
          <stop offset="100%" stop-color="${skyBot}"/>
        </linearGradient>
      </defs>
      <rect width="344" height="138" fill="url(#bsky)"/>
      <circle cx="294" cy="34" r="18" fill="${isNight ? '#e8e2c5' : '#fff5d6'}" opacity="${isNight ? 0.35 : 0.85}"/>
      <ellipse cx="172" cy="126" rx="210" ry="30" fill="${turfCol}"/>
      <rect x="0" y="112" width="344" height="26" fill="${turfCol}" opacity="0.88"/>
      <!-- Soft distant campus silhouette -->
      <rect x="18" y="72" width="46" height="42" rx="2" fill="${isNight ? '#242c40' : '#d6cfc3'}"/>
      <rect x="282" y="64" width="48" height="50" rx="2" fill="${isNight ? '#242c40' : '#d6cfc3'}"/>
      <!-- Stylized side trees -->
      <circle cx="48" cy="96" r="15" fill="${isNight ? '#354b2f' : '#7ea454'}"/>
      <circle cx="60" cy="100" r="11" fill="${isNight ? '#2d4027' : '#8fb363'}"/>
      <circle cx="295" cy="96" r="14" fill="${isNight ? '#354b2f' : '#7ea454'}"/>
      <!-- Hero Building Elevation -->
      <rect x="74" y="${by}" width="196" height="${bh}" rx="3" fill="${wall}" stroke="${trim}" stroke-width="1.5"/>
      ${roofSvg}
      ${windows}
      <rect x="158" y="94" width="28" height="18" rx="2" fill="${catCol}" opacity="0.85"/>
    </svg>`;
  }

  function renderDetailCard(b) {
    const card = document.getElementById('pc-card');
    const catCol = (CAT_META[b.cat] && CAT_META[b.cat].color) || '#5b1f82';
    const bannerHtml = (window.UOM_ARCH && typeof window.UOM_ARCH.makeBannerSVG === 'function')
      ? window.UOM_ARCH.makeBannerSVG(b, state.theme === 'night', catCol)
      : makeBannerSVG(b);
    document.getElementById('pc-banner-art').innerHTML = bannerHtml;
    document.getElementById('pc-code-pill').textContent = b.num ? `${b.id} · 校图 #${b.num}` : b.id;

    document.getElementById('pc-chips').innerHTML = `
      <span class="pc-cat-pill"><span class="dot" style="background:${catCol}"></span>${b.cat_en} · ${b.cat}</span>
      <span class="pc-cat-pill">${b.zone_en} · ${b.zone}</span>
      ${b.sister ? '<span class="pc-cat-pill" style="color:#7e22ce;border-color:rgba(126,34,206,0.3)">Sister 创新区</span>' : ''}
    `;
    document.getElementById('pc-title').textContent = b.name;
    document.getElementById('pc-title-cn').textContent = b.name_cn;

    document.getElementById('pc-metrics').innerHTML = `
      <div class="pc-metric"><div class="pc-metric-k">占地基底</div><div class="pc-metric-v">${b.val ? b.val.toLocaleString() + ' ㎡' : '—'}</div></div>
      <div class="pc-metric"><div class="pc-metric-k">参考建面</div><div class="pc-metric-v">${b.gfa ? b.gfa.toLocaleString() + ' ㎡' : '—'}</div></div>
      <div class="pc-metric"><div class="pc-metric-k">层数 / 高度</div><div class="pc-metric-v">${b.floors}F · ${Math.round(b.h)}m</div></div>
    `;

    const descEl = document.getElementById('pc-desc');
    descEl.textContent = b.uses || `${b.name} (${b.name_cn}) — 位于曼彻斯特大学${b.zone}片区。`;
    descEl.classList.remove('is-expanded');

    const evoEl = document.getElementById('pc-evo');
    evoEl.innerHTML = `<strong>2004→2026 演进口径：</strong>[${b.origin}] ${b.evolution || '沿用前次终版项目实测边界与轮廓。'}`;

    const moreBtn = document.getElementById('pc-more-btn');
    moreBtn.innerHTML = 'More <span style="font-size:10px">▾</span>';

    card.classList.add('is-open');
  }

  function updateOrbitBtnUI() {
    const btn = document.getElementById('pc-orbit-btn');
    if (btn) btn.classList.toggle('is-active', state.orbiting);
  }

  // --------------------------------------------------------------------------
  // Shortest-Path Wayfinding (Real OSM Dijkstra Graph + Animated 3D Ribbon)
  // --------------------------------------------------------------------------
  function initGraphAdjacency() {
    const n = DATA.graph.nodes.length;
    GRAPH_ADJ = Array.from({ length: n }, () => []);
    for (const [u, v, dist, drv] of DATA.graph.edges) {
      GRAPH_ADJ[u].push([v, dist, drv]);
      GRAPH_ADJ[v].push([u, dist, drv]);
    }
  }

  function runDijkstra(startIdx, endIdx, mode) {
    const n = GRAPH_ADJ.length;
    const dist = new Float64Array(n).fill(Infinity);
    const prev = new Int32Array(n).fill(-1);
    dist[startIdx] = 0;

    // Lightweight binary min-heap
    const heap = [[0, startIdx]];
    const push = (item) => {
      heap.push(item);
      let i = heap.length - 1;
      while (i > 0) {
        const p = (i - 1) >> 1;
        if (heap[p][0] <= heap[i][0]) break;
        [heap[p], heap[i]] = [heap[i], heap[p]];
        i = p;
      }
    };
    const pop = () => {
      const top = heap[0];
      const last = heap.pop();
      if (heap.length) {
        heap[0] = last;
        let i = 0;
        const len = heap.length;
        while (true) {
          let l = i * 2 + 1, r = l + 1, sm = i;
          if (l < len && heap[l][0] < heap[sm][0]) sm = l;
          if (r < len && heap[r][0] < heap[sm][0]) sm = r;
          if (sm === i) break;
          [heap[i], heap[sm]] = [heap[sm], heap[i]];
          i = sm;
        }
      }
      return top;
    };

    while (heap.length) {
      const [d, u] = pop();
      if (u === endIdx) break;
      if (d > dist[u]) continue;
      for (const [v, w, drv] of GRAPH_ADJ[u]) {
        // In drive/bus mode, strongly prefer roads over footpaths
        const cost = mode === 'drive' ? (drv ? w : w * 3.4) : w;
        const nd = d + cost;
        if (nd < dist[v]) {
          dist[v] = nd;
          prev[v] = u;
          push([nd, v]);
        }
      }
    }

    if (prev[endIdx] === -1 && startIdx !== endIdx) return null;
    const pathNodes = [];
    let cur = endIdx;
    while (cur !== -1) {
      pathNodes.push(cur);
      if (cur === startIdx) break;
      cur = prev[cur];
    }
    pathNodes.reverse();

    // Compute true metric distance along reconstructed path
    const pts = pathNodes.map(idx => DATA.graph.nodes[idx]);
    let trueDist = 0;
    for (let i = 1; i < pts.length; i++) {
      trueDist += Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]);
    }
    return { pts, distM: trueDist };
  }

  function makeDashedRouteTexture() {
    const cv = document.createElement('canvas');
    cv.width = 128; cv.height = 32;
    const ctx = cv.getContext('2d');
    ctx.fillStyle = '#2563eb';
    ctx.fillRect(0, 0, 128, 32);
    ctx.fillStyle = '#ffffff';
    ctx.fillRect(20, 7, 52, 18);
    const tex = configureTexture(new THREE.CanvasTexture(cv), true);
    return tex;
  }

  function clearRouteGraphics() {
    while (routeGroup.children.length) {
      const c = routeGroup.children.pop();
      if (c.geometry) c.geometry.dispose();
    }
    state.activeRoute = null;
  }

  function computeAndDrawRoute() {
    clearRouteGraphics();
    const fromB = BLD_BY_ID[state.dirFromId];
    const toB = BLD_BY_ID[state.dirToId];
    if (!fromB || !toB || fromB.id === toB.id) {
      renderDirectionsSummary();
      return;
    }

    const res = runDijkstra(fromB.gnode, toB.gnode, state.dirMode);
    if (!res) return;

    const fullPts = [[fromB.cx, fromB.cy], ...res.pts, [toB.cx, toB.cy]];
    const extraStart = Math.hypot(fromB.cx - res.pts[0][0], fromB.cy - res.pts[0][1]);
    const extraEnd = Math.hypot(toB.cx - res.pts[res.pts.length - 1][0], toB.cy - res.pts[res.pts.length - 1][1]);
    const distM = Math.round(res.distM + extraStart + extraEnd);
    const walkMin = Math.max(1, Math.round(distM / 78));
    const driveMin = Math.max(2, Math.round(distM / 270) + (distM > 900 ? 3 : 1));

    state.activeRoute = { pts: fullPts, distM, walkMin, driveMin };

    // Crisp outer border + animated blue-white dashed ribbon (BOTH transparent so renderOrder 15 < 16 is strictly respected!)
    const isNightRoute = state.theme === 'night';
    const outerGeo = buildRibbonGeometry([fullPts], 8.8, 0.78);
    const outerMesh = new THREE.Mesh(
      outerGeo,
      new THREE.MeshBasicMaterial({
        color: isNightRoute ? '#1e293b' : '#ffffff', transparent: true, opacity: isNightRoute ? 0.85 : 0.94, depthWrite: false,
        polygonOffset: true, polygonOffsetFactor: -12, polygonOffsetUnits: -12,
      })
    );
    outerMesh.renderOrder = 15;
    routeGroup.add(outerMesh);

    const dashTex = makeDashedRouteTexture();
    routeDashMat = new THREE.MeshBasicMaterial({
      map: dashTex, transparent: true, opacity: 0.98, depthWrite: false,
      polygonOffset: true, polygonOffsetFactor: -13, polygonOffsetUnits: -13,
    });
    const innerGeo = buildRibbonGeometry([fullPts], 5.8, 0.84);
    const innerMesh = new THREE.Mesh(innerGeo, routeDashMat);
    innerMesh.renderOrder = 16;
    routeGroup.add(innerMesh);

    renderDirectionsSummary();

    // Smoothly frame the entire route in camera
    let x0 = 1e9, x1 = -1e9, z0 = 1e9, z1 = -1e9;
    for (const [px, pz] of fullPts) {
      if (px < x0) x0 = px; if (px > x1) x1 = px;
      if (pz < z0) z0 = pz; if (pz > z1) z1 = pz;
    }
    const span = Math.max(240, Math.hypot(x1 - x0, z1 - z0) * 1.65);
    const fitZoom = Math.max(13.5, Math.min(17.2, distToZoom(span)));
    flyTo({ x: (x0 + x1) * 0.5, z: (z0 + z1) * 0.5, zoom: fitZoom });
  }

  // --------------------------------------------------------------------------
  // Sidebar UI Rendering (Places, Transit, Directions)
  // --------------------------------------------------------------------------
  function renderZoneStrip() {
    const strip = document.getElementById('zone-strip');
    strip.innerHTML = DATA.meta.zones.map(z => `
      <button class="zone-chip ${state.activeZone === z.id ? 'is-active' : ''}" data-zone="${z.id}">
        ${z.label}
      </button>
    `).join('');
    strip.querySelectorAll('.zone-chip').forEach(btn => {
      btn.addEventListener('click', () => {
        const zObj = DATA.meta.zones.find(x => x.id === btn.dataset.zone);
        if (!zObj) return;
        state.activeZone = zObj.id;
        renderZoneStrip();
        flyTo({ x: zObj.x, z: zObj.y, zoom: zObj.zoom, bearing: zObj.bearing, pitch: zObj.pitch });
      });
    });
  }

  function renderCategoryChips() {
    const counts = { ALL: DATA.buildings.length };
    for (const b of DATA.buildings) counts[b.cat] = (counts[b.cat] || 0) + 1;

    const strip = document.getElementById('cat-strip');
    let html = `<button class="cat-chip ${state.activeCategory === 'ALL' ? 'is-active' : ''}" data-cat="ALL">
      <span>All 全部</span><span class="cat-cnt">${counts.ALL}</span>
    </button>`;
    for (const c of CAT_ORDER) {
      if (!counts[c]) continue;
      const meta = CAT_META[c];
      html += `<button class="cat-chip ${state.activeCategory === c ? 'is-active' : ''}" data-cat="${c}">
        <span class="cat-dot" style="background:${meta.color}"></span>
        <span>${meta.en}</span>
        <span class="cat-cnt">${counts[c]}</span>
      </button>`;
    }
    strip.innerHTML = html;
    strip.querySelectorAll('.cat-chip').forEach(btn => {
      btn.addEventListener('click', () => {
        state.activeCategory = btn.dataset.cat;
        renderCategoryChips();
        renderDirectoryList();
      });
    });
  }

  function renderDirectoryList() {
    const body = document.getElementById('ui-shell-body');
    const q = state.searchQuery.trim().toLowerCase();
    const list = DATA.buildings.filter(b => {
      if (state.activeCategory !== 'ALL' && b.cat !== state.activeCategory) return false;
      if (!q) return true;
      return b.name.toLowerCase().includes(q) || b.name_cn.toLowerCase().includes(q) ||
        b.id.toLowerCase().includes(q) || b.zone.toLowerCase().includes(q) ||
        b.zone_en.toLowerCase().includes(q) || (b.uses || '').toLowerCase().includes(q);
    });

    const groups = {};
    for (const b of list) (groups[b.cat] = groups[b.cat] || []).push(b);

    let html = '';
    for (const c of CAT_ORDER) {
      const items = groups[c];
      if (!items || !items.length) continue;
      const meta = CAT_META[c];
      html += `<div class="dir-group-head">
        <span class="dir-group-dot" style="background:${meta.color}"></span>
        <span>${meta.en.toUpperCase()} · ${c} · ${items.length}</span>
      </div>`;
      items.sort((a, b) => a.name.localeCompare(b.name));
      for (const b of items) {
        html += `<button class="dir-row ${state.selectedId === b.id ? 'is-selected' : ''}" data-id="${b.id}">
          <div class="dir-row__left">
            <div class="dir-row__name">${b.name}</div>
            <div class="dir-row__sub">
              <span class="dir-row__badge">${b.id}</span>
              <span>${b.name_cn} · ${b.zone}</span>
            </div>
          </div>
          <svg class="dir-row__chev" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><path d="M9 18l6-6-6-6"/></svg>
        </button>`;
      }
    }

    if (!html) {
      html = '<div style="padding:28px 14px;text-align:center;color:var(--ink-3);font-size:13px;">未找到匹配的校园建筑 / No matching buildings</div>';
    }
    body.innerHTML = html;
    body.querySelectorAll('.dir-row').forEach(btn => {
      btn.addEventListener('click', () => handleBuildingClick(btn.dataset.id));
    });
  }

  function renderTransitPanel() {
    const body = document.getElementById('ui-shell-body');
    const runningCnt = DATA.transit.filter(r => r.running).length;
    const routes = DATA.transit.filter(r => state.transitFilter === 'all' || r.running);

    let html = `<div class="sp-root">
      <div class="sp-head">
        <div class="sp-filter-pills">
          <button class="sp-pill ${state.transitFilter === 'running' ? 'is-active' : ''}" data-tf="running">Running (${runningCnt})</button>
          <button class="sp-pill ${state.transitFilter === 'all' ? 'is-active' : ''}" data-tf="all">All (${DATA.transit.length})</button>
        </div>
        <label class="sp-master">
          <input type="checkbox" id="sp-master-chk" ${state.showTransit ? 'checked' : ''}/> Show all
        </label>
      </div>`;

    for (const tr of routes) {
      const checked = !!state.transitEnabled[tr.id];
      html += `<div class="sp-route">
        <div class="sp-route-top">
          <input type="checkbox" class="sp-r-chk" data-rid="${tr.id}" ${checked ? 'checked' : ''}/>
          <span class="sp-route-badge" style="background:${tr.color}">${tr.code}</span>
          <div class="sp-route-info">
            <div class="sp-route-name">${tr.name}</div>
            <div class="sp-route-sub">${tr.name_cn}</div>
            <div class="sp-route-sub">${tr.freq}</div>
          </div>
        </div>
        <div class="sp-stops">
          ${tr.stops.map(s => `<button class="sp-stop-chip" data-x="${s.x}" data-y="${s.y}" data-nm="${s.name}">${s.name}</button>`).join('')}
        </div>
      </div>`;
    }
    html += '</div>';
    body.innerHTML = html;

    body.querySelectorAll('.sp-pill').forEach(btn => {
      btn.addEventListener('click', () => {
        state.transitFilter = btn.dataset.tf;
        renderTransitPanel();
      });
    });
    const mChk = document.getElementById('sp-master-chk');
    if (mChk) {
      mChk.addEventListener('change', () => {
        state.showTransit = mChk.checked;
        document.getElementById('btn-transit-pill').classList.toggle('is-on', state.showTransit);
        updateTransitVisibility();
      });
    }
    body.querySelectorAll('.sp-r-chk').forEach(chk => {
      chk.addEventListener('change', () => {
        state.transitEnabled[chk.dataset.rid] = chk.checked;
        updateTransitVisibility();
      });
    });
    body.querySelectorAll('.sp-stop-chip').forEach(btn => {
      btn.addEventListener('click', () => {
        flyTo({ x: parseFloat(btn.dataset.x), z: parseFloat(btn.dataset.y), zoom: 17.1 });
        showToast(btn.dataset.nm);
      });
    });
  }

  function renderDirectionsPanel() {
    const body = document.getElementById('ui-shell-body');
    const fromB = BLD_BY_ID[state.dirFromId];
    const toB = BLD_BY_ID[state.dirToId];

    body.innerHTML = `<div class="dir-card">
      <div class="dir-back-row">
        <button class="dir-back-btn" id="dir-back-btn">← Back to Places</button>
        <button class="dir-back-btn" id="dir-clear-btn" style="color:var(--ink-3)">Clear</button>
      </div>
      <div class="dir-inputs">
        <div class="dir-field">
          <span class="dir-dot start"></span>
          <input id="dir-from-in" class="dir-input" placeholder="Choose starting point (输入起点)…" value="${fromB ? fromB.name : ''}" autocomplete="off"/>
        </div>
        <div class="dir-field">
          <span class="dir-dot end"></span>
          <input id="dir-to-in" class="dir-input" placeholder="Choose destination (输入终点)…" value="${toB ? toB.name : ''}" autocomplete="off"/>
        </div>
        <button class="dir-swap" id="dir-swap-btn" title="Swap start and destination">⇅</button>
      </div>
      <div id="dir-suggest" class="dir-suggest"></div>
      <button class="dir-pick-btn ${state.dirPicking ? 'is-picking' : ''}" id="dir-pick-btn">
        ${state.dirPicking ? 'Click any 3D building on the map…' : '◎ Choose starting point on map'}
      </button>
      <div class="dir-modes">
        <button class="dir-mode ${state.dirMode === 'walk' ? 'is-active' : ''}" data-dm="walk">
          <span>🚶 Walk 步行</span>
          <small id="dm-walk-eta">—</small>
        </button>
        <button class="dir-mode ${state.dirMode === 'drive' ? 'is-active' : ''}" data-dm="drive">
          <span>🚌 Bus / Drive 公交驾车</span>
          <small id="dm-drive-eta">—</small>
        </button>
      </div>
      <div id="dir-summary-box"></div>
    </div>`;

    document.getElementById('dir-back-btn').addEventListener('click', () => {
      state.dirPicking = false;
      document.getElementById('map-root').classList.remove('is-picking');
      clearRouteGraphics();
      switchTab('places');
    });
    document.getElementById('dir-clear-btn').addEventListener('click', () => {
      state.dirFromId = null;
      clearRouteGraphics();
      renderDirectionsPanel();
    });
    document.getElementById('dir-swap-btn').addEventListener('click', () => {
      [state.dirFromId, state.dirToId] = [state.dirToId, state.dirFromId];
      renderDirectionsPanel();
      computeAndDrawRoute();
    });
    document.getElementById('dir-pick-btn').addEventListener('click', () => {
      state.dirPicking = !state.dirPicking;
      document.getElementById('map-root').classList.toggle('is-picking', state.dirPicking);
      renderDirectionsPanel();
    });
    body.querySelectorAll('.dir-mode').forEach(btn => {
      btn.addEventListener('click', () => {
        state.dirMode = btn.dataset.dm;
        renderDirectionsPanel();
        computeAndDrawRoute();
      });
    });

    const wireSuggest = (inputEl, field) => {
      const sug = document.getElementById('dir-suggest');
      const showSug = () => {
        const q = inputEl.value.trim().toLowerCase();
        const matches = DATA.buildings.filter(b =>
          !q || b.name.toLowerCase().includes(q) || b.name_cn.toLowerCase().includes(q) || b.id.toLowerCase().includes(q)
        ).slice(0, 12);
        sug.innerHTML = matches.map(b => `<button class="sd-item" data-id="${b.id}">
          <div><div class="sd-name">${b.name}</div><div class="sd-sub">${b.name_cn} · ${b.zone}</div></div>
          <span class="sd-code">${b.id}</span>
        </button>`).join('');
        sug.classList.add('is-open');
        sug.querySelectorAll('.sd-item').forEach(btn => {
          btn.addEventListener('mousedown', (e) => {
            e.preventDefault();
            if (field === 'from') state.dirFromId = btn.dataset.id;
            else state.dirToId = btn.dataset.id;
            sug.classList.remove('is-open');
            renderDirectionsPanel();
            computeAndDrawRoute();
          });
        });
      };
      inputEl.addEventListener('focus', showSug);
      inputEl.addEventListener('input', showSug);
      inputEl.addEventListener('blur', () => setTimeout(() => sug.classList.remove('is-open'), 150));
    };

    wireSuggest(document.getElementById('dir-from-in'), 'from');
    wireSuggest(document.getElementById('dir-to-in'), 'to');
    renderDirectionsSummary();
  }

  function renderDirectionsSummary() {
    const box = document.getElementById('dir-summary-box');
    const wEta = document.getElementById('dm-walk-eta');
    const dEta = document.getElementById('dm-drive-eta');
    if (!box) return;
    if (!state.activeRoute) {
      if (wEta) wEta.textContent = 'Select start';
      if (dEta) dEta.textContent = 'Select start';
      box.innerHTML = `<div class="dir-summary"><div class="dir-note">选择起点建筑（或在地图上直接点击任意建筑），即可基于曼大真实 OSM 步行道与道路路网自动规划最短路径。</div></div>`;
      return;
    }
    const r = state.activeRoute;
    const distTxt = r.distM >= 1000 ? `${(r.distM / 1000).toFixed(2)} km` : `${r.distM} m`;
    if (wEta) wEta.textContent = `${r.walkMin} min`;
    if (dEta) dEta.textContent = `${r.driveMin} min`;
    const activeEta = state.dirMode === 'walk' ? `${r.walkMin} min` : `${r.driveMin} min`;

    box.innerHTML = `<div class="dir-summary">
      <div class="dir-summary-top">
        <div class="dir-eta">${activeEta}</div>
        <div class="dir-dist">${distTxt} · ${state.dirMode === 'walk' ? 'Via campus footpaths' : 'Via Oxford Rd corridor'}</div>
      </div>
      <div class="dir-note">${BLD_BY_ID[state.dirFromId].name} → ${BLD_BY_ID[state.dirToId].name}</div>
      <div class="dir-go-row">
        <button class="btn-primary" id="dir-focus-btn">Focus Route 聚焦路线</button>
      </div>
    </div>`;
    document.getElementById('dir-focus-btn').addEventListener('click', () => computeAndDrawRoute());
  }

  function switchTab(tab) {
    state.tab = tab;
    document.getElementById('tab-places').classList.toggle('is-active', tab === 'places');
    document.getElementById('tab-transit').classList.toggle('is-active', tab === 'transit');
    document.getElementById('search-wrap').style.display = tab === 'places' ? 'block' : 'none';
    document.getElementById('cat-strip').style.display = tab === 'places' ? 'flex' : 'none';
    document.getElementById('zone-strip').style.display = tab === 'directions' ? 'none' : 'flex';

    if (tab === 'places') renderDirectoryList();
    else if (tab === 'transit') renderTransitPanel();
    else if (tab === 'directions') renderDirectionsPanel();
  }

  // --------------------------------------------------------------------------
  // Theme Switch (Day / Night) & Controls Sync
  // --------------------------------------------------------------------------
  function applyTheme(theme) {
    state.theme = theme;
    document.documentElement.setAttribute('data-theme', theme);
    const isNight = theme === 'night';

    const skyCol = new THREE.Color(isNight ? '#131824' : '#ede9df');
    scene.background = skyCol;
    scene.fog.color = skyCol;
    scene.environment = isNight ? nightEnvMap : dayEnvMap;

    worldGroundMesh.material.color.set(isNight ? '#1c2230' : '#ece8de');
    campusTurfMesh.material.map = isNight ? turfTexNight : turfTexDay;
    campusTurfMesh.material.needsUpdate = true;

    contextBldsMesh.material[0].color.set(isNight ? '#2b3242' : '#ddd8ce');
    contextBldsMesh.material[1].color.set(isNight ? '#222836' : '#cfc9be');

    // Dim roads, curbs, footpaths, parks, water, pitch markings, and transit halos cleanly in Night Mode
    for (const tm of themeMaterials) {
      tm.mat.color.set(isNight ? tm.nightColor : tm.dayColor);
      if (tm.dayOpacity !== null && tm.nightOpacity !== null) {
        tm.mat.opacity = isNight ? tm.nightOpacity : tm.dayOpacity;
      }
    }

    hemiLight.color.set(isNight ? '#637aa8' : '#f2f7ff');
    hemiLight.groundColor.set(isNight ? '#1d2433' : '#c9bfa8');
    hemiLight.intensity = isNight ? 0.52 : 0.82;

    sunLight.color.set(isNight ? '#9db9ed' : '#fff6e5');
    sunLight.intensity = isNight ? 0.65 : 1.18;

    haloMesh.material.color.set(isNight ? '#b884f5' : '#5b1f82');

    if (window.UOM_ARCH && typeof window.UOM_ARCH.setArchTheme === 'function') {
      window.UOM_ARCH.setArchTheme(isNight);
    }
    refreshBuildingMaterials();
    if (state.selectedId && BLD_BY_ID[state.selectedId]) {
      renderDetailCard(BLD_BY_ID[state.selectedId]);
    }
  }

  function syncControlsUI() {
    const is2D = state.targetCam.pitch < 6;
    document.getElementById('btn-view-3d').classList.toggle('is-active', !is2D);
    document.getElementById('btn-view-2d').classList.toggle('is-active', is2D);

    const slider = document.getElementById('tilt-range');
    if (slider) {
      slider.value = Math.round(state.targetCam.pitch);
      const pct = (state.targetCam.pitch / 66) * 100;
      slider.style.background = `linear-gradient(90deg, var(--accent) ${pct}%, rgba(124,117,108,0.25) ${pct}%)`;
    }

    // Dynamic Reset North compass button (smoothly hides when bearing ≈ 0°)
    const bNorm = (((state.cam.bearing % 360) + 540) % 360) - 180;
    const compWrap = document.getElementById('mc-compass-wrap');
    const needle = document.getElementById('compass-needle');
    if (compWrap) compWrap.classList.toggle('is-visible', Math.abs(bNorm) > 2.5);
    if (needle) needle.style.transform = `rotate(${(-bNorm).toFixed(1)}deg)`;
  }

  // --------------------------------------------------------------------------
  // Pointer, Wheel, Keyboard & Raycasting Interactions
  // --------------------------------------------------------------------------
  function bindEvents() {
    const mapRoot = document.getElementById('map-root');
    mapRoot.style.touchAction = 'none';

    mapRoot.addEventListener('contextmenu', e => e.preventDefault());

    const beginRayPlanePan = (clientX, clientY) => {
      // Arrest any residual flyTo glide so grabbed ground stays locked 1:1 to cursor
      state.targetCam.x = state.cam.x;
      state.targetCam.z = state.cam.z;
      state.targetCam.zoom = state.cam.zoom;
      state.targetCam.bearing = state.cam.bearing;
      state.targetCam.pitch = state.cam.pitch;
      dragCamStart = {
        x: state.cam.x,
        z: state.cam.z,
        zoom: state.cam.zoom,
        bearing: state.cam.bearing,
        pitch: state.cam.pitch,
      };
      const dist = configureCameraFromState(_dragCam, dragCamStart, camera.aspect);
      dragGroundStart = rayPlaneHit(clientX, clientY, _dragCam, dist * 5.0);
    };

    const getTwoPointers = () => {
      const vals = Array.from(activePointers.values());
      return vals.length >= 2 ? [vals[0], vals[1]] : null;
    };

    mapRoot.addEventListener('pointerdown', e => {
      if (e.target.closest('#ui-shell, .mc-stack, #pc-card, .bottom-right-meta, #boundary-popover, #sidebar-reopen')) return;
      activePointers.set(e.pointerId, { x: e.clientX, y: e.clientY });
      state.orbiting = false;
      updateOrbitBtnUI();
      mapRoot.setPointerCapture(e.pointerId);

      // Two-finger touch pinch / pan / twist
      if (activePointers.size === 2) {
        const [p1, p2] = getTwoPointers();
        state.dragging = true;
        state.dragMoved = true;
        state.dragMode = 'pinch';
        const midX = (p1.x + p2.x) * 0.5;
        const midY = (p1.y + p2.y) * 0.5;
        beginRayPlanePan(midX, midY);
        pinchState = {
          dist: Math.max(10, Math.hypot(p2.x - p1.x, p2.y - p1.y)),
          angle: Math.atan2(p2.y - p1.y, p2.x - p1.x),
          startZoom: state.cam.zoom,
          startBearing: state.cam.bearing,
        };
        mapRoot.classList.add('is-dragging');
        return;
      }

      state.dragging = true;
      state.dragMoved = false;
      state.dragMode = (e.button === 2 || e.shiftKey || e.ctrlKey || e.metaKey) ? 'rotate' : 'pan';
      state.lastPtr = { x: e.clientX, y: e.clientY };
      if (state.dragMode === 'pan') {
        beginRayPlanePan(e.clientX, e.clientY);
      }
      mapRoot.classList.add('is-dragging');
    });

    mapRoot.addEventListener('pointermove', e => {
      const rect = renderer.domElement.getBoundingClientRect();
      pointerNDC.x = ((e.clientX - rect.left) / rect.width) * 2 - 1;
      pointerNDC.y = -((e.clientY - rect.top) / rect.height) * 2 + 1;

      if (activePointers.has(e.pointerId)) {
        activePointers.set(e.pointerId, { x: e.clientX, y: e.clientY });
      }

      if (state.dragging) {
        // Two-finger pinch zoom + twist + midpoint ground pan
        if (state.dragMode === 'pinch' && activePointers.size >= 2 && pinchState && dragCamStart) {
          const [p1, p2] = getTwoPointers();
          const curDist = Math.max(10, Math.hypot(p2.x - p1.x, p2.y - p1.y));
          const curAngle = Math.atan2(p2.y - p1.y, p2.x - p1.x);
          const zoomDelta = Math.log2(curDist / pinchState.dist);
          let angDelta = (curAngle - pinchState.angle) * RAD;
          while (angDelta > 180) angDelta -= 360;
          while (angDelta < -180) angDelta += 360;

          state.targetCam.zoom = Math.max(13.2, Math.min(18.6, pinchState.startZoom + zoomDelta));
          state.targetCam.bearing = pinchState.startBearing - angDelta;

          const midX = (p1.x + p2.x) * 0.5;
          const midY = (p1.y + p2.y) * 0.5;
          const baseDist = zoomToDist(dragCamStart.zoom);
          const hitNow = rayPlaneHit(midX, midY, _dragCam, baseDist * 5.0);
          if (dragGroundStart && hitNow) {
            state.targetCam.x = dragCamStart.x + (dragGroundStart.x - hitNow.x);
            state.targetCam.z = dragCamStart.z + (dragGroundStart.z - hitNow.z);
          }
          clampTarget(state.targetCam);
          syncControlsUI();
          return;
        }

        const dx = e.clientX - state.lastPtr.x;
        const dy = e.clientY - state.lastPtr.y;
        if (Math.hypot(dx, dy) > 2) state.dragMoved = true;
        state.lastPtr = { x: e.clientX, y: e.clientY };

        if (state.dragMode === 'pan' && dragCamStart && dragGroundStart) {
          // TRUE 1:1 Ray-Plane Ground Grabbing: the exact spot under cursor stays glued in ALL directions!
          const startDist = zoomToDist(dragCamStart.zoom);
          const hitNow = rayPlaneHit(e.clientX, e.clientY, _dragCam, startDist * 5.0);
          if (hitNow) {
            let dxWorld = dragGroundStart.x - hitNow.x;
            let dzWorld = dragGroundStart.z - hitNow.z;
            // Safe horizon clamp so extreme top-edge grazing drags never jump wildly
            const maxDelta = startDist * 4.2;
            const dLen = Math.hypot(dxWorld, dzWorld);
            if (dLen > maxDelta) {
              const k = maxDelta / dLen;
              dxWorld *= k;
              dzWorld *= k;
            }
            state.targetCam.x = dragCamStart.x + dxWorld;
            state.targetCam.z = dragCamStart.z + dzWorld;
            clampTarget(state.targetCam);
            // Instant 1:1 lock during active ground drag (zero rubber-band lag!)
            state.cam.x = state.targetCam.x;
            state.cam.z = state.targetCam.z;
          }
        } else if (state.dragMode === 'rotate') {
          // Intuitive 3D orbit & tilt: right-drag right rotates smoothly, up/down tilts cleanly
          state.targetCam.bearing += dx * 0.28;
          state.targetCam.pitch = Math.max(0, Math.min(66, state.targetCam.pitch - dy * 0.24));
          syncControlsUI();
        }
        return;
      }

      // Hover building raycast
      if (!e.target.closest('#ui-shell, .mc-stack, #pc-card, .bottom-right-meta, #boundary-popover')) {
        raycaster.setFromCamera(pointerNDC, camera);
        const hits = raycaster.intersectObjects(buildingMeshes, false);
        const newHover = hits.length ? hits[0].object.userData.id : null;
        if (newHover !== state.hoveredId) {
          state.hoveredId = newHover;
          mapRoot.style.cursor = state.dirPicking ? 'crosshair' : (newHover ? 'pointer' : 'grab');
          refreshBuildingMaterials();
        }
      }
    });

    const endPointer = (e, isCancel = false) => {
      activePointers.delete(e.pointerId);
      if (!state.dragging) return;
      if (activePointers.size === 1) {
        // Transition smoothly from 2-finger pinch back to 1-finger pan
        const rem = Array.from(activePointers.values())[0];
        state.dragMode = 'pan';
        pinchState = null;
        state.lastPtr = { x: rem.x, y: rem.y };
        beginRayPlanePan(rem.x, rem.y);
        return;
      }
      state.dragging = false;
      pinchState = null;
      dragCamStart = null;
      dragGroundStart = null;
      mapRoot.classList.remove('is-dragging');
      if (!isCancel && !state.dragMoved) {
        const rect = renderer.domElement.getBoundingClientRect();
        pointerNDC.x = ((e.clientX - rect.left) / rect.width) * 2 - 1;
        pointerNDC.y = -((e.clientY - rect.top) / rect.height) * 2 + 1;
        raycaster.setFromCamera(pointerNDC, camera);
        const hits = raycaster.intersectObjects(buildingMeshes, false);
        if (hits.length) {
          handleBuildingClick(hits[0].object.userData.id);
        } else if (!state.dirPicking) {
          clearSelection();
        }
      } else {
        scheduleHashSync();
      }
    };

    mapRoot.addEventListener('pointerup', e => endPointer(e, false));
    mapRoot.addEventListener('pointercancel', e => endPointer(e, true));

    mapRoot.addEventListener('wheel', e => {
      if (e.target.closest('#ui-shell, #pc-card, #boundary-popover')) return;
      e.preventDefault();
      state.orbiting = false;
      updateOrbitBtnUI();

      const oldZoom = state.targetCam.zoom;
      const delta = -Math.sign(e.deltaY) * Math.min(0.45, Math.abs(e.deltaY) * 0.0022);
      const newZoom = Math.max(13.2, Math.min(18.6, oldZoom + delta));
      if (Math.abs(newZoom - oldZoom) < 1e-4) return;

      // Smooth cursor-anchored zoom (anchors the exact ground point beneath pointer!)
      const dBefore = configureCameraFromState(_zoomCam, state.targetCam, camera.aspect);
      const hitBefore = rayPlaneHit(e.clientX, e.clientY, _zoomCam, dBefore * 4.5);
      state.targetCam.zoom = newZoom;
      const dAfter = configureCameraFromState(_zoomCam, state.targetCam, camera.aspect);
      const hitAfter = rayPlaneHit(e.clientX, e.clientY, _zoomCam, dAfter * 4.5);
      if (hitBefore && hitAfter) {
        const sx = hitBefore.x - hitAfter.x;
        const sz = hitBefore.z - hitAfter.z;
        // Guard against extreme grazing cursor shift
        if (Math.hypot(sx, sz) < dBefore * 1.2) {
          state.targetCam.x += sx;
          state.targetCam.z += sz;
        }
      }
      clampTarget(state.targetCam);
      scheduleHashSync();
    }, { passive: false });

    // Keyboard shortcuts
    window.addEventListener('keydown', e => {
      if (e.target.tagName === 'INPUT') return;
      if (e.key === 'Escape') {
        if (state.dirPicking) {
          state.dirPicking = false;
          mapRoot.classList.remove('is-picking');
          renderDirectionsPanel();
        } else clearSelection();
      } else if (e.key === '+' || e.key === '=') {
        flyTo({ zoom: state.targetCam.zoom + 0.5 });
      } else if (e.key === '-') {
        flyTo({ zoom: state.targetCam.zoom - 0.5 });
      } else if (e.key === '2') {
        flyTo({ pitch: 0 });
      } else if (e.key === '3') {
        flyTo({ pitch: 56 });
      } else if (e.key === 'r' || e.key === 'R') {
        flyTo({ bearing: 0 });
      }
    });

    // Header & Sidebar controls
    document.getElementById('theme-switch').addEventListener('click', () => {
      applyTheme(state.theme === 'day' ? 'night' : 'day');
    });
    document.getElementById('btn-collapse').addEventListener('click', () => {
      document.getElementById('ui-shell').classList.add('is-collapsed');
      document.getElementById('sidebar-reopen').classList.add('is-visible');
    });
    document.getElementById('sidebar-reopen').addEventListener('click', () => {
      document.getElementById('ui-shell').classList.remove('is-collapsed');
      document.getElementById('sidebar-reopen').classList.remove('is-visible');
    });

    document.getElementById('tab-places').addEventListener('click', () => switchTab('places'));
    document.getElementById('tab-transit').addEventListener('click', () => switchTab('transit'));

    // 4 Quick Layer Toggles
    document.getElementById('btn-boundary-toggle').addEventListener('click', function () {
      state.showBoundaries = !state.showBoundaries;
      this.classList.toggle('is-on', state.showBoundaries);
      if (boundaryGroup) boundaryGroup.visible = state.showBoundaries;
      showToast(state.showBoundaries ? '已显示终版实测校园边界（89.0 万㎡）' : '已隐藏校园边界线');
    });
    document.getElementById('btn-utils-toggle').addEventListener('click', function () {
      state.showUtilities = !state.showUtilities;
      this.classList.toggle('is-on', state.showUtilities);
      showToast(state.showUtilities ? '已显示无障碍/安保/校园入口点位' : '已隐藏校园服务点位');
    });
    document.getElementById('btn-zoning-toggle').addEventListener('click', function () {
      state.zoningColors = !state.zoningColors;
      this.classList.toggle('is-on', state.zoningColors);
      refreshBuildingMaterials();
      showToast(state.zoningColors ? '已切换：7大功能分区着色模式' : '已切换：写实建筑材质模式');
    });
    document.getElementById('btn-parking-toggle').addEventListener('click', function () {
      state.showParking = !state.showParking;
      this.classList.toggle('is-on', state.showParking);
      if (parkingMesh) parkingMesh.material = state.showParking ? parkingHighlightMat : parkingBaseMat;
      showToast(state.showParking ? '已高亮校园地面停车场' : '已关闭停车场高亮');
    });
    document.getElementById('btn-transit-pill').addEventListener('click', function () {
      state.showTransit = !state.showTransit;
      this.classList.toggle('is-on', state.showTransit);
      updateTransitVisibility();
      if (state.tab === 'transit') renderTransitPanel();
    });

    // Search Input + Typeahead Dropdown
    const sIn = document.getElementById('search-input');
    const sClr = document.getElementById('search-clear');
    const sDrop = document.getElementById('search-dropdown');

    const updateSearch = () => {
      const q = sIn.value.trim();
      state.searchQuery = q;
      sClr.classList.toggle('is-visible', q.length > 0);
      renderDirectoryList();

      if (!q) {
        sDrop.classList.remove('is-open');
        return;
      }
      const ql = q.toLowerCase();
      const matches = DATA.buildings.filter(b =>
        b.name.toLowerCase().includes(ql) || b.name_cn.toLowerCase().includes(ql) ||
        b.id.toLowerCase().includes(ql) || b.zone.toLowerCase().includes(ql)
      ).slice(0, 10);

      const hl = (txt) => {
        const i = txt.toLowerCase().indexOf(ql);
        if (i < 0) return txt;
        return txt.slice(0, i) + '<mark>' + txt.slice(i, i + q.length) + '</mark>' + txt.slice(i + q.length);
      };

      sDrop.innerHTML = matches.length
        ? matches.map(b => `<button class="sd-item" data-id="${b.id}">
            <div><div class="sd-name">${hl(b.name)}</div><div class="sd-sub">${hl(b.name_cn)} · ${b.zone}</div></div>
            <span class="sd-code">${b.id}</span>
          </button>`).join('')
        : '<div style="padding:12px;font-size:12px;color:var(--ink-3);text-align:center;">No matching campus buildings</div>';
      sDrop.classList.add('is-open');
      sDrop.querySelectorAll('.sd-item').forEach(btn => {
        btn.addEventListener('mousedown', (e) => {
          e.preventDefault();
          sDrop.classList.remove('is-open');
          selectBuilding(btn.dataset.id, true);
        });
      });
    };
    sIn.addEventListener('input', updateSearch);
    sIn.addEventListener('focus', () => { if (sIn.value.trim()) updateSearch(); });
    sIn.addEventListener('blur', () => setTimeout(() => sDrop.classList.remove('is-open'), 160));
    sClr.addEventListener('click', () => {
      sIn.value = '';
      updateSearch();
      sIn.focus();
    });

    // Right Floating Controls (.mc-stack)
    document.getElementById('btn-zoom-in').addEventListener('click', () => flyTo({ zoom: state.targetCam.zoom + 0.55 }));
    document.getElementById('btn-zoom-out').addEventListener('click', () => flyTo({ zoom: state.targetCam.zoom - 0.55 }));
    document.getElementById('btn-reset-north').addEventListener('click', () => flyTo({ bearing: 0 }));
    document.getElementById('btn-rot-left').addEventListener('click', () => flyTo({ bearing: state.targetCam.bearing - 28 }));
    document.getElementById('btn-rot-right').addEventListener('click', () => flyTo({ bearing: state.targetCam.bearing + 28 }));
    document.getElementById('btn-view-3d').addEventListener('click', () => flyTo({ pitch: 56 }));
    document.getElementById('btn-view-2d').addEventListener('click', () => flyTo({ pitch: 0 }));
    document.getElementById('tilt-range').addEventListener('input', e => {
      state.targetCam.pitch = parseFloat(e.target.value);
      syncControlsUI();
      scheduleHashSync();
    });

    // Building Detail Card Actions
    document.getElementById('pc-close').addEventListener('click', clearSelection);
    document.getElementById('pc-orbit-btn').addEventListener('click', () => {
      if (!state.selectedId) return;
      state.orbiting = !state.orbiting;
      if (state.orbiting) {
        const b = BLD_BY_ID[state.selectedId];
        state.targetCam.x = b.cx;
        state.targetCam.z = b.cy;
        state.targetCam.pitch = Math.max(46, state.targetCam.pitch);
        state.targetCam.zoom = Math.max(17.3, state.targetCam.zoom);
      }
      updateOrbitBtnUI();
    });
    document.getElementById('pc-more-btn').addEventListener('click', () => {
      const desc = document.getElementById('pc-desc');
      const exp = desc.classList.toggle('is-expanded');
      document.getElementById('pc-more-btn').innerHTML = exp ? 'Less <span style="font-size:10px">▴</span>' : 'More <span style="font-size:10px">▾</span>';
    });
    document.getElementById('pc-dir-btn').addEventListener('click', () => {
      if (!state.selectedId) return;
      state.dirToId = state.selectedId;
      if (!state.dirFromId || state.dirFromId === state.dirToId) {
        // Default convenient starting point (John Owens Old Quad or Main Library)
        state.dirFromId = state.dirToId === 'M29' ? 'M36' : 'M29';
      }
      switchTab('directions');
      document.getElementById('ui-shell').classList.remove('is-collapsed');
      document.getElementById('sidebar-reopen').classList.remove('is-visible');
      computeAndDrawRoute();
    });
    document.getElementById('pc-copy-btn').addEventListener('click', () => {
      scheduleHashSync();
      const url = window.location.href;
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(url).then(() => showToast('已复制当前建筑 3D 视角链接'));
      } else {
        showToast('视角链接已同步至浏览器地址栏');
      }
    });

    // Boundary Info Popover
    document.getElementById('attrib-info-btn').addEventListener('click', () => {
      document.getElementById('boundary-popover').classList.toggle('is-open');
    });
    document.getElementById('bp-close').addEventListener('click', () => {
      document.getElementById('boundary-popover').classList.remove('is-open');
    });

    window.addEventListener('resize', () => {
      const asp = window.innerWidth / window.innerHeight;
      camera.aspect = asp;
      camera.updateProjectionMatrix();
      if (_dragCam) { _dragCam.aspect = asp; _dragCam.updateProjectionMatrix(); }
      if (_zoomCam) { _zoomCam.aspect = asp; _zoomCam.updateProjectionMatrix(); }
      renderer.setSize(window.innerWidth, window.innerHeight);
    });
  }

  // --------------------------------------------------------------------------
  // Animation Loop (60 FPS Smooth Damping + Orbit + Bus Motion + Route Flow)
  // --------------------------------------------------------------------------
  let lastT = performance.now();
  function animate(now) {
    requestAnimationFrame(animate);
    const dt = Math.min(0.05, (now - lastT) / 1000);
    lastT = now;

    if (state.orbiting && state.selectedId) {
      state.targetCam.bearing += dt * 15;
    }

    const ease = 1 - Math.exp(-dt * 9.5);
    state.cam.x += (state.targetCam.x - state.cam.x) * ease;
    state.cam.z += (state.targetCam.z - state.cam.z) * ease;
    state.cam.zoom += (state.targetCam.zoom - state.cam.zoom) * ease;
    state.cam.pitch += (state.targetCam.pitch - state.cam.pitch) * ease;
    // Shortest-angle bearing interpolation
    let dB = state.targetCam.bearing - state.cam.bearing;
    while (dB > 180) dB -= 360;
    while (dB < -180) dB += 360;
    state.cam.bearing += dB * ease;

    updateCameraTransform();
    syncControlsUI();
    animateBuses(dt);

    // Subtle pulsing selection halo & flowing route dashes
    if (haloMesh && haloMesh.visible) {
      const pulse = 1 + Math.sin(now * 0.004) * 0.05;
      haloMesh.material.opacity = 0.34 + Math.sin(now * 0.004) * 0.12;
      haloMesh.rotation.z = now * 0.0004;
      const b = BLD_BY_ID[state.selectedId];
      if (b) {
        const rad = Math.max(16, Math.sqrt(Math.max(400, b.val || 1000)) * 0.72) * pulse;
        haloMesh.scale.set(rad, rad, 1);
      }
    }
    if (routeDashMat && routeDashMat.map) {
      routeDashMat.map.offset.x -= dt * 1.4;
    }

    renderer.render(scene, camera);
    updateProjectedOverlays();
  }

  // --------------------------------------------------------------------------
  // Bootstrap (Supports both inline bundled DATA and external fetch)
  // --------------------------------------------------------------------------
  async function boot() {
    setLoader(18, 'Loading measured UoM campus dataset…');
    if (window.__UOM_3D_DATA__) {
      DATA = window.__UOM_3D_DATA__;
    } else {
      const resp = await fetch('uom_3d_data.json');
      DATA = await resp.json();
    }

    for (const b of DATA.buildings) BLD_BY_ID[b.id] = b;

    setLoader(48, 'Constructing 3D architecture & OSM road graph…');
    await new Promise(r => setTimeout(r, 20));
    initGraphAdjacency();
    parseInitialHash();
    initScene();

    setLoader(82, 'Rendering campus lawns, trees & UI…');
    renderZoneStrip();
    renderCategoryChips();
    renderDirectoryList();
    bindEvents();
    updateCameraTransform();
    syncControlsUI();

    // Check URL ?b=<id> deep-link
    const params = new URLSearchParams(window.location.search);
    const initB = params.get('b');
    if (initB && BLD_BY_ID[initB]) {
      selectBuilding(initB, !window.location.hash.includes('c='));
    }

    setLoader(100, 'Ready · The University of Manchester');
    renderer.render(scene, camera);
    updateProjectedOverlays();

    setTimeout(() => {
      document.getElementById('loader-screen').classList.add('is-hidden');
    }, 280);

    requestAnimationFrame(animate);
  }

  boot().catch(err => {
    console.error(err);
    setLoader(0, 'Error loading campus map: ' + err.message);
  });
})();
