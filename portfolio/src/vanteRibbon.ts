import * as THREE from 'three';
import { ScrollTrigger } from 'gsap/ScrollTrigger';

export interface RibbonCardSpec {
  id: string;
  title: string;
  subtitle: string;
  stack: string;
  href: string;
  imageSrc?: string;
  plate?: {
    eyebrow: string;
    heading: string;
    detail: string;
    metrics: [string, string, string];
  };
}

export const RIBBON_WORK: RibbonCardSpec[] = [
  {
    id: 'devlens',
    title: 'DevLens AI',
    subtitle: 'GitHub intelligence & roadmaps',
    stack: 'Next.js 15 · Gemini API',
    href: 'https://devlens-git.vercel.app',
    imageSrc: './images/screens/devlens/screen-home-desktop.webp',
  },
  {
    id: 'buildmate',
    title: 'BuildMate',
    subtitle: 'Escrow academic project delivery',
    stack: 'TypeScript · Razorpay HMAC',
    href: 'https://nbuildmate.vercel.app',
    imageSrc: './images/screens/buildmate/screen-home-desktop.png',
  },
  {
    id: 'learnova',
    title: 'Learnova AI',
    subtitle: 'Interactive concept mastery graphs',
    stack: 'Python · Adaptive AI',
    href: 'https://learnova-ai-omega.vercel.app',
    imageSrc: './images/screens/learnova/screen-home-desktop.webp',
  },
  {
    id: 'batsense',
    title: 'BATsense',
    subtitle: 'Gyroscope smartphone cricket',
    stack: 'JavaScript · DeviceMotion',
    href: 'https://bat-sense-two.vercel.app',
    imageSrc: './images/screens/batsense/screen-home-desktop.webp',
  },
  {
    id: 'velvetcycle',
    title: 'VelvetCycle',
    subtitle: 'Privacy-first native Android tracker',
    stack: 'Kotlin · Biometric Vault',
    href: 'https://github.com/N-AVTEJ/VelvetCycle_tracker_app',
    plate: {
      eyebrow: '05 / KOTLIN NATIVE ANDROID',
      heading: 'VelvetCycle',
      detail: 'Calculator-disguise PIN gate, encrypted local storage, English / Hindi / Telugu.',
      metrics: ['Offline-first storage', 'Biometric + PIN lock', 'Zero ad trackers'],
    },
  },
  {
    id: 'autodoc',
    title: 'AutoDoc AI',
    subtitle: 'Automated doc-drift detection',
    stack: 'Multi-LLM · Vercel KV',
    href: 'https://github.com/N-AVTEJ/AutoDoc-ai-ForDevlopers',
    plate: {
      eyebrow: '06 / MULTI-LLM TOOLING',
      heading: 'AutoDoc AI',
      detail: 'Flags stale documentation automatically whenever source files change.',
      metrics: ['Gemini + Claude + OpenAI', 'Vercel KV caching', 'Git diff analysis'],
    },
  },
  // Cards 7 & 8 ride the 3D ribbon spiral for full strip continuity (first 6 settle in 3x2 grid)
  {
    id: 'buildmate-mobile',
    title: 'BuildMate Mobile',
    subtitle: 'Responsive 390 x 844 checkout flow',
    stack: 'Mobile PWA · RBAC',
    href: 'https://nbuildmate.vercel.app',
    imageSrc: './images/screens/buildmate/screen-home-phone.png',
  },
  {
    id: 'apex-speedo',
    title: 'Apex Moto Speedo',
    subtitle: 'Kalman-filtered GPS speedometer',
    stack: 'PWA · Geolocation API',
    href: 'https://speedmetergps.vercel.app',
    plate: {
      eyebrow: '08 / SIGNAL PROCESSING PWA',
      heading: 'Apex Moto Speedo',
      detail: '1D Kalman velocity smoothing, GPS jump rejection, and dropout watchdog.',
      metrics: ['Kalman velocity filter', 'Jump rejection gate', 'Superbike TFT UI'],
    },
  },
];

const clamp = (x: number, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const mix = (a: number, b: number, t: number) => a + (b - a) * t;
const ease = (t: number) => t * t * (3 - 2 * t);
const out = (t: number) => 1 - (1 - t) ** 3;
const span = (p: number, a: number, b: number) => clamp((p - a) / (b - a));

/** Generates a sharp 1440x900 dark editorial architectural texture for non-web/CLI projects */
function createSpecPlateTexture(spec: RibbonCardSpec): THREE.CanvasTexture {
  const w = 1440;
  const h = 900;
  const c = document.createElement('canvas');
  c.width = w;
  c.height = h;
  const ctx = c.getContext('2d')!;

  // Obsidian studio base with subtle blueprint grid
  ctx.fillStyle = '#111215';
  ctx.fillRect(0, 0, w, h);

  ctx.strokeStyle = 'rgba(244, 241, 234, 0.055)';
  ctx.lineWidth = 1;
  for (let x = 72; x < w; x += 72) {
    ctx.beginPath();
    ctx.moveTo(x, 0);
    ctx.lineTo(x, h);
    ctx.stroke();
  }
  for (let y = 72; y < h; y += 72) {
    ctx.beginPath();
    ctx.moveTo(0, y);
    ctx.lineTo(w, y);
    ctx.stroke();
  }

  // Subtle warm top-right editorial accent glow
  const grad = ctx.createRadialGradient(w * 0.85, h * 0.15, 20, w * 0.85, h * 0.15, 620);
  grad.addColorStop(0, 'rgba(232, 125, 53, 0.18)');
  grad.addColorStop(1, 'rgba(232, 125, 53, 0)');
  ctx.fillStyle = grad;
  ctx.fillRect(0, 0, w, h);

  // Outer architectural frame + orange corner marks
  ctx.strokeStyle = 'rgba(244, 241, 234, 0.16)';
  ctx.strokeRect(48, 48, w - 96, h - 96);

  ctx.strokeStyle = '#e87d35';
  ctx.lineWidth = 3;
  const m = 34;
  ctx.beginPath();
  ctx.moveTo(48, 48 + m); ctx.lineTo(48, 48); ctx.lineTo(48 + m, 48);
  ctx.moveTo(w - 48 - m, 48); ctx.lineTo(w - 48, 48); ctx.lineTo(w - 48, 48 + m);
  ctx.moveTo(48, h - 48 - m); ctx.lineTo(48, h - 48); ctx.lineTo(48 + m, h - 48);
  ctx.moveTo(w - 48 - m, h - 48); ctx.lineTo(w - 48, h - 48); ctx.lineTo(w - 48, h - 48 - m);
  ctx.stroke();

  const p = spec.plate!;
  ctx.fillStyle = '#e87d35';
  ctx.font = '500 24px "IBM Plex Mono", monospace';
  ctx.fillText(p.eyebrow, 108, 152);

  ctx.fillStyle = '#f4f1ea';
  ctx.font = '500 108px "Inter Tight", system-ui, sans-serif';
  ctx.fillText(p.heading, 104, 310);

  // Hairline rule under heading
  ctx.strokeStyle = 'rgba(244, 241, 234, 0.22)';
  ctx.lineWidth = 2;
  ctx.beginPath();
  ctx.moveTo(108, 362);
  ctx.lineTo(w - 108, 362);
  ctx.stroke();

  // Wrapped description
  ctx.fillStyle = 'rgba(244, 241, 234, 0.78)';
  ctx.font = '400 36px "Inter Tight", system-ui, sans-serif';
  const words = p.detail.split(' ');
  let line = '';
  let y = 444;
  for (const word of words) {
    const test = line ? `${line} ${word}` : word;
    if (ctx.measureText(test).width > w - 240) {
      ctx.fillText(line, 108, y);
      line = word;
      y += 52;
    } else {
      line = test;
    }
  }
  if (line) ctx.fillText(line, 108, y);

  // Three bottom architecture spec cells
  const cellY = 665;
  const cellW = (w - 216 - 48) / 3;
  p.metrics.forEach((label, idx) => {
    const x = 108 + idx * (cellW + 24);
    ctx.fillStyle = 'rgba(244, 241, 234, 0.045)';
    ctx.fillRect(x, cellY, cellW, 128);
    ctx.strokeStyle = 'rgba(244, 241, 234, 0.14)';
    ctx.lineWidth = 1.5;
    ctx.strokeRect(x, cellY, cellW, 128);
    ctx.fillStyle = '#e87d35';
    ctx.fillRect(x, cellY, 36, 3);
    ctx.fillStyle = '#f4f1ea';
    ctx.font = '500 26px "IBM Plex Mono", monospace';
    ctx.fillText(label, x + 28, cellY + 76);
  });

  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.NoColorSpace;
  tex.minFilter = THREE.LinearMipmapLinearFilter;
  tex.magFilter = THREE.LinearFilter;
  tex.needsUpdate = true;
  return tex;
}

export interface VanteRibbonHandle {
  jumpToProgress: (p: number) => void;
  destroy: () => void;
}

/**
 * MotionSites Vante ("Craft in Motion") 3D Curved Scroll Ribbon Hero.
 * Exact centripetal CatmullRomCurve3 rail + double-sided analytic rounded-rect ShaderMaterial,
 * driven by GSAP ScrollTrigger + Lenis and populated with Navtej's real live-app captures.
 */
export function mountVanteRibbon(
  scrollToY: (y: number) => void,
): VanteRibbonHandle | null {
  const track = document.getElementById('track');
  const stage = document.getElementById('stage');
  const canvas = document.getElementById('gl') as HTMLCanvasElement | null;
  const l1 = document.getElementById('l1');
  const l2 = document.getElementById('l2');
  const cap = document.getElementById('cap');
  const rule = document.getElementById('rule');
  const nameEl = document.getElementById('name');
  const introIds = ['hint', 'pager', 'cross', 'glow'];

  if (!track || !stage || !canvas || !l1 || !l2 || !cap || !rule || !nameEl) {
    return null;
  }

  const probe = document.createElement('canvas');
  const gl = probe.getContext('webgl2') || probe.getContext('webgl');
  if (!gl) {
    return null;
  }

  document.documentElement.classList.add('has-ribbon');

  const renderer = new THREE.WebGLRenderer({
    canvas,
    antialias: true,
    alpha: true,
    powerPreference: 'high-performance',
  });
  renderer.setClearColor(0x000000, 0);
  renderer.outputColorSpace = THREE.LinearSRGBColorSpace;

  const scene = new THREE.Scene();
  const FOV = 35;
  const camera = new THREE.PerspectiveCamera(FOV, 1, 0.1, 100);

  /* ---------- Vante centripetal CatmullRomCurve3 ribbon rail ---------- */
  let pathL = 1;
  const SAMPLES = 1200;
  const pathP: THREE.Vector3[] = [];
  const pathT: THREE.Vector3[] = [];
  const PH0 = -1.5;
  const PH1 = Math.PI * 2 + 1.35;

  function buildPath() {
    const pts: THREE.Vector3[] = [];
    for (let i = 0; i <= 160; i++) {
      const t = i / 160;
      const ph = mix(PH0, PH1, t);
      const cs = Math.cos(ph);
      const u = 2 * t - 1;
      const depth = cs > 0 ? 7.6 + 16.4 * cs ** 0.9 : 7.6 + 2.2 * cs;
      const edge = 0.84 + 0.5 * span(0.14 - t, 0, 0.14) + 0.8 * span(t, 0.84, 1);
      pts.push(
        new THREE.Vector3(
          edge * Math.sin(ph) * depth * 0.561,
          0.5 * Math.sign(u) * Math.abs(u) ** 1.4 * depth * 0.63,
          -depth,
        ),
      );
    }
    const curve = new THREE.CatmullRomCurve3(pts, false, 'centripetal');
    curve.arcLengthDivisions = 1500;
    pathL = curve.getLength();
    pathP.length = 0;
    pathT.length = 0;
    for (let i = 0; i <= SAMPLES; i++) {
      const u = i / SAMPLES;
      pathP.push(curve.getPointAt(u));
      pathT.push(curve.getTangentAt(u));
    }
  }

  const at = (s: number, op: THREE.Vector3, ot: THREE.Vector3) => {
    const f = clamp(s / pathL) * SAMPLES;
    const i = Math.min(SAMPLES - 1, Math.floor(f));
    const k = f - i;
    op.lerpVectors(pathP[i], pathP[i + 1], k);
    ot.lerpVectors(pathT[i], pathT[i + 1], k).normalize();
  };

  /* ---------- Cards with Vante analytic rounded-rect double-sided shader ---------- */
  const CARD_W = 2.1;
  const CARD_H = 1.32;
  const GAP = 0.03;
  const STEP = CARD_W + GAP;
  const NX = 28;
  const NY = 3;

  const vs = `
    varying vec2 vUv;
    void main() {
      vUv = uv;
      gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
    }
  `;

  const fs = `
    uniform sampler2D map;
    uniform vec2 cover;
    uniform float aspect, ready, radius, hover;
    varying vec2 vUv;
    void main() {
      vec2 q = (abs(vUv - 0.5) - 0.5) * vec2(aspect, 1.0) + radius;
      float d = length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - radius;
      float px = fwidth(d);
      float a = 1.0 - smoothstep(-px, px, d);
      if (a < 0.01) discard;
      vec2 uv = vUv;
      if (!gl_FrontFacing) uv.x = 1.0 - uv.x;
      vec2 sampleUv = (uv - 0.5) * cover + 0.5;
      vec3 c = mix(vec3(0.075), texture2D(map, sampleUv).rgb, ready);
      float edge = smoothstep(-0.012 - px, -0.012, d);
      vec3 edgeCol = mix(vec3(0.96, 0.94, 0.92), vec3(0.91, 0.49, 0.21), hover);
      gl_FragColor = vec4(mix(c, edgeCol, edge * mix(0.14, 0.55, hover)), a);
    }
  `;

  interface CardNode {
    i: number;
    spec: RibbonCardSpec;
    tex: THREE.Texture;
    geo: THREE.PlaneGeometry;
    mat: THREE.ShaderMaterial;
    mesh: THREE.Mesh;
    rect: { x: number; y: number; w: number; h: number; vw: number; vh: number; c: number; r: number } | null;
  }

  const loader = new THREE.TextureLoader();
  const maxAniso = Math.min(renderer.capabilities.getMaxAnisotropy(), 8);

  const cards: CardNode[] = RIBBON_WORK.map((spec, i) => {
    const geo = new THREE.PlaneGeometry(1, 1, NX, NY);
    let tex: THREE.Texture;
    let initialReady = 0;
    const coverVec = new THREE.Vector2(1, 1);

    if (spec.imageSrc) {
      tex = loader.load(spec.imageSrc, (loaded) => {
        loaded.colorSpace = THREE.NoColorSpace;
        loaded.anisotropy = maxAniso;
        loaded.minFilter = THREE.LinearMipmapLinearFilter;
        loaded.magFilter = THREE.LinearFilter;
        const img = loaded.image as HTMLImageElement;
        if (img && img.width && img.height) {
          const ia = img.width / img.height;
          const ca = CARD_W / CARD_H;
          mat.uniforms.cover.value.set(ia > ca ? ca / ia : 1, ia > ca ? 1 : ia / ca);
        }
        mat.uniforms.ready.value = 1;
      });
      tex.colorSpace = THREE.NoColorSpace;
    } else {
      tex = createSpecPlateTexture(spec);
      tex.anisotropy = maxAniso;
      initialReady = 1;
    }

    const mat = new THREE.ShaderMaterial({
      vertexShader: vs,
      fragmentShader: fs,
      transparent: true,
      side: THREE.DoubleSide,
      uniforms: {
        map: { value: tex },
        cover: { value: coverVec },
        aspect: { value: CARD_W / CARD_H },
        ready: { value: initialReady },
        radius: { value: 0.018 },
        hover: { value: 0 },
      },
    });

    const mesh = new THREE.Mesh(geo, mat);
    mesh.frustumCulled = false;
    scene.add(mesh);

    return { i, spec, tex, geo, mat, mesh, rect: null };
  });

  /* ---------- Layout & responsive projection ---------- */
  const GZ = 8;
  let W = 1;
  let H = 1;
  let asp = 1;
  let cols = 3;
  let rows = 2;
  let tanH = 0.3153;

  function resize() {
    W = stage!.clientWidth || window.innerWidth;
    H = stage!.clientHeight || window.innerHeight;
    asp = W / Math.max(1, H);
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    renderer.setSize(W, H, false);
    camera.aspect = asp;
    camera.fov = asp < 16 / 9 ? (Math.atan(0.561 / asp) * 360) / Math.PI : FOV;
    camera.updateProjectionMatrix();
    tanH = Math.tan((camera.fov * Math.PI) / 360);
    cols = asp < 0.9 ? 2 : 3;
    rows = asp < 0.9 ? 3 : 2;
  }

  window.addEventListener('resize', resize, { passive: true });
  resize();
  buildPath();

  function grid(i: number) {
    const vh = 2 * GZ * tanH;
    const vw = vh * asp;
    const gw = vw * (cols === 3 ? 0.74 : 0.88);
    const gap = gw * 0.017;
    const cw = (gw - gap * (cols - 1)) / cols;
    const ch = cw / (CARD_W / CARD_H);
    const gh = ch * rows + gap * 1.6 * (rows - 1);
    const c = i % cols;
    const r = Math.floor(i / cols);
    return {
      x: -gw / 2 + cw / 2 + c * (cw + gap),
      y: gh / 2 - ch / 2 - r * (ch + gap * 1.6),
      w: cw,
      h: ch,
      vw,
      vh,
      c,
      r,
    };
  }

  /* ---------- Pose computation ---------- */
  const op = new THREE.Vector3();
  const ot = new THREE.Vector3();
  const up = new THREE.Vector3();
  const Y = new THREE.Vector3(0, 1, 0);
  const vp = new THREE.Vector3();

  function poseRibbon(c: CardNode, head: number) {
    const pos = c.geo.attributes.position as THREE.BufferAttribute;
    const centre = head - c.i * STEP;
    for (let iy = 0; iy <= NY; iy++) {
      for (let ix = 0; ix <= NX; ix++) {
        const k = iy * (NX + 1) + ix;
        const lu = ix / NX - 0.5;
        const lv = 0.5 - iy / NY;
        at(centre + lu * CARD_W, op, ot);
        up.copy(Y).addScaledVector(ot, -Y.dot(ot)).normalize();
        vp.copy(op).addScaledVector(up, lv * CARD_H);
        pos.setXYZ(k, vp.x, vp.y, vp.z);
      }
    }
    pos.needsUpdate = true;
  }

  function poseGrid(c: CardNode, q: number) {
    const g = grid(c.i);
    const pos = c.geo.attributes.position as THREE.BufferAttribute;
    const dx = (g.c - (cols - 1) / 2) * 1.2;
    const dy = g.r < rows / 2 ? 1 : -1;
    const ox = dx * g.vw * 0.62 * (1 - q);
    const oy = dy * g.vh * (g.c === 1 ? 0.95 : 0.34) * (1 - q);
    const tilt = (1 - q) * 0.22 * (g.c - 1 || 0.5) * dy;
    const cs = Math.cos(tilt);
    const sn = Math.sin(tilt);
    for (let iy = 0; iy <= NY; iy++) {
      for (let ix = 0; ix <= NX; ix++) {
        const k = iy * (NX + 1) + ix;
        const x = (ix / NX - 0.5) * g.w;
        const y = (0.5 - iy / NY) * g.h;
        pos.setXYZ(
          k,
          g.x + ox + x * cs - y * sn,
          g.y + oy + x * sn + y * cs,
          -GZ - (1 - q) * 0.6 * Math.sin((ix / NX) * Math.PI),
        );
      }
    }
    pos.needsUpdate = true;
    c.rect = g;
  }

  /* ---------- ScrollTrigger-synced progress & render ---------- */
  let target = 0;
  let p = 0;
  let hoveredCard: CardNode | null = null;
  let inView = true;
  let rafId = 0;
  let disposed = false;

  const RIB_A = 0.14;
  const RIB_B = 0.63;

  function renderFrame() {
    const pp = p;
    const rise = 1 - out(span(pp, 0, 0.12));
    const run = mix(-42, 74, span(pp, 0, 0.58));

    l1!.style.transform = `translate3d(${run}vw, ${rise * 30}vh, 0)`;
    l2!.style.transform = `translate3d(${-run}vw, ${rise * 30}vh, 0)`;

    const capA = 1 - span(pp, 0.52, 0.57);
    cap!.style.opacity = String(capA);
    cap!.style.transform = `translate(-50%, calc(-50% + ${rise * 30}vh))`;

    const intro = 1 - span(pp, 0, 0.06);
    for (const id of introIds) {
      const el = document.getElementById(id);
      if (el) el.style.opacity = String(intro);
    }

    rule!.style.transform = `scaleX(${ease(span(pp, 0.72, 0.86))})`;

    const pr = span(pp, RIB_A, RIB_B);
    const head = mix(0, pathL + cards.length * STEP, pr);
    for (const c of cards) {
      const s = head - c.i * STEP;
      const end = pathL - CARD_W;
      const targetHover = hoveredCard === c && pp > 0.85 ? 1 : 0;
      c.mat.uniforms.hover.value += (targetHover - c.mat.uniforms.hover.value) * 0.16;

      if (s < end) {
        c.mesh.visible = s > CARD_W;
        c.rect = null;
        if (c.mesh.visible) poseRibbon(c, head);
      } else if (c.i < cols * rows) {
        const st = mix(RIB_A, RIB_B, (end + c.i * STEP) / (pathL + cards.length * STEP));
        const q = out(span(pp, st, st + 0.13));
        c.mesh.visible = q > 0.001;
        if (c.mesh.visible) poseGrid(c, q);
      } else {
        c.mesh.visible = false;
        c.rect = null;
      }
    }

    renderer.render(scene, camera);
  }

  /* ---------- Interactive hover pill + click-to-open project ---------- */
  const hitTest = (clientX: number, clientY: number): CardNode | null => {
    if (p <= 0.85) return null;
    const rect = stage.getBoundingClientRect();
    const nx = (clientX - rect.left) / Math.max(1, rect.width) - 0.5;
    const ny = 0.5 - (clientY - rect.top) / Math.max(1, rect.height);
    for (const c of cards) {
      const g = c.rect;
      if (!g) continue;
      const x = nx * g.vw;
      const y = ny * g.vh;
      if (Math.abs(x - g.x) < g.w / 2 && Math.abs(y - g.y) < g.h / 2) {
        return c;
      }
    }
    return null;
  };

  const onPointerMove = (e: PointerEvent) => {
    const hit = hitTest(e.clientX, e.clientY);
    hoveredCard = hit;
    stage.style.cursor = hit ? 'pointer' : '';
    nameEl.style.opacity = hit ? '1' : '0';
    if (hit) {
      const rect = stage.getBoundingClientRect();
      nameEl.textContent = `${hit.spec.title} — ${hit.spec.stack}`;
      const px = Math.min(rect.width - 240, Math.max(12, e.clientX - rect.left + 16));
      const py = Math.min(rect.height - 44, Math.max(12, e.clientY - rect.top + 16));
      nameEl.style.transform = `translate3d(${px}px, ${py}px, 0)`;
    }
  };

  const onPointerLeave = () => {
    hoveredCard = null;
    stage.style.cursor = '';
    nameEl.style.opacity = '0';
  };

  const onClick = (e: MouseEvent) => {
    const hit = hitTest(e.clientX, e.clientY);
    if (hit) {
      window.open(hit.spec.href, '_blank', 'noopener,noreferrer');
    }
  };

  stage.addEventListener('pointermove', onPointerMove, { passive: true });
  stage.addEventListener('pointerleave', onPointerLeave, { passive: true });
  stage.addEventListener('click', onClick);

  /* ---------- Pager controls jump smoothly through Vante scroll chapters ---------- */
  const jumpToProgress = (targetP: number) => {
    const trackTop = track.offsetTop;
    const scrollable = Math.max(1, track.offsetHeight - window.innerHeight);
    scrollToY(trackTop + clamp(targetP, 0, 1) * scrollable);
  };

  const pagerPrev = document.querySelector<HTMLButtonElement>('[data-ribbon-prev]');
  const pagerNext = document.querySelector<HTMLButtonElement>('[data-ribbon-next]');
  const onPrev = () => jumpToProgress(Math.max(0, target - 0.34));
  const onNext = () => jumpToProgress(Math.min(0.95, target < 0.2 ? 0.42 : 0.94));
  pagerPrev?.addEventListener('click', onPrev);
  pagerNext?.addEventListener('click', onNext);

  /* ---------- GSAP ScrollTrigger binding ---------- */
  const trigger = ScrollTrigger.create({
    trigger: track,
    start: 'top top',
    end: 'bottom bottom',
    scrub: true,
    onUpdate: (self) => {
      target = self.progress;
    },
    onToggle: (self) => {
      inView = self.isActive;
      if (inView) startLoop();
      else stopLoop();
    },
  });

  const tick = () => {
    if (disposed || !inView) {
      rafId = 0;
      return;
    }
    p += (target - p) * 0.09;
    if (Math.abs(target - p) < 0.00005) p = target;
    renderFrame();
    rafId = window.requestAnimationFrame(tick);
  };

  const startLoop = () => {
    if (!rafId && !disposed) {
      rafId = window.requestAnimationFrame(tick);
    }
  };

  const stopLoop = () => {
    if (rafId) {
      window.cancelAnimationFrame(rafId);
      rafId = 0;
    }
  };

  renderFrame();
  startLoop();

  return {
    jumpToProgress,
    destroy: () => {
      disposed = true;
      stopLoop();
      trigger.kill();
      window.removeEventListener('resize', resize);
      stage.removeEventListener('pointermove', onPointerMove);
      stage.removeEventListener('pointerleave', onPointerLeave);
      stage.removeEventListener('click', onClick);
      pagerPrev?.removeEventListener('click', onPrev);
      pagerNext?.removeEventListener('click', onNext);
      document.documentElement.classList.remove('has-ribbon');
      cards.forEach((c) => {
        c.geo.dispose();
        c.mat.dispose();
        c.tex.dispose();
      });
      renderer.dispose();
    },
  };
}
