"""Generates the complete dual-theme (GitHub Dark + Light) animated SVG suite for N-AVTEJ/N-AVTEJ.

Brand palette:
- Primary accent: Chartreuse / vibrant green (#A3F000 dark / #4D7C0F + #76C400 light)
- Supporting surfaces: Deep charcoal (#0E1216 / #151B21 dark), neutral pale paper (#F6F8F5 light)
- 100% GitHub-safe SVG 1.1 + inline CSS @keyframes with prefers-reduced-motion fallback.

Run:
    python tools/build_profile_assets.py
"""
import os
import textwrap
from xml.sax.saxutils import escape as esc

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
ASSETS = os.path.join(ROOT, "assets")

DIRS = [
    "banner",
    "separators",
    "project-previews",
    "diagrams",
    "stats",
    "footer",
]
for d in DIRS:
    os.makedirs(os.path.join(ASSETS, d), exist_ok=True)

THEMES = {
    "dark": {
        "bg": "#0E1216",
        "panel": "#141A20",
        "panel2": "#1A222A",
        "ink": "#F2F6F2",
        "ink2": "#B4C0CA",
        "muted": "#7C8894",
        "rule": "#242F3A",
        "grid": "#1B242D",
        "accent": "#A3F000",
        "accent2": "#48D86A",
        "accent_soft": "rgba(163, 240, 0, 0.12)",
        "accent_ink": "#0E1216",
        "bar_bg": "#1D2630",
        "chip_bg": "#151C23",
        "chip_stroke": "#273340",
    },
    "light": {
        "bg": "#F6F8F5",
        "panel": "#ECF1EA",
        "panel2": "#E3EAE1",
        "ink": "#11161A",
        "ink2": "#3A4650",
        "muted": "#5E6B75",
        "rule": "#CFD9CE",
        "grid": "#DFE7DD",
        "accent": "#4D7C0F",
        "accent2": "#65A30D",
        "accent_soft": "rgba(77, 124, 15, 0.10)",
        "accent_ink": "#F6F8F5",
        "bar_bg": "#DCE4DA",
        "chip_bg": "#EDF2EB",
        "chip_stroke": "#C9D5C7",
    },
}

SANS = "'Segoe UI',system-ui,-apple-system,Helvetica,Arial,sans-serif"
MONO = "'JetBrains Mono','SF Mono',ui-monospace,Menlo,Consolas,monospace"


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


def txt(x, y, val, size=14, fill="#F2F6F2", weight=400, cls="s", anchor="start", extra=""):
    return (
        f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" '
        f'font-weight="{weight}" text-anchor="{anchor}" class="{cls}" {extra}>'
        f"{esc(val)}</text>"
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
# 1. HERO BANNER (1000 x 312)
# ---------------------------------------------------------------------------
def build_hero(mode):
    c = THEMES[mode]
    w, h = 1000, 312
    css = """
    @keyframes trace { 0% { stroke-dashoffset: 2600; } 100% { stroke-dashoffset: 0; } }
    @keyframes scan { 0% { transform: translateX(-220px); opacity: 0; } 15% { opacity: 0.9; } 85% { opacity: 0.9; } 100% { transform: translateX(960px); opacity: 0; } }
    @keyframes nodePulse { 0%, 100% { opacity: 0.35; } 50% { opacity: 1; } }
    @keyframes cursorBlink { 0%, 49% { opacity: 1; } 50%, 100% { opacity: 0; } }
    .frame-trace { stroke-dasharray: 2600; stroke-dashoffset: 0; animation: trace 2.2s cubic-bezier(0.16, 1, 0.3, 1) 1; }
    .scan-beam { animation: scan 7.5s linear infinite; }
    .node-a { animation: nodePulse 3.6s ease-in-out infinite; }
    .node-b { animation: nodePulse 3.6s ease-in-out 1.2s infinite; }
    .node-c { animation: nodePulse 3.6s ease-in-out 2.4s infinite; }
    .cur { animation: cursorBlink 1.1s steps(1) infinite; }
    """
    defs = f"""
    <pattern id="grid-{mode}" width="28" height="28" patternUnits="userSpaceOnUse">
      <path d="M 28 0 L 0 0 0 28" fill="none" stroke="{c['grid']}" stroke-width="1"/>
    </pattern>
    <linearGradient id="accent-grad-{mode}" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="{c['accent']}" stop-opacity="0.95"/>
      <stop offset="55%" stop-color="{c['accent2']}" stop-opacity="0.75"/>
      <stop offset="100%" stop-color="{c['accent']}" stop-opacity="0.15"/>
    </linearGradient>
    <linearGradient id="scan-grad-{mode}" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="{c['accent']}" stop-opacity="0"/>
      <stop offset="50%" stop-color="{c['accent']}" stop-opacity="0.85"/>
      <stop offset="100%" stop-color="{c['accent']}" stop-opacity="0"/>
    </linearGradient>
    <radialGradient id="ambient-{mode}" cx="0.86" cy="0.22" r="0.55">
      <stop offset="0%" stop-color="{c['accent']}" stop-opacity="{'0.13' if mode == 'dark' else '0.09'}"/>
      <stop offset="100%" stop-color="{c['accent']}" stop-opacity="0"/>
    </radialGradient>
    <clipPath id="hero-clip-{mode}">
      <rect x="8" y="8" width="{w-16}" height="{h-16}" rx="10"/>
    </clipPath>
    """

    b = [
        f'<rect width="{w}" height="{h}" rx="10" fill="{c["bg"]}"/>',
        f'<g clip-path="url(#hero-clip-{mode})">',
        f'<rect x="8" y="8" width="{w-16}" height="{h-16}" fill="url(#grid-{mode})" opacity="0.55"/>',
        f'<rect x="8" y="8" width="{w-16}" height="{h-16}" fill="url(#ambient-{mode})"/>',
        # Top subtle chartreuse gradient trace beam
        f'<rect x="8" y="8" width="220" height="2" fill="url(#scan-grad-{mode})" class="scan-beam"/>',
        # Right-side subtle architectural code-graph motif
        f'<g transform="translate(694, 52)">',
        f'<rect x="0" y="0" width="266" height="208" rx="8" fill="{c["panel"]}" stroke="{c["rule"]}" stroke-width="1"/>',
        f'<line x1="0" y1="34" x2="266" y2="34" stroke="{c["rule"]}" stroke-width="1"/>',
        txt(16, 22, "profile.config.ts", 11.5, c["muted"], 500, "m"),
        txt(250, 22, "2028", 11, c["accent"], 600, "m", "end"),
        # Structured code motif lines (real facts only)
        txt(16, 62, "const engineer = {", 11.5, c["muted"], 400, "m"),
        txt(28, 84, 'focus: ["Full-Stack", "AI"],', 11.5, c["ink"], 500, "m"),
        txt(28, 106, 'stack: ["TS", "Python", "Kotlin"],', 11.5, c["ink2"], 400, "m"),
        txt(28, 128, 'base:  "Hyderabad, IN",', 11.5, c["ink2"], 400, "m"),
        txt(28, 150, 'edu:   "B.Tech CS \'28",', 11.5, c["ink2"], 400, "m"),
        txt(28, 172, 'open:  "Internships & SWE"', 11.5, c["accent"], 600, "m"),
        txt(16, 194, "};", 11.5, c["muted"], 400, "m"),
        # Subtle pulsing conduit nodes on right edge of code box
        f'<circle cx="246" cy="80" r="2.8" fill="{c["accent"]}" class="node-a"/>',
        f'<circle cx="246" cy="124" r="2.8" fill="{c["accent2"]}" class="node-b"/>',
        f'<circle cx="246" cy="168" r="2.8" fill="{c["accent"]}" class="node-c"/>',
        "</g>",
        "</g>",
        # Animated outer stroke border
        f'<rect x="8" y="8" width="{w-16}" height="{h-16}" rx="10" fill="none" stroke="{c["rule"]}" stroke-width="1"/>',
        f'<rect x="8" y="8" width="{w-16}" height="{h-16}" rx="10" fill="none" stroke="url(#accent-grad-{mode})" stroke-width="1.2" class="frame-trace"/>',
        # Terminal status prompt line
        f'<rect x="44" y="42" width="8" height="8" rx="2" fill="{c["accent"]}"/>',
        txt(62, 50, "navtej@github ~ main", 12, c["muted"], 500, "m"),
        f'<rect x="209" y="39" width="7" height="13" fill="{c["accent"]}" class="cur"/>',
        # Display Name
        txt(44, 122, "Navtej Madipadiga", 52, c["ink"], 700, "s", extra='letter-spacing="-1.4"'),
        # Role Identity Line
        txt(44, 160, "Full-Stack Developer  |  AI Application Developer", 18, c["accent"], 600, "s"),
        # Positioning Statement (plain, crisp, wrapped cleanly)
        txt(44, 196, "Building intelligent digital products through full-stack engineering", 14.5, c["ink2"], 400, "s"),
        txt(44, 217, "and applied AI.", 14.5, c["ink2"], 400, "s"),
        # Bottom hairline + verified metadata strip
        f'<line x1="44" y1="244" x2="660" y2="244" stroke="{c["rule"]}" stroke-width="1"/>',
        txt(44, 270, "Aurora University  /  ElevanceSkills Intern  /  AVISHKRUTI 2nd Place", 12.2, c["muted"], 500, "m"),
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
# 2. ANIMATED SECTION SEPARATOR (1000 x 18)
# ---------------------------------------------------------------------------
def build_divider(mode):
    c = THEMES[mode]
    w, h = 1000, 18
    css = """
    @keyframes glide { 0% { transform: translateX(-160px); opacity: 0; } 20% { opacity: 1; } 80% { opacity: 1; } 100% { transform: translateX(1000px); opacity: 0; } }
    .pulse { animation: glide 6.5s linear infinite; }
    """
    defs = f"""
    <linearGradient id="div-g-{mode}" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="{c['accent']}" stop-opacity="0"/>
      <stop offset="50%" stop-color="{c['accent']}" stop-opacity="0.9"/>
      <stop offset="100%" stop-color="{c['accent']}" stop-opacity="0"/>
    </linearGradient>
    <clipPath id="div-c-{mode}"><rect x="0" y="0" width="{w}" height="{h}"/></clipPath>
    """
    body = (
        f'<g clip-path="url(#div-c-{mode})">'
        f'<line x1="0" y1="9" x2="{w}" y2="9" stroke="{c["rule"]}" stroke-width="1"/>'
        f'<rect x="0" y="8" width="160" height="2" fill="url(#div-g-{mode})" class="pulse"/>'
        f'<rect x="496" y="6" width="8" height="6" rx="1" fill="{c["bg"]}" stroke="{c["accent"]}" stroke-width="1"/>'
        f"</g>"
    )
    return svg_wrap(w, h, css, defs, body, "Section divider")


# ---------------------------------------------------------------------------
# 3. FEATURED PROJECT PREVIEW CARDS (490 x 244)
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
    w, h = 490, 244
    css = """
    @keyframes barSlide { 0% { transform: translateX(-110px); opacity: 0; } 25% { opacity: 0.9; } 75% { opacity: 0.9; } 100% { transform: translateX(490px); opacity: 0; } }
    .top-bar { animation: barSlide 9s linear infinite; }
    """
    defs = f"""
    <linearGradient id="pg-{slug}-{mode}" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="{c['accent']}" stop-opacity="0"/>
      <stop offset="50%" stop-color="{c['accent']}" stop-opacity="0.9"/>
      <stop offset="100%" stop-color="{c['accent']}" stop-opacity="0"/>
    </linearGradient>
    <clipPath id="pc-{slug}-{mode}"><rect x="2" y="2" width="{w-4}" height="{h-4}" rx="8"/></clipPath>
    """
    b = [
        f'<rect width="{w}" height="{h}" rx="8" fill="{c["bg"]}"/>',
        f'<g clip-path="url(#pc-{slug}-{mode})">',
        f'<rect x="2" y="2" width="{w-4}" height="2" fill="{c["rule"]}"/>',
        f'<rect x="0" y="2" width="110" height="2" fill="url(#pg-{slug}-{mode})" class="top-bar"/>',
        "</g>",
        f'<rect x="2" y="2" width="{w-4}" height="{h-4}" rx="8" fill="none" stroke="{c["rule"]}" stroke-width="1"/>',
        # Top row: index + green bar + status pill
        f'<rect x="24" y="24" width="22" height="3" rx="1.5" fill="{c["accent"]}"/>',
        txt(54, 29, num, 11.5, c["muted"], 600, "m"),
        f'<rect x="366" y="15" width="100" height="22" rx="4" fill="{c["accent_soft"]}" stroke="{c["accent"]}" stroke-opacity="0.45" stroke-width="1"/>',
        txt(416, 30, badge, 10.2, c["accent"], 600, "m", "middle"),
        # Project Title
        txt(24, 68, name, 25, c["ink"], 700, "s", extra='letter-spacing="-0.5"'),
    ]

    y = 95
    for ln in textwrap.wrap(problem, 58)[:2]:
        b.append(txt(24, y, ln, 13, c["ink2"], 400, "s"))
        y += 18

    y += 7
    b.append(f'<line x1="24" y1="{y - 8}" x2="466" y2="{y - 8}" stroke="{c["rule"]}" stroke-width="1"/>')
    y += 7
    for ln in textwrap.wrap(highlight, 60)[:2]:
        b.append(txt(24, y, ln, 12.2, c["ink"], 500, "s"))
        y += 17

    b.append(chips(24, 202, stack, 442, c))
    return svg_wrap(w, h, css, defs, "".join(b), f"{name}: {problem}")


# ---------------------------------------------------------------------------
# 4. AI & ENGINEERING FOCUS ARCHITECTURE DIAGRAM (1000 x 210)
# ---------------------------------------------------------------------------
def build_architecture_diagram(mode):
    c = THEMES[mode]
    w, h = 1000, 210
    css = """
    @keyframes flow { 0% { stroke-dashoffset: 48; } 100% { stroke-dashoffset: 0; } }
    @keyframes blinkDot { 0%, 100% { opacity: 0.35; } 50% { opacity: 1; } }
    .wire { stroke-dasharray: 6 6; animation: flow 2.4s linear infinite; }
    .dot1 { animation: blinkDot 2.8s ease-in-out infinite; }
    .dot2 { animation: blinkDot 2.8s ease-in-out 0.7s infinite; }
    .dot3 { animation: blinkDot 2.8s ease-in-out 1.4s infinite; }
    .dot4 { animation: blinkDot 2.8s ease-in-out 2.1s infinite; }
    """
    defs = ""
    stages = [
        ("01", "Interface Layer", "Next.js, React, Kotlin", "Responsive web, PWA & Android", "dot1"),
        ("02", "API & Auth Gate", "Node, Flask, OAuth, RBAC", "Server-verified payments & state", "dot2"),
        ("03", "Applied AI Core", "Gemini, Claude, OpenAI", "RAG pipelines, structured output", "dot3"),
        ("04", "Persistent Data", "PostgreSQL, MySQL, KV", "3NF schemas, triggers, encryption", "dot4"),
    ]
    b = [
        f'<rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="10" fill="{c["bg"]}" stroke="{c["rule"]}" stroke-width="1"/>',
        txt(28, 34, "End-to-End Applied AI & Full-Stack Architecture Pattern", 13.5, c["ink"], 600, "s"),
        txt(970, 33, "PRODUCTION FLOW", 10.5, c["accent"], 700, "m", "end", extra='letter-spacing="0.8"'),
        f'<line x1="28" y1="48" x2="970" y2="48" stroke="{c["rule"]}" stroke-width="1"/>',
    ]

    card_w = 210
    gap = 34
    start_x = 28
    cy = 68
    ch = 118

    for idx, (num, title, tech, sub, dot_cls) in enumerate(stages):
        x = start_x + idx * (card_w + gap)
        b.append(
            f'<rect x="{x}" y="{cy}" width="{card_w}" height="{ch}" rx="8" '
            f'fill="{c["panel"]}" stroke="{c["rule"]}" stroke-width="1"/>'
        )
        b.append(f'<rect x="{x}" y="{cy}" width="{card_w}" height="3" rx="1.5" fill="{c["accent"]}" opacity="0.85"/>')
        b.append(txt(x + 16, cy + 28, num, 11, c["accent"], 600, "m"))
        b.append(f'<circle cx="{x + card_w - 18}" cy="{cy + 24}" r="3.2" fill="{c["accent"]}" class="{dot_cls}"/>')
        b.append(txt(x + 16, cy + 54, title, 15.5, c["ink"], 700, "s"))
        b.append(txt(x + 16, cy + 78, tech, 11.5, c["ink2"], 500, "m"))
        b.append(txt(x + 16, cy + 98, sub, 11.2, c["muted"], 400, "s"))

        if idx < len(stages) - 1:
            x1 = x + card_w + 2
            x2 = x + card_w + gap - 2
            ym = cy + ch // 2
            b.append(
                f'<line x1="{x1}" y1="{ym}" x2="{x2}" y2="{ym}" '
                f'stroke="{c["accent"]}" stroke-width="1.6" class="wire"/>'
            )

    return svg_wrap(w, h, css, defs, "".join(b), "End-to-end applied AI and full-stack architecture diagram")


# ---------------------------------------------------------------------------
# 5. VERIFIED GITHUB LANGUAGE & REPO SNAPSHOT CARD (495 x 210)
# ---------------------------------------------------------------------------
# Verified from live GitHub API across 55 original public repos (52 with primary language)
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
    defs = f"""
    <linearGradient id="lg-{mode}" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="{c['accent']}"/>
      <stop offset="100%" stop-color="{c['accent2']}"/>
    </linearGradient>
    """
    b = [
        f'<rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="8" fill="{c["bg"]}" stroke="{c["rule"]}" stroke-width="1"/>',
        txt(24, 30, "Repository Language Distribution", 14.5, c["ink"], 700, "s"),
        txt(471, 30, "55 original repos | 134 stars", 11.2, c["accent"], 600, "m", "end"),
        f'<line x1="24" y1="42" x2="471" y2="42" stroke="{c["rule"]}" stroke-width="1"/>',
    ]

    # Stacked full-width proportional bar
    bar_x, bar_y, bar_w, bar_h = 24, 54, 447, 10
    b.append(f'<rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" rx="5" fill="{c["bar_bg"]}"/>')
    shades_dark = ["#A3F000", "#7FD81C", "#58C242", "#3EA45C", "#388569", "#4B6B78", "#6B7885"]
    shades_light = ["#4D7C0F", "#5F9412", "#74AD1D", "#3F8A4D", "#3B7A69", "#4C6B78", "#6B7782"]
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

    # 2-column clean legend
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
# 6. PROFESSIONAL FOOTER (1000 x 92)
# ---------------------------------------------------------------------------
def build_footer(mode):
    c = THEMES[mode]
    w, h = 1000, 92
    css = """
    @keyframes footScan { 0% { transform: translateX(-180px); opacity: 0; } 20% { opacity: 0.85; } 80% { opacity: 0.85; } 100% { transform: translateX(1000px); opacity: 0; } }
    .foot-beam { animation: footScan 8s linear infinite; }
    """
    defs = f"""
    <linearGradient id="fg-{mode}" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="{c['accent']}" stop-opacity="0"/>
      <stop offset="50%" stop-color="{c['accent']}" stop-opacity="0.9"/>
      <stop offset="100%" stop-color="{c['accent']}" stop-opacity="0"/>
    </linearGradient>
    <clipPath id="fc-{mode}"><rect x="2" y="2" width="{w-4}" height="{h-4}" rx="8"/></clipPath>
    """
    b = [
        f'<rect width="{w}" height="{h}" rx="8" fill="{c["bg"]}"/>',
        f'<g clip-path="url(#fc-{mode})">',
        f'<rect x="0" y="2" width="180" height="2" fill="url(#fg-{mode})" class="foot-beam"/>',
        "</g>",
        f'<rect x="2" y="2" width="{w-4}" height="{h-4}" rx="8" fill="none" stroke="{c["rule"]}" stroke-width="1"/>',
        f'<rect x="32" y="34" width="6" height="24" rx="2" fill="{c["accent"]}"/>',
        txt(50, 44, "Navtej Madipadiga", 16.5, c["ink"], 700, "s"),
        txt(50, 63, "Full-Stack Developer | AI Application Developer  /  B.Tech CS Class of 2028", 12, c["muted"], 500, "m"),
        txt(968, 44, "madipadiganavtej@gmail.com", 13.5, c["accent"], 600, "m", "end"),
        txt(968, 63, "Hyderabad, India  /  github.com/N-AVTEJ", 12, c["muted"], 500, "m", "end"),
    ]
    return svg_wrap(w, h, css, defs, "".join(b), "Navtej Madipadiga footer")


def save(rel_path, content):
    full = os.path.join(ASSETS, rel_path)
    with open(full, "w", encoding="utf-8") as f:
        f.write(content)


def main():
    count = 0
    for mode in ("dark", "light"):
        save(f"banner/hero-{mode}.svg", build_hero(mode))
        save(f"separators/divider-{mode}.svg", build_divider(mode))
        save(f"diagrams/ai-architecture-{mode}.svg", build_architecture_diagram(mode))
        save(f"stats/languages-{mode}.svg", build_language_stats(mode))
        save(f"footer/footer-{mode}.svg", build_footer(mode))
        count += 5
        for slug, num, name, badge, problem, highlight, stack in PROJECTS:
            save(
                f"project-previews/{slug}-{mode}.svg",
                build_project_card(mode, slug, num, name, badge, problem, highlight, stack),
            )
            count += 1
    print(f"Generated {count} dual-theme animated chartreuse SVG assets in ./assets")


if __name__ == "__main__":
    main()
