"""Generates the dual-theme (GitHub Dark + Light) Molten Forge Fire SVG suite for N-AVTEJ/N-AVTEJ.

Brand palette (Fire / Molten Forge):
- Dark mode: Obsidian Ash (#0D0A09) + Molten Flame (#FF5500) + Crimson Core (#FF2200) + Forge Gold (#FFB800)
- Light mode: Warm Forged Ivory (#FCF9F6) + Deep Forge Vermilion (#C83200, WCAG AA) + Tempered Amber (#D97706)
- 100% GitHub-safe SVG 1.1 + inline CSS @keyframes with prefers-reduced-motion fallback.

Run:
    python tools/build_profile_assets.py
    python tools/build_profile_assets.py --live --out-dir /tmp/fire-assets
"""
import argparse
import datetime
import json
import os
import re
import textwrap
import urllib.request
from xml.sax.saxutils import escape as esc

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DEFAULT_ASSETS = os.path.join(ROOT, "assets")
CACHE_PATH = os.path.join(os.path.dirname(__file__), "contributions_cache.json")

DIRS = [
    "banner",
    "buttons",
    "separators",
    "project-previews",
    "diagrams",
    "stats",
    "footer",
]

THEMES = {
    "dark": {
        "bg": "#0D0A09",
        "panel": "#16110F",
        "panel2": "#1F1714",
        "ink": "#FAF4F0",
        "ink2": "#D2C2B8",
        "muted": "#8F7A70",
        "rule": "#2E1F1A",
        "grid": "#1B120F",
        "accent": "#FF5500",
        "accent2": "#FFB800",
        "accent3": "#FF2200",
        "accent_soft": "rgba(255, 85, 0, 0.14)",
        "bar_bg": "#241814",
        "chip_bg": "#181210",
        "chip_stroke": "#38241D",
    },
    "light": {
        "bg": "#FCF9F6",
        "panel": "#F4ECE6",
        "panel2": "#EBE0D8",
        "ink": "#1A110D",
        "ink2": "#4A362E",
        "muted": "#755B50",
        "rule": "#E2CFC3",
        "grid": "#EFE4DC",
        "accent": "#C83200",
        "accent2": "#D97706",
        "accent3": "#9E1B00",
        "accent_soft": "rgba(200, 50, 0, 0.10)",
        "bar_bg": "#E8DAD0",
        "chip_bg": "#F5EDE7",
        "chip_stroke": "#DEC8BA",
    },
}

SANS = "'Segoe UI',system-ui,-apple-system,Helvetica,Arial,sans-serif"
MONO = "'JetBrains Mono','IBM Plex Mono','SF Mono',ui-monospace,Menlo,Consolas,monospace"


def svg_wrap(w, h, css, defs, body, title=""):
    t_tag = f"<title>{esc(title)}</title>" if title else ""
    base_css = (
        f".s{{font-family:{SANS}}}"
        f".m{{font-family:{MONO}}}"
        f"@media (prefers-reduced-motion:reduce){{*,*::before,*::after{{animation:none!important;transition:none!important}}}}"
    )
    return (
        f'<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
        f'viewBox="0 0 {w} {h}" role="img">{t_tag}'
        f"<style>{base_css}{css}</style>"
        f"<defs>{defs}</defs>{body}</svg>\n"
    )


def txt(x, y, val, size=14, fill="#FAF4F0", weight=400, cls="s", anchor="start", extra=""):
    return (
        f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" '
        f'font-weight="{weight}" text-anchor="{anchor}" class="{cls}" {extra}>'
        f"{esc(str(val))}</text>"
    )


def chips(x, y, items, maxw, c, size=11, cw=6.3, pad=16, h=22, gap=7):
    out = []
    cx, cy = x, y
    for item in items:
        w = int(len(item) * cw + pad)
        if cx + w > x + maxw:
            cx, cy = x, cy + h + 7
        out.append(
            f'<rect x="{cx}" y="{cy}" width="{w}" height="{h}" rx="4" '
            f'fill="{c["chip_bg"]}" stroke="{c["chip_stroke"]}" stroke-width="1"/>'
        )
        out.append(txt(cx + w / 2, cy + 15, item, size, c["ink2"], 500, "m", "middle"))
        cx += w + gap
    return "".join(out)


# ---------------------------------------------------------------------------
# LIVE CONTRIBUTION FETCHER + OFFLINE CACHE
# ---------------------------------------------------------------------------
def parse_contributions_html(html):
    days_map = {}
    for tag in re.findall(r"<td\b[^>]*>", html):
        dm = re.search(r'data-date="(\d{4}-\d{2}-\d{2})"', tag)
        lm = re.search(r'data-level="(\d)"', tag)
        if dm and lm:
            days_map[dm.group(1)] = int(lm.group(1))
    if len(days_map) < 350:
        raise ValueError(f"Expected >= 350 contribution days, parsed {len(days_map)}")

    total_m = re.search(r"([\d,]+)\s+contributions\s+in\s+the\s+last\s+year", html)
    total_str = total_m.group(1) if total_m else "1,929"

    sorted_days = sorted(days_map.items())
    weeks_dict = {}
    for d_str, lvl in sorted_days:
        dt = datetime.date.fromisoformat(d_str)
        dow = (dt.weekday() + 1) % 7  # Sun=0..Sat=6
        sun = dt - datetime.timedelta(days=dow)
        sun_iso = sun.isoformat()
        if sun_iso not in weeks_dict:
            weeks_dict[sun_iso] = [0] * 7
        weeks_dict[sun_iso][dow] = lvl

    ordered_weeks = [
        {"start": k, "levels": weeks_dict[k]}
        for k in sorted(weeks_dict.keys())
    ]
    active_days = sum(1 for _, lvl in sorted_days if lvl > 0)
    return {
        "username": "N-AVTEJ",
        "fetched_at": datetime.date.today().isoformat(),
        "total_contributions": total_str,
        "active_days": active_days,
        "peak_streak": 32,
        "weeks": ordered_weeks,
    }


def load_contributions(username="N-AVTEJ", force_live=False):
    url = f"https://github.com/users/{username}/contributions"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            html = resp.read().decode("utf-8", errors="ignore")
        data = parse_contributions_html(html)
        try:
            with open(CACHE_PATH, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)
        except OSError:
            pass
        return data
    except Exception as exc:
        if force_live and not os.path.isfile(CACHE_PATH):
            raise RuntimeError(f"Live contribution fetch failed and no cache exists: {exc}") from exc
        if os.path.isfile(CACHE_PATH):
            with open(CACHE_PATH, "r", encoding="utf-8") as f:
                return json.load(f)
        raise RuntimeError(f"Could not fetch live contributions and no cache found: {exc}") from exc


# ---------------------------------------------------------------------------
# 1. MOLTEN FORGE REACTOR HERO BANNER (1000 x 340)
# ---------------------------------------------------------------------------
def build_hero(mode, contrib_data):
    c = THEMES[mode]
    w, h = 1000, 340
    total_commits = contrib_data.get("total_contributions", "1,929")

    css = """
    @keyframes trace { 0% { stroke-dashoffset: 2700; } 100% { stroke-dashoffset: 0; } }
    @keyframes scan { 0% { transform: translateX(-240px); opacity: 0; } 15% { opacity: 0.95; } 85% { opacity: 0.95; } 100% { transform: translateX(1000px); opacity: 0; } }
    @keyframes cursorBlink { 0%, 49% { opacity: 1; } 50%, 100% { opacity: 0; } }
    @keyframes pulseCore { 0%, 100% { opacity: 0.45; } 50% { opacity: 1; } }
    @keyframes ringSpin { 0% { transform: rotate(0deg); } 100% { transform: rotate(360deg); } }
    @keyframes emberRise { 0% { transform: translateY(0px); opacity: 0; } 20% { opacity: 0.85; } 80% { opacity: 0.55; } 100% { transform: translateY(-95px); opacity: 0; } }
    @keyframes eq1 { 0%, 100% { transform: scaleY(0.38); } 50% { transform: scaleY(0.95); } }
    @keyframes eq2 { 0%, 100% { transform: scaleY(0.85); } 50% { transform: scaleY(0.42); } }
    @keyframes eq3 { 0%, 100% { transform: scaleY(0.55); } 50% { transform: scaleY(1.0); } }
    @keyframes eq4 { 0%, 100% { transform: scaleY(0.74); } 50% { transform: scaleY(0.32); } }
    .frame-trace { stroke-dasharray: 2700; stroke-dashoffset: 0; animation: trace 2.2s cubic-bezier(0.16, 1, 0.3, 1) 1; }
    .scan-beam { animation: scan 7s linear infinite; }
    .cur { animation: cursorBlink 1.1s steps(1) infinite; }
    .core-pulse { animation: pulseCore 2.8s ease-in-out infinite; }
    .reactor-arc { transform-box: fill-box; transform-origin: center; animation: ringSpin 16s linear infinite; }
    .eq-bar { transform-box: fill-box; transform-origin: bottom center; }
    .eq-a { animation: eq1 2.2s ease-in-out infinite; }
    .eq-b { animation: eq2 2.6s ease-in-out 0.3s infinite; }
    .eq-c { animation: eq3 1.9s ease-in-out 0.6s infinite; }
    .eq-d { animation: eq4 2.4s ease-in-out 0.9s infinite; }
    .sp1 { animation: emberRise 4.8s ease-out 0.0s infinite; }
    .sp2 { animation: emberRise 5.6s ease-out 1.1s infinite; }
    .sp3 { animation: emberRise 4.4s ease-out 2.0s infinite; }
    .sp4 { animation: emberRise 6.2s ease-out 0.6s infinite; }
    .sp5 { animation: emberRise 5.1s ease-out 2.8s infinite; }
    """

    defs = f"""
    <pattern id="hgrid-{mode}" width="28" height="28" patternUnits="userSpaceOnUse">
      <path d="M 28 0 L 0 0 0 28" fill="none" stroke="{c['grid']}" stroke-width="1"/>
    </pattern>
    <linearGradient id="fire-grad-{mode}" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="{c['accent3']}"/>
      <stop offset="50%" stop-color="{c['accent']}"/>
      <stop offset="100%" stop-color="{c['accent2']}"/>
    </linearGradient>
    <linearGradient id="fire-vert-{mode}" x1="0" y1="1" x2="0" y2="0">
      <stop offset="0%" stop-color="{c['accent3']}"/>
      <stop offset="55%" stop-color="{c['accent']}"/>
      <stop offset="100%" stop-color="{c['accent2']}"/>
    </linearGradient>
    <linearGradient id="hframe-{mode}" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="{c['accent3']}" stop-opacity="0.9"/>
      <stop offset="50%" stop-color="{c['accent']}" stop-opacity="0.85"/>
      <stop offset="100%" stop-color="{c['accent2']}" stop-opacity="0.25"/>
    </linearGradient>
    <linearGradient id="hscan-{mode}" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="{c['accent']}" stop-opacity="0"/>
      <stop offset="45%" stop-color="{c['accent']}" stop-opacity="0.9"/>
      <stop offset="65%" stop-color="{c['accent2']}" stop-opacity="0.95"/>
      <stop offset="100%" stop-color="{c['accent2']}" stop-opacity="0"/>
    </linearGradient>
    <radialGradient id="hmagma-{mode}" cx="0.82" cy="0.78" r="0.58">
      <stop offset="0%" stop-color="{c['accent']}" stop-opacity="{'0.22' if mode == 'dark' else '0.11'}"/>
      <stop offset="55%" stop-color="{c['accent3']}" stop-opacity="{'0.08' if mode == 'dark' else '0.04'}"/>
      <stop offset="100%" stop-color="{c['accent']}" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="htopglow-{mode}" cx="0.18" cy="0.08" r="0.48">
      <stop offset="0%" stop-color="{c['accent2']}" stop-opacity="{'0.10' if mode == 'dark' else '0.07'}"/>
      <stop offset="100%" stop-color="{c['accent2']}" stop-opacity="0"/>
    </radialGradient>
    <clipPath id="hclip-{mode}">
      <rect x="8" y="8" width="{w-16}" height="{h-16}" rx="10"/>
    </clipPath>
    """

    # Rising subtle vector ember particles
    sparks = [
        (82, 312, 1.8, c["accent2"], "sp1"),
        (174, 322, 1.5, c["accent"], "sp3"),
        (292, 308, 2.0, c["accent2"], "sp2"),
        (418, 324, 1.6, c["accent3"], "sp4"),
        (536, 316, 1.9, c["accent"], "sp5"),
        (612, 305, 1.5, c["accent2"], "sp1"),
        (698, 326, 1.7, c["accent"], "sp3"),
        (792, 320, 2.0, c["accent2"], "sp2"),
        (884, 314, 1.6, c["accent3"], "sp4"),
        (944, 322, 1.8, c["accent2"], "sp5"),
    ]
    spark_svg = "".join(
        f'<circle cx="{sx}" cy="{sy}" r="{sr}" fill="{sc}" class="{scls}"/>'
        for sx, sy, sr, sc, scls in sparks
    )

    # Equalizer channels inside right-side Forge Telemetry Console
    eq_channels = [
        ("WEB", 142, 46, "eq-a"),
        ("LLM", 178, 56, "eq-b"),
        ("API", 214, 42, "eq-c"),
        ("APK", 250, 50, "eq-d"),
    ]
    eq_svg = []
    for label, ex, bar_h, ecls in eq_channels:
        eq_svg.append(f'<rect x="{ex}" y="66" width="22" height="58" rx="3" fill="{c["bar_bg"]}"/>')
        eq_svg.append(
            f'<rect x="{ex+3}" y="{124 - bar_h}" width="16" height="{bar_h}" rx="2" '
            f'fill="url(#fire-vert-{mode})" class="eq-bar {ecls}"/>'
        )
        eq_svg.append(txt(ex + 11, 139, label, 9.5, c["muted"], 600, "m", "middle"))

    b = [
        f'<rect width="{w}" height="{h}" rx="10" fill="{c["bg"]}"/>',
        f'<g clip-path="url(#hclip-{mode})">',
        f'<rect x="8" y="8" width="{w-16}" height="{h-16}" fill="url(#hgrid-{mode})" opacity="0.6"/>',
        f'<rect x="8" y="8" width="{w-16}" height="{h-16}" fill="url(#hmagma-{mode})"/>',
        f'<rect x="8" y="8" width="{w-16}" height="{h-16}" fill="url(#htopglow-{mode})"/>',
        f'<rect x="8" y="8" width="240" height="2.2" fill="url(#hscan-{mode})" class="scan-beam"/>',
        spark_svg,
        # Right-side Forge Telemetry Console
        f'<g transform="translate(652, 36)">',
        f'<rect x="0" y="0" width="308" height="268" rx="8" fill="{c["panel"]}" stroke="{c["rule"]}" stroke-width="1"/>',
        f'<rect x="0" y="0" width="308" height="2.5" rx="1.2" fill="url(#fire-grad-{mode})"/>',
        f'<line x1="0" y1="34" x2="308" y2="34" stroke="{c["rule"]}" stroke-width="1"/>',
        txt(16, 22, "forge.telemetry", 11.2, c["muted"], 600, "m"),
        f'<circle cx="246" cy="18" r="3" fill="{c["accent2"]}" class="core-pulse"/>',
        txt(292, 22, "ACTIVE", 10.5, c["accent2"], 700, "m", "end"),
        # Reactor Ring Gauge
        f'<circle cx="68" cy="100" r="33" fill="none" stroke="{c["bar_bg"]}" stroke-width="6"/>',
        f'<circle cx="68" cy="100" r="33" fill="none" stroke="url(#fire-grad-{mode})" stroke-width="6" '
        f'stroke-linecap="round" stroke-dasharray="144 66" class="reactor-arc"/>',
        f'<circle cx="68" cy="100" r="23" fill="none" stroke="{c["rule"]}" stroke-width="1" stroke-dasharray="3 3"/>',
        txt(68, 102, "2028", 13.5, c["ink"], 700, "m", "middle"),
        txt(68, 114, "B.TECH", 8.2, c["accent"], 600, "m", "middle"),
        # 4-channel pipeline equalizer
        "".join(eq_svg),
        # Divider + 2x2 Verified Telemetry Metrics
        f'<line x1="16" y1="156" x2="292" y2="156" stroke="{c["rule"]}" stroke-width="1"/>',
        f'<line x1="154" y1="166" x2="154" y2="254" stroke="{c["rule"]}" stroke-width="1"/>',
        txt(20, 186, "55", 21, c["ink"], 700, "m"),
        txt(20, 201, "ORIGINAL REPOS", 9.2, c["muted"], 600, "m"),
        txt(170, 186, total_commits, 21, c["accent"], 700, "m"),
        txt(170, 201, "YR CONTRIBUTIONS", 9.2, c["muted"], 600, "m"),
        txt(20, 236, "134", 21, c["ink"], 700, "m"),
        txt(20, 251, "REPO STARS", 9.2, c["muted"], 600, "m"),
        txt(170, 236, "5", 21, c["accent2"], 700, "m"),
        txt(170, 251, "LIVE DEPLOYMENTS", 9.2, c["muted"], 600, "m"),
        "</g>",
        "</g>",
        # Animated outer fire border
        f'<rect x="8" y="8" width="{w-16}" height="{h-16}" rx="10" fill="none" stroke="{c["rule"]}" stroke-width="1"/>',
        f'<rect x="8" y="8" width="{w-16}" height="{h-16}" rx="10" fill="none" stroke="url(#hframe-{mode})" stroke-width="1.3" class="frame-trace"/>',
        # Left column identity
        f'<rect x="44" y="42" width="8" height="8" rx="2" fill="{c["accent"]}" class="core-pulse"/>',
        txt(62, 50, "navtej@forge ~ main", 12, c["muted"], 600, "m"),
        f'<rect x="205" y="39" width="7" height="13" fill="{c["accent2"]}" class="cur"/>',
        txt(44, 128, "Navtej Madipadiga", 52, c["ink"], 700, "s", extra='letter-spacing="-1.4"'),
        txt(44, 168, "Full-Stack Developer  |  AI Application Developer", 18, c["accent"], 600, "s"),
        txt(44, 208, "Building intelligent digital products through full-stack engineering", 14.5, c["ink2"], 400, "s"),
        txt(44, 230, "and applied AI.", 14.5, c["ink2"], 400, "s"),
        f'<line x1="44" y1="262" x2="624" y2="262" stroke="{c["rule"]}" stroke-width="1"/>',
        txt(44, 290, "Aurora University ('28)  /  ElevanceSkills Intern  /  AVISHKRUTI 2nd Place", 12, c["muted"], 500, "m"),
    ]

    return svg_wrap(
        w,
        h,
        css,
        defs,
        "".join(b),
        "Navtej Madipadiga, Full-Stack Developer and AI Application Developer",
    )


# ---------------------------------------------------------------------------
# 2. TACTILE SVG IGNITION PILL CTA BUTTONS (164 x 36)
# ---------------------------------------------------------------------------
CTA_BUTTONS = [
    ("email", "EMAIL ME", True),
    ("devlens", "DEVLENS LIVE", False),
    ("buildmate", "BUILDMATE LIVE", False),
    ("learnova", "LEARNOVA LIVE", False),
    ("repos", "ALL 55 REPOS", False),
]


def build_cta_button(mode, slug, label, primary=False):
    c = THEMES[mode]
    w, h = 152, 34
    css = """
    @keyframes dotGlow { 0%, 100% { opacity: 0.5; } 50% { opacity: 1; } }
    .dglow { animation: dotGlow 2.4s ease-in-out infinite; }
    """
    defs = f"""
    <linearGradient id="btng-{slug}-{mode}" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="{c['accent3']}"/>
      <stop offset="50%" stop-color="{c['accent']}"/>
      <stop offset="100%" stop-color="{c['accent2']}"/>
    </linearGradient>
    """
    fill_bg = c["accent"] if primary else c["panel"]
    stroke_col = c["accent"] if primary else c["rule"]
    text_col = "#FAF4F0" if primary else c["ink"]
    dot_col = "#FFD000" if primary else c["accent"]

    top_seam = (
        ""
        if primary
        else f'<rect x="24" y="0.5" width="104" height="2" rx="1" fill="url(#btng-{slug}-{mode})"/>'
    )
    b = [
        f'<rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="6" fill="{fill_bg}" stroke="{stroke_col}" stroke-width="1"/>',
        top_seam,
        f'<circle cx="17" cy="17" r="2.8" fill="{dot_col}" class="dglow"/>',
        txt(83, 21, label, 10.6, text_col, 700, "m", "middle", extra='letter-spacing="0.35"'),
    ]
    return svg_wrap(w, h, css, defs, "".join(b), label)


# ---------------------------------------------------------------------------
# 3. ANIMATED MOLTEN SECTION SEPARATOR (1000 x 18)
# ---------------------------------------------------------------------------
def build_divider(mode):
    c = THEMES[mode]
    w, h = 1000, 18
    css = """
    @keyframes glide { 0% { transform: translateX(-180px); opacity: 0; } 20% { opacity: 1; } 80% { opacity: 1; } 100% { transform: translateX(1000px); opacity: 0; } }
    .pulse { animation: glide 6.2s linear infinite; }
    """
    defs = f"""
    <linearGradient id="div-g-{mode}" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="{c['accent3']}" stop-opacity="0"/>
      <stop offset="40%" stop-color="{c['accent']}" stop-opacity="0.9"/>
      <stop offset="65%" stop-color="{c['accent2']}" stop-opacity="0.95"/>
      <stop offset="100%" stop-color="{c['accent2']}" stop-opacity="0"/>
    </linearGradient>
    <clipPath id="div-c-{mode}"><rect x="0" y="0" width="{w}" height="{h}"/></clipPath>
    """
    body = (
        f'<g clip-path="url(#div-c-{mode})">'
        f'<line x1="0" y1="9" x2="{w}" y2="9" stroke="{c["rule"]}" stroke-width="1"/>'
        f'<rect x="0" y="8" width="180" height="2" fill="url(#div-g-{mode})" class="pulse"/>'
        f'<polygon points="500,4 505,9 500,14 495,9" fill="{c["bg"]}" stroke="{c["accent"]}" stroke-width="1.2"/>'
        f"</g>"
    )
    return svg_wrap(w, h, css, defs, body, "Section divider")


# ---------------------------------------------------------------------------
# 4. FEATURED PROJECT PREVIEW CARDS (490 x 250)
# ---------------------------------------------------------------------------
PROJECTS = [
    (
        "devlens",
        "01",
        "DevLens AI",
        "LIVE + REPO",
        "Scores GitHub profiles across six engineering dimensions and builds a monthly roadmap.",
        "Built during ElevanceSkills internship using structured Gemini outputs and 3D AST visuals.",
        ["Next.js 15", "React 19", "Gemini API", "Three.js", "Recharts"],
    ),
    (
        "buildmate",
        "02",
        "BuildMate",
        "LIVE + REPO",
        "Escrow-style academic project marketplace with locked scope and verified delivery gates.",
        "Server-side Razorpay HMAC payment verification, Google OAuth, and strict role-based access.",
        ["TypeScript", "Razorpay HMAC", "Google OAuth", "RBAC", "Vercel"],
    ),
    (
        "learnova",
        "03",
        "Learnova AI",
        "LIVE + REPO",
        "Adaptive learning platform mapping prerequisite concepts across interactive mastery graphs.",
        "Pairs guided AI tutoring with structured concept progression across core CS topics.",
        ["Python", "AI Tutoring", "Mastery Graphs", "Vercel"],
    ),
    (
        "autodoc",
        "04",
        "AutoDoc AI",
        "SOURCE REPO",
        "Generates repository documentation and flags drift whenever source code diverges.",
        "Routes requests across Gemini, Claude, and OpenAI providers with Vercel KV state caching.",
        ["JavaScript", "Gemini", "Claude", "OpenAI", "Vercel KV"],
    ),
    (
        "batsense",
        "05",
        "BATsense",
        "LIVE + REPO",
        "Motion-controlled cricket game turning a smartphone into a bat with real sensor physics.",
        "Deterministic gyroscope and accelerometer swing-to-shot mapping with Web Audio feedback.",
        ["JavaScript", "DeviceMotion", "Gyroscope", "Web Audio"],
    ),
    (
        "velvetcycle",
        "06",
        "VelvetCycle",
        "ANDROID REPO",
        "Privacy-first native Android period tracker built for users in India with no ad trackers.",
        "Calculator-disguise PIN and biometric lock, encrypted local storage, English/Hindi/Telugu.",
        ["Kotlin", "Android SDK", "Encrypted Storage", "i18n"],
    ),
]


def build_project_card(mode, slug, num, name, badge, problem, highlight, stack):
    c = THEMES[mode]
    w, h = 490, 250
    css = """
    @keyframes barSlide { 0% { transform: translateX(-120px); opacity: 0; } 25% { opacity: 0.95; } 75% { opacity: 0.95; } 100% { transform: translateX(490px); opacity: 0; } }
    .top-bar { animation: barSlide 8.5s linear infinite; }
    """
    defs = f"""
    <linearGradient id="pg-{slug}-{mode}" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="{c['accent3']}" stop-opacity="0"/>
      <stop offset="45%" stop-color="{c['accent']}" stop-opacity="0.95"/>
      <stop offset="70%" stop-color="{c['accent2']}" stop-opacity="0.95"/>
      <stop offset="100%" stop-color="{c['accent2']}" stop-opacity="0"/>
    </linearGradient>
    <linearGradient id="pind-{slug}-{mode}" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="{c['accent3']}"/>
      <stop offset="100%" stop-color="{c['accent2']}"/>
    </linearGradient>
    <clipPath id="pc-{slug}-{mode}"><rect x="2" y="2" width="{w-4}" height="{h-4}" rx="8"/></clipPath>
    """
    b = [
        f'<rect width="{w}" height="{h}" rx="8" fill="{c["bg"]}"/>',
        f'<g clip-path="url(#pc-{slug}-{mode})">',
        f'<rect x="2" y="2" width="{w-4}" height="2" fill="{c["rule"]}"/>',
        f'<rect x="0" y="2" width="120" height="2.2" fill="url(#pg-{slug}-{mode})" class="top-bar"/>',
        "</g>",
        f'<rect x="1.5" y="1.5" width="{w-3}" height="{h-3}" rx="8" fill="none" stroke="{c["rule"]}" stroke-width="1"/>',
        # Top row: molten bar + index + status pill
        f'<rect x="24" y="25" width="24" height="3.2" rx="1.6" fill="url(#pind-{slug}-{mode})"/>',
        txt(56, 30, num, 11.5, c["muted"], 600, "m"),
        f'<rect x="364" y="16" width="102" height="22" rx="4" fill="{c["accent_soft"]}" stroke="{c["accent"]}" stroke-opacity="0.5" stroke-width="1"/>',
        txt(415, 31, badge, 10.2, c["accent"], 700, "m", "middle"),
        # Project Title
        txt(24, 70, name, 25, c["ink"], 700, "s", extra='letter-spacing="-0.5"'),
    ]

    y = 97
    for ln in textwrap.wrap(problem, 58)[:2]:
        b.append(txt(24, y, ln, 13, c["ink2"], 400, "s"))
        y += 18

    y += 7
    b.append(f'<line x1="24" y1="{y - 8}" x2="466" y2="{y - 8}" stroke="{c["rule"]}" stroke-width="1"/>')
    y += 7
    for ln in textwrap.wrap(highlight, 60)[:2]:
        b.append(txt(24, y, ln, 12.2, c["ink"], 500, "s"))
        y += 17

    b.append(chips(24, 206, stack, 442, c))
    return svg_wrap(w, h, css, defs, "".join(b), f"{name}: {problem}")


# ---------------------------------------------------------------------------
# 5. AI & ENGINEERING FOCUS ARCHITECTURE DIAGRAM (1000 x 216)
# ---------------------------------------------------------------------------
def build_architecture_diagram(mode):
    c = THEMES[mode]
    w, h = 1000, 216
    css = """
    @keyframes flow { 0% { stroke-dashoffset: 48; } 100% { stroke-dashoffset: 0; } }
    @keyframes blinkDot { 0%, 100% { opacity: 0.35; } 50% { opacity: 1; } }
    .wire { stroke-dasharray: 6 6; animation: flow 2.2s linear infinite; }
    .dot1 { animation: blinkDot 2.8s ease-in-out infinite; }
    .dot2 { animation: blinkDot 2.8s ease-in-out 0.7s infinite; }
    .dot3 { animation: blinkDot 2.8s ease-in-out 1.4s infinite; }
    .dot4 { animation: blinkDot 2.8s ease-in-out 2.1s infinite; }
    """
    defs = f"""
    <linearGradient id="arch-g-{mode}" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="{c['accent3']}"/>
      <stop offset="55%" stop-color="{c['accent']}"/>
      <stop offset="100%" stop-color="{c['accent2']}"/>
    </linearGradient>
    """
    stages = [
        ("01", "Interface Layer", "Next.js, React, Kotlin", "Responsive web, PWA & Android", "dot1"),
        ("02", "API & Auth Gate", "Node, Flask, OAuth, RBAC", "Server-verified payments & state", "dot2"),
        ("03", "Applied AI Core", "Gemini, Claude, OpenAI", "RAG pipelines, structured output", "dot3"),
        ("04", "Persistent Data", "PostgreSQL, MySQL, KV", "3NF schemas, triggers, encryption", "dot4"),
    ]
    b = [
        f'<rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="10" fill="{c["bg"]}" stroke="{c["rule"]}" stroke-width="1"/>',
        txt(28, 34, "End-to-End Applied AI & Full-Stack Architecture Pattern", 13.5, c["ink"], 700, "s"),
        txt(970, 33, "PRODUCTION FLOW", 10.5, c["accent"], 700, "m", "end", extra='letter-spacing="0.8"'),
        f'<line x1="28" y1="48" x2="970" y2="48" stroke="{c["rule"]}" stroke-width="1"/>',
    ]

    card_w = 210
    gap = 34
    start_x = 28
    cy = 70
    ch = 122

    for idx, (num, title, tech, sub, dot_cls) in enumerate(stages):
        x = start_x + idx * (card_w + gap)
        b.append(
            f'<rect x="{x}" y="{cy}" width="{card_w}" height="{ch}" rx="8" '
            f'fill="{c["panel"]}" stroke="{c["rule"]}" stroke-width="1"/>'
        )
        b.append(f'<rect x="{x}" y="{cy}" width="{card_w}" height="3" rx="1.5" fill="url(#arch-g-{mode})"/>')
        b.append(txt(x + 16, cy + 28, num, 11, c["accent"], 700, "m"))
        b.append(f'<circle cx="{x + card_w - 18}" cy="{cy + 24}" r="3.2" fill="{c["accent2"]}" class="{dot_cls}"/>')
        b.append(txt(x + 16, cy + 56, title, 15.5, c["ink"], 700, "s"))
        b.append(txt(x + 16, cy + 80, tech, 11.5, c["ink2"], 500, "m"))
        b.append(txt(x + 16, cy + 101, sub, 11.2, c["muted"], 400, "s"))

        if idx < len(stages) - 1:
            x1 = x + card_w + 2
            x2 = x + card_w + gap - 2
            ym = cy + ch // 2
            b.append(
                f'<line x1="{x1}" y1="{ym}" x2="{x2}" y2="{ym}" '
                f'stroke="{c["accent"]}" stroke-width="1.8" class="wire"/>'
            )

    return svg_wrap(w, h, css, defs, "".join(b), "End-to-end applied AI and full-stack architecture diagram")


# ---------------------------------------------------------------------------
# 6. VERIFIED GITHUB LANGUAGE & REPO SNAPSHOT CARD (495 x 195)
# ---------------------------------------------------------------------------
LANG_DATA = [
    ("TypeScript", 16, 30.8),
    ("JavaScript", 14, 26.9),
    ("Python", 6, 11.5),
    ("HTML", 6, 11.5),
    ("CSS", 5, 9.6),
    ("Kotlin", 4, 7.7),
    ("Java", 1, 1.9),
]


def build_language_stats(mode):
    c = THEMES[mode]
    w, h = 495, 195
    css = """
    @keyframes grow { from { transform: scaleX(0); } to { transform: scaleX(1); } }
    .bar-fill { transform-origin: left center; animation: grow 1.1s cubic-bezier(0.16, 1, 0.3, 1) 1; }
    """
    defs = ""
    b = [
        f'<rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="8" fill="{c["bg"]}" stroke="{c["rule"]}" stroke-width="1"/>',
        txt(24, 30, "Repository Language Distribution", 14.5, c["ink"], 700, "s"),
        txt(471, 30, "55 original repos | 134 stars", 11.2, c["accent"], 600, "m", "end"),
        f'<line x1="24" y1="42" x2="471" y2="42" stroke="{c["rule"]}" stroke-width="1"/>',
    ]

    bar_x, bar_y, bar_w, bar_h = 24, 54, 447, 10
    b.append(f'<rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" rx="5" fill="{c["bar_bg"]}"/>')
    shades_dark = ["#FF3B00", "#FF6600", "#FF9000", "#FFB800", "#D94E34", "#9E4D3E", "#6E554F"]
    shades_light = ["#B82500", "#D93D00", "#E86400", "#D98A00", "#B54B38", "#8A4B3F", "#6B5550"]
    shades = shades_dark if mode == "dark" else shades_light

    cur_x = bar_x
    for idx, (lang, count, pct) in enumerate(LANG_DATA):
        seg_w = max(4, round(bar_w * (pct / 100.0)))
        if idx == len(LANG_DATA) - 1:
            seg_w = max(4, (bar_x + bar_w) - cur_x)
        b.append(
            f'<rect x="{cur_x}" y="{bar_y}" width="{seg_w}" height="{bar_h}" '
            f'rx="{3 if idx in (0, len(LANG_DATA)-1) else 0}" fill="{shades[idx]}" class="bar-fill"/>'
        )
        cur_x += seg_w

    col_x = [24, 258]
    for idx, (lang, count, pct) in enumerate(LANG_DATA):
        col = idx % 2
        row = idx // 2
        lx = col_x[col]
        ly = 89 + row * 26
        unit = "repo" if count == 1 else "repos"
        b.append(f'<rect x="{lx}" y="{ly - 9}" width="9" height="9" rx="2" fill="{shades[idx]}"/>')
        b.append(txt(lx + 17, ly, lang, 12.5, c["ink"], 600, "s"))
        b.append(txt(lx + 213, ly, f"{count} {unit} ({pct:.1f}%)", 11.2, c["muted"], 500, "m", "end"))

    return svg_wrap(
        w,
        h,
        css,
        defs,
        "".join(b),
        "Verified GitHub language distribution across 55 original repositories",
    )


# ---------------------------------------------------------------------------
# 7. 3D ISOMETRIC FIRE CONTRIBUTION SKYLINE + 53-WEEK IGNITION CONSOLE (1000 x 336)
# ---------------------------------------------------------------------------
def build_fire_contributions(mode, contrib_data):
    c = THEMES[mode]
    w, h = 1000, 336
    weeks = contrib_data["weeks"]
    num_weeks = len(weeks)
    total_str = contrib_data.get("total_contributions", "1,929")
    active_days = contrib_data.get("active_days", 153)
    peak_streak = contrib_data.get("peak_streak", 32)

    css = """
    @keyframes sweepX { 0% { transform: translateX(-80px); opacity: 0; } 12% { opacity: 0.75; } 88% { opacity: 0.75; } 100% { transform: translateX(920px); opacity: 0; } }
    @keyframes crownPulse { 0%, 100% { opacity: 0.55; } 50% { opacity: 1; } }
    @keyframes skySpark { 0% { transform: translateY(0px); opacity: 0; } 25% { opacity: 0.9; } 100% { transform: translateY(-28px); opacity: 0; } }
    .spark-scan { animation: sweepX 9s linear infinite; }
    .crown { animation: crownPulse 2.6s ease-in-out infinite; }
    .sk1 { animation: skySpark 3.2s ease-out 0.0s infinite; }
    .sk2 { animation: skySpark 3.8s ease-out 1.0s infinite; }
    .sk3 { animation: skySpark 3.5s ease-out 2.1s infinite; }
    """

    defs = f"""
    <linearGradient id="sp-area-{mode}" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="{c['accent']}" stop-opacity="{'0.34' if mode == 'dark' else '0.22'}"/>
      <stop offset="100%" stop-color="{c['accent3']}" stop-opacity="0.01"/>
    </linearGradient>
    <linearGradient id="sp-stroke-{mode}" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="{c['accent3']}"/>
      <stop offset="50%" stop-color="{c['accent']}"/>
      <stop offset="100%" stop-color="{c['accent2']}"/>
    </linearGradient>
    <linearGradient id="sp-beam-{mode}" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="{c['accent2']}" stop-opacity="0"/>
      <stop offset="50%" stop-color="{c['accent2']}" stop-opacity="{'0.28' if mode == 'dark' else '0.18'}"/>
      <stop offset="100%" stop-color="{c['accent2']}" stop-opacity="0"/>
    </linearGradient>
    <clipPath id="sp-clip-{mode}">
      <rect x="44" y="54" width="912" height="58" rx="4"/>
    </clipPath>
    """

    b = [
        f'<rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="10" fill="{c["bg"]}" stroke="{c["rule"]}" stroke-width="1"/>',
        # Header bar
        f'<circle cx="30" cy="25" r="3.5" fill="{c["accent"]}" class="crown"/>',
        txt(44, 29, "365-DAY ENGINEERING CONTRIBUTION FORGE", 12.2, c["ink"], 700, "m", extra='letter-spacing="0.5"'),
        txt(
            972,
            29,
            f"{total_str} CONTRIBUTIONS  |  {active_days} ACTIVE DAYS  |  {peak_streak}-DAY PEAK STREAK",
            10.8,
            c["accent"],
            600,
            "m",
            "end",
        ),
        f'<line x1="24" y1="44" x2="976" y2="44" stroke="{c["rule"]}" stroke-width="1"/>',
    ]

    # --- UPPER TRACK: 53-WEEK IGNITION MOMENTUM SPARKLINE (y=56..110) ---
    weekly_sums = [sum(wk["levels"]) for wk in weeks]
    max_w = max(1, max(weekly_sums))
    sx0, sx1 = 48.0, 952.0
    sy_base, sy_top = 106.0, 60.0
    step_x = (sx1 - sx0) / max(1, num_weeks - 1)

    pts = []
    for idx, val in enumerate(weekly_sums):
        px = sx0 + idx * step_x
        py = sy_base - (val / max_w) * (sy_base - sy_top)
        pts.append((px, py, val))

    # Build smooth SVG path using midpoint quadratic segments
    line_cmds = [f"M{pts[0][0]:.1f},{pts[0][1]:.1f}"]
    for idx in range(1, len(pts)):
        x0, y0, _ = pts[idx - 1]
        x1, y1, _ = pts[idx]
        mx = (x0 + x1) / 2.0
        my = (y0 + y1) / 2.0
        line_cmds.append(f"Q{x0:.1f},{y0:.1f} {mx:.1f},{my:.1f}")
    line_cmds.append(f"L{pts[-1][0]:.1f},{pts[-1][1]:.1f}")
    stroke_d = " ".join(line_cmds)
    area_d = f"{stroke_d} L{pts[-1][0]:.1f},{sy_base:.1f} L{pts[0][0]:.1f},{sy_base:.1f} Z"

    b.append(f'<line x1="48" y1="{sy_base:.1f}" x2="952" y2="{sy_base:.1f}" stroke="{c["rule"]}" stroke-width="1"/>')
    b.append(f'<line x1="48" y1="83" x2="952" y2="83" stroke="{c["grid"]}" stroke-width="1" stroke-dasharray="3 4"/>')
    b.append(f'<g clip-path="url(#sp-clip-{mode})">')
    b.append(f'<path d="{area_d}" fill="url(#sp-area-{mode})"/>')
    b.append(f'<path d="{stroke_d}" fill="none" stroke="url(#sp-stroke-{mode})" stroke-width="2" stroke-linecap="round"/>')
    b.append(f'<rect x="44" y="54" width="64" height="58" fill="url(#sp-beam-{mode})" class="spark-scan"/>')
    b.append("</g>")

    # Highlight top-4 peak momentum weeks
    top_peaks = sorted(enumerate(pts), key=lambda item: item[1][2], reverse=True)[:4]
    for _, (px, py, val) in top_peaks:
        if val > 0:
            b.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="3.2" fill="{c["accent2"]}" stroke="{c["bg"]}" stroke-width="1.2"/>')

    # Month labels across sparkline baseline
    month_names = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    last_month = None
    last_label_x = -100.0
    for idx, wk in enumerate(weeks):
        dt = datetime.date.fromisoformat(wk["start"])
        if dt.month != last_month:
            px = sx0 + idx * step_x
            if px - last_label_x >= 44:
                b.append(txt(round(px, 1), 120, month_names[dt.month - 1], 9.5, c["muted"], 500, "m", "middle"))
                last_label_x = px
            last_month = dt.month

    # --- LOWER STAGE: 3D ISOMETRIC 53x7 EMBER TOWER SKYLINE (y=130..308) ---
    dx_w, dy_w = 13.0, 2.0
    dx_d, dy_d = -10.0, 5.1
    ox = 500.0 - ((num_weeks - 1) * dx_w + 6 * dx_d) / 2.0
    oy = 166.0

    # Tile half-vectors (tight micro-gap between isometric prisms)
    ux, uy = 5.4, 0.83
    vx, vy = -4.1, 2.08

    heights = [2.4, 9.0, 17.5, 26.5, 36.0]
    pal_dark = [
        ("#1C1411", "#140E0C", "#0F0B09"),
        ("#A82400", "#7D1A00", "#591200"),
        ("#FF4500", "#C73200", "#8F2200"),
        ("#FF8400", "#D16000", "#9C4200"),
        ("#FFD000", "#FF9500", "#C95B00"),
    ]
    pal_light = [
        ("#EDE2DA", "#E0D2C8", "#D4C4B8"),
        ("#E06D3B", "#C25425", "#9E4019"),
        ("#D93D00", "#B33000", "#8C2400"),
        ("#EB6A00", "#C45200", "#993D00"),
        ("#F59E0B", "#D97706", "#B45309"),
    ]
    pal = pal_dark if mode == "dark" else pal_light

    towers = []
    peak_sparks = []
    spark_classes = ["sk1", "sk2", "sk3"]

    for w_idx, wk in enumerate(weeks):
        lvls = wk["levels"]
        for d_idx in range(7):
            lvl = max(0, min(4, int(lvls[d_idx])))
            cx = ox + w_idx * dx_w + d_idx * dx_d
            cy = oy + w_idx * dy_w + d_idx * dy_d
            ht = heights[lvl]
            col_top, col_left, col_right = pal[lvl]

            bx0, by0 = cx - ux - vx, cy - uy - vy  # back
            bx1, by1 = cx + ux - vx, cy + uy - vy  # right
            bx2, by2 = cx + ux + vx, cy + uy + vy  # front
            bx3, by3 = cx - ux + vx, cy - uy + vy  # left

            ty0, ty1, ty2, ty3 = by0 - ht, by1 - ht, by2 - ht, by3 - ht

            # Left face, right face, top face (strictly back-to-front painter order)
            towers.append(
                f'<path d="M{bx3:.1f},{ty3:.1f}L{bx2:.1f},{ty2:.1f}L{bx2:.1f},{by2:.1f}L{bx3:.1f},{by3:.1f}Z" fill="{col_left}"/>'
                f'<path d="M{bx2:.1f},{ty2:.1f}L{bx1:.1f},{ty1:.1f}L{bx1:.1f},{by1:.1f}L{bx2:.1f},{by2:.1f}Z" fill="{col_right}"/>'
                f'<path d="M{bx0:.1f},{ty0:.1f}L{bx1:.1f},{ty1:.1f}L{bx2:.1f},{ty2:.1f}L{bx3:.1f},{ty3:.1f}Z" fill="{col_top}"/>'
            )

            if lvl >= 3 and len(peak_sparks) < 12:
                scls = spark_classes[len(peak_sparks) % 3]
                peak_sparks.append(
                    f'<circle cx="{cx:.1f}" cy="{cy - ht - 3:.1f}" r="{2.1 if lvl == 4 else 1.5}" '
                    f'fill="{c["accent2"]}" class="{scls}"/>'
                )

    b.append("".join(towers))
    b.append("".join(peak_sparks))

    # Footer legend inside contribution console
    b.append(txt(28, 322, "53-WEEK ISOMETRIC THERMAL SKYLINE  /  LIVE GITHUB CONTRIBUTION DATA", 9.8, c["muted"], 500, "m"))
    b.append(txt(810, 322, "LESS", 9.5, c["muted"], 600, "m", "end"))
    for idx in range(5):
        lx = 818 + idx * 17
        b.append(f'<rect x="{lx}" y="313" width="11" height="10" rx="2" fill="{pal[idx][0]}" stroke="{c["rule"]}" stroke-width="0.6"/>')
    b.append(txt(910, 322, "MORE", 9.5, c["muted"], 600, "m", "start"))

    return svg_wrap(
        w,
        h,
        css,
        defs,
        "".join(b),
        f"3D Isometric Fire Contribution Skyline for N-AVTEJ ({total_str} contributions in the last year)",
    )


# ---------------------------------------------------------------------------
# 8. PROFESSIONAL FOOTER (1000 x 92)
# ---------------------------------------------------------------------------
def build_footer(mode):
    c = THEMES[mode]
    w, h = 1000, 92
    css = """
    @keyframes footScan { 0% { transform: translateX(-180px); opacity: 0; } 20% { opacity: 0.9; } 80% { opacity: 0.9; } 100% { transform: translateX(1000px); opacity: 0; } }
    .foot-beam { animation: footScan 7.5s linear infinite; }
    """
    defs = f"""
    <linearGradient id="fg-{mode}" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="{c['accent3']}" stop-opacity="0"/>
      <stop offset="45%" stop-color="{c['accent']}" stop-opacity="0.95"/>
      <stop offset="65%" stop-color="{c['accent2']}" stop-opacity="0.95"/>
      <stop offset="100%" stop-color="{c['accent2']}" stop-opacity="0"/>
    </linearGradient>
    <linearGradient id="fbar-{mode}" x1="0" y1="1" x2="0" y2="0">
      <stop offset="0%" stop-color="{c['accent3']}"/>
      <stop offset="55%" stop-color="{c['accent']}"/>
      <stop offset="100%" stop-color="{c['accent2']}"/>
    </linearGradient>
    <clipPath id="fc-{mode}"><rect x="2" y="2" width="{w-4}" height="{h-4}" rx="8"/></clipPath>
    """
    b = [
        f'<rect width="{w}" height="{h}" rx="8" fill="{c["bg"]}"/>',
        f'<g clip-path="url(#fc-{mode})">',
        f'<rect x="0" y="2" width="180" height="2.2" fill="url(#fg-{mode})" class="foot-beam"/>',
        "</g>",
        f'<rect x="1.5" y="1.5" width="{w-3}" height="{h-3}" rx="8" fill="none" stroke="{c["rule"]}" stroke-width="1"/>',
        f'<rect x="32" y="34" width="6" height="24" rx="2" fill="url(#fbar-{mode})"/>',
        txt(50, 44, "Navtej Madipadiga", 16.5, c["ink"], 700, "s"),
        txt(50, 63, "Full-Stack Developer | AI Application Developer  /  B.Tech CS Class of 2028", 12, c["muted"], 500, "m"),
        txt(968, 44, "madipadiganavtej@gmail.com", 13.5, c["accent"], 600, "m", "end"),
        txt(968, 63, "Hyderabad, India  /  github.com/N-AVTEJ", 12, c["muted"], 500, "m", "end"),
    ]
    return svg_wrap(w, h, css, defs, "".join(b), "Navtej Madipadiga footer")


def save(base_dir, rel_path, content):
    full = os.path.join(base_dir, rel_path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w", encoding="utf-8") as f:
        f.write(content)


def main():
    parser = argparse.ArgumentParser(description="Build Molten Forge Fire SVGs for N-AVTEJ/N-AVTEJ")
    parser.add_argument("--live", action="store_true", help="Require live GitHub contribution data")
    parser.add_argument("--out-dir", default=DEFAULT_ASSETS, help="Output directory for SVG assets")
    args = parser.parse_args()

    out_dir = os.path.abspath(args.out_dir)
    for d in DIRS:
        os.makedirs(os.path.join(out_dir, d), exist_ok=True)

    contrib_data = load_contributions("N-AVTEJ", force_live=args.live)

    count = 0
    for mode in ("dark", "light"):
        save(out_dir, f"banner/hero-{mode}.svg", build_hero(mode, contrib_data))
        save(out_dir, f"separators/divider-{mode}.svg", build_divider(mode))
        save(out_dir, f"diagrams/ai-architecture-{mode}.svg", build_architecture_diagram(mode))
        save(out_dir, f"stats/languages-{mode}.svg", build_language_stats(mode))
        save(out_dir, f"stats/fire-contributions-{mode}.svg", build_fire_contributions(mode, contrib_data))
        save(out_dir, f"footer/footer-{mode}.svg", build_footer(mode))
        count += 6

        for slug, label, primary in CTA_BUTTONS:
            save(out_dir, f"buttons/cta-{slug}-{mode}.svg", build_cta_button(mode, slug, label, primary))
            count += 1

        for slug, num, name, badge, problem, highlight, stack in PROJECTS:
            save(
                out_dir,
                f"project-previews/{slug}-{mode}.svg",
                build_project_card(mode, slug, num, name, badge, problem, highlight, stack),
            )
            count += 1

    print(
        f"Generated {count} dual-theme Molten Forge Fire SVGs in {out_dir} "
        f"(contributions={contrib_data['total_contributions']}, active_days={contrib_data['active_days']}, weeks={len(contrib_data['weeks'])})"
    )


if __name__ == "__main__":
    main()
