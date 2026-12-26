import { initMotion } from './motion';

declare global {
  interface Window {
    hallmarkSlots?: (map: Record<string, string | { src: string; alt?: string }>) => void;
  }
}

// Hallmark slot utility (F18)
window.hallmarkSlots = (m) => {
  for (const [k, v] of Object.entries(m)) {
    const s = document.querySelector<HTMLElement>(`[data-slot="${k}"]`);
    if (!s) continue;
    const im = new Image();
    im.src = typeof v === 'string' ? v : v.src;
    im.alt = (typeof v === 'object' && v.alt) || s.dataset.alt || '';
    s.querySelectorAll(':scope > img').forEach((o) => o.remove());
    s.prepend(im);
  }
};

document.querySelectorAll<HTMLImageElement>('[data-slot] img').forEach((i) => {
  if (i.complete && !i.naturalWidth) {
    i.remove();
  } else {
    i.addEventListener('error', () => i.remove(), { once: true });
  }
});

// Initialize GSAP + ScrollTrigger + Lenis + Three.js 3D choreography
const motion = initMotion();

// Retract top banner on scroll
const header = document.querySelector<HTMLElement>('[data-header]');
if (header) {
  let ticking = false;
  window.addEventListener(
    'scroll',
    () => {
      if (ticking) return;
      ticking = true;
      requestAnimationFrame(() => {
        header.classList.toggle('is-retracted', window.scrollY > 48);
        ticking = false;
      });
    },
    { passive: true },
  );
}

// Smooth Lenis anchor navigation + auto-close mobile menu
document.querySelectorAll<HTMLAnchorElement>('a[href^="#"]').forEach((anchor) => {
  anchor.addEventListener('click', (e) => {
    const href = anchor.getAttribute('href');
    if (!href || href === '#') return;
    const target = document.querySelector<HTMLElement>(href);
    if (!target) return;
    e.preventDefault();
    const openMenu = anchor.closest<HTMLDetailsElement>('details.nav-menu');
    if (openMenu) openMenu.open = false;
    motion.scrollToElement(target);
  });
});

// Interactive tablist wired to both click/keyboard and pinned ScrollTrigger sync
document.querySelectorAll<HTMLElement>('[data-switch]').forEach((root) => {
  const tabs = Array.from(root.querySelectorAll<HTMLButtonElement>('[role="tab"]'));
  tabs.forEach((tab, idx) => {
    tab.addEventListener('click', () => motion.selectWorkByIndex(idx, true));
    tab.addEventListener('keydown', (e) => {
      if (e.key === 'ArrowDown' || e.key === 'ArrowRight') {
        e.preventDefault();
        const nextIdx = (idx + 1) % tabs.length;
        motion.selectWorkByIndex(nextIdx, true);
        tabs[nextIdx]?.focus();
      } else if (e.key === 'ArrowUp' || e.key === 'ArrowLeft') {
        e.preventDefault();
        const prevIdx = (idx - 1 + tabs.length) % tabs.length;
        motion.selectWorkByIndex(prevIdx, true);
        tabs[prevIdx]?.focus();
      }
    });
  });
});

// Direct email copy helper
const copyBtn = document.querySelector<HTMLButtonElement>('[data-copy-email]');
const copyStatus = document.querySelector<HTMLElement>('[data-copy-status]');
if (copyBtn && copyStatus) {
  copyBtn.addEventListener('click', () => {
    const email = 'madipadiganavtej@gmail.com';
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(email).then(
        () => {
          copyStatus.textContent = 'Copied madipadiganavtej@gmail.com to clipboard.';
        },
        () => {
          copyStatus.textContent = 'Copy unavailable in this browser. Email madipadiganavtej@gmail.com directly.';
        },
      );
    } else {
      copyStatus.textContent = 'Email madipadiganavtej@gmail.com directly.';
    }
  });
}
