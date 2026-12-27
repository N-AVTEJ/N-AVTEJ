import * as THREE from 'three';
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js';

interface WeekRecord {
  start: string;
  dates?: string[];
  counts?: number[];
  levels: number[];
}

interface StreakInfo {
  current_streak?: string;
  longest_streak?: string;
}

interface ContributionsPayload {
  username: string;
  total_contributions: string;
  active_days: number;
  peak_streak?: number;
  streak?: StreakInfo;
  weeks: WeekRecord[];
}

interface TileRecord {
  index: number;
  weekIdx: number;
  dayIdx: number;
  date: string;
  weekday: string;
  count: number;
  level: number;
  wx: number;
  wz: number;
  baseY: number;
  height: number;
  mesh: THREE.Mesh;
  baseMat: THREE.MeshPhysicalMaterial;
  currentLift: number;
}

interface ContribStageDebug {
  ready: boolean;
  totalCells: number;
  activeDays: number;
  getPeakCellScreenPos: () => { x: number; y: number; date: string; count: number; level: number } | null;
}

declare global {
  interface Window {
    __CONTRIB_STAGE__?: ContribStageDebug;
  }
}

const WEEKDAYS = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'];
const WEEKDAYS_SHORT = ['SUN', 'MON', 'TUE', 'WED', 'THU', 'FRI', 'SAT'];
const MONTHS_SHORT = ['JAN', 'FEB', 'MAR', 'APR', 'MAY', 'JUN', 'JUL', 'AUG', 'SEP', 'OCT', 'NOV', 'DEC'];

const LEVEL_META = [
  { label: 'Level 0 / Flat Surface', color: '#262B35' },
  { label: 'Level 1 / Raised Charcoal', color: '#3E4654' },
  { label: 'Level 2 / Warm Amber', color: '#C47717' },
  { label: 'Level 3 / Architectural Orange', color: '#E06D10' },
  { label: 'Level 4 / Golden-Orange', color: '#F9A91D' },
];

const PITCH = 0.58;
const TILE_SIZE = 0.44;
const TILE_RADIUS = 0.065;
const ROWS = 7;
const DECK_TOP_Y = 0.0;

function addDaysIso(iso: string, delta: number): string {
  const [y, m, d] = iso.split('-').map(Number);
  const dt = new Date(Date.UTC(y, m - 1, d + delta));
  return dt.toISOString().slice(0, 10);
}

function formatDateHuman(iso: string): string {
  const [y, m, d] = iso.split('-').map(Number);
  const months = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  return `${months[(m - 1) % 12]} ${d}, ${y}`;
}

function createRoundedRectShape(width: number, height: number, radius: number): THREE.Shape {
  const hw = width * 0.5;
  const hh = height * 0.5;
  const r = Math.min(radius, hw, hh);
  const shape = new THREE.Shape();
  shape.moveTo(-hw + r, -hh);
  shape.lineTo(hw - r, -hh);
  shape.quadraticCurveTo(hw, -hh, hw, -hh + r);
  shape.lineTo(hw, hh - r);
  shape.quadraticCurveTo(hw, hh, hw - r, hh);
  shape.lineTo(-hw + r, hh);
  shape.quadraticCurveTo(-hw, hh, -hw, hh - r);
  shape.lineTo(-hw, -hh + r);
  shape.quadraticCurveTo(-hw, -hh, -hw + r, -hh);
  return shape;
}

function computeTileHeight(level: number, count: number): number {
  if (level <= 0) return 0.03;
  if (level === 1) return 0.16 + Math.min(3, Math.max(1, count)) * 0.04;
  if (level === 2) {
    const t = Math.min(1, Math.max(0, (count - 4) / 8));
    return 0.44 + t * 0.28;
  }
  if (level === 3) {
    const t = Math.min(1, Math.max(0, (count - 13) / 16));
    return 0.92 + t * 0.46;
  }
  const t = Math.min(1, Math.max(0, (count - 30) / 45));
  return 1.62 + t * 0.72;
}

function createPlinthLabelDecal(text: string, color: string, widthWorld: number, heightWorld: number): THREE.Mesh {
  const canvas = document.createElement('canvas');
  canvas.width = 256;
  canvas.height = 96;
  const ctx = canvas.getContext('2d');
  if (ctx) {
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    ctx.font = "600 54px 'Segoe UI', system-ui, sans-serif";
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillStyle = color;
    ctx.fillText(text, canvas.width / 2, canvas.height / 2);
  }
  const tex = new THREE.CanvasTexture(canvas);
  tex.anisotropy = 4;
  tex.minFilter = THREE.LinearFilter;
  const mat = new THREE.MeshBasicMaterial({
    map: tex,
    transparent: true,
    depthWrite: false,
    opacity: 0.88,
  });
  const geo = new THREE.PlaneGeometry(widthWorld, heightWorld);
  geo.rotateX(-Math.PI / 2);
  return new THREE.Mesh(geo, mat);
}

function updateHud(data: ContributionsPayload, firstDate: string, lastDate: string): void {
  const periodEl = document.getElementById('period-line');
  const totalEl = document.getElementById('stat-total');
  const activeEl = document.getElementById('stat-active');
  const currentEl = document.getElementById('stat-current');
  const longestEl = document.getElementById('stat-longest');

  const st = data.streak ?? {};
  const curNum = parseInt(String(st.current_streak ?? '0').replace(/\D/g, ''), 10) || 0;
  const longNum = parseInt(String(st.longest_streak ?? data.peak_streak ?? '0').replace(/\D/g, ''), 10) || 0;

  if (periodEl && firstDate && lastDate) {
    periodEl.textContent = `${formatDateHuman(firstDate)} to ${formatDateHuman(lastDate)}  /  ${data.weeks.length} weeks`;
  }
  if (totalEl) totalEl.textContent = data.total_contributions || '0';
  if (activeEl) activeEl.textContent = String(data.active_days ?? 0);
  if (currentEl) currentEl.textContent = `${curNum} ${curNum === 1 ? 'day' : 'days'}`;
  if (longestEl) longestEl.textContent = `${longNum} ${longNum === 1 ? 'day' : 'days'}`;
}

async function initArchitecture(): Promise<void> {
  const canvas = document.getElementById('contrib-canvas') as HTMLCanvasElement | null;
  if (!canvas) return;

  const resp = await fetch('./contributions.json');
  if (!resp.ok) {
    throw new Error(`Failed to fetch contributions.json: ${resp.status}`);
  }
  const data = (await resp.json()) as ContributionsPayload;
  const weeks = data.weeks;
  const numWeeks = weeks.length;

  let firstDate = '';
  let lastDate = '';
  for (let wi = 0; wi < numWeeks; wi++) {
    const wk = weeks[wi];
    for (let di = 0; di < ROWS; di++) {
      const dIso = wk.dates ? (wk.dates[di] ?? '') : addDaysIso(wk.start, di);
      if (!dIso) continue;
      if (!firstDate || dIso < firstDate) firstDate = dIso;
      if (!lastDate || dIso > lastDate) lastDate = dIso;
    }
  }
  updateHud(data, firstDate, lastDate);

  // Renderer with soft shadows and physically-based studio tone mapping
  const renderer = new THREE.WebGLRenderer({
    canvas,
    antialias: true,
    powerPreference: 'high-performance',
  });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  renderer.setSize(window.innerWidth, window.innerHeight);
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.05;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  renderer.setClearColor(0x0b0c0f, 1);

  const scene = new THREE.Scene();
  scene.background = new THREE.Color(0x0b0c0f);
  scene.fog = new THREE.FogExp2(0x0b0c0f, 0.011);

  // Subtle studio reflections via RoomEnvironment
  const pmrem = new THREE.PMREMGenerator(renderer);
  const roomEnv = new RoomEnvironment();
  const envTarget = pmrem.fromScene(roomEnv, 0.04);
  scene.environment = envTarget.texture;
  scene.environmentIntensity = 0.42;
  roomEnv.dispose();
  pmrem.dispose();

  const camera = new THREE.PerspectiveCamera(34, window.innerWidth / window.innerHeight, 0.2, 160);

  // Controlled Studio Lighting: Soft directional key, cool slate fill, warm subtle rim
  const hemiLight = new THREE.HemisphereLight(0xdbe4f0, 0x161920, 0.45);
  scene.add(hemiLight);

  const keyLight = new THREE.DirectionalLight(0xfff6ea, 2.35);
  keyLight.position.set(-14, 24, 15);
  keyLight.castShadow = true;
  keyLight.shadow.mapSize.width = 2048;
  keyLight.shadow.mapSize.height = 2048;
  keyLight.shadow.camera.near = 6;
  keyLight.shadow.camera.far = 65;
  keyLight.shadow.camera.left = -22;
  keyLight.shadow.camera.right = 22;
  keyLight.shadow.camera.top = 10;
  keyLight.shadow.camera.bottom = -10;
  keyLight.shadow.bias = -0.0004;
  keyLight.shadow.radius = 3.0;
  scene.add(keyLight);

  const fillLight = new THREE.DirectionalLight(0x8fa8c8, 0.55);
  fillLight.position.set(18, 12, -14);
  scene.add(fillLight);

  const rimLight = new THREE.DirectionalLight(0xffb86c, 0.35);
  rimLight.position.set(14, 8, 12);
  scene.add(rimLight);

  // Architectural Monolithic Plinth & Smoked-Glass Recessed Deck
  const gridW = numWeeks * PITCH;
  const gridD = ROWS * PITCH;
  const plinthW = gridW + 3.0;
  const plinthD = gridD + 2.4;

  // Matte-black studio table floor catching soft ground shadow
  const floorGeo = new THREE.PlaneGeometry(140, 140);
  floorGeo.rotateX(-Math.PI / 2);
  const floorMat = new THREE.MeshStandardMaterial({
    color: 0x090a0d,
    roughness: 0.92,
    metalness: 0.06,
  });
  const floorMesh = new THREE.Mesh(floorGeo, floorMat);
  floorMesh.position.y = -0.68;
  floorMesh.receiveShadow = true;
  scene.add(floorMesh);

  // Outer machined dark-graphite plinth chassis
  const plinthShape = createRoundedRectShape(plinthW, plinthD, 0.42);
  const plinthGeo = new THREE.ExtrudeGeometry(plinthShape, {
    depth: 0.58,
    bevelEnabled: true,
    bevelThickness: 0.05,
    bevelSize: 0.05,
    bevelSegments: 3,
  });
  plinthGeo.rotateX(-Math.PI / 2);
  const plinthMat = new THREE.MeshPhysicalMaterial({
    color: 0x13161c,
    roughness: 0.52,
    metalness: 0.36,
    clearcoat: 0.18,
    clearcoatRoughness: 0.45,
  });
  const plinthMesh = new THREE.Mesh(plinthGeo, plinthMat);
  plinthMesh.position.set(-0.25, -0.62, 0.15);
  plinthMesh.receiveShadow = true;
  plinthMesh.castShadow = true;
  scene.add(plinthMesh);

  // Brushed dark-metallic hairline trim ring around plinth edge
  const trimGeo = new THREE.BoxGeometry(plinthW + 0.04, 0.04, plinthD + 0.04);
  const trimMat = new THREE.MeshStandardMaterial({
    color: 0x2c323e,
    roughness: 0.32,
    metalness: 0.78,
  });
  const trimMesh = new THREE.Mesh(trimGeo, trimMat);
  trimMesh.position.set(-0.25, -0.02, 0.15);
  trimMesh.receiveShadow = true;
  scene.add(trimMesh);

  // Smoked-glass recessed calendar deck bed
  const deckGeo = new THREE.BoxGeometry(gridW + 0.52, 0.04, gridD + 0.48);
  const deckMat = new THREE.MeshPhysicalMaterial({
    color: 0x0c0e13,
    roughness: 0.24,
    metalness: 0.18,
    clearcoat: 0.58,
    clearcoatRoughness: 0.26,
  });
  const deckMesh = new THREE.Mesh(deckGeo, deckMat);
  deckMesh.position.set(0, DECK_TOP_Y - 0.02, 0);
  deckMesh.receiveShadow = true;
  scene.add(deckMesh);

  // 5 Physical Material Presets (Dark Graphite -> Raised Charcoal -> Amber -> Orange -> Golden-Orange)
  const levelMaterials: THREE.MeshPhysicalMaterial[] = [
    new THREE.MeshPhysicalMaterial({
      color: 0x171b22,
      roughness: 0.78,
      metalness: 0.18,
    }),
    new THREE.MeshPhysicalMaterial({
      color: 0x2a303a,
      roughness: 0.58,
      metalness: 0.32,
      clearcoat: 0.12,
      clearcoatRoughness: 0.45,
    }),
    new THREE.MeshPhysicalMaterial({
      color: 0xbf7215,
      roughness: 0.38,
      metalness: 0.22,
      clearcoat: 0.28,
      clearcoatRoughness: 0.32,
    }),
    new THREE.MeshPhysicalMaterial({
      color: 0xe27012,
      roughness: 0.32,
      metalness: 0.22,
      clearcoat: 0.35,
      clearcoatRoughness: 0.26,
    }),
    new THREE.MeshPhysicalMaterial({
      color: 0xf8a61c,
      emissive: 0x2d1500,
      emissiveIntensity: 0.22,
      roughness: 0.26,
      metalness: 0.26,
      clearcoat: 0.46,
      clearcoatRoughness: 0.2,
    }),
  ];

  // Shared hover highlight material (subtle architectural warm lift, no saturated neon)
  const hoverMat = new THREE.MeshPhysicalMaterial({
    color: 0xffc65c,
    emissive: 0x5c2d00,
    emissiveIntensity: 0.35,
    roughness: 0.22,
    metalness: 0.34,
    clearcoat: 0.55,
    clearcoatRoughness: 0.16,
  });

  // Quantized ExtrudeGeometry cache so every chamfered rounded tile keeps uniform 45-deg bevels
  const tileShape = createRoundedRectShape(TILE_SIZE, TILE_SIZE, TILE_RADIUS);
  const geoCache = new Map<string, THREE.ExtrudeGeometry>();

  function getExtrudedTileGeometry(height: number): THREE.ExtrudeGeometry {
    const qh = Math.round(height * 40) / 40;
    const key = qh.toFixed(3);
    const cached = geoCache.get(key);
    if (cached) return cached;
    const bevel = qh < 0.08 ? 0.012 : 0.024;
    const geo = new THREE.ExtrudeGeometry(tileShape, {
      depth: Math.max(0.015, qh - bevel * 2),
      bevelEnabled: true,
      bevelThickness: bevel,
      bevelSize: bevel,
      bevelSegments: 3,
    });
    geo.rotateX(-Math.PI / 2);
    // Align bottom face cleanly to y = 0
    geo.computeBoundingBox();
    if (geo.boundingBox) {
      geo.translate(0, -geo.boundingBox.min.y, 0);
    }
    geoCache.set(key, geo);
    return geo;
  }

  // Ambient-occlusion recessed sockets under every cell (InstancedMesh)
  const socketGeo = new THREE.PlaneGeometry(TILE_SIZE + 0.08, TILE_SIZE + 0.08);
  socketGeo.rotateX(-Math.PI / 2);
  const socketMat = new THREE.MeshBasicMaterial({ color: 0x060709 });
  const socketInst = new THREE.InstancedMesh(socketGeo, socketMat, numWeeks * ROWS);
  const dummy = new THREE.Object3D();

  // Build 371 precision rounded extruded architectural tiles
  const tiles: TileRecord[] = [];
  const tileMeshes: THREE.Mesh[] = [];
  let peakTile: TileRecord | null = null;
  let cellCounter = 0;

  for (let wi = 0; wi < numWeeks; wi++) {
    const wk = weeks[wi];
    for (let di = 0; di < ROWS; di++) {
      const date = wk.dates ? (wk.dates[di] ?? '') : addDaysIso(wk.start, di);
      if (!date) continue;
      const level = Math.max(0, Math.min(4, Number(wk.levels?.[di] ?? 0)));
      const count = Number(wk.counts?.[di] ?? (level === 0 ? 0 : level * 4));

      const wx = (wi - (numWeeks - 1) * 0.5) * PITCH;
      const wz = (di - (ROWS - 1) * 0.5) * PITCH;
      const height = computeTileHeight(level, count);

      dummy.position.set(wx, DECK_TOP_Y + 0.002, wz);
      dummy.rotation.set(0, 0, 0);
      dummy.scale.set(1, 1, 1);
      dummy.updateMatrix();
      socketInst.setMatrixAt(cellCounter, dummy.matrix);

      const geo = getExtrudedTileGeometry(height);
      const baseMat = levelMaterials[level];
      const mesh = new THREE.Mesh(geo, baseMat);
      mesh.position.set(wx, DECK_TOP_Y + 0.004, wz);
      mesh.castShadow = level > 0;
      mesh.receiveShadow = true;
      mesh.userData.tileIndex = cellCounter;
      scene.add(mesh);

      const rec: TileRecord = {
        index: cellCounter,
        weekIdx: wi,
        dayIdx: di,
        date,
        weekday: WEEKDAYS[di],
        count,
        level,
        wx,
        wz,
        baseY: DECK_TOP_Y + 0.004,
        height,
        mesh,
        baseMat,
        currentLift: 0,
      };
      tiles.push(rec);
      tileMeshes.push(mesh);
      if (!peakTile || rec.count > peakTile.count) {
        peakTile = rec;
      }
      cellCounter += 1;
    }
  }
  socketInst.count = cellCounter;
  socketInst.instanceMatrix.needsUpdate = true;
  scene.add(socketInst);

  // Subtle laser-etched architectural Month & Weekday labels flush on plinth bezel
  let lastMonth = -1;
  let lastLabelX = -999;
  for (let wi = 0; wi < numWeeks; wi++) {
    const monthIdx = parseInt(weeks[wi].start.slice(5, 7), 10) - 1;
    if (wi === 0 && numWeeks > 1) {
      const nextMonth = parseInt(weeks[1].start.slice(5, 7), 10) - 1;
      if (nextMonth !== monthIdx) continue;
    }
    if (monthIdx !== lastMonth) {
      const wx = (wi - (numWeeks - 1) * 0.5) * PITCH;
      if (wx - lastLabelX >= 1.5) {
        const decal = createPlinthLabelDecal(MONTHS_SHORT[monthIdx] || '', '#D0D7E2', 1.62, 0.62);
        decal.position.set(wx + 0.25, DECK_TOP_Y + 0.014, gridD * 0.5 + 0.72);
        scene.add(decal);
        lastLabelX = wx;
      }
      lastMonth = monthIdx;
    }
  }

  for (const di of [0, 2, 4, 6]) {
    const wz = (di - (ROWS - 1) * 0.5) * PITCH;
    const decal = createPlinthLabelDecal(WEEKDAYS_SHORT[di], '#9BA5B5', 1.24, 0.48);
    decal.position.set(-gridW * 0.5 - 0.92, DECK_TOP_Y + 0.014, wz);
    scene.add(decal);
  }

  // Ergonomic Architectural Camera Framing
  const isMobileInit = window.innerWidth < 760;
  const defaultOrbit = {
    yaw: 0.14,
    pitch: isMobileInit ? 0.68 : 0.54,
    dist: isMobileInit ? 44.0 : 35.5,
    targetX: isMobileInit ? 3.2 : -0.25,
    targetZ: 0.2,
  };
  const orbit = { ...defaultOrbit };
  const targetOrbit = { ...defaultOrbit };

  const pointer = new THREE.Vector2(-10, -10);
  const pointerScreen = { x: 0, y: 0 };
  let isDragging = false;
  let pointerMoved = false;
  let dragStart = { x: 0, y: 0 };

  const raycaster = new THREE.Raycaster();
  const tooltipEl = document.getElementById('day-tooltip');
  const ttWeekdayEl = document.getElementById('tt-weekday');
  const ttDateEl = document.getElementById('tt-date');
  const ttCountEl = document.getElementById('tt-count');
  const ttSwatchEl = document.getElementById('tt-swatch');
  const ttLevelEl = document.getElementById('tt-level');

  let hoveredTile: TileRecord | null = null;

  function showTooltip(tile: TileRecord, sx: number, sy: number): void {
    if (!tooltipEl) return;
    if (ttWeekdayEl) ttWeekdayEl.textContent = tile.weekday;
    if (ttDateEl) ttDateEl.textContent = tile.date;
    if (ttCountEl) {
      ttCountEl.textContent = `${tile.count} ${tile.count === 1 ? 'contribution' : 'contributions'}`;
    }
    const meta = LEVEL_META[tile.level] ?? LEVEL_META[0];
    if (ttLevelEl) ttLevelEl.textContent = meta.label;
    if (ttSwatchEl) ttSwatchEl.style.background = meta.color;

    const pad = 16;
    const tipW = 228;
    const tipH = 96;
    let tx = sx + 18;
    let ty = sy - tipH - 14;
    if (tx + tipW > window.innerWidth - pad) tx = sx - tipW - 18;
    if (tx < pad) tx = pad;
    if (ty < pad) ty = sy + 20;
    if (ty + tipH > window.innerHeight - pad) ty = window.innerHeight - tipH - pad;

    tooltipEl.style.transform = `translate3d(${Math.round(tx)}px, ${Math.round(ty)}px, 0)`;
    tooltipEl.classList.add('visible');
  }

  function hideTooltip(): void {
    if (tooltipEl) tooltipEl.classList.remove('visible');
  }

  function setHoveredTile(next: TileRecord | null): void {
    if (hoveredTile && hoveredTile !== next) {
      hoveredTile.mesh.material = hoveredTile.baseMat;
    }
    hoveredTile = next;
    if (hoveredTile) {
      hoveredTile.mesh.material = hoverMat;
      canvas!.classList.add('is-hovering');
      showTooltip(hoveredTile, pointerScreen.x, pointerScreen.y);
    } else {
      canvas!.classList.remove('is-hovering');
      hideTooltip();
    }
  }

  function updateHover(): void {
    if (isDragging) return;
    raycaster.setFromCamera(pointer, camera);
    const hits = raycaster.intersectObjects(tileMeshes, false);
    if (hits.length > 0) {
      const idx = hits[0].object.userData.tileIndex as number | undefined;
      if (idx !== undefined && tiles[idx]) {
        setHoveredTile(tiles[idx]);
        return;
      }
    }
    if (hoveredTile) setHoveredTile(null);
  }

  canvas.addEventListener('pointerdown', (e) => {
    isDragging = true;
    pointerMoved = false;
    dragStart = { x: e.clientX, y: e.clientY };
    canvas.classList.add('is-dragging');
  });

  window.addEventListener('pointermove', (e) => {
    const rect = canvas.getBoundingClientRect();
    pointer.x = ((e.clientX - rect.left) / rect.width) * 2 - 1;
    pointer.y = -((e.clientY - rect.top) / rect.height) * 2 + 1;
    pointerScreen.x = e.clientX;
    pointerScreen.y = e.clientY;

    if (isDragging) {
      const dx = e.clientX - dragStart.x;
      const dy = e.clientY - dragStart.y;
      if (Math.abs(dx) + Math.abs(dy) > 3) pointerMoved = true;
      dragStart = { x: e.clientX, y: e.clientY };
      targetOrbit.yaw = Math.max(-0.68, Math.min(0.68, targetOrbit.yaw - dx * 0.004));
      targetOrbit.pitch = Math.max(0.32, Math.min(1.18, targetOrbit.pitch + dy * 0.0038));
      setHoveredTile(null);
    } else {
      updateHover();
    }
  });

  window.addEventListener('pointerup', () => {
    if (isDragging) {
      isDragging = false;
      canvas.classList.remove('is-dragging');
      if (!pointerMoved) updateHover();
    }
  });

  canvas.addEventListener(
    'wheel',
    (e) => {
      e.preventDefault();
      targetOrbit.dist = Math.max(15.0, Math.min(48.0, targetOrbit.dist + e.deltaY * 0.015));
    },
    { passive: false },
  );

  const resetBtn = document.getElementById('reset-view');
  resetBtn?.addEventListener('click', () => {
    const mob = window.innerWidth < 760;
    targetOrbit.yaw = 0.14;
    targetOrbit.pitch = mob ? 0.68 : 0.54;
    targetOrbit.dist = mob ? 44.0 : 35.5;
    targetOrbit.targetX = mob ? 3.2 : -0.25;
  });

  window.addEventListener('resize', () => {
    camera.aspect = window.innerWidth / window.innerHeight;
    camera.updateProjectionMatrix();
    renderer.setSize(window.innerWidth, window.innerHeight);
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  });

  const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  function updateCamera(): void {
    const damp = reducedMotion ? 1.0 : 0.09;
    orbit.yaw += (targetOrbit.yaw - orbit.yaw) * damp;
    orbit.pitch += (targetOrbit.pitch - orbit.pitch) * damp;
    orbit.dist += (targetOrbit.dist - orbit.dist) * damp;
    orbit.targetX += (targetOrbit.targetX - orbit.targetX) * damp;

    const px = isDragging || reducedMotion ? 0 : Math.max(-1, Math.min(1, pointer.x)) * 0.12;
    const py = isDragging || reducedMotion ? 0 : Math.max(-1, Math.min(1, pointer.y)) * 0.06;

    const rHoriz = Math.cos(orbit.pitch) * orbit.dist;
    camera.position.set(
      orbit.targetX + Math.sin(orbit.yaw) * rHoriz + px,
      Math.sin(orbit.pitch) * orbit.dist + py,
      orbit.targetZ + Math.cos(orbit.yaw) * rHoriz,
    );
    camera.lookAt(orbit.targetX, 0.35, orbit.targetZ);
  }

  updateCamera();
  camera.updateMatrixWorld();

  window.__CONTRIB_STAGE__ = {
    ready: true,
    totalCells: tiles.length,
    activeDays: data.active_days,
    getPeakCellScreenPos: () => {
      if (!peakTile) return null;
      const v = new THREE.Vector3(peakTile.wx, peakTile.baseY + peakTile.height * 0.6, peakTile.wz);
      v.project(camera);
      return {
        x: (v.x + 1) * 0.5 * window.innerWidth,
        y: (-v.y + 1) * 0.5 * window.innerHeight,
        date: peakTile.date,
        count: peakTile.count,
        level: peakTile.level,
      };
    },
  };

  function animate(): void {
    requestAnimationFrame(animate);
    const liftDamp = reducedMotion ? 1.0 : 0.16;

    // Subtle smooth hover elevation across all tiles
    for (let i = 0; i < tiles.length; i++) {
      const t = tiles[i];
      const desired = t === hoveredTile ? 0.16 : 0;
      if (Math.abs(t.currentLift - desired) > 0.0005) {
        t.currentLift += (desired - t.currentLift) * liftDamp;
        t.mesh.position.y = t.baseY + t.currentLift;
      }
    }

    updateCamera();
    renderer.render(scene, camera);
  }

  animate();
}

initArchitecture().catch((err) => {
  console.error('Failed to initialize 3D Contribution Architecture:', err);
});
