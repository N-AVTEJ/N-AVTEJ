"""Generates unified Editorial Studio (light + dark) SVG plates for the N-AVTEJ GitHub profile README.

Design grammar mirrors the Hallmark Studio portfolio system:
- Cool studio-white proof paper (light) / deep GitHub-native obsidian plate (dark)
- Blue-black / chalk ink hierarchy with subtle 1px architectural crop marks
- Single restrained cadmium-orange construction hairline accent
- Strictly static SVGs (zero flashing/pulsing animations; reduced-motion native)

Run:
    python tools/build_bento.py
"""
import os
import textwrap
from xml.sax.saxutils import escape as esc

OUT = os.path.join(os.path.dirname(__file__), "..", "assets")
os.makedirs(OUT, exist_ok=True)

THEMES = {
    "light": {
        "bg": "#F4F7F8",
        "surface": "#EAEFF2",
        "ink": "#121826",
        "ink2": "#3B4657",
        "muted": "#616D7E",
        "rule": "#CFD6DF",
        "mark": "#4D5766",
        "dot": "#C6CFD9",
        "accent": "#DE6B20",
        "chip_bg": "#E9EEF2",
        "chip_stroke": "#CBD3DC",
    },
    "dark": {
        "bg": "#0D1117",
        "surface": "#141A23",
        "ink": "#EDF2F7",
        "ink2": "#AAB5C5",
        "muted": "#7C8798",
        "rule": "#252E3D",
        "mark": "#6D798C",
        "dot": "#222B39",
        "accent": "#E87D35",
        "chip_bg": "#151C26",
        "chip_stroke": "#283344",
    },
}

SERIF = "Georgia,'Times New Roman',ui-serif,serif"
SANS = "'Segoe UI',system-ui,-apple-system,Helvetica,Arial,sans-serif"
MONO = "ui-monospace,'SF Mono',Menlo,Consolas,monospace"


def svg_wrap(w, h, body, title="", extra_css=""):
    t_tag = f"<title>{esc(title)}</title>" if title else ""
    css = (
        f".s{{font-family:{SERIF}}}"
        f".b{{font-family:{SANS}}}"
        f".m{{font-family:{MONO}}}"
        f"{extra_css}"
    )
    return (
        f'<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
        f'viewBox="0 0 {w} {h}" role="img">{t_tag}'
        f"<style>{css}</style>{body}</svg>\n"
    )


def crop_marks(x, y, w, h, color, length=9, offset=7):
    x1, y1 = x - offset, y - offset
    x2, y2 = x + w + offset, y + h + offset
    segs = [
        # top-left
        (x1, y, x1 + length, y),
        (x, y1, x, y1 + length),
        # top-right
        (x2 - length, y, x2, y),
        (x + w, y1, x + w, y1 + length),
        # bottom-left
        (x1, y + h, x1 + length, y + h),
        (x, y2 - length, x, y2),
        # bottom-right
        (x2 - length, y + h, x2, y + h),
        (x + w, y2 - length, x + w, y2),
    ]
    return "".join(
        f'<line x1="{a}" y1="{b}" x2="{c}" y2="{d}" stroke="{color}" stroke-width="1"/>'
        for a, b, c, d in segs
    )


def txt(x, y, value, size=14, fill="#121826", weight=400, cls="b", anchor="start", extra=""):
    return (
        f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" '
        f'font-weight="{weight}" text-anchor="{anchor}" class="{cls}" {extra}>'
        f"{esc(value)}</text>"
    )


def chips(x, y, items, maxw, c, size=11, cw=6.4, pad=16, h=22, gap=7):
    out = []
    cx, cy = x, y
    for item in items:
        w = int(len(item) * cw + pad)
        if cx + w > x + maxw:
            cx, cy = x, cy + h + 7
        out.append(
            f'<rect x="{cx}" y="{cy}" width="{w}" height="{h}" rx="3" '
            f'fill="{c["chip_bg"]}" stroke="{c["chip_stroke"]}" stroke-width="1"/>'
        )
        out.append(txt(cx + w / 2, cy + 15, item, size, c["ink2"], 500, "b", "middle"))
        cx += w + gap
    return "".join(out)


def build_hero(mode):
    c = THEMES[mode]
    w, h = 1000, 300
    b = [
        f'<defs><pattern id="dots-{mode}" width="22" height="22" patternUnits="userSpaceOnUse">'
        f'<circle cx="1.5" cy="1.5" r="0.9" fill="{c["dot"]}"/></pattern></defs>',
        f'<rect width="{w}" height="{h}" rx="3" fill="{c["bg"]}"/>',
        f'<rect x="14" y="14" width="{w-28}" height="108" fill="url(#dots-{mode})" opacity="0.55"/>',
        f'<rect x="14" y="14" width="{w-28}" height="{h-28}" rx="2" fill="none" stroke="{c["rule"]}" stroke-width="1"/>',
        crop_marks(14, 14, w - 28, h - 28, c["mark"], length=8, offset=5),
        # Top editorial folio strip
        txt(44, 46, "Hyderabad, India", 12, c["muted"], 500, "b"),
        txt(220, 46, "B.Tech Computer Science, Class of 2028", 12, c["muted"], 500, "b"),
        txt(956, 46, "Open to SWE & AI internships", 12, c["ink"], 500, "b", "end"),
        f'<line x1="44" y1="62" x2="956" y2="62" stroke="{c["rule"]}" stroke-width="1"/>',
        # Orange typographic construction guides behind display name (1-shot plotter draw)
        f'<line class="plot-rule" x1="44" y1="98" x2="624" y2="98" stroke="{c["accent"]}" stroke-width="1" stroke-opacity="0.65"/>',
        f'<line class="plot-rule plot-rule-2" x1="44" y1="158" x2="624" y2="158" stroke="{c["accent"]}" stroke-width="1" stroke-opacity="0.85"/>',
        # Display name
        txt(44, 152, "Navtej Madipadiga", 56, c["ink"], 400, "s plot-name", extra='letter-spacing="-1.2"'),
        # Role & concrete focus line
        txt(44, 198, "Full-stack engineer and AI product builder.", 18, c["ink"], 500, "b"),
        txt(
            44,
            226,
            "Designing and shipping end-to-end web, mobile, and LLM systems solo — from schema to deployment.",
            13.5,
            c["ink2"],
            400,
            "b",
        ),
        # Bottom left link cues
        f'<rect x="44" y="246" width="8" height="8" rx="1" fill="{c["accent"]}"/>',
        txt(60, 254, "madipadiganavtej@gmail.com", 12.5, c["ink"], 500, "m"),
        txt(295, 254, "github.com/N-AVTEJ", 12.5, c["muted"], 500, "m"),
        # Vertical rule dividing right ledger
        f'<line x1="658" y1="84" x2="658" y2="262" stroke="{c["rule"]}" stroke-width="1"/>',
    ]

    # Right column factual ledger (3 crisp entries, zero fluff)
    ledger = [
        ("Education", "Aurora University, Hyderabad", "B.Tech CS (2024 – 2028)"),
        ("Experience", "ElevanceSkills Intern", "Shipped DevLens AI end to end"),
        ("Recognition", "2nd Place, AVISHKRUTI", "50+ teams · Finalist at IIT-H & IIT-M"),
    ]
    ly = 104
    for i, (label, primary, secondary) in enumerate(ledger):
        b.append(txt(684, ly, label, 11.5, c["muted"], 500, "b"))
        b.append(txt(684, ly + 19, primary, 14.5, c["ink"], 600, "b"))
        b.append(txt(684, ly + 36, secondary, 12, c["ink2"], 400, "b"))
        if i < len(ledger) - 1:
            b.append(
                f'<line x1="684" y1="{ly + 48}" x2="956" y2="{ly + 48}" '
                f'stroke="{c["rule"]}" stroke-width="1"/>'
            )
        ly += 62

    hero_css = (
        "@keyframes drawRule{from{stroke-dashoffset:580}to{stroke-dashoffset:0}}"
        "@keyframes fadeIn{from{opacity:0}to{opacity:1}}"
        ".plot-rule{stroke-dasharray:580;stroke-dashoffset:0;animation:drawRule .75s cubic-bezier(.16,1,.3,1) both}"
        ".plot-rule-2{animation-delay:.1s}"
        ".plot-name{animation:fadeIn .55s cubic-bezier(.16,1,.3,1) .14s both}"
        "@media(prefers-reduced-motion:reduce){.plot-rule,.plot-name{animation:none;stroke-dasharray:none;opacity:1}}"
    )
    return svg_wrap(
        w,
        h,
        "".join(b),
        "Navtej Madipadiga — Full-stack engineer and AI product builder, Hyderabad.",
        hero_css,
    )


PROJECTS = [
    (
        "devlens",
        "01",
        "DevLens AI",
        "Live app + Source",
        "Developer career intelligence engine that audits a GitHub profile across six engineering dimensions and generates a monthly roadmap.",
        "Built during ElevanceSkills internship with structured Gemini outputs.",
        ["Next.js 15", "React 19", "Gemini API", "Three.js", "Recharts"],
    ),
    (
        "buildmate",
        "02",
        "BuildMate",
        "Live app + Source",
        "Escrow-style student project marketplace governing quotation, locked scope, server-verified Razorpay payments, and delivery gating.",
        "Backend-authoritative HMAC payment verification and role-based access.",
        ["TypeScript", "Razorpay", "Google OAuth", "RBAC", "Vercel"],
    ),
    (
        "batsense",
        "03",
        "BATsense",
        "Live app + Source",
        "Motion-controlled cricket game turning a smartphone into a bat via real-time gyroscope and accelerometer telemetry.",
        "Deterministic swing-to-shot physics with zero RNG and Web Audio cues.",
        ["JavaScript", "DeviceMotion", "Gyroscope", "Web Audio"],
    ),
    (
        "velvetcycle",
        "04",
        "VelvetCycle",
        "Android Source",
        "Privacy-first native Android period tracker built for India with calculator disguise lock, biometric PIN, and Hindi/Telugu support.",
        "Offline-first architecture with encrypted on-device storage and no ads.",
        ["Kotlin", "Android", "Encrypted Storage", "Hindi / Telugu"],
    ),
    (
        "autodoc",
        "05",
        "AutoDoc AI",
        "Source",
        "Automated code documentation generator with drift detection that flags stale docs whenever source files change.",
        "Multi-provider LLM router across Gemini, Claude, and OpenAI with Vercel KV.",
        ["JavaScript", "Gemini", "Claude", "OpenAI", "Vercel KV"],
    ),
    (
        "apex",
        "06",
        "Apex Moto Speedo",
        "Live app + Source",
        "High-contrast motorcycle GPS speedometer PWA engineered for glanceable road legibility and reliable speed tracking.",
        "Kalman-filtered velocity smoothing, GPS jump rejection, and dropout watchdog.",
        ["JavaScript", "PWA", "Geolocation API", "Kalman Filter"],
    ),
]


def build_project(mode, num, name, badge, desc, detail, stack):
    c = THEMES[mode]
    w, h = 490, 236
    b = [
        f'<rect width="{w}" height="{h}" rx="3" fill="{c["bg"]}"/>',
        f'<rect x="10" y="10" width="{w-20}" height="{h-20}" rx="2" fill="none" stroke="{c["rule"]}" stroke-width="1"/>',
        crop_marks(10, 10, w - 20, h - 20, c["mark"], length=6, offset=4),
        # Top ink hairline accent on left
        f'<line x1="28" y1="26" x2="54" y2="26" stroke="{c["accent"]}" stroke-width="1.5"/>',
        txt(64, 30, num, 11.5, c["muted"], 500, "m"),
        txt(462, 30, badge, 11.5, c["muted"], 500, "b", "end"),
        txt(28, 68, name, 27, c["ink"], 400, "s", extra='letter-spacing="-0.4"'),
    ]

    y = 95
    for line in textwrap.wrap(desc, 58)[:3]:
        b.append(txt(28, y, line, 13, c["ink2"], 400, "b"))
        y += 18

    y += 5
    b.append(f'<line x1="28" y1="{y - 8}" x2="462" y2="{y - 8}" stroke="{c["rule"]}" stroke-width="1"/>')
    y += 7
    for line in textwrap.wrap(detail, 60)[:2]:
        b.append(txt(28, y, line, 12.2, c["ink"], 500, "b"))
        y += 16

    b.append(chips(28, 194, stack, 434, c))
    return svg_wrap(w, h, "".join(b), f"{name} — {desc}")


def build_contact(mode):
    c = THEMES[mode]
    w, h = 1000, 104
    b = [
        f'<rect width="{w}" height="{h}" rx="3" fill="{c["bg"]}"/>',
        f'<rect x="14" y="14" width="{w-28}" height="{h-28}" rx="2" fill="none" stroke="{c["rule"]}" stroke-width="1"/>',
        crop_marks(14, 14, w - 28, h - 28, c["mark"], length=7, offset=5),
        f'<line x1="44" y1="36" x2="72" y2="36" stroke="{c["accent"]}" stroke-width="1.5"/>',
        txt(44, 62, "Available for SWE & AI Engineering Internships (2026–2027)", 21, c["ink"], 400, "s"),
        txt(956, 50, "madipadiganavtej@gmail.com", 14, c["ink"], 600, "m", "end"),
        txt(956, 70, "Hyderabad, India  /  github.com/N-AVTEJ", 12, c["muted"], 500, "b", "end"),
    ]
    return svg_wrap(w, h, "".join(b), "Contact Navtej Madipadiga — madipadiganavtej@gmail.com")


def write_svg(filename, content):
    path = os.path.join(OUT, filename)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)


def main():
    for mode in ("light", "dark"):
        write_svg(f"hero-{mode}.svg", build_hero(mode))
        write_svg(f"contact-{mode}.svg", build_contact(mode))
        for slug, num, name, badge, desc, detail, stack in PROJECTS:
            write_svg(f"p-{slug}-{mode}.svg", build_project(mode, num, name, badge, desc, detail, stack))
    print("Generated 16 light/dark Studio editorial SVGs in ./assets")


if __name__ == "__main__":
    main()
