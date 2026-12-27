import * as THREE from 'three';

interface WeekRecord {
  start: string;
  dates?: string[];
  counts?: number[];
  levels: number[];
}

interface StreakInfo {
  current_streak?: string;
  current_range?: string;
  current_start_iso?: string;
  current_start_label?: string;
  current_end_iso?: string;
  longest_streak?: string;
  total_all_time?: string;
}

interface ContributionsPayload {
  username: string;
  total_contributions: string;
  active_days: number;
  today_iso?: string;
  today_count?: number;
  today_level?: number;
  max_daily_count?: number;
  streak_start_date?: string;
  streak_start_label?: string;
  streak?: StreakInfo;
  weeks: WeekRecord[];
}

interface DayCell {
  index: number;
  weekIdx: number;
  dayIdx: number;
  date: string;
  weekday: string;
  count: number;
  level: number;
  wx: number;
  wy: number;
  wz: number;
  inStreak: boolean;
}

interface FlameStageDebug {
  ready: boolean;
  totalCells: number;
  activeDays: number;
  getPeakCellScreenPos: () => { x: number; y: number; date: string; count: number; level: number } | null;
}

declare global {
  interface Window {
    __FLAME_STAGE__?: FlameStageDebug;
  }
}

const WEEKDAYS = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'];
const WEEKDAYS_SHORT = ['SUN', 'MON', 'TUE', 'WED', 'THU', 'FRI', 'SAT'];
const MONTHS_SHORT = ['JAN', 'FEB', 'MAR', 'APR', 'MAY', 'JUN', 'JUL', 'AUG', 'SEP', 'OCT', 'NOV', 'DEC'];
const LEVEL_META = [
  { name: 'Level 0 / Unburned Ground', color: '#47362E' },
  { name: 'Level 1 / Glowing Embers', color: '#C62812' },
  { name: 'Level 2 / Natural Flame', color: '#E84A0C' },
  { name: 'Level 3 / Bright Flame', color: '#FF6500' },
  { name: 'Level 4 / Intense Fire', color: '#FFB000' },
];

const CELL_STEP = 0.62;
const BOARD_ROWS = 7;

function hash01(seed: number): number {
  let x = (Math.imul(seed | 0, 1103515245) + 12345) & 0x7fffffff;
  x ^= x >> 13;
  x = Math.imul(x, 1597334677) & 0x7fffffff;
  return (x & 0xffff) / 65535.0;
}

function addDaysIso(iso: string, delta: number): string {
  const [y, m, d] = iso.split('-').map(Number);
  const dt = new Date(Date.UTC(y, m - 1, d + delta));
  return dt.toISOString().slice(0, 10);
}

function terrainHeight(x: number, z: number): number {
  return (
    Math.sin(x * 0.24 + z * 0.42) * 0.16 +
    Math.cos(x * 0.51 - z * 0.66) * 0.11 +
    Math.sin(x * 1.15 + z * 0.94) * 0.055
  );
}

function createLabelSprite(text: string, color = '#9E897E', fontSize = 36): THREE.Sprite {
  const canvas = document.createElement('canvas');
  canvas.width = 160;
  canvas.height = 64;
  const ctx = canvas.getContext('2d');
  if (ctx) {
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    ctx.font = `600 ${fontSize}px 'Segoe UI', system-ui, sans-serif`;
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillStyle = color;
    ctx.fillText(text, canvas.width / 2, canvas.height / 2);
  }
  const texture = new THREE.CanvasTexture(canvas);
  texture.minFilter = THREE.LinearFilter;
  const material = new THREE.SpriteMaterial({
    map: texture,
    transparent: true,
    depthWrite: false,
    opacity: 0.86,
  });
  const sprite = new THREE.Sprite(material);
  sprite.scale.set(1.15, 0.46, 1);
  return sprite;
}

function createCrossedFlameGeometry(): THREE.BufferGeometry {
  // 3 intersecting vertical curved planes (0, 60, 120 deg) so every flame has 3D volumetric depth from any orbit angle
  const planeA = new THREE.PlaneGeometry(1.0, 1.0, 6, 12);
  planeA.translate(0, 0.5, 0);

  const angles = [0, Math.PI / 3, (2 * Math.PI) / 3];
  const positions: number[] = [];
  const uvs: number[] = [];
  const indices: number[] = [];
  const basePos = planeA.attributes.position;
  const baseUv = planeA.attributes.uv;
  const baseIdx = planeA.index!;

  let vertexOffset = 0;
  for (const ang of angles) {
    const c = Math.cos(ang);
    const s = Math.sin(ang);
    for (let i = 0; i < basePos.count; i++) {
      const px = basePos.getX(i);
      const py = basePos.getY(i);
      const pz = basePos.getZ(i);
      positions.push(px * c - pz * s, py, px * s + pz * c);
      uvs.push(baseUv.getX(i), baseUv.getY(i));
    }
    for (let i = 0; i < baseIdx.count; i++) {
      indices.push(baseIdx.getX(i) + vertexOffset);
    }
    vertexOffset += basePos.count;
  }

  planeA.dispose();
  const merged = new THREE.BufferGeometry();
  merged.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3));
  merged.setAttribute('uv', new THREE.Float32BufferAttribute(uvs, 2));
  merged.setIndex(indices);
  return merged;
}

const TERRAIN_VERT = /* glsl */ `
  varying vec2 vUv;
  varying vec3 vWorldPos;
  varying float vElev;

  void main() {
    vUv = uv;
    vec4 wp = modelMatrix * vec4(position, 1.0);
    vWorldPos = wp.xyz;
    vElev = position.y;
    gl_Position = projectionMatrix * viewMatrix * wp;
  }
`;

const TERRAIN_FRAG = /* glsl */ `
  precision highp float;

  uniform float uTime;
  uniform sampler2D uHeatMap;
  uniform vec2 uBoardSize;

  varying vec2 vUv;
  varying vec3 vWorldPos;
  varying float vElev;

  float hash21(vec2 p) {
    p = fract(p * vec2(123.34, 456.21));
    p += dot(p, p + 45.32);
    return fract(p.x * p.y);
  }

  float noise(vec2 p) {
    vec2 i = floor(p);
    vec2 f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    float a = hash21(i);
    float b = hash21(i + vec2(1.0, 0.0));
    float c = hash21(i + vec2(0.0, 1.0));
    float d = hash21(i + vec2(1.0, 1.0));
    return mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
  }

  float fbm(vec2 p) {
    float v = 0.0;
    float a = 0.5;
    for (int i = 0; i < 4; i++) {
      v += a * noise(p);
      p = p * 2.07 + vec2(13.1, 7.7);
      a *= 0.5;
    }
    return v;
  }

  void main() {
    // Map world XZ into calendar heatmap UV [0..1]
    vec2 boardUv = vec2(
      (vWorldPos.x / uBoardSize.x) + 0.5,
      (vWorldPos.z / uBoardSize.y) + 0.5
    );
    float inBoard =
      step(0.0, boardUv.x) * step(boardUv.x, 1.0) *
      step(0.0, boardUv.y) * step(boardUv.y, 1.0);

    vec2 clampedUv = clamp(boardUv, 0.0, 1.0);
    // Soft multi-tap heat sampling for wide natural ground firelight bounce
    float hCenter = texture2D(uHeatMap, clampedUv).r;
    float hSpread = (
      texture2D(uHeatMap, clamp(clampedUv + vec2(0.022, 0.0), 0.0, 1.0)).r +
      texture2D(uHeatMap, clamp(clampedUv - vec2(0.022, 0.0), 0.0, 1.0)).r +
      texture2D(uHeatMap, clamp(clampedUv + vec2(0.0, 0.12), 0.0, 1.0)).r +
      texture2D(uHeatMap, clamp(clampedUv - vec2(0.0, 0.12), 0.0, 1.0)).r
    ) * 0.25;

    float edgeDistX = max(0.0, abs(boardUv.x - 0.5) - 0.5);
    float edgeDistZ = max(0.0, abs(boardUv.y - 0.5) - 0.5);
    float outerDecay = exp(-(edgeDistX * edgeDistX * 55.0 + edgeDistZ * edgeDistZ * 9.0));
    float localHeat = mix(hCenter, hSpread, 0.45) * outerDecay;

    // Volcanic basalt rock texture (#090706 .. #17110E .. #221915)
    float rockFine = fbm(vWorldPos.xz * 2.2);
    float rockCoarse = fbm(vWorldPos.xz * 0.55 + vec2(4.2, -3.1));
    vec3 basaltDark = vec3(0.043, 0.031, 0.027);
    vec3 basaltMid = vec3(0.090, 0.067, 0.055); // #17110E
    vec3 basaltHi = vec3(0.145, 0.105, 0.085);
    vec3 col = mix(basaltDark, basaltMid, rockCoarse);
    col = mix(col, basaltHi, smoothstep(0.45, 0.85, rockFine) * 0.42);

    // Subtle volcanic lava cracks between high-activity areas
    float crackField = abs(fbm(vWorldPos.xz * 2.1 + vec2(rockCoarse * 1.4, -rockFine * 1.2)) - 0.5);
    float crackLine = smoothstep(0.052, 0.004, crackField);
    float crackHeat = smoothstep(0.10, 0.62, localHeat) * inBoard;
    float lavaPulse = 0.80 + 0.20 * sin(uTime * 2.4 + vWorldPos.x * 1.3 + vWorldPos.z * 1.7);
    vec3 lavaColor = mix(vec3(0.776, 0.157, 0.071), vec3(1.0, 0.690, 0.0), smoothstep(0.028, 0.003, crackField));
    col += lavaColor * crackLine * crackHeat * 1.85 * lavaPulse;

    // Dynamic firelight reflections on volcanic ground
    float flicker = 0.86 + 0.14 * sin(uTime * 5.2 + vWorldPos.x * 2.1) * cos(uTime * 3.7 - vWorldPos.z * 2.7);
    float specRough = smoothstep(0.32, 0.86, rockFine);
    vec3 fireBounce = mix(vec3(0.776, 0.157, 0.071), vec3(1.0, 0.396, 0.0), clamp(localHeat * 1.35, 0.0, 1.0));
    col += fireBounce * localHeat * (0.34 + 0.52 * specRough) * flicker;
    col += vec3(1.0, 0.690, 0.0) * pow(localHeat, 2.2) * specRough * 0.42 * flicker;

    // Seamless blend into deep volcanic black (#090706) at perimeter
    float radialFade = smoothstep(28.0, 12.0, length(vWorldPos.xz * vec2(0.55, 1.55)));
    col = mix(vec3(0.035, 0.027, 0.024), col, radialFade);

    gl_FragColor = vec4(col, 1.0);
  }
`;

const FLAME_VERT = /* glsl */ `
  attribute float aSeed;
  attribute float aIntensity;
  attribute float aLean;

  uniform float uTime;

  varying vec2 vUv;
  varying float vSeed;
  varying float vIntensity;

  void main() {
    vUv = uv;
    vSeed = aSeed;
    vIntensity = aIntensity;

    vec3 pos = position;
    float y = uv.y;

    // Organic wind sway & turbulent tip curl (stronger higher up the flame)
    float t = uTime * (2.6 + aIntensity * 1.8) + aSeed * 37.0;
    float swayX = sin(t + y * 4.2) * 0.16 * y * y + aLean * y * 0.28;
    float swayZ = cos(t * 0.85 + y * 3.6 + aSeed * 12.0) * 0.12 * y * y;
    float breathe = 1.0 + 0.08 * sin(t * 1.35 + aSeed * 9.0) * y;

    pos.x = pos.x * breathe + swayX;
    pos.z = pos.z * breathe + swayZ;
    pos.y *= (0.94 + 0.10 * sin(t * 1.7 + aSeed * 19.0));

    vec4 mvPos = modelViewMatrix * instanceMatrix * vec4(pos, 1.0);
    gl_Position = projectionMatrix * mvPos;
  }
`;

const FLAME_FRAG = /* glsl */ `
  precision highp float;

  uniform float uTime;

  varying vec2 vUv;
  varying float vSeed;
  varying float vIntensity;

  float hash21(vec2 p) {
    p = fract(p * vec2(234.34, 435.345));
    p += dot(p, p + 34.23);
    return fract(p.x * p.y);
  }

  float noise(vec2 p) {
    vec2 i = floor(p);
    vec2 f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    float a = hash21(i);
    float b = hash21(i + vec2(1.0, 0.0));
    float c = hash21(i + vec2(0.0, 1.0));
    float d = hash21(i + vec2(1.0, 1.0));
    return mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
  }

  float fbm(vec2 p) {
    float v = 0.0;
    float amp = 0.54;
    for (int i = 0; i < 4; i++) {
      v += amp * noise(p);
      p = p * 2.12 + vec2(3.7, -5.1);
      amp *= 0.5;
    }
    return v;
  }

  void main() {
    // Centered coordinates: x in [-1..1], y in [0..1]
    float x = (vUv.x - 0.5) * 2.0;
    float y = vUv.y;

    float speed = 1.9 + vIntensity * 1.4;
    vec2 flowUv = vec2(x * 1.55 + vSeed * 11.3, y * 2.45 - uTime * speed + vSeed * 7.1);
    float turb = fbm(flowUv);
    float turb2 = fbm(flowUv * 1.95 + vec2(4.2, -uTime * speed * 0.62));

    // Naturally irregular silhouette (not a flat triangle or repeated teardrop)
    float lateralWarp = (turb - 0.5) * (0.48 + 0.56 * y);
    float xWarped = x + lateralWarp;
    float taper = mix(0.88, 0.09, pow(y, 0.80));
    float radial = abs(xWarped) / max(0.05, taper);

    // Sculpt torn fire tongues at the upper tip
    float flameShape = 1.0 - radial - y * 0.40 + (turb * 0.60 + turb2 * 0.30) * (0.42 + 0.56 * y);
    flameShape *= smoothstep(0.0, 0.10, y);
    flameShape *= smoothstep(1.0, 0.72, y);

    float alpha = smoothstep(0.10, 0.52, flameShape);
    if (alpha < 0.015) discard;

    // Photographic blackbody temperature gradient calibrated for 3-plane additive stacking:
    // Rich deep red outer wisps (#C62812) -> vibrant orange (#FF6500) -> amber (#FFB000) -> tight yellow-white core (#FFF6D6)
    float coreDist = length(vec2(xWarped * 1.55, (y - 0.19) * 1.95));
    float coreHeat = smoothstep(0.68, 0.0, coreDist) * (0.55 + 0.45 * vIntensity);
    float temp = clamp(flameShape * 0.68 + coreHeat * 0.58 - y * 0.34, 0.0, 1.2);

    vec3 deepRed = vec3(0.58, 0.06, 0.015);      // Deep volcanic crimson edge
    vec3 crimson = vec3(0.776, 0.157, 0.055);    // #C62812
    vec3 orange = vec3(0.98, 0.34, 0.01);        // #FF6500
    vec3 amber = vec3(1.0, 0.64, 0.04);          // #FFB000
    vec3 yellowWhite = vec3(1.0, 0.94, 0.76);    // #FFF6D6

    vec3 col = mix(deepRed, crimson, smoothstep(0.08, 0.32, temp));
    col = mix(col, orange, smoothstep(0.32, 0.62, temp));
    col = mix(col, amber, smoothstep(0.62, 0.86, temp));
    col = mix(col, yellowWhite, smoothstep(0.86, 1.12, temp));

    // Balanced per-blade opacity so 3 crossed additive planes produce saturated orange/red envelopes with bright cores
    float edgeFade = smoothstep(0.0, 0.25, alpha);
    gl_FragColor = vec4(col * (0.52 + 0.22 * vIntensity), alpha * edgeFade * 0.44);
  }
`;

const POOL_FRAG = /* glsl */ `
  precision highp float;
  uniform float uTime;
  varying vec2 vUv;
  varying float vSeed;
  varying float vIntensity;

  void main() {
    float d = length((vUv - 0.5) * 2.0);
    float falloff = smoothstep(1.0, 0.0, d);
    falloff = pow(falloff, 2.1);
    float flicker = 0.82 + 0.18 * sin(uTime * 4.5 + vSeed * 25.0);
    vec3 col = mix(vec3(0.776, 0.157, 0.071), vec3(1.0, 0.46, 0.04), falloff * vIntensity);
    gl_FragColor = vec4(col, falloff * 0.42 * vIntensity * flicker);
  }
`;

const POOL_VERT = /* glsl */ `
  attribute float aSeed;
  attribute float aIntensity;
  varying vec2 vUv;
  varying float vSeed;
  varying float vIntensity;

  void main() {
    vUv = uv;
    vSeed = aSeed;
    vIntensity = aIntensity;
    gl_Position = projectionMatrix * modelViewMatrix * instanceMatrix * vec4(position, 1.0);
  }
`;

const EMBER_PARTICLE_VERT = /* glsl */ `
  attribute float aPhase;
  attribute float aSpeed;
  attribute float aSize;
  attribute vec3 aDrift;

  uniform float uTime;
  uniform float uPixelRatio;

  varying float vLife;
  varying float vPhase;

  void main() {
    float life = fract(aPhase + uTime * aSpeed);
    vLife = life;
    vPhase = aPhase;

    vec3 pos = position;
    pos.y += life * aDrift.y;
    pos.x += sin(life * 6.2831 + aPhase * 21.0) * 0.28 + aDrift.x * life;
    pos.z += cos(life * 5.1 + aPhase * 17.0) * 0.22 + aDrift.z * life;

    vec4 mvPos = modelViewMatrix * vec4(pos, 1.0);
    gl_Position = projectionMatrix * mvPos;
    float fadeScale = sin(life * 3.14159);
    gl_PointSize = clamp((aSize * uPixelRatio * 24.0) / max(1.0, -mvPos.z), 1.5, 11.0) * (0.45 + 0.55 * fadeScale);
  }
`;

const EMBER_PARTICLE_FRAG = /* glsl */ `
  precision highp float;
  varying float vLife;
  varying float vPhase;

  void main() {
    float d = length(gl_PointCoord - 0.5) * 2.0;
    if (d > 1.0) discard;
    float core = smoothstep(1.0, 0.0, d);
    float env = smoothstep(0.0, 0.14, vLife) * smoothstep(1.0, 0.55, vLife);
    vec3 col = mix(vec3(1.0, 0.396, 0.0), vec3(1.0, 0.94, 0.72), core * (1.0 - vLife * 0.5));
    gl_FragColor = vec4(col, core * env * 0.92);
  }
`;

const SMOKE_VERT = /* glsl */ `
  attribute float aPhase;
  attribute float aSpeed;
  attribute float aSize;
  attribute vec3 aDrift;

  uniform float uTime;
  uniform float uPixelRatio;

  varying float vLife;
  varying float vPhase;

  void main() {
    float life = fract(aPhase + uTime * aSpeed);
    vLife = life;
    vPhase = aPhase;

    vec3 pos = position;
    pos.y += life * aDrift.y;
    pos.x += life * aDrift.x + sin(life * 3.4 + aPhase * 15.0) * 0.24;
    pos.z += life * aDrift.z + cos(life * 2.9 + aPhase * 11.0) * 0.18;

    vec4 mvPos = modelViewMatrix * vec4(pos, 1.0);
    gl_Position = projectionMatrix * mvPos;
    float grow = 0.65 + life * 1.45;
    gl_PointSize = clamp((aSize * grow * uPixelRatio * 46.0) / max(1.0, -mvPos.z), 8.0, 72.0);
  }
`;

const SMOKE_FRAG = /* glsl */ `
  precision highp float;
  varying float vLife;
  varying float vPhase;

  void main() {
    vec2 p = (gl_PointCoord - 0.5) * 2.0;
    float d = length(p);
    if (d > 1.0) discard;
    float soft = pow(1.0 - d, 2.2);
    float env = smoothstep(0.0, 0.22, vLife) * smoothstep(1.0, 0.35, vLife);
    // Warm-lit volcanic soot near the flame fading into cool dark ash smoke
    vec3 warmSoot = vec3(0.36, 0.22, 0.16);
    vec3 coolAsh = vec3(0.18, 0.15, 0.14);
    vec3 col = mix(warmSoot, coolAsh, smoothstep(0.0, 0.65, vLife));
    gl_FragColor = vec4(col, soft * env * 0.22);
  }
`;

function updateHud(data: ContributionsPayload): void {
  const totalEl = document.getElementById('stat-total');
  const activeEl = document.getElementById('stat-active');
  const peakEl = document.getElementById('stat-peak');
  const streakDaysEl = document.getElementById('streak-days');
  const streakStatusEl = document.getElementById('streak-status');
  const streakStartEl = document.getElementById('streak-start');
  const streakTodayEl = document.getElementById('streak-today');
  const streakTodaySubEl = document.getElementById('streak-today-sub');

  const st = data.streak ?? {};
  const streakNum = parseInt(String(st.current_streak ?? '0').replace(/\D/g, ''), 10) || 0;
  const startLabel =
    data.streak_start_label ||
    st.current_start_label ||
    (st.current_range ? st.current_range.split(' - ')[0] : '') ||
    'Not active';
  const todayCount = data.today_count ?? 0;

  if (totalEl) totalEl.textContent = data.total_contributions || '0';
  if (activeEl) activeEl.textContent = String(data.active_days ?? 0);
  if (peakEl) peakEl.textContent = String(data.max_daily_count ?? 0);
  if (streakDaysEl) streakDaysEl.textContent = `${streakNum} ${streakNum === 1 ? 'day' : 'days'}`;
  if (streakStatusEl) streakStatusEl.textContent = streakNum > 0 ? 'Burning live' : 'Dormant';
  if (streakStartEl) streakStartEl.textContent = streakNum > 0 ? startLabel : 'Inactive';
  if (streakTodayEl) streakTodayEl.textContent = String(todayCount);
  if (streakTodaySubEl) streakTodaySubEl.textContent = todayCount === 1 ? 'commit' : 'commits';
}

async function initVolcanicFlame(): Promise<void> {
  const canvas = document.getElementById('flame-canvas') as HTMLCanvasElement | null;
  if (!canvas) return;

  const response = await fetch('./contributions.json');
  if (!response.ok) {
    throw new Error(`Failed to load contributions.json: ${response.status}`);
  }
  const data = (await response.json()) as ContributionsPayload;
  updateHud(data);

  const weeks = data.weeks;
  const numWeeks = weeks.length;
  const boardW = numWeeks * CELL_STEP;
  const boardD = BOARD_ROWS * CELL_STEP;

  const streakStartIso = data.streak_start_date || data.streak?.current_start_iso || '';
  const streakEndIso = data.streak?.current_end_iso || data.today_iso || '';
  const streakNum = parseInt(String(data.streak?.current_streak ?? '0').replace(/\D/g, ''), 10) || 0;

  // Build flat 371-day structured array with exact world positions
  const cells: DayCell[] = [];
  const heatBytes = new Uint8Array(numWeeks * BOARD_ROWS * 4);
  let peakCell: DayCell | null = null;

  for (let wi = 0; wi < numWeeks; wi++) {
    const wk = weeks[wi];
    for (let di = 0; di < BOARD_ROWS; di++) {
      const level = Math.max(0, Math.min(4, Number(wk.levels?.[di] ?? 0)));
      const count = Number(wk.counts?.[di] ?? (level === 0 ? 0 : level * 4));
      const date = wk.dates?.[di] || addDaysIso(wk.start, di);

      const wx = (wi - (numWeeks - 1) * 0.5) * CELL_STEP;
      const wz = (di - (BOARD_ROWS - 1) * 0.5) * CELL_STEP;
      const wy = terrainHeight(wx, wz) + level * 0.032;

      const inStreak =
        streakNum > 0 && Boolean(streakStartIso && streakEndIso && date >= streakStartIso && date <= streakEndIso && level > 0);

      const cell: DayCell = {
        index: cells.length,
        weekIdx: wi,
        dayIdx: di,
        date,
        weekday: WEEKDAYS[di],
        count,
        level,
        wx,
        wy,
        wz,
        inStreak,
      };
      cells.push(cell);

      if (!peakCell || cell.count > peakCell.count) {
        peakCell = cell;
      }

      const heatVal = Math.min(255, Math.round((level / 4) * 190 + Math.min(65, count * 1.4)));
      const texIdx = (di * numWeeks + wi) * 4;
      heatBytes[texIdx] = heatVal;
      heatBytes[texIdx + 1] = Math.round((level / 4) * 255);
      heatBytes[texIdx + 2] = inStreak ? 255 : 0;
      heatBytes[texIdx + 3] = 255;
    }
  }

  // Three.js Renderer, Scene & Camera
  const renderer = new THREE.WebGLRenderer({
    canvas,
    antialias: true,
    powerPreference: 'high-performance',
  });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  renderer.setSize(window.innerWidth, window.innerHeight);
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.12;
  renderer.setClearColor(0x090706, 1);

  const scene = new THREE.Scene();
  scene.background = new THREE.Color(0x090706);
  scene.fog = new THREE.FogExp2(0x090706, 0.017);

  const camera = new THREE.PerspectiveCamera(36, window.innerWidth / window.innerHeight, 0.2, 140);

  // Lighting: subtle cool ambient + warm volcanic rim lights
  const ambient = new THREE.AmbientLight(0x281a14, 1.35);
  scene.add(ambient);

  const hearthLight = new THREE.PointLight(0xff6500, 12, 34, 1.4);
  hearthLight.position.set(6.5, 4.2, 1.5);
  scene.add(hearthLight);

  const rimLight = new THREE.DirectionalLight(0xffb000, 0.55);
  rimLight.position.set(-10, 9, -8);
  scene.add(rimLight);

  // Heat DataTexture for lava cracks and ground firelight reflections
  const heatTex = new THREE.DataTexture(heatBytes, numWeeks, BOARD_ROWS, THREE.RGBAFormat);
  heatTex.minFilter = THREE.LinearFilter;
  heatTex.magFilter = THREE.LinearFilter;
  heatTex.wrapS = THREE.ClampToEdgeWrapping;
  heatTex.wrapT = THREE.ClampToEdgeWrapping;
  heatTex.needsUpdate = true;

  // 1. Displaced Volcanic Basalt Terrain
  const terrainW = boardW + 18;
  const terrainD = boardD + 16;
  const terrainGeo = new THREE.PlaneGeometry(terrainW, terrainD, 160, 56);
  terrainGeo.rotateX(-Math.PI / 2);
  const tPos = terrainGeo.attributes.position;
  for (let i = 0; i < tPos.count; i++) {
    const px = tPos.getX(i);
    const pz = tPos.getZ(i);
    const distFromBoardX = Math.max(0, Math.abs(px) - boardW * 0.52);
    const distFromBoardZ = Math.max(0, Math.abs(pz) - boardD * 0.55);
    const rimSwell = (distFromBoardX * 0.03 + distFromBoardZ * 0.04) * (0.4 + 0.6 * Math.sin(px * 0.35 + pz * 0.5));
    tPos.setY(i, terrainHeight(px, pz) + rimSwell * 0.35);
  }
  terrainGeo.computeVertexNormals();

  const terrainMat = new THREE.ShaderMaterial({
    vertexShader: TERRAIN_VERT,
    fragmentShader: TERRAIN_FRAG,
    uniforms: {
      uTime: { value: 0 },
      uHeatMap: { value: heatTex },
      uBoardSize: { value: new THREE.Vector2(boardW, boardD) },
    },
  });
  const terrainMesh = new THREE.Mesh(terrainGeo, terrainMat);
  scene.add(terrainMesh);

  // 2. 371 Volcanic Basalt Calendar Pedestal Tiles (InstancedMesh + Raycast Target)
  const tileGeo = new THREE.BoxGeometry(CELL_STEP * 0.84, 0.14, CELL_STEP * 0.84);
  const tileMat = new THREE.MeshStandardMaterial({
    color: 0xffffff,
    roughness: 0.86,
    metalness: 0.14,
  });
  const tileInst = new THREE.InstancedMesh(tileGeo, tileMat, cells.length);
  const dummy = new THREE.Object3D();
  const tileColor = new THREE.Color();

  for (let i = 0; i < cells.length; i++) {
    const c = cells[i];
    dummy.position.set(c.wx, c.wy - 0.04, c.wz);
    dummy.rotation.set(0, 0, 0);
    dummy.scale.set(1, 1 + c.level * 0.12, 1);
    dummy.updateMatrix();
    tileInst.setMatrixAt(i, dummy.matrix);

    if (c.level === 0) {
      const shade = 0.85 + hash01(i * 19) * 0.22;
      tileColor.setRGB(0.095 * shade, 0.072 * shade, 0.062 * shade);
    } else if (c.level === 1) {
      tileColor.setHex(0x28150e);
    } else if (c.level === 2) {
      tileColor.setHex(0x3a190d);
    } else if (c.level === 3) {
      tileColor.setHex(0x4d1f0d);
    } else {
      tileColor.setHex(0x66270e);
    }
    if (c.inStreak) {
      tileColor.lerp(new THREE.Color(0xb85814), 0.35);
    }
    tileInst.setColorAt(i, tileColor);
  }
  tileInst.instanceMatrix.needsUpdate = true;
  if (tileInst.instanceColor) tileInst.instanceColor.needsUpdate = true;
  scene.add(tileInst);

  // Hover highlight ring on terrain
  const hoverRingGeo = new THREE.RingGeometry(CELL_STEP * 0.36, CELL_STEP * 0.48, 24);
  hoverRingGeo.rotateX(-Math.PI / 2);
  const hoverRingMat = new THREE.MeshBasicMaterial({
    color: 0xffb000,
    transparent: true,
    opacity: 0.92,
    depthWrite: false,
  });
  const hoverRing = new THREE.Mesh(hoverRingGeo, hoverRingMat);
  hoverRing.visible = false;
  scene.add(hoverRing);

  // 3. Level 1 Small Glowing Volcanic Embers (InstancedMesh)
  const l1Cells = cells.filter((c) => c.level === 1);
  const emberCoords: { x: number; y: number; z: number; sx: number; sy: number; sz: number; col: number }[] = [];
  for (const c of l1Cells) {
    const nuggets = 3 + (c.count % 2);
    for (let k = 0; k < nuggets; k++) {
      const s = c.index * 41 + k * 17;
      emberCoords.push({
        x: c.wx + (hash01(s + 1) - 0.5) * CELL_STEP * 0.56,
        y: c.wy + 0.055,
        z: c.wz + (hash01(s + 2) - 0.5) * CELL_STEP * 0.56,
        sx: 0.055 + hash01(s + 3) * 0.055,
        sy: 0.032 + hash01(s + 4) * 0.032,
        sz: 0.055 + hash01(s + 5) * 0.055,
        col: k === 0 ? 0xffb000 : k === 1 ? 0xff6500 : 0xc62812,
      });
    }
  }
  if (emberCoords.length > 0) {
    const embGeo = new THREE.DodecahedronGeometry(1, 0);
    const embMat = new THREE.MeshBasicMaterial({ color: 0xffffff });
    const embInst = new THREE.InstancedMesh(embGeo, embMat, emberCoords.length);
    const ec = new THREE.Color();
    for (let i = 0; i < emberCoords.length; i++) {
      const e = emberCoords[i];
      dummy.position.set(e.x, e.y, e.z);
      dummy.rotation.set(hash01(i * 7) * 3.1, hash01(i * 11) * 3.1, 0);
      dummy.scale.set(e.sx, e.sy, e.sz);
      dummy.updateMatrix();
      embInst.setMatrixAt(i, dummy.matrix);
      ec.setHex(e.col);
      embInst.setColorAt(i, ec);
    }
    embInst.instanceMatrix.needsUpdate = true;
    if (embInst.instanceColor) embInst.instanceColor.needsUpdate = true;
    scene.add(embInst);
  }

  // 4. Levels 2, 3, 4 Realistic Procedural 3D Volumetric Flames (InstancedMesh + Custom GLSL Fire Shader)
  const flameCells = cells.filter((c) => c.level >= 2);
  const flameGeo = createCrossedFlameGeometry();
  const flameSeeds = new Float32Array(flameCells.length);
  const flameIntensities = new Float32Array(flameCells.length);
  const flameLeans = new Float32Array(flameCells.length);

  const flameMat = new THREE.ShaderMaterial({
    vertexShader: FLAME_VERT,
    fragmentShader: FLAME_FRAG,
    uniforms: {
      uTime: { value: 0 },
    },
    transparent: true,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
    side: THREE.DoubleSide,
  });

  const flameInst = new THREE.InstancedMesh(flameGeo, flameMat, Math.max(1, flameCells.length));
  for (let i = 0; i < flameCells.length; i++) {
    const c = flameCells[i];
    const seed = hash01(c.index * 97 + c.count * 31);
    let height = 0.9;
    let width = 0.62;
    let intensity = 0.45;

    if (c.level === 2) {
      const t = Math.min(1, Math.max(0, (c.count - 4) / 8));
      height = 0.80 + t * 0.50 + (hash01(c.index * 13) - 0.5) * 0.18;
      width = 0.54 + t * 0.16;
      intensity = 0.42 + t * 0.18;
    } else if (c.level === 3) {
      const t = Math.min(1, Math.max(0, (c.count - 13) / 16));
      height = 1.48 + t * 0.78 + (hash01(c.index * 17) - 0.5) * 0.24;
      width = 0.74 + t * 0.22;
      intensity = 0.66 + t * 0.16;
    } else {
      const t = Math.min(1, Math.max(0, (c.count - 30) / 40));
      height = 2.40 + t * 1.25 + (hash01(c.index * 23) - 0.5) * 0.28;
      width = 1.02 + t * 0.30;
      intensity = 0.86 + t * 0.14;
    }

    dummy.position.set(c.wx, c.wy + 0.03, c.wz);
    dummy.rotation.set(0, seed * Math.PI * 2, 0);
    dummy.scale.set(width, height, width);
    dummy.updateMatrix();
    flameInst.setMatrixAt(i, dummy.matrix);

    flameSeeds[i] = seed;
    flameIntensities[i] = intensity;
    flameLeans[i] = (hash01(c.index * 53) - 0.44) * 0.9;
  }
  flameGeo.setAttribute('aSeed', new THREE.InstancedBufferAttribute(flameSeeds, 1));
  flameGeo.setAttribute('aIntensity', new THREE.InstancedBufferAttribute(flameIntensities, 1));
  flameGeo.setAttribute('aLean', new THREE.InstancedBufferAttribute(flameLeans, 1));
  flameInst.instanceMatrix.needsUpdate = true;
  if (flameCells.length > 0) scene.add(flameInst);

  // 5. Ground Firelight Illumination Pools under L1-L4 active days
  const litCells = cells.filter((c) => c.level >= 1);
  const poolGeo = new THREE.PlaneGeometry(1, 1);
  poolGeo.rotateX(-Math.PI / 2);
  const poolSeeds = new Float32Array(litCells.length);
  const poolInt = new Float32Array(litCells.length);
  const poolMat = new THREE.ShaderMaterial({
    vertexShader: POOL_VERT,
    fragmentShader: POOL_FRAG,
    uniforms: { uTime: { value: 0 } },
    transparent: true,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
  });
  const poolInst = new THREE.InstancedMesh(poolGeo, poolMat, Math.max(1, litCells.length));
  for (let i = 0; i < litCells.length; i++) {
    const c = litCells[i];
    const rad = c.level === 1 ? 0.82 : c.level === 2 ? 1.45 : c.level === 3 ? 2.15 : 3.0;
    dummy.position.set(c.wx, c.wy + 0.055, c.wz);
    dummy.rotation.set(0, 0, 0);
    dummy.scale.set(rad, 1, rad);
    dummy.updateMatrix();
    poolInst.setMatrixAt(i, dummy.matrix);
    poolSeeds[i] = hash01(c.index * 29);
    poolInt[i] = c.level === 1 ? 0.36 : c.level === 2 ? 0.56 : c.level === 3 ? 0.82 : 1.0;
  }
  poolGeo.setAttribute('aSeed', new THREE.InstancedBufferAttribute(poolSeeds, 1));
  poolGeo.setAttribute('aIntensity', new THREE.InstancedBufferAttribute(poolInt, 1));
  poolInst.instanceMatrix.needsUpdate = true;
  if (litCells.length > 0) scene.add(poolInst);

  // 6. GPU Particle System: Floating Embers & Sparks (controlled count)
  const sparkSource = cells.filter((c) => c.level >= 2);
  const sparkCount = Math.min(240, sparkSource.length * 3);
  const spPos = new Float32Array(sparkCount * 3);
  const spPhase = new Float32Array(sparkCount);
  const spSpeed = new Float32Array(sparkCount);
  const spSize = new Float32Array(sparkCount);
  const spDrift = new Float32Array(sparkCount * 3);

  for (let i = 0; i < sparkCount; i++) {
    const src = sparkSource[i % Math.max(1, sparkSource.length)];
    const s = i * 71 + 19;
    spPos[i * 3] = src.wx + (hash01(s + 1) - 0.5) * 0.45;
    spPos[i * 3 + 1] = src.wy + 0.25 + hash01(s + 2) * 0.5;
    spPos[i * 3 + 2] = src.wz + (hash01(s + 3) - 0.5) * 0.45;
    spPhase[i] = hash01(s + 4);
    spSpeed[i] = 0.14 + hash01(s + 5) * 0.18 + (src.level >= 4 ? 0.08 : 0);
    spSize[i] = 1.6 + hash01(s + 6) * 2.2 + (src.level >= 4 ? 0.8 : 0);
    spDrift[i * 3] = (hash01(s + 7) - 0.35) * 1.1;
    spDrift[i * 3 + 1] = 2.6 + src.level * 0.85 + hash01(s + 8) * 1.6;
    spDrift[i * 3 + 2] = (hash01(s + 9) - 0.5) * 0.8;
  }

  const emberGeo = new THREE.BufferGeometry();
  emberGeo.setAttribute('position', new THREE.BufferAttribute(spPos, 3));
  emberGeo.setAttribute('aPhase', new THREE.BufferAttribute(spPhase, 1));
  emberGeo.setAttribute('aSpeed', new THREE.BufferAttribute(spSpeed, 1));
  emberGeo.setAttribute('aSize', new THREE.BufferAttribute(spSize, 1));
  emberGeo.setAttribute('aDrift', new THREE.BufferAttribute(spDrift, 3));
  const emberMat = new THREE.ShaderMaterial({
    vertexShader: EMBER_PARTICLE_VERT,
    fragmentShader: EMBER_PARTICLE_FRAG,
    uniforms: {
      uTime: { value: 0 },
      uPixelRatio: { value: Math.min(window.devicePixelRatio || 1, 2) },
    },
    transparent: true,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
  });
  if (sparkCount > 0) {
    scene.add(new THREE.Points(emberGeo, emberMat));
  }

  // 7. GPU Particle System: Thin Rising Smoke Plumes above L3/L4 flames
  const smokeSource = cells.filter((c) => c.level >= 3);
  const smokeCount = Math.min(110, smokeSource.length * 3);
  const smPos = new Float32Array(smokeCount * 3);
  const smPhase = new Float32Array(smokeCount);
  const smSpeed = new Float32Array(smokeCount);
  const smSize = new Float32Array(smokeCount);
  const smDrift = new Float32Array(smokeCount * 3);

  for (let i = 0; i < smokeCount; i++) {
    const src = smokeSource[i % Math.max(1, smokeSource.length)];
    const s = i * 89 + 41;
    smPos[i * 3] = src.wx + (hash01(s + 1) - 0.5) * 0.4;
    smPos[i * 3 + 1] = src.wy + (src.level === 4 ? 1.85 : 1.15);
    smPos[i * 3 + 2] = src.wz + (hash01(s + 2) - 0.5) * 0.4;
    smPhase[i] = hash01(s + 3);
    smSpeed[i] = 0.08 + hash01(s + 4) * 0.07;
    smSize[i] = 3.2 + hash01(s + 5) * 2.6 + (src.level === 4 ? 1.0 : 0);
    smDrift[i * 3] = 0.65 + hash01(s + 6) * 0.8;
    smDrift[i * 3 + 1] = 3.2 + hash01(s + 7) * 2.2;
    smDrift[i * 3 + 2] = (hash01(s + 8) - 0.5) * 0.7;
  }

  const smokeGeo = new THREE.BufferGeometry();
  smokeGeo.setAttribute('position', new THREE.BufferAttribute(smPos, 3));
  smokeGeo.setAttribute('aPhase', new THREE.BufferAttribute(smPhase, 1));
  smokeGeo.setAttribute('aSpeed', new THREE.BufferAttribute(smSpeed, 1));
  smokeGeo.setAttribute('aSize', new THREE.BufferAttribute(smSize, 1));
  smokeGeo.setAttribute('aDrift', new THREE.BufferAttribute(smDrift, 3));
  const smokeMat = new THREE.ShaderMaterial({
    vertexShader: SMOKE_VERT,
    fragmentShader: SMOKE_FRAG,
    uniforms: {
      uTime: { value: 0 },
      uPixelRatio: { value: Math.min(window.devicePixelRatio || 1, 2) },
    },
    transparent: true,
    depthWrite: false,
  });
  if (smokeCount > 0) {
    scene.add(new THREE.Points(smokeGeo, smokeMat));
  }

  // 8. 3D Calendar Month & Weekday Labels anchored cleanly around the volcanic plateau
  let lastMonth = -1;
  let lastLabelX = -999;
  for (let wi = 0; wi < numWeeks; wi++) {
    const monthIdx = parseInt(weeks[wi].start.slice(5, 7), 10) - 1;
    if (wi === 0 && numWeeks > 1) {
      const nextMonth = parseInt(weeks[1].start.slice(5, 7), 10) - 1;
      if (nextMonth !== monthIdx) continue;
    }
    if (monthIdx !== lastMonth) {
      const wx = (wi - (numWeeks - 1) * 0.5) * CELL_STEP;
      if (wx - lastLabelX >= 1.5) {
        const sprite = createLabelSprite(MONTHS_SHORT[monthIdx] || '', '#A69085', 34);
        sprite.scale.set(1.35, 0.54, 1);
        sprite.position.set(wx + 0.3, terrainHeight(wx, boardD * 0.5 + 0.82) + 0.2, boardD * 0.5 + 0.82);
        scene.add(sprite);
        lastLabelX = wx;
      }
      lastMonth = monthIdx;
    }
  }

  for (const di of [0, 2, 4, 6]) {
    const wz = (di - (BOARD_ROWS - 1) * 0.5) * CELL_STEP;
    const wx = -boardW * 0.5 - 1.15;
    const sprite = createLabelSprite(WEEKDAYS_SHORT[di], '#8A756A', 32);
    sprite.scale.set(1.15, 0.46, 1);
    sprite.position.set(wx, terrainHeight(wx, wz) + 0.18, wz);
    scene.add(sprite);
  }

  // Camera Orbit & Smooth Parallax State (frames full 53-week landscape cleanly)
  const isMobileInit = window.innerWidth < 760;
  const defaultOrbit = {
    yaw: 0.0,
    pitch: isMobileInit ? 0.62 : 0.47,
    dist: isMobileInit ? 46.0 : 37.5,
    targetX: isMobileInit ? 4.2 : -0.2,
    targetZ: 0.25,
  };
  const orbit = { ...defaultOrbit };
  const targetOrbit = { ...defaultOrbit };

  const pointer = new THREE.Vector2(-10, -10);
  const pointerScreen = { x: 0, y: 0 };
  let isDragging = false;
  let dragStart = { x: 0, y: 0 };
  let pointerMoved = false;

  const raycaster = new THREE.Raycaster();
  const tooltipEl = document.getElementById('day-tooltip');
  const ttWeekdayEl = document.getElementById('tt-weekday');
  const ttDateEl = document.getElementById('tt-date');
  const ttCountEl = document.getElementById('tt-count');
  const ttDotEl = document.getElementById('tt-dot');
  const ttLevelEl = document.getElementById('tt-level');

  let hoveredIdx = -1;

  function showTooltip(cell: DayCell, sx: number, sy: number): void {
    if (!tooltipEl) return;
    if (ttWeekdayEl) ttWeekdayEl.textContent = cell.weekday;
    if (ttDateEl) ttDateEl.textContent = cell.date;
    if (ttCountEl) {
      ttCountEl.textContent = `${cell.count} ${cell.count === 1 ? 'contribution' : 'contributions'}`;
    }
    const meta = LEVEL_META[cell.level] ?? LEVEL_META[0];
    if (ttLevelEl) ttLevelEl.textContent = meta.name;
    if (ttDotEl) {
      ttDotEl.style.background = meta.color;
      ttDotEl.style.boxShadow = cell.level > 0 ? `0 0 10px ${meta.color}` : 'none';
    }

    const pad = 16;
    const tipW = 224;
    const tipH = 98;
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

  function updateHoverFromPointer(): void {
    if (isDragging) return;
    raycaster.setFromCamera(pointer, camera);
    let cell: DayCell | null = null;

    // Check basalt tiles first, then fall back to hovering any flame volume directly
    const tileHits = raycaster.intersectObject(tileInst, false);
    if (tileHits.length > 0 && tileHits[0].instanceId !== undefined) {
      cell = cells[tileHits[0].instanceId] ?? null;
    } else if (flameCells.length > 0) {
      const flameHits = raycaster.intersectObject(flameInst, false);
      if (flameHits.length > 0 && flameHits[0].instanceId !== undefined) {
        cell = flameCells[flameHits[0].instanceId] ?? null;
      }
    }

    if (cell) {
      hoveredIdx = cell.index;
      hoverRing.visible = true;
      hoverRing.position.set(cell.wx, cell.wy + 0.08, cell.wz);
      canvas!.classList.add('is-hovering');
      showTooltip(cell, pointerScreen.x, pointerScreen.y);
      return;
    }
    if (hoveredIdx !== -1) {
      hoveredIdx = -1;
      hoverRing.visible = false;
      canvas!.classList.remove('is-hovering');
      hideTooltip();
    }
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
      targetOrbit.yaw = Math.max(-0.85, Math.min(0.85, targetOrbit.yaw - dx * 0.0045));
      targetOrbit.pitch = Math.max(0.22, Math.min(1.18, targetOrbit.pitch + dy * 0.004));
      hideTooltip();
      hoverRing.visible = false;
    } else {
      updateHoverFromPointer();
    }
  });

  window.addEventListener('pointerup', () => {
    if (isDragging) {
      isDragging = false;
      canvas.classList.remove('is-dragging');
      if (!pointerMoved) {
        updateHoverFromPointer();
      }
    }
  });

  canvas.addEventListener(
    'wheel',
    (e) => {
      e.preventDefault();
      targetOrbit.dist = Math.max(11.5, Math.min(42, targetOrbit.dist + e.deltaY * 0.015));
    },
    { passive: false },
  );

  const resetBtn = document.getElementById('reset-view');
  resetBtn?.addEventListener('click', () => {
    const mob = window.innerWidth < 760;
    targetOrbit.yaw = 0.0;
    targetOrbit.pitch = mob ? 0.62 : 0.47;
    targetOrbit.dist = mob ? 46.0 : 37.5;
    targetOrbit.targetX = mob ? 4.2 : -0.2;
  });

  window.addEventListener('resize', () => {
    camera.aspect = window.innerWidth / window.innerHeight;
    camera.updateProjectionMatrix();
    renderer.setSize(window.innerWidth, window.innerHeight);
    const pr = Math.min(window.devicePixelRatio || 1, 2);
    renderer.setPixelRatio(pr);
    emberMat.uniforms.uPixelRatio.value = pr;
    smokeMat.uniforms.uPixelRatio.value = pr;
  });

  const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const clock = new THREE.Clock();

  function updateCamera(): void {
    orbit.yaw += (targetOrbit.yaw - orbit.yaw) * 0.09;
    orbit.pitch += (targetOrbit.pitch - orbit.pitch) * 0.09;
    orbit.dist += (targetOrbit.dist - orbit.dist) * 0.09;

    const parallaxX = isDragging ? 0 : Math.max(-1, Math.min(1, pointer.x)) * 0.16;
    const parallaxY = isDragging ? 0 : Math.max(-1, Math.min(1, pointer.y)) * 0.08;

    const rHoriz = Math.cos(orbit.pitch) * orbit.dist;
    camera.position.set(
      orbit.targetX + Math.sin(orbit.yaw) * rHoriz + parallaxX,
      Math.sin(orbit.pitch) * orbit.dist + parallaxY,
      orbit.targetZ + Math.cos(orbit.yaw) * rHoriz,
    );
    camera.lookAt(orbit.targetX, 0.35, orbit.targetZ);
  }

  // Initialize camera immediately so first frame and debug projection are exact
  updateCamera();
  camera.updateMatrixWorld();

  window.__FLAME_STAGE__ = {
    ready: true,
    totalCells: cells.length,
    activeDays: data.active_days,
    getPeakCellScreenPos: () => {
      if (!peakCell) return null;
      const v = new THREE.Vector3(peakCell.wx, peakCell.wy, peakCell.wz);
      v.project(camera);
      return {
        x: ((v.x + 1) * 0.5) * window.innerWidth,
        y: ((-v.y + 1) * 0.5) * window.innerHeight,
        date: peakCell.date,
        count: peakCell.count,
        level: peakCell.level,
      };
    },
  };

  function animate(): void {
    requestAnimationFrame(animate);
    const dt = reducedMotion ? 0 : clock.getDelta();
    const t = reducedMotion ? 1.2 : terrainMat.uniforms.uTime.value + dt;

    terrainMat.uniforms.uTime.value = t;
    flameMat.uniforms.uTime.value = t;
    poolMat.uniforms.uTime.value = t;
    emberMat.uniforms.uTime.value = t;
    smokeMat.uniforms.uTime.value = t;

    hearthLight.intensity = 11.2 + Math.sin(t * 5.1) * 1.4 + Math.cos(t * 3.3) * 0.8;

    updateCamera();
    renderer.render(scene, camera);
  }

  animate();
}

initVolcanicFlame().catch((err) => {
  console.error('Failed to initialize 3D Contribution Flame:', err);
});
