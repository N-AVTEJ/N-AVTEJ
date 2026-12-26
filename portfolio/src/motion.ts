import gsap from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
import Lenis from 'lenis';
import { mountVanteRibbon, type VanteRibbonHandle } from './vanteRibbon';
import { mountCaseStage3D } from './stage3d';

gsap.registerPlugin(ScrollTrigger);

export interface MotionController {
  scrollToElement: (el: HTMLElement | string) => void;
  selectWorkByIndex: (index: number, fromUserClick?: boolean) => void;
  destroy: () => void;
}

export function initMotion(): MotionController {
  const workRoot = document.querySelector<HTMLElement>('[data-switch]');
  const tabs = workRoot ? Array.from(workRoot.querySelectorAll<HTMLButtonElement>('[role="tab"]')) : [];
  const workCounter = document.querySelector<HTMLElement>('[data-work-counter]');
  let activeIndex = 0;
  let lenis: Lenis | null = null;
  let ribbon: VanteRibbonHandle | null = null;

  const formatCounter = (idx: number) =>
    `${String(idx + 1).padStart(2, '0')} / ${String(tabs.length).padStart(2, '0')}`;

  const activateTab = (index: number, animatePanel: boolean) => {
    const clamped = Math.max(0, Math.min(tabs.length - 1, index));
    if (clamped === activeIndex && animatePanel) return;
    activeIndex = clamped;

    if (workCounter) {
      workCounter.textContent = formatCounter(clamped);
    }

    tabs.forEach((tab, i) => {
      const active = i === clamped;
      tab.setAttribute('aria-selected', String(active));
      tab.tabIndex = active ? 0 : -1;
      const panelId = tab.getAttribute('aria-controls');
      const panel = panelId ? document.getElementById(panelId) : null;
      if (!panel) return;
      panel.hidden = !active;

      if (active && animatePanel) {
        const frame = panel.querySelector<HTMLElement>('.screen-frame, .spec-sheet');
        const img = panel.querySelector<HTMLElement>('.screen-frame > img');
        const foot = panel.querySelector<HTMLElement>('.work-panel__foot');

        if (frame) {
          gsap.fromTo(
            frame,
            { clipPath: 'inset(0 0 16% 0)', opacity: 0.68 },
            {
              clipPath: 'inset(0 0 0% 0)',
              opacity: 1,
              duration: 0.54,
              ease: 'power3.out',
              overwrite: 'auto',
              clearProps: 'clipPath',
            },
          );
        }
        if (img) {
          gsap.fromTo(
            img,
            { scale: 1.055 },
            { scale: 1, duration: 0.68, ease: 'power3.out', overwrite: 'auto' },
          );
        }
        if (foot) {
          gsap.fromTo(
            foot,
            { y: 12, opacity: 0 },
            { y: 0, opacity: 1, duration: 0.44, ease: 'power3.out', overwrite: 'auto' },
          );
        }
      }
    });
  };

  const scrollToY = (y: number) => {
    if (lenis) {
      lenis.scrollTo(y, { duration: 1.1 });
      return;
    }
    window.scrollTo({ top: y, behavior: 'auto' });
  };

  const scrollToElement = (target: HTMLElement | string) => {
    if (lenis) {
      lenis.scrollTo(target, { offset: -64, duration: 1.15 });
      return;
    }
    const el = typeof target === 'string' ? document.querySelector<HTMLElement>(target) : target;
    el?.scrollIntoView({ behavior: 'auto', block: 'start' });
  };

  const selectWorkByIndex = (index: number, _fromUserClick = false) => {
    const prefersReduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    activateTab(index, !prefersReduced);
  };

  const mm = gsap.matchMedia();

  // 1. All viewports with motion allowed: Lenis + Vante 3D Curved Ribbon Hero + Editorial Reveals
  mm.add('(prefers-reduced-motion: no-preference)', () => {
    document.documentElement.classList.add('has-motion');

    lenis = new Lenis({
      lerp: 0.085,
      wheelMultiplier: 0.95,
      smoothWheel: true,
    });
    lenis.on('scroll', ScrollTrigger.update);
    const onTick = (time: number) => {
      lenis?.raf(time * 1000);
    };
    gsap.ticker.add(onTick);
    gsap.ticker.lagSmoothing(0);

    // Mount MotionSites Vante 3D Curved Ribbon Hero
    ribbon = mountVanteRibbon(scrollToY);

    // Reading progress hairline spine
    const spineFill = document.querySelector<HTMLElement>('[data-spine-fill]');
    if (spineFill) {
      gsap.fromTo(
        spineFill,
        { scaleY: 0 },
        {
          scaleY: 1,
          ease: 'none',
          scrollTrigger: {
            trigger: document.documentElement,
            start: 'top top',
            end: 'bottom bottom',
            scrub: true,
          },
        },
      );
    }

    // Section 1 (#practice): Horizontal hairline clip reveals
    const ledgerRows = Array.from(document.querySelectorAll<HTMLElement>('.ledger__row'));
    if (ledgerRows.length) {
      gsap.from(ledgerRows, {
        clipPath: 'inset(0 100% 0 0)',
        duration: 0.7,
        stagger: 0.09,
        ease: 'power3.out',
        clearProps: 'clipPath',
        scrollTrigger: {
          trigger: '.ledger',
          start: 'top 82%',
          once: true,
        },
      });
    }

    // Section 4 (#stack): Horizontal row sweep
    const stackRows = Array.from(document.querySelectorAll<HTMLElement>('.stack-table tbody tr'));
    if (stackRows.length) {
      gsap.from(stackRows, {
        clipPath: 'inset(0 100% 0 0)',
        duration: 0.6,
        stagger: 0.07,
        ease: 'power3.out',
        clearProps: 'clipPath',
        scrollTrigger: {
          trigger: '.stack-table',
          start: 'top 84%',
          once: true,
        },
      });
    }

    // Section 5 (#contact): Scrubbed editorial clip-wipe headline
    const contactHead = document.querySelector<HTMLElement>('#contact-heading');
    if (contactHead) {
      gsap.fromTo(
        contactHead,
        { clipPath: 'inset(0 100% 0 0)' },
        {
          clipPath: 'inset(0 0% 0 0)',
          ease: 'none',
          scrollTrigger: {
            trigger: '#contact',
            start: 'top 88%',
            end: 'top 46%',
            scrub: 0.4,
          },
        },
      );
    }

    if (document.fonts && document.fonts.ready) {
      document.fonts.ready.then(() => ScrollTrigger.refresh());
    }

    return () => {
      ribbon?.destroy();
      ribbon = null;
      gsap.ticker.remove(onTick);
      lenis?.destroy();
      lenis = null;
      document.documentElement.classList.remove('has-motion');
    };
  });

  // 2. Desktop >= 960px with motion allowed: Dark 3D BuildMate Stage + Scrubbed Pillar Track + Magnetic Controls
  mm.add('(prefers-reduced-motion: no-preference) and (min-width: 60rem)', () => {
    const cleanups: Array<() => void> = [];

    const caseSection = document.querySelector<HTMLElement>('#case');
    const caseHost = document.querySelector<HTMLElement>('[data-case-3d]');
    let unmount3D: (() => void) | null = null;

    if (caseSection && caseHost) {
      unmount3D = mountCaseStage3D({
        section: caseSection,
        host: caseHost,
        desktopSrc: './images/screens/buildmate/screen-home-desktop.png',
        mobileSrc: './images/screens/buildmate/screen-home-phone.png',
      });
    }

    const caseItems = Array.from(document.querySelectorAll<HTMLElement>('.case-notes__item'));
    const caseTrackFill = document.querySelector<HTMLElement>('[data-case-track]');
    if (caseItems.length) {
      const notesTrigger = ScrollTrigger.create({
        trigger: '.case-pair',
        start: 'top 74%',
        end: 'bottom 40%',
        scrub: true,
        onUpdate: (self) => {
          if (caseTrackFill) {
            caseTrackFill.style.transform = `scaleY(${Math.max(0.08, self.progress)})`;
          }
          const activePillar = Math.min(caseItems.length - 1, Math.floor(self.progress * caseItems.length));
          caseItems.forEach((item, idx) => {
            item.classList.toggle('is-active', idx === activePillar);
          });
        },
      });
      cleanups.push(() => notesTrigger.kill());
    }

    const caseSecondary = document.querySelector<HTMLElement>('.case-secondary__shell');
    if (caseSecondary) {
      gsap.fromTo(
        caseSecondary,
        { y: 26 },
        {
          y: -16,
          ease: 'none',
          scrollTrigger: {
            trigger: '.case-pair',
            start: 'top bottom',
            end: 'bottom top',
            scrub: true,
          },
        },
      );
    }

    // Tactile damped magnetic buttons (fine pointer only, ±5px, zero overshoot)
    if (window.matchMedia('(pointer: fine)').matches) {
      document.querySelectorAll<HTMLElement>('.btn--primary, .contact-actions .btn').forEach((btn) => {
        const xTo = gsap.quickTo(btn, 'x', { duration: 0.28, ease: 'power3.out' });
        const yTo = gsap.quickTo(btn, 'y', { duration: 0.28, ease: 'power3.out' });
        const onMove = (e: PointerEvent) => {
          const r = btn.getBoundingClientRect();
          xTo(((e.clientX - r.left) / r.width - 0.5) * 10);
          yTo(((e.clientY - r.top) / r.height - 0.5) * 8);
        };
        const onLeave = () => {
          xTo(0);
          yTo(0);
        };
        btn.addEventListener('pointermove', onMove, { passive: true });
        btn.addEventListener('pointerleave', onLeave, { passive: true });
        cleanups.push(() => {
          btn.removeEventListener('pointermove', onMove);
          btn.removeEventListener('pointerleave', onLeave);
        });
      });
    }

    return () => {
      cleanups.forEach((fn) => fn());
      unmount3D?.();
      unmount3D = null;
    };
  });

  return {
    scrollToElement,
    selectWorkByIndex,
    destroy: () => mm.revert(),
  };
}
