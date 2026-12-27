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
import math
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
def compute_calendar_streak(sorted_days):
    longest = 0
    longest_start = longest_end = ""
    cur = 0
    cur_start = ""
    for d_str, lvl in sorted_days:
        if lvl > 0:
            if cur == 0:
                cur_start = d_str
            cur += 1
            if cur >= longest:
                longest = cur
                longest_start, longest_end = cur_start, d_str
        else:
            cur = 0

    # Current streak ending at last active day (today or yesterday)
    current = 0
    c_start = c_end = ""
    if sorted_days:
        idx = len(sorted_days) - 1
        if sorted_days[idx][1] == 0 and idx > 0 and sorted_days[idx - 1][1] > 0:
            idx -= 1
        c_end = sorted_days[idx][0]
        while idx >= 0 and sorted_days[idx][1] > 0:
            c_start = sorted_days[idx][0]
            current += 1
            idx -= 1

    def fmt_short(iso_s):
        if not iso_s:
            return ""
        dt = datetime.date.fromisoformat(iso_s)
        return dt.strftime("%b %d").replace(" 0", " ")

    return {
        "total_all_time": "1,956",
        "total_range": "Nov 21, 2024 - Present",
        "current_streak": str(current),
        "current_range": f"{fmt_short(c_start)} - {fmt_short(c_end)}" if current > 0 else "Active",
        "longest_streak": str(longest),
        "longest_range": f"{fmt_short(longest_start)} - {fmt_short(longest_end)}" if longest > 0 else "32 Days",
    }


def fetch_live_streak(username, fallback_streak):
    url = f"https://streak-stats.demolab.com?user={username}&theme=dark&disable_animations=true"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            svg_txt = resp.read().decode("utf-8", errors="ignore")
        texts = [
            re.sub(r"\s+", " ", t).strip()
            for t in re.findall(r"<text[^>]*>([\s\S]*?)</text>", svg_txt)
        ]
        # Expected order from streak-stats:
        # 0: Total num, 1: Total Contributions, 2: Total range,
        # 3: Current Streak, 4: Current range, 5: Current num,
        # 6: Longest num, 7: Longest Streak, 8: Longest range
        if len(texts) >= 9 and "Total Contributions" in texts[1] and "Longest Streak" in texts[7]:
            return {
                "total_all_time": texts[0],
                "total_range": texts[2],
                "current_streak": texts[5],
                "current_range": texts[4],
                "longest_streak": texts[6],
                "longest_range": texts[8],
            }
    except Exception:
        pass
    return fallback_streak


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
    today_level = sorted_days[-1][1] if sorted_days else 1

    # Aggregate last 12 calendar months for upper-right mini velocity histogram
    month_abbr = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"]
    month_buckets = {}
    month_order = []
    for d_str, lvl in sorted_days:
        ym = d_str[:7]
        if ym not in month_buckets:
            month_buckets[ym] = 0
            month_order.append(ym)
        month_buckets[ym] += lvl
    monthly_sums = [
        {"ym": ym, "label": month_abbr[int(ym[5:7]) - 1], "sum": month_buckets[ym]}
        for ym in month_order[-12:]
    ]

    cal_streak = compute_calendar_streak(sorted_days)
    live_streak = fetch_live_streak("N-AVTEJ", cal_streak)

    return {
        "username": "N-AVTEJ",
        "fetched_at": datetime.date.today().isoformat(),
        "total_contributions": total_str,
        "active_days": active_days,
        "today_level": today_level,
        "monthly_sums": monthly_sums,
        "peak_streak": int(live_streak.get("longest_streak", 32) or 32),
        "streak": live_streak,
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
        "AI DIAGNOSTICS",
        "DevLens AI",
        "LIVE + REPO",
        "Scores GitHub profiles across six engineering dimensions and builds a monthly roadmap.",
        "Built during ElevanceSkills internship using structured Gemini outputs and 3D AST visuals.",
        ["Next.js 15", "React 19", "Gemini API", "Three.js", "Recharts"],
    ),
    (
        "buildmate",
        "ESCROW FINTECH",
        "BuildMate",
        "LIVE + REPO",
        "Escrow-style academic project marketplace with locked scope and verified delivery gates.",
        "Server-side Razorpay HMAC payment verification, Google OAuth, and strict role-based access.",
        ["TypeScript", "Razorpay HMAC", "Google OAuth", "RBAC", "Vercel"],
    ),
    (
        "learnova",
        "ADAPTIVE EDTECH",
        "Learnova AI",
        "LIVE + REPO",
        "Adaptive learning platform mapping prerequisite concepts across interactive mastery graphs.",
        "Pairs guided AI tutoring with structured concept progression across core CS topics.",
        ["Python", "AI Tutoring", "Mastery Graphs", "Vercel"],
    ),
    (
        "autodoc",
        "MULTI-LLM DOCS",
        "AutoDoc AI",
        "SOURCE REPO",
        "Generates repository documentation and flags drift whenever source code diverges.",
        "Routes requests across Gemini, Claude, and OpenAI providers with Vercel KV state caching.",
        ["JavaScript", "Gemini", "Claude", "OpenAI", "Vercel KV"],
    ),
    (
        "batsense",
        "SENSOR PHYSICS",
        "BATsense",
        "LIVE + REPO",
        "Motion-controlled cricket game turning a smartphone into a bat with real sensor physics.",
        "Deterministic gyroscope and accelerometer swing-to-shot mapping with Web Audio feedback.",
        ["JavaScript", "DeviceMotion", "Gyroscope", "Web Audio"],
    ),
    (
        "velvetcycle",
        "ANDROID PRIVACY",
        "VelvetCycle",
        "ANDROID REPO",
        "Privacy-first native Android period tracker built for users in India with no ad trackers.",
        "Calculator-disguise PIN and biometric lock, encrypted local storage, English/Hindi/Telugu.",
        ["Kotlin", "Android SDK", "Encrypted Storage", "i18n"],
    ),
]


def build_project_card(mode, slug, domain_tag, name, badge, problem, highlight, stack):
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
        # Top row: molten indicator bar + domain label + status pill
        f'<rect x="24" y="25" width="22" height="3.2" rx="1.6" fill="url(#pind-{slug}-{mode})"/>',
        txt(54, 30, domain_tag, 10.5, c["muted"], 600, "m", extra='letter-spacing="0.4"'),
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
# 6B. LIVING FIRE PHOENIX + 3-STATE LIFE ENGINE STREAK SVG (495 x 195)
# ---------------------------------------------------------------------------
def build_fire_streak(mode, contrib_data, simulate_state="auto"):
    c = THEMES[mode]
    w, h = 495, 195
    st = contrib_data.get("streak") or {
        "total_all_time": "1,956",
        "total_range": "Nov 21, 2024 - Present",
        "current_streak": "12",
        "current_range": "Dec 15 - Dec 26",
        "longest_streak": "32",
        "longest_range": "Nov 12 - Dec 13",
    }

    cur_num = int(re.sub(r"\D", "", str(st.get("current_streak", "0"))) or 0)
    today_lvl = int(contrib_data.get("today_level", 1))

    if simulate_state != "auto":
        life_state = simulate_state.upper()
    else:
        if cur_num == 0:
            life_state = "DEAD"
        elif today_lvl > 0:
            life_state = "THRIVING"
        else:
            life_state = "AT_RISK"

    disp_streak = "0" if life_state == "DEAD" else str(cur_num)
    if life_state == "DEAD":
        tier_label = "FALLEN ASH"
        sub_label = "COMMIT TO REVIVE"
        hp_cells = 0
        bpm_text = "0 BPM | FLATLINED"
        orbit_dur = "0s"
        beat_dur = "0s"
        ecg_dur = "0s"
    else:
        if cur_num <= 3:
            tier_label = "EMBER HATCHLING"
        elif cur_num <= 13:
            tier_label = "FLAME PHOENIX"
        elif cur_num <= 29:
            tier_label = "SOLAR PHOENIX"
        else:
            tier_label = "IMMORTAL PHOENIX"

        if life_state == "THRIVING":
            sub_label = st["current_range"]
            hp_cells = 5
            bpm_text = "78 BPM | ALIVE"
            orbit_dur = "4.6s"
            beat_dur = "1.9s"
            ecg_dur = "2.5s"
        else:
            sub_label = "COMMIT TODAY TO SURVIVE"
            hp_cells = 2
            bpm_text = "132 BPM | AT RISK"
            orbit_dur = "2.5s"
            beat_dur = "1.05s"
            ecg_dur = "1.35s"

    ash_main = "#4E4642" if mode == "dark" else "#9E948E"
    ash_dark = "#332D2A" if mode == "dark" else "#786E68"
    smoke_col = "#8A817C" if mode == "dark" else "#8E847E"
    dead_red = "#E52B12" if mode == "dark" else "#B81D0A"

    css = f"""
    @keyframes lubDub {{
      0% {{ transform: scale(0.95); opacity: 0.45; }}
      14% {{ transform: scale(1.13); opacity: 0.85; }}
      26% {{ transform: scale(1.01); opacity: 0.40; }}
      40% {{ transform: scale(1.24); opacity: 0.70; }}
      78%, 100% {{ transform: scale(1.36); opacity: 0; }}
    }}
    @keyframes wingL {{
      0%, 100% {{ transform: rotate(0deg) translateY(0px); }}
      42% {{ transform: rotate(-8deg) translateY(-2px); }}
    }}
    @keyframes wingR {{
      0%, 100% {{ transform: rotate(0deg) translateY(0px); }}
      42% {{ transform: rotate(8deg) translateY(-2px); }}
    }}
    @keyframes eyeBlink {{
      0%, 92%, 100% {{ opacity: 1; }}
      95%, 97% {{ opacity: 0.1; }}
    }}
    @keyframes ecgMove {{
      0% {{ stroke-dashoffset: 504; }}
      100% {{ stroke-dashoffset: 0; }}
    }}
    @keyframes sparkUp {{
      0% {{ transform: translateY(0px); opacity: 0; }}
      22% {{ opacity: 0.95; }}
      100% {{ transform: translateY(-22px); opacity: 0; }}
    }}
    @keyframes smokeDrift {{
      0% {{ transform: translate(0px, 0px) scale(0.75); opacity: 0; }}
      25% {{ opacity: 0.45; }}
      100% {{ transform: translate(5px, -24px) scale(1.55); opacity: 0; }}
    }}
    @keyframes flatBlink {{
      0%, 49% {{ opacity: 1; }}
      50%, 100% {{ opacity: 0.25; }}
    }}
    @keyframes hpPulse {{
      0%, 100% {{ opacity: 0.65; }}
      50% {{ opacity: 1; }}
    }}
    .lub-ring {{ transform-box: fill-box; transform-origin: center; animation: lubDub {beat_dur if life_state != 'DEAD' else '1s'} ease-out infinite; }}
    .lub-ring2 {{ transform-box: fill-box; transform-origin: center; animation: lubDub {beat_dur if life_state != 'DEAD' else '1s'} ease-out 0.32s infinite; }}
    .phx-wl {{ transform-origin: -2px 3px; animation: wingL {beat_dur if life_state != 'DEAD' else '1s'} ease-in-out infinite; }}
    .phx-wr {{ transform-origin: 2px 3px; animation: wingR {beat_dur if life_state != 'DEAD' else '1s'} ease-in-out infinite; }}
    .phx-eye {{ animation: eyeBlink 4.2s linear infinite; }}
    .ecg-pulse {{ stroke-dasharray: 86 418; animation: ecgMove {ecg_dur if life_state != 'DEAD' else '1s'} linear infinite; }}
    .em1 {{ animation: sparkUp 1.8s ease-out 0.0s infinite; }}
    .em2 {{ animation: sparkUp 2.1s ease-out 0.65s infinite; }}
    .em3 {{ animation: sparkUp 1.6s ease-out 1.2s infinite; }}
    .sm1 {{ animation: smokeDrift 3.6s ease-out 0.0s infinite; }}
    .sm2 {{ animation: smokeDrift 4.2s ease-out 1.2s infinite; }}
    .sm3 {{ animation: smokeDrift 3.9s ease-out 2.4s infinite; }}
    .flat-dot {{ animation: flatBlink 1.3s steps(1) infinite; }}
    .hp-warn {{ animation: hpPulse 0.9s ease-in-out infinite; }}
    """

    defs = f"""
    <radialGradient id="st-glow-{mode}" cx="0.5" cy="0.44" r="0.52">
      <stop offset="0%" stop-color="{dead_red if life_state == 'DEAD' else c['accent']}" stop-opacity="{'0.10' if life_state == 'DEAD' else ('0.23' if mode == 'dark' else '0.12')}"/>
      <stop offset="100%" stop-color="{c['accent']}" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="st-comet-{mode}" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="{c['accent3']}"/>
      <stop offset="55%" stop-color="{c['accent']}"/>
      <stop offset="100%" stop-color="{c['accent2']}"/>
    </linearGradient>
    <linearGradient id="st-flame-{mode}" x1="0" y1="1" x2="0" y2="0">
      <stop offset="0%" stop-color="{c['accent3']}"/>
      <stop offset="52%" stop-color="{c['accent']}"/>
      <stop offset="100%" stop-color="{c['accent2']}"/>
    </linearGradient>
    <linearGradient id="st-ecg-{mode}" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="{c['accent3']}"/>
      <stop offset="50%" stop-color="{c['accent']}"/>
      <stop offset="100%" stop-color="{c['accent2']}"/>
    </linearGradient>
    <mask id="st-mask-{mode}">
      <rect width="{w}" height="{h}" fill="white"/>
      <ellipse cx="247.5" cy="40" rx="22" ry="15" fill="black"/>
    </mask>
    """

    core_flame_frames = ";".join([
        "M0 5 C-4 4 -4.5 -2 -2 -6.5 C-0.8 -9 0 -12 0 -15.5 C1 -12 2 -9 3 -6.5 C4.5 -2 4 4 0 5 Z",
        "M0 5 C-4.5 3.5 -4 -3 -1.8 -7.5 C-0.5 -10 -1.5 -13 -0.8 -17 C1 -12.5 3 -9 3.5 -5.5 C4.5 -1 4 4 0 5 Z",
        "M0 5 C-3.5 4 -5 -2 -2.5 -6 C-1 -8.5 1 -11.5 1.2 -16 C2.5 -12 3.8 -8.5 4 -5.5 C4.5 -1 4 4 0 5 Z",
        "M0 5 C-4 4 -4.5 -2 -2 -6.5 C-0.8 -9 0 -12 0 -15.5 C1 -12 2 -9 3 -6.5 C4.5 -2 4 4 0 5 Z",
    ])

    ecg_alive_d = (
        "M24 177 L154 177 L166 177 L173 172 L180 181 L187 166 L194 185 L201 174 L210 177 "
        "L285 177 L293 173 L300 181 L307 168 L314 184 L321 177 L471 177"
    )

    # Ring + Aura section
    if life_state == "DEAD":
        ring_svg = (
            f'<g mask="url(#st-mask-{mode})">'
            f'<circle cx="247.5" cy="80" r="36" fill="none" stroke="{c["rule"]}" stroke-width="3.6" stroke-dasharray="9 3"/>'
            f'<circle cx="247.5" cy="80" r="29" fill="none" stroke="{c["grid"]}" stroke-width="1"/>'
            f"</g>"
        )
        phoenix_svg = (
            f'<g transform="translate(247.5, 40)">'
            # Rising cold ash smoke wisps
            f'<circle cx="-5" cy="-14" r="3.0" fill="{smoke_col}" class="sm1"/>'
            f'<circle cx="4" cy="-16" r="2.5" fill="{smoke_col}" class="sm2"/>'
            f'<circle cx="0" cy="-19" r="3.4" fill="{smoke_col}" class="sm3"/>'
            # Drooped ash wings
            f'<path d="M-3 2 C-10 4 -17 9 -21 15 C-15 14 -10 11 -4 7 Z" fill="{ash_dark}"/>'
            f'<path d="M3 2 C10 4 17 9 21 15 C15 14 10 11 4 7 Z" fill="{ash_dark}"/>'
            # Extinguished bowed head/body stone
            f'<path d="M0 7 C-6 6 -8 0 -6 -6 C-4 -10 -2 -12 0 -14 C2 -12 4 -10 6 -6 C8 0 6 6 0 7 Z" fill="{ash_main}"/>'
            f'<line x1="-2.8" y1="-6" x2="2.8" y2="-2" stroke="{c["bg"]}" stroke-width="1"/>'
            f"</g>"
        )
        ecg_svg = (
            f'<line x1="24" y1="177" x2="471" y2="177" stroke="{dead_red}" stroke-width="1.6" stroke-opacity="0.85"/>'
            f'<circle cx="247.5" cy="177" r="3.4" fill="{dead_red}" class="flat-dot"/>'
            + txt(471, 169, bpm_text, 8.6, dead_red, 700, "m", "end", extra='letter-spacing="0.4"')
        )
    else:
        ring_svg = (
            f'<circle cx="247.5" cy="80" r="36" fill="none" stroke="{c["accent"]}" stroke-width="1.4" class="lub-ring"/>'
            f'<circle cx="247.5" cy="80" r="36" fill="none" stroke="{c["accent2"]}" stroke-width="1" class="lub-ring2"/>'
            f"<g>"
            f'<circle cx="247.5" cy="80" r="29" fill="none" stroke="{c["rule"]}" stroke-width="1.2" stroke-dasharray="3 5"/>'
            f'<animateTransform attributeName="transform" type="rotate" from="360 247.5 80" to="0 247.5 80" dur="14s" repeatCount="indefinite"/>'
            f"</g>"
            f'<g mask="url(#st-mask-{mode})">'
            f'<circle cx="247.5" cy="80" r="36" fill="none" stroke="{c["bar_bg"]}" stroke-width="4.2"/>'
            f"<g>"
            f'<circle cx="247.5" cy="80" r="36" fill="none" stroke="url(#st-comet-{mode})" stroke-width="4.4" '
            f'stroke-linecap="round" stroke-dasharray="132 95"/>'
            f'<circle cx="247.5" cy="44" r="6.4" fill="{c["accent2"]}" opacity="0.28"/>'
            f'<circle cx="247.5" cy="44" r="3.3" fill="{c["accent2"]}"/>'
            f'<animateTransform attributeName="transform" type="rotate" from="0 247.5 80" to="360 247.5 80" dur="{orbit_dur}" repeatCount="indefinite"/>'
            f"</g>"
            f"</g>"
        )
        phoenix_svg = (
            f'<g transform="translate(247.5, 41)">'
            # Rising sparks
            f'<circle cx="-7" cy="-21" r="1.4" fill="{c["accent2"]}" class="em1"/>'
            f'<circle cx="6" cy="-23" r="1.2" fill="{c["accent"]}" class="em2"/>'
            f'<circle cx="0" cy="-26" r="1.5" fill="{c["accent2"]}" class="em3"/>'
            # Sculpted left & right breathing fire wings
            f'<g class="phx-wl">'
            f'<path d="M-3 4 C-11 2 -19 -3 -25 -12 C-18 -11 -13 -8 -9 -5 C-14 -10 -18 -15 -20 -21 C-13 -17 -8 -12 -4 -5 Z" fill="url(#st-flame-{mode})"/>'
            f"</g>"
            f'<g class="phx-wr">'
            f'<path d="M3 4 C11 2 19 -3 25 -12 C18 -11 13 -8 9 -5 C14 -10 18 -15 20 -21 C13 -17 8 -12 4 -5 Z" fill="url(#st-flame-{mode})"/>'
            f"</g>"
            # Phoenix body, crest plume & head
            f'<path d="M0 7 C-7 5 -8 -3 -5 -10 C-3 -14 -2 -19 0 -24 C2 -19 3 -14 5 -10 C8 -3 7 5 0 7 Z" fill="url(#st-flame-{mode})"/>'
            # Living morphing golden inner spirit flame
            f'<path d="M0 5 C-4 4 -4.5 -2 -2 -6.5 C-0.8 -9 0 -12 0 -15.5 C1 -12 2 -9 3 -6.5 C4.5 -2 4 4 0 5 Z" fill="#FFD000">'
            f'<animate attributeName="d" dur="0.95s" repeatCount="indefinite" values="{core_flame_frames}"/>'
            f"</path>"
            # Glowing blinking phoenix eyes
            f'<circle cx="-2.2" cy="-10" r="0.95" fill="#FFF8DC" class="phx-eye"/>'
            f'<circle cx="2.2" cy="-10" r="0.95" fill="#FFF8DC" class="phx-eye"/>'
            f"</g>"
        )
        ecg_svg = (
            f'<path d="{ecg_alive_d}" fill="none" stroke="{c["accent"]}" stroke-opacity="0.22" stroke-width="1.2" stroke-linejoin="round"/>'
            f'<path d="{ecg_alive_d}" fill="none" stroke="url(#st-ecg-{mode})" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" class="ecg-pulse"/>'
            + txt(471, 169, bpm_text, 8.6, c["accent"] if life_state == "THRIVING" else dead_red, 700, "m", "end", extra='letter-spacing="0.4"')
        )

    # 5-Cell Vitality HP Bar (x=200..295, y=150)
    hp_svg = []
    for i in range(5):
        hx = 200 + i * 19.5
        lit = i < hp_cells
        if lit:
            h_fill = f"url(#st-ecg-{mode})" if life_state == "THRIVING" else dead_red
            h_cls = ' class="hp-warn"' if life_state == "AT_RISK" else ""
            hp_svg.append(f'<rect x="{hx:.1f}" y="150" width="16.5" height="4.5" rx="2" fill="{h_fill}"{h_cls}/>')
        else:
            hp_svg.append(f'<rect x="{hx:.1f}" y="150" width="16.5" height="4.5" rx="2" fill="{c["bar_bg"]}" stroke="{c["rule"]}" stroke-width="0.6"/>')

    b = [
        f'<rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="8" fill="{c["bg"]}" stroke="{c["rule"]}" stroke-width="1"/>',
        f'<circle cx="247.5" cy="80" r="76" fill="url(#st-glow-{mode})"/>',
        # Column dividers
        f'<line x1="154" y1="22" x2="154" y2="154" stroke="{c["rule"]}" stroke-width="1"/>',
        f'<line x1="341" y1="22" x2="341" y2="154" stroke="{c["rule"]}" stroke-width="1"/>',
        # Left Column: Total Contributions
        txt(79, 44, "TOTAL SHIPPED", 9.2, c["muted"], 600, "m", "middle", extra='letter-spacing="0.6"'),
        txt(79, 86, st["total_all_time"], 27, c["ink"], 700, "s", "middle"),
        txt(79, 111, "Total Contributions", 11.5, c["ink2"], 500, "s", "middle"),
        txt(79, 130, st["total_range"], 9.4, c["muted"], 500, "m", "middle"),
        # Right Column: Longest Streak
        txt(416, 44, "PEAK ENDURANCE", 9.2, c["muted"], 600, "m", "middle", extra='letter-spacing="0.6"'),
        txt(416, 86, st["longest_streak"], 27, c["accent2"], 700, "s", "middle"),
        txt(416, 111, "Longest Streak", 11.5, c["ink2"], 500, "s", "middle"),
        txt(416, 130, st["longest_range"], 9.4, c["muted"], 500, "m", "middle"),
        # Center Living Phoenix + Streak Ring
        ring_svg,
        phoenix_svg,
        txt(247.5, 90, disp_streak, 28, c["muted"] if life_state == "DEAD" else c["ink"], 700, "s", "middle"),
        txt(247.5, 130, tier_label, 10.0, dead_red if life_state == "DEAD" else c["accent"], 700, "m", "middle", extra='letter-spacing="0.7"'),
        txt(247.5, 143, sub_label, 9.0, c["muted"], 500, "m", "middle"),
        "".join(hp_svg),
        # Bottom Vital-Sign ECG / Flatline Monitor
        txt(24, 169, "LIFE VITALITY", 8.4, c["muted"], 600, "m", "start", extra='letter-spacing="0.5"'),
        ecg_svg,
    ]

    return svg_wrap(
        w,
        h,
        css,
        defs,
        "".join(b),
        f"Living Fire Phoenix Streak ({life_state}): {disp_streak} days current streak, {st['total_all_time']} total contributions, {st['longest_streak']} days peak streak",
    )


# ---------------------------------------------------------------------------
# 7. HALLMARK LIVING EMERALD & FIREFLY CONTRIBUTION FOREST (1000 x 340)
# ---------------------------------------------------------------------------
def build_fire_contributions(mode, contrib_data):
    w, h = 1000, 340
    weeks = contrib_data["weeks"]
    num_weeks = len(weeks)
    total_str = contrib_data.get("total_contributions", "1,932")
    active_days = contrib_data.get("active_days", 149)

    if mode == "dark":
        tok = """
        :root {
          --paper: #0D0A09;
          --sky-top: #0B110E;
          --sky-bot: #111D17;
          --mist: rgba(64, 180, 115, 0.14);
          --gold-mist: rgba(255, 196, 70, 0.12);
          --ink: #FAF4F0;
          --ink-2: #C9D4CD;
          --muted: #88968E;
          --rule: #2A231F;
          --r0: #111B16;
          --r1: #13201A;
          --r2: #15251E;
          --r3: #172A21;
          --r4: #182E24;
          --r5: #162920;
          --r6: #122119;
          --ridge-edge: #213B2E;
          --seed: #2D4A3B;
          --bark: #3D281E;
          --bark-hi: #593B2C;
          --l1-d: #1B4D33;
          --l1-l: #286E49;
          --l2-d: #1F6642;
          --l2-l: #349663;
          --l3-d: #237D4F;
          --l3-m: #38B273;
          --l3-h: #6EE7A8;
          --l4-d: #2B965E;
          --l4-m: #4CD98D;
          --l4-h: #9BF8C6;
          --l4-c: #DDFEEB;
          --firefly: #FFD166;
          --halo-3: rgba(76, 217, 141, 0.18);
          --halo-4: rgba(255, 209, 102, 0.24);
          --font-sans: 'Segoe UI', system-ui, -apple-system, Helvetica, Arial, sans-serif;
        }
        """
    else:
        tok = """
        :root {
          --paper: #FCF9F6;
          --sky-top: #F4F8F5;
          --sky-bot: #E4F0E8;
          --mist: rgba(45, 138, 86, 0.10);
          --gold-mist: rgba(217, 119, 6, 0.10);
          --ink: #1A1613;
          --ink-2: #384A40;
          --muted: #63736A;
          --rule: #DFD3C8;
          --r0: #D8E8DD;
          --r1: #CCE0D3;
          --r2: #C0D8C8;
          --r3: #B3CEBC;
          --r4: #A6C4B0;
          --r5: #98B9A3;
          --r6: #89AD95;
          --ridge-edge: #799E86;
          --seed: #6E947B;
          --bark: #5C3D2E;
          --bark-hi: #78513E;
          --l1-d: #2D6A4F;
          --l1-l: #3B8765;
          --l2-d: #236E4B;
          --l2-l: #319465;
          --l3-d: #1B7A4D;
          --l3-m: #2BA36A;
          --l3-h: #57C991;
          --l4-d: #147849;
          --l4-m: #22B06D;
          --l4-h: #5CE0A0;
          --l4-c: #A8F5CE;
          --firefly: #D97706;
          --halo-3: rgba(43, 163, 106, 0.15);
          --halo-4: rgba(217, 119, 6, 0.19);
          --font-sans: 'Segoe UI', system-ui, -apple-system, Helvetica, Arial, sans-serif;
        }
        """

    css = (
        tok
        + """
        .f-card { fill: var(--paper); stroke: var(--rule); stroke-width: 1; }
        .f-rule { stroke: var(--rule); stroke-width: 1; }
        .f-head { font-family: var(--font-sans); font-size: 15px; font-weight: 600; fill: var(--ink); }
        .f-stat { font-family: var(--font-sans); font-size: 12.5px; font-weight: 500; fill: var(--ink-2); font-variant-numeric: tabular-nums; }
        .f-meta { font-family: var(--font-sans); font-size: 11px; font-weight: 400; fill: var(--muted); }
        .f-leg  { font-family: var(--font-sans); font-size: 10.5px; font-weight: 500; fill: var(--muted); }
        .r0 { fill: var(--r0); } .r1 { fill: var(--r1); } .r2 { fill: var(--r2); }
        .r3 { fill: var(--r3); } .r4 { fill: var(--r4); } .r5 { fill: var(--r5); } .r6 { fill: var(--r6); }
        .r-edge { fill: none; stroke: var(--ridge-edge); stroke-width: 0.9; opacity: 0.65; }
        .seed { fill: var(--seed); opacity: 0.55; }
        .bark { fill: var(--bark); }
        .bark-hi { fill: var(--bark-hi); }
        .l1-d { fill: var(--l1-d); } .l1-l { fill: var(--l1-l); }
        .l2-d { fill: var(--l2-d); } .l2-l { fill: var(--l2-l); }
        .l3-d { fill: var(--l3-d); } .l3-m { fill: var(--l3-m); } .l3-h { fill: var(--l3-h); }
        .l4-d { fill: var(--l4-d); } .l4-m { fill: var(--l4-m); } .l4-h { fill: var(--l4-h); } .l4-c { fill: var(--l4-c); }
        .halo-3 { fill: var(--halo-3); }
        .halo-4 { fill: var(--halo-4); }
        .ff { fill: var(--firefly); }
        @keyframes breezeA { 0%, 100% { transform: rotate(-1.7deg); } 50% { transform: rotate(2.1deg); } }
        @keyframes breezeB { 0%, 100% { transform: rotate(1.9deg); } 50% { transform: rotate(-1.6deg); } }
        @keyframes fireflyFloat {
          0%, 100% { transform: translate(0px, 0px); opacity: 0.35; }
          35% { transform: translate(-3.5px, -8px); opacity: 1; }
          70% { transform: translate(2.5px, -13px); opacity: 0.72; }
        }
        .sw0 { transform-origin: 0px 0px; animation: breezeA 5.4s ease-in-out -0.4s infinite; }
        .sw1 { transform-origin: 0px 0px; animation: breezeB 6.1s ease-in-out -1.9s infinite; }
        .sw2 { transform-origin: 0px 0px; animation: breezeA 5.8s ease-in-out -3.1s infinite; }
        .sw3 { transform-origin: 0px 0px; animation: breezeB 6.5s ease-in-out -4.4s infinite; }
        .ff0 { animation: fireflyFloat 3.6s ease-in-out 0.0s infinite; }
        .ff1 { animation: fireflyFloat 4.2s ease-in-out -1.4s infinite; }
        .ff2 { animation: fireflyFloat 3.9s ease-in-out -2.6s infinite; }
        """
    )

    defs = f"""
    <linearGradient id="fsky-{mode}" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" style="stop-color:var(--sky-top)"/>
      <stop offset="100%" style="stop-color:var(--sky-bot)"/>
    </linearGradient>
    <radialGradient id="fmist-{mode}" cx="0.72" cy="0.58" r="0.46">
      <stop offset="0%" style="stop-color:var(--mist)"/>
      <stop offset="100%" style="stop-color:var(--sky-bot);stop-opacity:0"/>
    </radialGradient>
    <radialGradient id="fgold-{mode}" cx="0.82" cy="0.44" r="0.32">
      <stop offset="0%" style="stop-color:var(--gold-mist)"/>
      <stop offset="100%" style="stop-color:var(--sky-bot);stop-opacity:0"/>
    </radialGradient>
    <clipPath id="fclip-{mode}">
      <rect x="24" y="54" width="952" height="230" rx="7"/>
    </clipPath>
    """

    def ridge_y(d_idx, x_val):
        return (
            158.0
            + d_idx * 18.2
            + 4.2 * math.sin(x_val / 120.0 + d_idx * 0.85)
            + 2.0 * math.cos(x_val / 56.0 - d_idx * 0.55)
        )

    def render_tree(lvl, sw_cls):
        if lvl == 1:
            # Stage 1: Slender pine sprout (~19px)
            return (
                f'<g class="{sw_cls}">'
                f'<path class="bark" d="M-0.9 0L-0.6 -7L0.6 -7L0.9 0Z"/>'
                f'<path class="l1-d" d="M0 -19L-5.2 -9L-2.4 -9L-6.2 -4.5L0 -4.5Z"/>'
                f'<path class="l1-l" d="M0 -19L5.2 -9L2.4 -9L6.2 -4.5L0 -4.5Z"/>'
                f"</g>"
            )
        if lvl == 2:
            # Stage 2: Sculpted 3-tier alpine conifer (~33px)
            return (
                f'<g class="{sw_cls}">'
                f'<path class="bark" d="M-1.3 0L-0.8 -11L0.8 -11L1.3 0Z"/>'
                f'<path class="l2-d" d="M0 -33L-5.5 -22L-2.5 -22L-8.0 -14L-3.8 -14L-10.2 -7L0 -7Z"/>'
                f'<path class="l2-l" d="M0 -33L5.5 -22L2.5 -22L8.0 -14L3.8 -14L10.2 -7L0 -7Z"/>'
                f"</g>"
            )
        if lvl == 3:
            # Stage 3: Branching lush emerald canopy tree (~48px) + 1 golden firefly
            return (
                f'<g class="{sw_cls}">'
                f'<circle cx="0" cy="-32" r="16" class="halo-3"/>'
                f'<path class="bark" d="M-2.1 0L-1.2 -19L-5.5 -25L-4.3 -26L-0.9 -21L0.9 -21L4.5 -27L5.6 -26L1.2 -19L2.1 0Z"/>'
                f'<ellipse cx="-4.5" cy="-29" rx="9.5" ry="7.8" class="l3-d"/>'
                f'<ellipse cx="4.8" cy="-30" rx="9.0" ry="7.4" class="l3-m"/>'
                f'<ellipse cx="0" cy="-37" rx="10.2" ry="8.4" class="l3-m"/>'
                f'<ellipse cx="2.5" cy="-40" rx="6.2" ry="4.6" class="l3-h"/>'
                f'<circle cx="9.5" cy="-42" r="1.7" class="ff ff1"/>'
                f"</g>"
            )
        # Stage 4: Ancient Radiant World-Tree (~64px) + halo + 3 golden fireflies
        return (
            f'<g class="{sw_cls}">'
            f'<circle cx="0" cy="-43" r="24" class="halo-4"/>'
            f'<path class="bark" d="M-3.2 0C-2.1 -8 -1.6 -17 -1.5 -25L-8.5 -34L-7.0 -35.5L-1.1 -28L1.1 -28L7.2 -36L8.7 -34.5L1.5 -25C1.6 -17 2.1 -8 3.2 0Z"/>'
            f'<path class="bark-hi" d="M0.3 0C0.6 -8 0.9 -17 1.0 -25L7.2 -35.5L8.2 -34.6L1.4 -24.5C1.5 -16.5 1.9 -8 2.6 0Z"/>'
            f'<ellipse cx="-8.5" cy="-38" rx="11.5" ry="8.5" class="l4-d"/>'
            f'<ellipse cx="8.5" cy="-39" rx="11.2" ry="8.4" class="l4-m"/>'
            f'<ellipse cx="0" cy="-46" rx="14.5" ry="11.0" class="l4-m"/>'
            f'<ellipse cx="3.2" cy="-51" rx="9.6" ry="6.8" class="l4-h"/>'
            f'<ellipse cx="4.5" cy="-54" rx="5.2" ry="3.4" class="l4-c"/>'
            f'<circle cx="-13" cy="-51" r="1.9" class="ff ff0"/>'
            f'<circle cx="14" cy="-55" r="2.1" class="ff ff1"/>'
            f'<circle cx="2" cy="-63" r="1.6" class="ff ff2"/>'
            f"</g>"
        )

    b = [
        f'<rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="10" class="f-card"/>',
        # Hallmark Floor #9 & #10 compliant header: sentence case, untracked, no decorative dot or middle dots
        f'<text x="28" y="31" class="f-head">Contribution forest</text>',
        f'<text x="972" y="31" text-anchor="end" class="f-stat">{esc(total_str)} contributions across {active_days} active days</text>',
        f'<line x1="24" y1="45" x2="976" y2="45" class="f-rule"/>',
        # Clipped woodland sanctuary
        f'<g clip-path="url(#fclip-{mode})">',
        f'<rect x="24" y="54" width="952" height="230" fill="url(#fsky-{mode})"/>',
        f'<rect x="24" y="54" width="952" height="230" fill="url(#fmist-{mode})"/>',
        f'<rect x="24" y="54" width="952" height="230" fill="url(#fgold-{mode})"/>',
    ]

    # Paint 7 rolling woodland ridges + planted trees strictly back-to-front (d=0..6)
    step_x = 908.0 / max(1, num_weeks - 1)
    for d_idx in range(7):
        xs = list(range(24, 977, 24))
        if xs[-1] != 976:
            xs.append(976)
        top_pts = [f"{xv} {ridge_y(d_idx, xv):.1f}" for xv in xs]
        ridge_poly = f"M24 284 L" + " L".join(top_pts) + " L976 284 Z"
        ridge_line = "M" + " L".join(top_pts)
        b.append(f'<path class="r{d_idx}" d="{ridge_poly}"/>')
        b.append(f'<path class="r-edge" d="{ridge_line}"/>')

        depth_s = 0.76 + 0.044 * d_idx
        depth_op = 0.84 + 0.026 * d_idx
        row_items = [f'<g opacity="{depth_op:.2f}">']
        for w_idx, wk in enumerate(weeks):
            lvl = max(0, min(4, int(wk["levels"][d_idx])))
            jx = ((w_idx * 11 + d_idx * 17) % 9 - 4) * 0.85
            tx = 46.0 + w_idx * step_x + jx
            ty = ridge_y(d_idx, tx) + 2.0
            if lvl == 0:
                row_items.append(f'<ellipse cx="{tx:.1f}" cy="{ty:.1f}" rx="1.5" ry="0.7" class="seed"/>')
            else:
                sw_cls = f"sw{(w_idx + d_idx) % 4}"
                row_items.append(f'<g transform="translate({tx:.1f},{ty:.1f}) scale({depth_s:.2f})">{render_tree(lvl, sw_cls)}</g>')
        row_items.append("</g>")
        b.append("".join(row_items))

    b.append("</g>")
    b.append('<rect x="24" y="54" width="952" height="230" rx="7" fill="none" class="f-rule"/>')

    # Sentence-case month timeline below the forest frame
    month_abbr = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    last_m = None
    last_mx = -100.0
    for w_idx, wk in enumerate(weeks):
        dt = datetime.date.fromisoformat(wk["start"])
        if dt.month != last_m:
            mx = 46.0 + w_idx * step_x
            if mx - last_mx >= 48:
                b.append(f'<text x="{mx:.1f}" y="302" text-anchor="middle" class="f-meta">{month_abbr[dt.month - 1]}</text>')
                last_mx = mx
            last_m = dt.month

    # Bottom caption & 5-stage botanical legend (sentence case, untracked)
    b.append('<text x="28" y="325" class="f-meta">Each active day grows one tree, scaled by daily commit intensity</text>')
    legend_items = [
        ("Dormant", "seed", 600),
        ("Sprout", "l1-l", 676),
        ("Conifer", "l2-l", 746),
        ("Canopy", "l3-m", 818),
        ("Ancient", "l4-h", 892),
    ]
    for lbl, cls_name, lx in legend_items:
        b.append(f'<rect x="{lx}" y="316" width="10" height="10" rx="2.5" class="{cls_name}"/>')
        b.append(f'<text x="{lx + 15}" y="325" class="f-leg">{lbl}</text>')

    return svg_wrap(
        w,
        h,
        css,
        defs,
        "".join(b),
        f"Contribution forest for N-AVTEJ: {total_str} contributions growing {active_days} trees across 53 weeks",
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
    parser.add_argument(
        "--simulate-state",
        choices=["auto", "thriving", "at_risk", "dead"],
        default="auto",
        help="Override streak life state for QA preview testing",
    )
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
        save(out_dir, f"stats/fire-streak-{mode}.svg", build_fire_streak(mode, contrib_data, args.simulate_state))
        save(out_dir, f"stats/fire-contributions-{mode}.svg", build_fire_contributions(mode, contrib_data))
        save(out_dir, f"footer/footer-{mode}.svg", build_footer(mode))
        count += 7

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
