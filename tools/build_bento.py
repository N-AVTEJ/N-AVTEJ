"""Generates Vante-matched animated light + dark SVG plates for the N-AVTEJ GitHub profile README.

Design language unified with portfolio/ (Vante Obsidian + Studio Light):
- Dark mode  : #0A0A0B obsidian canvas, #F4F1EA warm ivory ink, #E87D35 bronze-orange signal
- Light mode : #F5F4F0 warm studio paper, #111216 charcoal ink, #D9681F bronze-orange signal
- Animations : Pure SVG CSS keyframes + SMIL, self-hosted, zero external dependencies,
               with full `@media (prefers-reduced-motion: reduce)` fallbacks.

Run:
    python tools/build_bento.py
"""
import os
import textwrap
from xml.sax.saxutils import escape as esc

OUT = os.path.join(os.path.dirname(__file__), "..", "assets")
os.makedirs(OUT, exist_ok=True)

THEMES = {
    "dark": {
        "bg": "#0A0A0B",
        "surface": "#111215",
        "surface2": "#16181D",
        "ink": "#F4F1EA",
        "ink2": "#B8B5AE",
        "muted": "#82807A",
        "rule": "#25262B",
        "rule_hi": "#3A3B42",
        "grid": "#181A1F",
        "accent": "#E87D35",
        "accent_soft": "#3D2414",
        "chip_bg": "#15171C",
        "chip_stroke": "#2A2C33",
        "glow_op": "0.14",
    },
    "light": {
        "bg": "#F5F4F0",
        "surface": "#ECEAE3",
        "surface2": "#FFFFFF",
        "ink": "#111216",
        "ink2": "#40424A",
        "muted": "#6B6D75",
        "rule": "#D5D3CA",
        "rule_hi": "#AEACA2",
        "grid": "#E5E3DA",
        "accent": "#D9681F",
        "accent_soft": "#F4DFCF",
        "chip_bg": "#EAE8E0",
        "chip_stroke": "#CFCBC0",
        "glow_op": "0.12",
    },
}

SANS = "'Inter Tight','Segoe UI',system-ui,-apple-system,Helvetica,Arial,sans-serif"
MONO = "'IBM Plex Mono','SF Mono',ui-monospace,Menlo,Consolas,monospace"


def svg_wrap(w, h, css, defs, body, title=""):
    t_tag = f"<title>{esc(title)}</title>" if title else ""
    base_css = (
        f".s{{font-family:{SANS}}}"
        f".m{{font-family:{MONO}}}"
        "@media (prefers-reduced-motion:reduce){"
        "*{animation:none !important;transition:none !important;}"
        ".r-cycle-1{opacity:1 !important}.r-cycle-2,.r-cycle-3{opacity:0 !important}"
        "}"
    )
    return (
        f'<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
        f'viewBox="0 0 {w} {h}" role="img">{t_tag}'
        f"<style>{base_css}{css}</style><defs>{defs}</defs>{body}</svg>\n"
    )


def crop_marks(x, y, w, h, color, length=9, offset=6):
    x1, y1 = x - offset, y - offset
    x2, y2 = x + w + offset, y + h + offset
    segs = [
        (x1, y, x1 + length, y), (x, y1, x, y1 + length),
        (x2 - length, y, x2, y), (x + w, y1, x + w, y1 + length),
        (x1, y + h, x1 + length, y + h), (x, y2 - length, x, y2),
        (x2 - length, y + h, x2, y + h), (x + w, y2 - length, x + w, y2),
    ]
    return "".join(
        f'<line x1="{a}" y1="{b}" x2="{c}" y2="{d}" stroke="{color}" stroke-width="1"/>'
        for a, b, c, d in segs
    )


def txt(x, y, value, size=14, fill="#F4F1EA", weight=400, cls="s", anchor="start", extra=""):
    return (
        f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" '
        f'font-weight="{weight}" text-anchor="{anchor}" class="{cls}" {extra}>'
        f"{esc(value)}</text>"
    )


def chips(x, y, items, maxw, c, size=11, cw=6.3, pad=16, h=22, gap=7):
    out = []
    cx, cy = x, y
    for item in items:
        w = int(len(item) * cw + pad)
        if cx + w > x + maxw:
            cx, cy = x, cy + h + 7
        out.append(
            f'<rect x="{cx}" y="{cy}" width="{w}" height="{h}" rx="11" '
            f'fill="{c["chip_bg"]}" stroke="{c["chip_stroke"]}" stroke-width="1"/>'
        )
        out.append(txt(cx + w / 2, cy + 14.5, item, size, c["ink2"], 500, "m", "middle"))
        cx += w + gap
    return "".join(out)


# ==============================================================================
# 1. ANIMATED VANTE HERO BANNER (1000 x 356)
# ==============================================================================
def build_hero(mode):
    c = THEMES[mode]
    w, h = 1000, 356
    css = """
    @keyframes drawLine{from{stroke-dashoffset:1000}to{stroke-dashoffset:0}}
    @keyframes fadeUp{from{opacity:0;transform:translateY(10px)}to{opacity:1;transform:translateY(0)}}
    @keyframes scanBar{0%{transform:translateX(-140px);opacity:0}12%{opacity:1}88%{opacity:1}100%{transform:translateX(600px);opacity:0}}
    @keyframes spinSlow{from{transform:rotate(0deg)}to{transform:rotate(360deg)}}
    @keyframes pulseDot{0%,100%{opacity:1;transform:scale(1)}50%{opacity:.35;transform:scale(.82)}}
    @keyframes role1{0%,28%{opacity:1;transform:translateY(0)}33%,95%{opacity:0;transform:translateY(-6px)}100%{opacity:1;transform:translateY(0)}}
    @keyframes role2{0%,31%{opacity:0;transform:translateY(6px)}36%,61%{opacity:1;transform:translateY(0)}66%,100%{opacity:0;transform:translateY(-6px)}}
    @keyframes role3{0%,64%{opacity:0;transform:translateY(6px)}69%,94%{opacity:1;transform:translateY(0)}99%,100%{opacity:0;transform:translateY(-6px)}}
    .draw{stroke-dasharray:1000;animation:drawLine 1.1s cubic-bezier(.16,1,.3,1) forwards}
    .fu1{animation:fadeUp .65s cubic-bezier(.16,1,.3,1) .08s both}
    .fu2{animation:fadeUp .65s cubic-bezier(.16,1,.3,1) .18s both}
    .fu3{animation:fadeUp .65s cubic-bezier(.16,1,.3,1) .28s both}
    .fu4{animation:fadeUp .65s cubic-bezier(.16,1,.3,1) .38s both}
    .scan{animation:scanBar 5.5s cubic-bezier(.4,0,.2,1) infinite}
    .spin{transform-box:fill-box;transform-origin:center;animation:spinSlow 26s linear infinite}
    .pdot{transform-box:fill-box;transform-origin:center;animation:pulseDot 2.4s ease-in-out infinite}
    .r-cycle-1{animation:role1 9s ease-in-out infinite}
    .r-cycle-2{animation:role2 9s ease-in-out infinite}
    .r-cycle-3{animation:role3 9s ease-in-out infinite}
    """
    defs = f"""
    <pattern id="grid-{mode}" width="32" height="32" patternUnits="userSpaceOnUse">
      <path d="M 32 0 L 0 0 0 32" fill="none" stroke="{c['grid']}" stroke-width="1"/>
    </pattern>
    <radialGradient id="topglow-{mode}" cx="0.28" cy="0" r="0.8">
      <stop offset="0%" stop-color="{c['accent']}" stop-opacity="{c['glow_op']}"/>
      <stop offset="55%" stop-color="{c['ink']}" stop-opacity="0.03"/>
      <stop offset="100%" stop-color="{c['bg']}" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="scanGrad-{mode}" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="{c['accent']}" stop-opacity="0"/>
      <stop offset="50%" stop-color="{c['accent']}" stop-opacity="1"/>
      <stop offset="100%" stop-color="{c['accent']}" stop-opacity="0"/>
    </linearGradient>
    <clipPath id="scanClip-{mode}">
      <rect x="44" y="218" width="586" height="8"/>
    </clipPath>
    """

    b = [
        f'<rect width="{w}" height="{h}" rx="8" fill="{c["bg"]}"/>',
        f'<rect x="14" y="14" width="{w-28}" height="{h-28}" rx="4" fill="url(#grid-{mode})"/>',
        f'<rect x="14" y="14" width="{w-28}" height="{h-28}" rx="4" fill="url(#topglow-{mode})"/>',
        f'<rect x="14" y="14" width="{w-28}" height="{h-28}" rx="4" fill="none" stroke="{c["rule"]}" stroke-width="1"/>',
        crop_marks(14, 14, w - 28, h - 28, c["rule_hi"], length=8, offset=5),

        # Top navigation / brand folio
        f'<g transform="translate(44,36)">'
        f'<path d="M9 0l9 15h-5.1L9 7.9 5.1 15H0z" fill="{c["ink"]}"/>'
        f'</g>',
        txt(72, 48, "NAVTEJ", 13.5, c["ink"], 600, "s", extra='letter-spacing="1.8"'),
        txt(162, 48, "HYDERABAD, INDIA", 11.5, c["muted"], 500, "m", extra='letter-spacing="0.8"'),
        # Live status pill top right
        f'<rect x="728" y="31" width="228" height="24" rx="12" fill="{c["surface"]}" stroke="{c["rule"]}" stroke-width="1"/>',
        f'<circle class="pdot" cx="744" cy="43" r="3.5" fill="{c["accent"]}"/>',
        txt(756, 47, "OPEN TO 2026–27 INTERNSHIPS", 10.5, c["ink"], 500, "m", extra='letter-spacing="0.4"'),
        f'<line class="draw" x1="44" y1="68" x2="956" y2="68" stroke="{c["rule"]}" stroke-width="1"/>',

        # Rotating precision orbital crosshair watermark behind headline right edge
        f'<g transform="translate(578,152)" opacity="0.55">'
        f'<g class="spin">'
        f'<circle cx="0" cy="0" r="38" fill="none" stroke="{c["rule_hi"]}" stroke-width="1" stroke-dasharray="4 6"/>'
        f'<circle cx="0" cy="0" r="22" fill="none" stroke="{c["accent"]}" stroke-width="1" stroke-opacity="0.55"/>'
        f'<line x1="-46" y1="0" x2="-28" y2="0" stroke="{c["rule_hi"]}" stroke-width="1"/>'
        f'<line x1="28" y1="0" x2="46" y2="0" stroke="{c["rule_hi"]}" stroke-width="1"/>'
        f'<line x1="0" y1="-46" x2="0" y2="-28" stroke="{c["rule_hi"]}" stroke-width="1"/>'
        f'<line x1="0" y1="28" x2="0" y2="46" stroke="{c["rule_hi"]}" stroke-width="1"/>'
        f'</g>'
        f'<circle cx="0" cy="0" r="2.5" fill="{c["accent"]}"/>'
        f'</g>',

        # Display Name lockup (Vante tight grotesk)
        '<g class="fu1">' + txt(44, 146, "NAVTEJ", 66, c["ink"], 600, "s", extra='letter-spacing="-2.6"') + "</g>",
        '<g class="fu2">' + txt(44, 206, "MADIPADIGA", 66, c["ink"], 400, "s", extra='letter-spacing="-2.6"') + "</g>",

        # Calibrated baseline rule with animated traveling bronze scan spark
        f'<line class="draw" x1="44" y1="222" x2="630" y2="222" stroke="{c["rule_hi"]}" stroke-width="1"/>',
        f'<g clip-path="url(#scanClip-{mode})">'
        f'<rect class="scan" x="44" y="220.5" width="140" height="3" fill="url(#scanGrad-{mode})"/>'
        f'</g>',

        # Animated cycling verified role line (pure CSS, reduced-motion safe)
        f'<g class="fu3">'
        f'<text x="44" y="252" font-size="16" font-weight="500" fill="{c["accent"]}" class="m r-cycle-1">&gt; Full-Stack Systems Engineer — Next.js, TypeScript, Python</text>'
        f'<text x="44" y="252" font-size="16" font-weight="500" fill="{c["accent"]}" class="m r-cycle-2">&gt; AI Product Builder — Gemini, Claude, RAG &amp; Drift Tooling</text>'
        f'<text x="44" y="252" font-size="16" font-weight="500" fill="{c["accent"]}" class="m r-cycle-3">&gt; Solo Shipper — 6 Verified Systems, 5 Live Deployments</text>'
        f'</g>',

        f'<g class="fu4">'
        + txt(44, 282, "Designing and shipping production web, native Android, and LLM applications solo —", 13.5, c["ink2"], 400, "s")
        + txt(44, 302, "from normalized SQL schemas and HMAC payment verification to WebGL frontends.", 13.5, c["ink2"], 400, "s")
        + "</g>",

        # Vertical architectural divider
        f'<line class="draw" x1="664" y1="86" x2="664" y2="318" stroke="{c["rule"]}" stroke-width="1"/>',
    ]

    # Right Dossier Column (4 crisp factual rows)
    dossier = [
        ("EDUCATION", "Aurora University", "B.Tech CS · Class of 2028"),
        ("INTERNSHIP", "ElevanceSkills", "Shipped DevLens AI end to end"),
        ("BEST FINISH", "2nd / 50+ Teams", "AVISHKRUTI Build-a-Thon 2025"),
        ("HACKATHONS", "IIT-H & IIT-M Finalist", "Top 1000 · Vibe Hacks"),
    ]
    ly = 102
    for i, (k, v, sub) in enumerate(dossier):
        b.append(f'<g class="fu{min(4, i+1)}">')
        b.append(txt(690, ly, k, 10, c["muted"], 500, "m", extra='letter-spacing="1.1"'))
        b.append(txt(690, ly + 18, v, 15, c["ink"], 600, "s"))
        b.append(txt(690, ly + 35, sub, 12, c["ink2"], 400, "s"))
        if i < len(dossier) - 1:
            b.append(f'<line x1="690" y1="{ly+45}" x2="956" y2="{ly+45}" stroke="{c["rule"]}" stroke-width="1"/>')
        b.append("</g>")
        ly += 58

    return svg_wrap(
        w, h, css, defs, "".join(b),
        "Navtej Madipadiga — Full-Stack Systems Engineer and AI Product Builder, Hyderabad.",
    )


# ==============================================================================
# 2. ANIMATED SIGNAL DIVIDER (1000 x 24)
# ==============================================================================
def build_divider(mode):
    c = THEMES[mode]
    w, h = 1000, 24
    css = """
    @keyframes travel{0%{transform:translateX(-120px);opacity:0}10%{opacity:1}90%{opacity:1}100%{transform:translateX(1040px);opacity:0}}
    .spark{animation:travel 6.5s cubic-bezier(.4,0,.2,1) infinite}
    """
    defs = f"""
    <linearGradient id="divg-{mode}" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="{c['accent']}" stop-opacity="0"/>
      <stop offset="50%" stop-color="{c['accent']}" stop-opacity="1"/>
      <stop offset="100%" stop-color="{c['accent']}" stop-opacity="0"/>
    </linearGradient>
    <clipPath id="divc-{mode}"><rect x="0" y="9" width="{w}" height="6"/></clipPath>
    """
    body = (
        f'<line x1="0" y1="12" x2="{w}" y2="12" stroke="{c["rule"]}" stroke-width="1"/>'
        f'<g clip-path="url(#divc-{mode})">'
        f'<rect class="spark" x="0" y="11" width="120" height="2" fill="url(#divg-{mode})"/>'
        f'</g>'
        f'<rect x="494" y="6" width="12" height="12" fill="{c["bg"]}"/>'
        f'<line x1="497" y1="12" x2="503" y2="12" stroke="{c["accent"]}" stroke-width="1"/>'
        f'<line x1="500" y1="9" x2="500" y2="15" stroke="{c["accent"]}" stroke-width="1"/>'
    )
    return svg_wrap(w, h, css, defs, body, "Section divider")


# ==============================================================================
# 3. SIX BESPOKE ANIMATED PROJECT PLATES (490 x 264)
# ==============================================================================
def widget_devlens(c):
    """Animated 6-axis AST Radar sweep."""
    return f"""
    <g transform="translate(420,54)">
      <circle cx="0" cy="0" r="28" fill="none" stroke="{c['rule_hi']}" stroke-width="1"/>
      <circle cx="0" cy="0" r="17" fill="none" stroke="{c['rule']}" stroke-width="1"/>
      <polygon points="0,-24 20,-10 17,14 -3,22 -22,8 -18,-13" fill="{c['accent']}" fill-opacity="0.16" stroke="{c['accent']}" stroke-width="1.2"/>
      <g class="spin">
        <line x1="0" y1="0" x2="0" y2="-28" stroke="{c['accent']}" stroke-width="1.5"/>
        <circle cx="0" cy="-28" r="2.2" fill="{c['accent']}"/>
      </g>
      <circle cx="0" cy="0" r="2.2" fill="{c['ink']}"/>
    </g>
    """


def widget_buildmate(c):
    """Animated 3-stage Escrow Verification Pipeline."""
    return f"""
    <g transform="translate(362,48)">
      <line x1="8" y1="8" x2="88" y2="8" stroke="{c['rule_hi']}" stroke-width="1.2"/>
      <line x1="8" y1="8" x2="88" y2="8" stroke="{c['accent']}" stroke-width="1.5" stroke-dasharray="22 80" class="flow"/>
      <circle cx="8" cy="8" r="5" fill="{c['surface2']}" stroke="{c['ink']}" stroke-width="1.2"/>
      <circle cx="48" cy="8" r="6" fill="{c['accent_soft']}" stroke="{c['accent']}" stroke-width="1.4" class="pdot"/>
      <circle cx="88" cy="8" r="5" fill="{c['surface2']}" stroke="{c['ink']}" stroke-width="1.2"/>
      <text x="8" y="25" font-size="8.5" fill="{c['muted']}" text-anchor="middle" class="m">LOCK</text>
      <text x="48" y="25" font-size="8.5" fill="{c['accent']}" text-anchor="middle" class="m">HMAC</text>
      <text x="88" y="25" font-size="8.5" fill="{c['muted']}" text-anchor="middle" class="m">SHIP</text>
    </g>
    """


def widget_learnova(c):
    """Animated Concept Mastery Knowledge Graph."""
    return f"""
    <g transform="translate(368,36)">
      <line x1="12" y1="24" x2="44" y2="8" stroke="{c['rule_hi']}" stroke-width="1"/>
      <line x1="12" y1="24" x2="44" y2="38" stroke="{c['rule_hi']}" stroke-width="1"/>
      <line x1="44" y1="8" x2="78" y2="22" stroke="{c['accent']}" stroke-width="1.2" stroke-dasharray="10 18" class="flow"/>
      <line x1="44" y1="38" x2="78" y2="22" stroke="{c['rule_hi']}" stroke-width="1"/>
      <circle cx="12" cy="24" r="5" fill="{c['ink']}" fill-opacity="0.85"/>
      <circle cx="44" cy="8" r="5.5" fill="{c['accent']}" class="pdot"/>
      <circle cx="44" cy="38" r="4.5" fill="{c['surface2']}" stroke="{c['ink2']}" stroke-width="1.2"/>
      <circle cx="78" cy="22" r="6" fill="{c['accent_soft']}" stroke="{c['accent']}" stroke-width="1.4"/>
    </g>
    """


def widget_batsense(c):
    """Animated Gyroscope Swing Arc."""
    return f"""
    <g transform="translate(370,38)">
      <path d="M 8 34 Q 44 -4 80 30" fill="none" stroke="{c['rule_hi']}" stroke-width="1.2" stroke-dasharray="3 3"/>
      <path d="M 8 34 Q 44 -4 80 30" fill="none" stroke="{c['accent']}" stroke-width="2" stroke-dasharray="28 90" class="flow"/>
      <circle cx="14" cy="29" r="3" fill="{c['ink2']}"/>
      <circle cx="78" cy="28" r="4.5" fill="{c['accent']}" class="pdot"/>
    </g>
    """


def widget_velvetcycle(c):
    """Animated Privacy Vault Concentric Ring."""
    return f"""
    <g transform="translate(420,54)">
      <g class="spin">
        <circle cx="0" cy="0" r="26" fill="none" stroke="{c['rule_hi']}" stroke-width="1" stroke-dasharray="10 6"/>
      </g>
      <circle cx="0" cy="0" r="18" fill="{c['surface2']}" stroke="{c['accent']}" stroke-width="1.2"/>
      <rect x="-6" y="-2" width="12" height="9" rx="2" fill="none" stroke="{c['ink']}" stroke-width="1.4"/>
      <path d="M-3.5,-2 V-5.5 A3.5,3.5 0 0 1 3.5,-5.5 V-2" fill="none" stroke="{c['accent']}" stroke-width="1.4"/>
    </g>
    """


def widget_autodoc(c):
    """Animated Code-to-Doc Drift Scan Lines."""
    return f"""
    <g transform="translate(372,34)">
      <rect x="0" y="0" width="84" height="44" rx="4" fill="{c['surface2']}" stroke="{c['rule_hi']}" stroke-width="1"/>
      <line x1="10" y1="12" x2="54" y2="12" stroke="{c['ink2']}" stroke-width="2" stroke-linecap="round"/>
      <line x1="10" y1="22" x2="70" y2="22" stroke="{c['accent']}" stroke-width="2" stroke-linecap="round"/>
      <line x1="10" y1="32" x2="46" y2="32" stroke="{c['muted']}" stroke-width="2" stroke-linecap="round"/>
      <rect class="scanV" x="2" y="4" width="80" height="3" fill="{c['accent']}" fill-opacity="0.75"/>
    </g>
    """


PROJECTS = [
    (
        "devlens", "01", "DevLens AI", "LIVE + REPO",
        "Career intelligence engine auditing GitHub profiles across six engineering dimensions with Gemini roadmaps.",
        "Built solo during ElevanceSkills internship · live AST telemetry.",
        ["Next.js 15", "React 19", "Gemini API", "Three.js", "Recharts"],
        widget_devlens,
    ),
    (
        "buildmate", "02", "BuildMate", "LIVE + REPO",
        "Escrow-style academic project marketplace governing locked scope, Razorpay payments, and delivery release.",
        "Server-authoritative HMAC payment verification, OAuth & RBAC.",
        ["TypeScript", "Razorpay", "Google OAuth", "RBAC", "Vercel"],
        widget_buildmate,
    ),
    (
        "learnova", "03", "Learnova AI", "LIVE + REPO",
        "Adaptive learning workspace pairing AI tutoring with interactive concept mastery prerequisite graphs.",
        "Visual knowledge maps across algorithms, backend & systems tracks.",
        ["Python", "Adaptive AI", "Graph UI", "Vercel"],
        widget_learnova,
    ),
    (
        "batsense", "04", "BATsense", "LIVE + REPO",
        "Motion-controlled cricket game turning a smartphone into a bat via real-time gyroscope and accelerometer vectors.",
        "Deterministic swing-to-shot physics with zero RNG and Web Audio.",
        ["JavaScript", "DeviceMotion", "Gyroscope", "Web Audio"],
        widget_batsense,
    ),
    (
        "velvetcycle", "05", "VelvetCycle", "ANDROID REPO",
        "Privacy-first native Android period tracker built for India with calculator disguise lock and local encryption.",
        "Offline-first Kotlin codebase supporting English, Hindi & Telugu.",
        ["Kotlin", "Android", "Biometric Lock", "Hindi / Telugu"],
        widget_velvetcycle,
    ),
    (
        "autodoc", "06", "AutoDoc AI", "TOOLING REPO",
        "Automated code documentation generator with drift detection flagging stale docs whenever source files change.",
        "Multi-provider LLM router across Gemini, Claude, and OpenAI.",
        ["JavaScript", "Gemini", "Claude", "OpenAI", "Vercel KV"],
        widget_autodoc,
    ),
]


def build_project(mode, num, name, badge, desc, highlight, stack, widget_fn):
    c = THEMES[mode]
    w, h = 490, 264
    css = """
    @keyframes spinSlow{from{transform:rotate(0deg)}to{transform:rotate(360deg)}}
    @keyframes flowDash{from{stroke-dashoffset:102}to{stroke-dashoffset:0}}
    @keyframes pulseDot{0%,100%{opacity:1}50%{opacity:.35}}
    @keyframes scanVert{0%,100%{transform:translateY(0);opacity:.3}50%{transform:translateY(32px);opacity:.95}}
    .spin{transform-box:fill-box;transform-origin:center;animation:spinSlow 14s linear infinite}
    .flow{animation:flowDash 2.8s linear infinite}
    .pdot{animation:pulseDot 2.2s ease-in-out infinite}
    .scanV{animation:scanVert 3.2s ease-in-out infinite}
    """
    defs = f"""
    <radialGradient id="cg-{mode}-{num}" cx="0.95" cy="0.05" r="0.7">
      <stop offset="0%" stop-color="{c['accent']}" stop-opacity="0.12"/>
      <stop offset="100%" stop-color="{c['bg']}" stop-opacity="0"/>
    </radialGradient>
    """
    b = [
        f'<rect width="{w}" height="{h}" rx="8" fill="{c["bg"]}"/>',
        f'<rect x="10" y="10" width="{w-20}" height="{h-20}" rx="5" fill="{c["surface"]}"/>',
        f'<rect x="10" y="10" width="{w-20}" height="{h-20}" rx="5" fill="url(#cg-{mode}-{num})"/>',
        f'<rect x="10" y="10" width="{w-20}" height="{h-20}" rx="5" fill="none" stroke="{c["rule"]}" stroke-width="1"/>',
        crop_marks(10, 10, w - 20, h - 20, c["rule_hi"], length=6, offset=4),

        # Top index + status pill
        f'<rect x="28" y="28" width="24" height="2" fill="{c["accent"]}"/>',
        txt(60, 33, f"{num}  /  {badge}", 10.5, c["muted"], 500, "m", extra='letter-spacing="0.8"'),

        # Bespoke animated micro-diagram
        widget_fn(c),

        # Project Title
        txt(28, 82, name, 30, c["ink"], 600, "s", extra='letter-spacing="-0.9"'),
    ]

    y = 112
    for ln in textwrap.wrap(desc, 52)[:3]:
        b.append(txt(28, y, ln, 13, c["ink2"], 400, "s"))
        y += 18

    b.append(f'<line x1="28" y1="168" x2="462" y2="168" stroke="{c["rule"]}" stroke-width="1"/>')
    b.append(f'<circle cx="33" cy="187" r="2.5" fill="{c["accent"]}"/>')
    b.append(txt(44, 191, highlight, 12.2, c["ink"], 500, "s"))
    b.append(chips(28, 214, stack, 434, c))

    return svg_wrap(w, h, css, defs, "".join(b), f"{name} — {desc}")


# ==============================================================================
# 4. ANIMATED ARCHITECTURAL STACK SCHEMATIC (1000 x 198)
# ==============================================================================
def build_stack(mode):
    c = THEMES[mode]
    w, h = 1000, 214
    css = """
    @keyframes flowBus{from{stroke-dashoffset:160}to{stroke-dashoffset:0}}
    .bus{stroke-dasharray:26 134;animation:flowBus 4.2s linear infinite}
    """
    layers = [
        ("01", "LANGUAGES", ["TypeScript", "JavaScript", "Python", "Kotlin", "Java", "SQL"]),
        ("02", "FRONTEND", ["Next.js 15", "React 19", "Android", "Tailwind", "Three.js", "GSAP"]),
        ("03", "BACKEND", ["Node.js", "Express", "Flask", "PostgreSQL", "MySQL", "Supabase"]),
        ("04", "AI / LLM", ["Gemini API", "Claude API", "OpenAI", "RAG", "Scikit-learn", "TensorFlow"]),
        ("05", "SECURITY", ["Docker", "Actions", "Vercel KV", "OAuth", "RBAC", "HMAC"]),
    ]

    b = [
        f'<rect width="{w}" height="{h}" rx="8" fill="{c["bg"]}"/>',
        f'<rect x="14" y="14" width="{w-28}" height="{h-28}" rx="4" fill="{c["surface"]}" stroke="{c["rule"]}" stroke-width="1"/>',
        crop_marks(14, 14, w - 28, h - 28, c["rule_hi"], length=7, offset=5),
        # Animated top data bus cleanly above column headers
        f'<line x1="36" y1="34" x2="964" y2="34" stroke="{c["rule"]}" stroke-width="1"/>',
        f'<line class="bus" x1="36" y1="34" x2="964" y2="34" stroke="{c["accent"]}" stroke-width="2"/>',
    ]

    col_w = 184
    start_x = 36
    for i, (num, title, items) in enumerate(layers):
        x = start_x + i * col_w
        # Node seated cleanly on top bus at y=34
        b.append(f'<circle cx="{x + 8}" cy="34" r="3.5" fill="{c["accent"] if i in (0, 3) else c["ink"]}"/>')
        b.append(txt(x + 4, 58, f"{num}  {title}", 10.5, c["ink"], 600, "m", extra='letter-spacing="0.9"'))
        if i > 0:
            b.append(f'<line x1="{x - 10}" y1="48" x2="{x - 10}" y2="184" stroke="{c["rule"]}" stroke-width="1"/>')
        for j, tech in enumerate(items):
            ty = 82 + j * 18
            if j < 6:
                b.append(txt(x + 4, ty, tech, 12.2, c["ink2"], 400, "s"))

    return svg_wrap(w, h, css, "", "".join(b), "Navtej Madipadiga — Technical Stack Across Five Layers")


# ==============================================================================
# 5. ANIMATED CLOSING CTA BANNER (1000 x 132)
# ==============================================================================
def build_contact(mode):
    c = THEMES[mode]
    w, h = 1000, 132
    css = """
    @keyframes scanFoot{0%{transform:translateX(-160px);opacity:0}12%{opacity:1}88%{opacity:1}100%{transform:translateX(960px);opacity:0}}
    @keyframes pulseDot{0%,100%{opacity:1}50%{opacity:.35}}
    .scanF{animation:scanFoot 6s cubic-bezier(.4,0,.2,1) infinite}
    .pdot{animation:pulseDot 2.2s ease-in-out infinite}
    """
    defs = f"""
    <radialGradient id="fg-{mode}" cx="0.82" cy="0.5" r="0.65">
      <stop offset="0%" stop-color="{c['accent']}" stop-opacity="{c['glow_op']}"/>
      <stop offset="100%" stop-color="{c['bg']}" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="fgScan-{mode}" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="{c['accent']}" stop-opacity="0"/>
      <stop offset="50%" stop-color="{c['accent']}" stop-opacity="1"/>
      <stop offset="100%" stop-color="{c['accent']}" stop-opacity="0"/>
    </linearGradient>
    <clipPath id="fgClip-{mode}"><rect x="14" y="14" width="{w-28}" height="4"/></clipPath>
    """
    b = [
        f'<rect width="{w}" height="{h}" rx="8" fill="{c["bg"]}"/>',
        f'<rect x="14" y="14" width="{w-28}" height="{h-28}" rx="4" fill="{c["surface"]}"/>',
        f'<rect x="14" y="14" width="{w-28}" height="{h-28}" rx="4" fill="url(#fg-{mode})"/>',
        f'<rect x="14" y="14" width="{w-28}" height="{h-28}" rx="4" fill="none" stroke="{c["rule"]}" stroke-width="1"/>',
        crop_marks(14, 14, w - 28, h - 28, c["rule_hi"], length=7, offset=5),
        f'<g clip-path="url(#fgClip-{mode})">'
        f'<rect class="scanF" x="14" y="14" width="160" height="2" fill="url(#fgScan-{mode})"/>'
        f'</g>',
        f'<circle class="pdot" cx="48" cy="46" r="3.5" fill="{c["accent"]}"/>',
        txt(60, 50, "AVAILABLE FOR 2026–2027 SWE & AI INTERNSHIPS", 10.5, c["muted"], 500, "m", extra='letter-spacing="0.9"'),
        txt(44, 86, "Let’s build something worth shipping.", 28, c["ink"], 500, "s", extra='letter-spacing="-0.8"'),
        # Right CTA pill
        f'<rect x="688" y="42" width="268" height="46" rx="23" fill="{c["accent"]}"/>',
        txt(822, 69, "madipadiganavtej@gmail.com", 13.5, "#0A0A0B", 600, "m", "middle"),
    ]
    return svg_wrap(w, h, css, defs, "".join(b), "Contact Navtej Madipadiga — madipadiganavtej@gmail.com")


def write_svg(filename, content):
    with open(os.path.join(OUT, filename), "w", encoding="utf-8") as f:
        f.write(content)


def main():
    for mode in ("dark", "light"):
        write_svg(f"hero-{mode}.svg", build_hero(mode))
        write_svg(f"divider-{mode}.svg", build_divider(mode))
        write_svg(f"stack-{mode}.svg", build_stack(mode))
        write_svg(f"contact-{mode}.svg", build_contact(mode))
        for slug, num, name, badge, desc, highlight, stack, widget_fn in PROJECTS:
            write_svg(
                f"p-{slug}-{mode}.svg",
                build_project(mode, num, name, badge, desc, highlight, stack, widget_fn),
            )
    print("Generated 20 animated light/dark Vante SVGs in ./assets")


if __name__ == "__main__":
    main()
