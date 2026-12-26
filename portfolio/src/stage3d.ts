import * as THREE from 'three';
import { ScrollTrigger } from 'gsap/ScrollTrigger';

interface Stage3DOptions {
  section: HTMLElement;
  host: HTMLElement;
  desktopSrc: string;
  mobileSrc: string;
}

/**
 * Dark-obsidian Three.js + ScrollTrigger.create({ scrub: true }) 3D proof stage
 * for the opened BuildMate engineering case.
 * Includes `data-keep` so Hallmark's `[data-slot]` rule preserves the live canvas.
 */
export function mountCaseStage3D({ section, host, desktopSrc, mobileSrc }: Stage3DOptions): () => void {
  const probeCanvas = document.createElement('canvas');
  const gl = probeCanvas.getContext('webgl2') || probeCanvas.getContext('webgl');
  if (!gl) {
    return () => {};
  }

  let disposed = false;
  let activeInView = false;
  let rafId = 0;

  const canvas = document.createElement('canvas');
  canvas.className = 'case-3d-canvas';
  canvas.setAttribute('aria-hidden', 'true');
  canvas.setAttribute('data-keep', '');
  host.appendChild(canvas);

  const renderer = new THREE.WebGLRenderer({
    canvas,
    alpha: true,
    antialias: true,
    powerPreference: 'high-performance',
  });
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));

  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(30, 16 / 10, 0.1, 45);
  camera.position.set(0, 0.08, 5.55);

  const ambientLight = new THREE.AmbientLight(0xf4f1ea, 1.15);
  scene.add(ambientLight);

  const keyLight = new THREE.DirectionalLight(0xf4f1ea, 1.5);
  keyLight.position.set(-2.4, 4.0, 4.8);
  scene.add(keyLight);

  const rimLight = new THREE.DirectionalLight(0xe87d35, 0.9);
  rimLight.position.set(3.8, -1.2, 2.2);
  scene.add(rimLight);

  const root = new THREE.Group();
  scene.add(root);

  const loader = new THREE.TextureLoader();
  const maxAniso = Math.min(renderer.capabilities.getMaxAnisotropy(), 8);

  const configureTexture = (tex: THREE.Texture) => {
    tex.colorSpace = THREE.SRGBColorSpace;
    tex.anisotropy = maxAniso;
    tex.minFilter = THREE.LinearMipmapLinearFilter;
    tex.magFilter = THREE.LinearFilter;
    tex.needsUpdate = true;
  };

  let loadedCount = 0;
  const markLoaded = () => {
    loadedCount += 1;
    if (loadedCount >= 2 && !disposed) {
      host.classList.add('has-3d');
      renderOnce();
    }
  };

  const desktopTex = loader.load(desktopSrc, (t) => {
    configureTexture(t);
    markLoaded();
  });
  const mobileTex = loader.load(mobileSrc, (t) => {
    configureTexture(t);
    markLoaded();
  });

  // Primary 16:10 BuildMate desktop slab
  const deskGroup = new THREE.Group();
  deskGroup.position.set(-0.28, 0.04, 0);
  root.add(deskGroup);

  const deskW = 3.52;
  const deskH = deskW * (10 / 16);
  const deskGeo = new THREE.PlaneGeometry(deskW, deskH);
  const deskMat = new THREE.MeshBasicMaterial({ map: desktopTex });
  const deskMesh = new THREE.Mesh(deskGeo, deskMat);
  deskMesh.position.z = 0.022;
  deskGroup.add(deskMesh);

  const slabGeo = new THREE.BoxGeometry(deskW + 0.05, deskH + 0.05, 0.038);
  const slabMat = new THREE.MeshStandardMaterial({
    color: 0x222328,
    roughness: 0.35,
    metalness: 0.3,
  });
  const slabMesh = new THREE.Mesh(slabGeo, slabMat);
  deskGroup.add(slabMesh);

  // Subtle rim edge framing the obsidian slab
  const bw = deskW / 2 + 0.11;
  const bh = deskH / 2 + 0.11;
  const bracketLen = 0.2;
  const zB = 0.06;
  const bracketVerts = new Float32Array([
    -bw, bh, zB, -bw + bracketLen, bh, zB,
    -bw, bh, zB, -bw, bh - bracketLen, zB,
    bw, bh, zB, bw - bracketLen, bh, zB,
    bw, bh, zB, bw, bh - bracketLen, zB,
    -bw, -bh, zB, -bw + bracketLen, -bh, zB,
    -bw, -bh, zB, -bw, -bh + bracketLen, zB,
    bw, -bh, zB, bw - bracketLen, -bh, zB,
    bw, -bh, zB, bw, -bh + bracketLen, zB,
  ]);
  const bracketGeo = new THREE.BufferGeometry();
  bracketGeo.setAttribute('position', new THREE.BufferAttribute(bracketVerts, 3));
  const bracketMat = new THREE.LineBasicMaterial({ color: 0xe87d35, transparent: true, opacity: 0.92 });
  const brackets = new THREE.LineSegments(bracketGeo, bracketMat);
  deskGroup.add(brackets);

  // Companion floating BuildMate mobile slab
  const mobGroup = new THREE.Group();
  mobGroup.position.set(1.56, -0.06, 0.42);
  root.add(mobGroup);

  const mobW = 0.88;
  const mobH = 1.66;
  const mobGeo = new THREE.PlaneGeometry(mobW, mobH);
  const mobMat = new THREE.MeshBasicMaterial({ map: mobileTex });
  const mobMesh = new THREE.Mesh(mobGeo, mobMat);
  mobMesh.position.z = 0.02;
  mobGroup.add(mobMesh);

  const mobSlabGeo = new THREE.BoxGeometry(mobW + 0.04, mobH + 0.04, 0.034);
  const mobSlabMat = new THREE.MeshStandardMaterial({
    color: 0x222328,
    roughness: 0.35,
    metalness: 0.32,
  });
  const mobSlabMesh = new THREE.Mesh(mobSlabGeo, mobSlabMat);
  mobGroup.add(mobSlabMesh);

  // World-space architectural dimension leader line
  const leaderVerts = new Float32Array([
    1.56, -1.16, 0.04, 1.56, -1.36, 0.04,
    -2.04, -1.16, 0.04, -2.04, -1.36, 0.04,
    -2.04, -1.26, 0.04, 1.56, -1.26, 0.04,
  ]);
  const leaderGeo = new THREE.BufferGeometry();
  leaderGeo.setAttribute('position', new THREE.BufferAttribute(leaderVerts, 3));
  const leaderMat = new THREE.LineBasicMaterial({ color: 0xf4f1ea, transparent: true, opacity: 0.25 });
  const leaderLines = new THREE.LineSegments(leaderGeo, leaderMat);
  root.add(leaderLines);

  // Dark obsidian architectural drafting floor grid
  const gridHelper = new THREE.GridHelper(11, 22, 0x3b3a38, 0x222225);
  gridHelper.position.set(0, -1.48, -0.45);
  const gridMats = Array.isArray(gridHelper.material) ? gridHelper.material : [gridHelper.material];
  gridMats.forEach((m) => {
    m.transparent = true;
    m.opacity = 0.55;
  });
  scene.add(gridHelper);

  const state = {
    scrollProgress: 0.48,
    smoothProgress: 0.48,
    pointerX: 0,
    pointerY: 0,
    smoothPointerX: 0,
    smoothPointerY: 0,
  };

  const updateSize = () => {
    const rect = host.getBoundingClientRect();
    const w = Math.max(1, Math.round(rect.width));
    const h = Math.max(1, Math.round(rect.height));
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
    renderOnce();
  };

  const applyPose = (p: number, px: number, py: number) => {
    const entry = Math.min(1, p / 0.38);
    const entryEase = 1 - Math.pow(1 - entry, 3);
    const exit = p > 0.64 ? (p - 0.64) / 0.36 : 0;
    const exitEase = exit * exit * (3 - 2 * exit);

    root.rotation.y = -0.38 * (1 - entryEase) + 0.26 * exitEase + px * 0.065;
    root.rotation.x = 0.17 * (1 - entryEase) - 0.12 * exitEase - py * 0.045;
    root.position.z = -0.95 * (1 - entryEase) - 0.22 * exitEase;
    root.position.y = -0.16 * (1 - entryEase) + 0.14 * exitEase;

    mobGroup.position.x = 0.96 + 0.64 * entryEase + 0.16 * exitEase;
    mobGroup.position.z = 0.14 + 0.34 * entryEase + 0.18 * exitEase;
    mobGroup.rotation.y = -0.34 * (1 - entryEase) - 0.16 + px * 0.05;
    mobGroup.position.y = -0.06 + Math.sin(p * Math.PI) * 0.09;

    brackets.position.z = 0.025 + Math.sin(entryEase * Math.PI * 0.5) * 0.045;
    leaderLines.position.y = -0.06 * (1 - entryEase);
    gridHelper.rotation.y = (p - 0.5) * 0.16;
  };

  const renderOnce = () => {
    if (disposed) return;
    applyPose(state.smoothProgress, state.smoothPointerX, state.smoothPointerY);
    renderer.render(scene, camera);
  };

  const tick = () => {
    if (disposed || !activeInView) {
      rafId = 0;
      return;
    }
    state.smoothProgress += (state.scrollProgress - state.smoothProgress) * 0.11;
    state.smoothPointerX += (state.pointerX - state.smoothPointerX) * 0.08;
    state.smoothPointerY += (state.pointerY - state.smoothPointerY) * 0.08;
    renderOnce();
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

  const onPointerMove = (e: PointerEvent) => {
    const rect = host.getBoundingClientRect();
    if (!rect.width || !rect.height) return;
    state.pointerX = ((e.clientX - rect.left) / rect.width - 0.5) * 2;
    state.pointerY = ((e.clientY - rect.top) / rect.height - 0.5) * 2;
  };

  const onPointerLeave = () => {
    state.pointerX = 0;
    state.pointerY = 0;
  };

  host.addEventListener('pointermove', onPointerMove, { passive: true });
  host.addEventListener('pointerleave', onPointerLeave, { passive: true });

  const ro = new ResizeObserver(updateSize);
  ro.observe(host);
  updateSize();

  const trigger = ScrollTrigger.create({
    trigger: section,
    start: 'top bottom',
    end: 'bottom top',
    scrub: true,
    onUpdate: (self) => {
      state.scrollProgress = self.progress;
      if (!activeInView) {
        state.smoothProgress = self.progress;
        renderOnce();
      }
    },
    onToggle: (self) => {
      activeInView = self.isActive;
      if (activeInView) startLoop();
      else stopLoop();
    },
  });

  activeInView = trigger.isActive;
  if (activeInView) startLoop();

  return () => {
    disposed = true;
    stopLoop();
    trigger.kill();
    ro.disconnect();
    host.removeEventListener('pointermove', onPointerMove);
    host.removeEventListener('pointerleave', onPointerLeave);
    host.classList.remove('has-3d');
    canvas.remove();

    desktopTex.dispose();
    mobileTex.dispose();
    deskGeo.dispose();
    deskMat.dispose();
    slabGeo.dispose();
    slabMat.dispose();
    bracketGeo.dispose();
    bracketMat.dispose();
    mobGeo.dispose();
    mobMat.dispose();
    mobSlabGeo.dispose();
    mobSlabMat.dispose();
    leaderGeo.dispose();
    leaderMat.dispose();
    gridHelper.geometry.dispose();
    gridMats.forEach((m) => m.dispose());
    renderer.dispose();
  };
}
