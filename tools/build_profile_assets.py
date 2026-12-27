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
PORTFOLIO_DATA_PATH = os.path.join(ROOT, "portfolio", "public", "contributions.json")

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

    def fmt_full(iso_s):
        if not iso_s:
            return ""
        dt = datetime.date.fromisoformat(iso_s)
        return dt.strftime("%b %d, %Y").replace(" 0", " ")

    return {
        "total_all_time": "1,956",
        "total_range": "Nov 21, 2024 - Present",
        "current_streak": str(current),
        "current_range": f"{fmt_short(c_start)} - {fmt_short(c_end)}" if current > 0 else "Active",
        "current_start_iso": c_start,
        "current_start_label": fmt_full(c_start) if current > 0 else "Not active",
        "current_end_iso": c_end,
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


def count_to_fire_level(count):
    """Deterministic 5-tier volcanic fire intensity from exact daily contribution count."""
    if count <= 0:
        return 0
    if count <= 3:
        return 1
    if count <= 12:
        return 2
    if count <= 29:
        return 3
    return 4


def parse_contributions_html(html):
    tooltip_counts = {}
    for cid, body in re.findall(r'<tool-tip[^>]*\bfor="([^"]+)"[^>]*>([\s\S]*?)</tool-tip>', html):
        clean_body = re.sub(r"<[^>]+>", " ", body)
        clean_body = re.sub(r"\s+", " ", clean_body).strip()
        cm = re.search(r"(\d+)\s+contribution", clean_body, re.IGNORECASE)
        if cm:
            tooltip_counts[cid] = int(cm.group(1))
        elif "no contribution" in clean_body.lower():
            tooltip_counts[cid] = 0

    has_exact_counts = len(tooltip_counts) > 100
    fallback_counts = {0: 0, 1: 2, 2: 8, 3: 18, 4: 35}

    days_map = {}
    for tag in re.findall(r"<td\b[^>]*>", html):
        dm = re.search(r'data-date="(\d{4}-\d{2}-\d{2})"', tag)
        lm = re.search(r'data-level="(\d)"', tag)
        if dm and lm:
            d_iso = dm.group(1)
            gh_lvl = int(lm.group(1))
            im = re.search(r'\bid="([^"]+)"', tag)
            cid = im.group(1) if im else ""
            if has_exact_counts and cid in tooltip_counts:
                cnt = tooltip_counts[cid]
                lvl = count_to_fire_level(cnt)
            else:
                cnt = fallback_counts.get(gh_lvl, 0)
                lvl = gh_lvl
            days_map[d_iso] = (lvl, cnt)

    if len(days_map) < 350:
        raise ValueError(f"Expected >= 350 contribution days, parsed {len(days_map)}")

    total_m = re.search(r"([\d,]+)\s+contributions\s+in\s+the\s+last\s+year", html)
    total_str = total_m.group(1) if total_m else "1,929"

    sorted_days_full = sorted(days_map.items())
    sorted_days = [(d_str, pair[0]) for d_str, pair in sorted_days_full]

    weeks_dict = {}
    for d_str, (lvl, cnt) in sorted_days_full:
        dt = datetime.date.fromisoformat(d_str)
        dow = (dt.weekday() + 1) % 7  # Sun=0..Sat=6
        sun = dt - datetime.timedelta(days=dow)
        sun_iso = sun.isoformat()
        if sun_iso not in weeks_dict:
            weeks_dict[sun_iso] = {
                "dates": [""] * 7,
                "counts": [0] * 7,
                "levels": [0] * 7,
            }
        weeks_dict[sun_iso]["dates"][dow] = d_str
        weeks_dict[sun_iso]["counts"][dow] = cnt
        weeks_dict[sun_iso]["levels"][dow] = lvl

    ordered_weeks = [
        {
            "start": k,
            "dates": weeks_dict[k]["dates"],
            "counts": weeks_dict[k]["counts"],
            "levels": weeks_dict[k]["levels"],
        }
        for k in sorted(weeks_dict.keys())
    ]
    active_days = sum(1 for _, (lvl, _) in sorted_days_full if lvl > 0)
    today_iso = sorted_days_full[-1][0] if sorted_days_full else datetime.date.today().isoformat()
    today_level = sorted_days_full[-1][1][0] if sorted_days_full else 0
    today_count = sorted_days_full[-1][1][1] if sorted_days_full else 0
    max_daily_count = max((cnt for _, (_, cnt) in sorted_days_full), default=0)

    # Aggregate last 12 calendar months for upper-right mini velocity histogram
    month_abbr = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"]
    month_buckets = {}
    month_order = []
    for d_str, (lvl, cnt) in sorted_days_full:
        ym = d_str[:7]
        if ym not in month_buckets:
            month_buckets[ym] = 0
            month_order.append(ym)
        month_buckets[ym] += cnt if has_exact_counts else lvl
    monthly_sums = [
        {"ym": ym, "label": month_abbr[int(ym[5:7]) - 1], "sum": month_buckets[ym]}
        for ym in month_order[-12:]
    ]

    cal_streak = compute_calendar_streak(sorted_days)
    live_streak = fetch_live_streak("N-AVTEJ", cal_streak)
    cal_cur = int(re.sub(r"\D", "", str(cal_streak.get("current_streak", "0"))) or 0)
    live_cur = int(re.sub(r"\D", "", str(live_streak.get("current_streak", "0"))) or 0)
    if cal_cur >= live_cur:
        live_streak["current_streak"] = str(cal_cur)
        live_streak["current_range"] = cal_streak["current_range"]
    live_streak["current_start_iso"] = cal_streak.get("current_start_iso", "")
    live_streak["current_start_label"] = cal_streak.get("current_start_label", "")
    live_streak["current_end_iso"] = cal_streak.get("current_end_iso", "")

    return {
        "username": "N-AVTEJ",
        "fetched_at": datetime.date.today().isoformat(),
        "total_contributions": total_str,
        "active_days": active_days,
        "today_iso": today_iso,
        "today_level": today_level,
        "today_count": today_count,
        "max_daily_count": max_daily_count,
        "streak_start_date": cal_streak.get("current_start_iso", ""),
        "streak_start_label": cal_streak.get("current_start_label", ""),
        "monthly_sums": monthly_sums,
        "peak_streak": int(live_streak.get("longest_streak", 32) or 32),
        "streak": live_streak,
        "weeks": ordered_weeks,
    }


def _sync_portfolio_json(data):
    try:
        os.makedirs(os.path.dirname(PORTFOLIO_DATA_PATH), exist_ok=True)
        with open(PORTFOLIO_DATA_PATH, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
    except OSError:
        pass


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
        _sync_portfolio_json(data)
        return data
    except Exception as exc:
        if force_live and not os.path.isfile(CACHE_PATH):
            raise RuntimeError(f"Live contribution fetch failed and no cache exists: {exc}") from exc
        if os.path.isfile(CACHE_PATH):
            with open(CACHE_PATH, "r", encoding="utf-8") as f:
                cached = json.load(f)
            _sync_portfolio_json(cached)
            return cached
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
# 7. 3D ARCHITECTURAL CONTRIBUTION SCULPTURE (1020 x 340, 3:1)
# ---------------------------------------------------------------------------
def build_architectural_contributions(mode, contrib_data):
    w, h = 1020, 340
    weeks = contrib_data["weeks"]
    num_weeks = len(weeks)
    total_str = contrib_data.get("total_contributions", "1,935")
    active_days = contrib_data.get("active_days", 150)
    st = contrib_data.get("streak") or {}
    cur_num = int(re.sub(r"\D", "", str(st.get("current_streak", "0"))) or 0)
    longest_num = int(re.sub(r"\D", "", str(st.get("longest_streak", contrib_data.get("peak_streak", 0)))) or 0)

    # Extract exact dates, counts, and levels (preserving verified daily data; empty string = future slot)
    lvl_grid = [[0] * 7 for _ in range(num_weeks)]
    cnt_grid = [[0] * 7 for _ in range(num_weeks)]
    date_grid = [[""] * 7 for _ in range(num_weeks)]
    valid_grid = [[False] * 7 for _ in range(num_weeks)]
    first_date = ""
    last_date = ""
    for wi, wk in enumerate(weeks):
        dates_arr = wk.get("dates")
        counts_arr = wk.get("counts") or [0] * 7
        levels_arr = wk.get("levels") or [0] * 7
        for di in range(7):
            lv = max(0, min(4, int(levels_arr[di])))
            lvl_grid[wi][di] = lv
            cnt_grid[wi][di] = int(counts_arr[di]) if di < len(counts_arr) else 0
            if dates_arr is not None:
                d_iso = dates_arr[di] if di < len(dates_arr) else ""
            else:
                d_iso = (datetime.date.fromisoformat(wk["start"]) + datetime.timedelta(days=di)).isoformat()
            if d_iso:
                valid_grid[wi][di] = True
                date_grid[wi][di] = d_iso
                if not first_date or d_iso < first_date:
                    first_date = d_iso
                if not last_date or d_iso > last_date:
                    last_date = d_iso

    def fmt_date_human(iso_s):
        if not iso_s:
            return ""
        dt = datetime.date.fromisoformat(iso_s)
        return dt.strftime("%b %d, %Y").replace(" 0", " ")

    period_label = f"{fmt_date_human(first_date)} to {fmt_date_human(last_date)}  /  {num_weeks} weeks"

    # Outer architectural card tokens adapt cleanly to GitHub Dark & Light themes,
    # while the recessed CNC dark-graphite plinth preserves authentic dark-surface materials in both.
    if mode == "dark":
        card_bg = "#0C0D10"
        card_border = "#232730"
        rule_c = "#1D2129"
        ink = "#F2F4F8"
        ink_sub = "#98A1AF"
        muted = "#7A8392"
        stat_bg = "#13161C"
        stat_border = "#242934"
        stat_sep = "#232833"
        accent_val = "#F59E0B"
        plinth_rim = "#2A303B"
    else:
        card_bg = "#F6F7F9"
        card_border = "#D5DBE3"
        rule_c = "#E1E5EC"
        ink = "#12151B"
        ink_sub = "#4D5664"
        muted = "#5F6877"
        stat_bg = "#ECEFF4"
        stat_border = "#D4DAE3"
        stat_sep = "#D0D7E0"
        accent_val = "#C46308"
        plinth_rim = "#BFC7D4"

    css = f"""
    :root {{
      --a-bg: {card_bg};
      --a-border: {card_border};
      --a-rule: {rule_c};
      --a-ink: {ink};
      --a-sub: {ink_sub};
      --a-muted: {muted};
      --a-stat-bg: {stat_bg};
      --a-stat-b: {stat_border};
      --a-stat-sep: {stat_sep};
      --a-accent: {accent_val};
      --font-sans: 'Segoe UI', system-ui, -apple-system, Helvetica, Arial, sans-serif;
    }}
    .ac-card {{ fill: var(--a-bg); stroke: var(--a-border); stroke-width: 1; }}
    .ac-rule {{ stroke: var(--a-rule); stroke-width: 1; }}
    .ac-title {{ font-family: var(--font-sans); font-size: 15.5px; font-weight: 600; fill: var(--a-ink); }}
    .ac-sub {{ font-family: var(--font-sans); font-size: 11px; font-weight: 400; fill: var(--a-sub); font-variant-numeric: tabular-nums; }}
    .ac-stat-box {{ fill: var(--a-stat-bg); stroke: var(--a-stat-b); stroke-width: 1; }}
    .ac-stat-sep {{ stroke: var(--a-stat-sep); stroke-width: 1; }}
    .ac-s-lbl {{ font-family: var(--font-sans); font-size: 9px; font-weight: 600; fill: var(--a-muted); letter-spacing: 0.75px; }}
    .ac-s-val {{ font-family: var(--font-sans); font-size: 14px; font-weight: 700; fill: var(--a-ink); font-variant-numeric: tabular-nums; }}
    .ac-s-hi {{ fill: var(--a-accent); }}
    .ac-axis {{ font-family: var(--font-sans); font-size: 10px; font-weight: 500; fill: #848E9C; letter-spacing: 0.4px; }}
    .ac-month {{ font-family: var(--font-sans); font-size: 10.8px; font-weight: 600; fill: #B5BDC9; letter-spacing: 0.35px; }}
    .ac-foot {{ font-family: var(--font-sans); font-size: 10.5px; font-weight: 400; fill: var(--a-muted); }}
    .ac-leg {{ font-family: var(--font-sans); font-size: 10.5px; font-weight: 500; fill: var(--a-sub); }}
    .ac-tray-rim {{ fill: none; stroke: {plinth_rim}; stroke-width: 1.1; }}
    """

    defs = f"""
    <linearGradient id="ac-tray-{mode}" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#14171D"/>
      <stop offset="50%" stop-color="#101217"/>
      <stop offset="100%" stop-color="#0B0C10"/>
    </linearGradient>
    <radialGradient id="ac-key-{mode}" cx="0.22" cy="0.12" r="0.72">
      <stop offset="0%" stop-color="#FFFFFF" stop-opacity="0.06"/>
      <stop offset="55%" stop-color="#C8D2E2" stop-opacity="0.015"/>
      <stop offset="100%" stop-color="#000000" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="ac-bevel-{mode}" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#222731"/>
      <stop offset="45%" stop-color="#15181F"/>
      <stop offset="100%" stop-color="#0B0D11"/>
    </linearGradient>
    <linearGradient id="ac-l1-top-{mode}" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#333944"/>
      <stop offset="100%" stop-color="#232730"/>
    </linearGradient>
    <linearGradient id="ac-l1-front-{mode}" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#22262F"/>
      <stop offset="100%" stop-color="#14171D"/>
    </linearGradient>
    <linearGradient id="ac-l2-top-{mode}" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#CF8320"/>
      <stop offset="100%" stop-color="#A6600E"/>
    </linearGradient>
    <linearGradient id="ac-l2-front-{mode}" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#96540B"/>
      <stop offset="100%" stop-color="#572F05"/>
    </linearGradient>
    <linearGradient id="ac-l3-top-{mode}" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#F08620"/>
      <stop offset="100%" stop-color="#C9600A"/>
    </linearGradient>
    <linearGradient id="ac-l3-front-{mode}" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#B85508"/>
      <stop offset="100%" stop-color="#6B2F04"/>
    </linearGradient>
    <linearGradient id="ac-l4-top-{mode}" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#FFC74A"/>
      <stop offset="55%" stop-color="#F8A118"/>
      <stop offset="100%" stop-color="#DF7C0B"/>
    </linearGradient>
    <linearGradient id="ac-l4-front-{mode}" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#DC7A0C"/>
      <stop offset="100%" stop-color="#803E04"/>
    </linearGradient>
    <clipPath id="ac-clip-{mode}">
      <rect x="18" y="60" width="984" height="242" rx="8"/>
    </clipPath>
    """

    # Consistent architectural 3/4 perspective projection (53 columns x 7 rows)
    # Camera positioned slightly right-front elevated so every tile reveals top cap, front wall, and shaded right wall.
    def project(u, v):
        nv = v / 7.0
        x_left = 92.0 - 40.0 * nv
        x_right = 990.0 - 22.0 * nv
        px = x_left + (u / max(1, num_weeks)) * (x_right - x_left)
        py = 104.0 + 162.0 * nv
        return px, py

    def rounded_quad(pts, frac=0.20):
        """Convert 4 quad vertices into a smooth slightly-rounded rectangular SVG path."""
        segs = []
        for idx in range(4):
            p_prev = pts[(idx - 1) % 4]
            p_curr = pts[idx]
            p_next = pts[(idx + 1) % 4]
            ax = p_curr[0] + (p_prev[0] - p_curr[0]) * frac
            ay = p_curr[1] + (p_prev[1] - p_curr[1]) * frac
            bx = p_curr[0] + (p_next[0] - p_curr[0]) * frac
            by = p_curr[1] + (p_next[1] - p_curr[1]) * frac
            if idx == 0:
                segs.append(f"M{ax:.1f} {ay:.1f}")
            else:
                segs.append(f"L{ax:.1f} {ay:.1f}")
            segs.append(f"Q{p_curr[0]:.1f} {p_curr[1]:.1f} {bx:.1f} {by:.1f}")
        segs.append("Z")
        return "".join(segs)

    def tile_height(lv, cnt):
        if lv <= 0:
            return 0.0
        if lv == 1:
            return 4.6 + min(3, max(1, cnt)) * 0.75
        if lv == 2:
            t = min(1.0, max(0.0, (cnt - 4) / 8.0))
            return 10.5 + t * 5.0
        if lv == 3:
            t = min(1.0, max(0.0, (cnt - 13) / 16.0))
            return 18.5 + t * 7.5
        t = min(1.0, max(0.0, (cnt - 30) / 45.0))
        return 29.0 + t * 11.5

    mat_specs = {
        1: (f"url(#ac-l1-top-{mode})", f"url(#ac-l1-front-{mode})", "#12151B", "#404754"),
        2: (f"url(#ac-l2-top-{mode})", f"url(#ac-l2-front-{mode})", "#4D2904", "#E29D42"),
        3: (f"url(#ac-l3-top-{mode})", f"url(#ac-l3-front-{mode})", "#5C2703", "#F7A854"),
        4: (f"url(#ac-l4-top-{mode})", f"url(#ac-l4-front-{mode})", "#703604", "#FFE394"),
    }

    level_names = ["Flat", "Charcoal", "Amber", "Orange", "Golden-Orange"]
    weekday_names = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]
    weekday_short = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]
    month_short = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

    b = [
        f'<rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="10" class="ac-card"/>',
        # Minimal Statistics Header (above grid)
        '<text x="22" y="25" class="ac-title">Contribution Architecture</text>',
        f'<text x="22" y="42" class="ac-sub">{esc(period_label)}</text>',
        # Right Smoked-Glass 4-Metric Header Bar
        '<rect x="536" y="10" width="466" height="38" rx="7" class="ac-stat-box"/>',
        '<text x="554" y="23" class="ac-s-lbl">TOTAL (365D)</text>',
        f'<text x="554" y="39" class="ac-s-val">{esc(total_str)}</text>',
        '<line x1="654" y1="17" x2="654" y2="41" class="ac-stat-sep"/>',
        '<text x="670" y="23" class="ac-s-lbl">ACTIVE DAYS</text>',
        f'<text x="670" y="39" class="ac-s-val">{active_days}</text>',
        '<line x1="766" y1="17" x2="766" y2="41" class="ac-stat-sep"/>',
        '<text x="782" y="23" class="ac-s-lbl">CURRENT STREAK</text>',
        f'<text x="782" y="39" class="ac-s-val ac-s-hi">{cur_num} days</text>',
        '<line x1="890" y1="17" x2="890" y2="41" class="ac-stat-sep"/>',
        '<text x="906" y="23" class="ac-s-lbl">LONGEST</text>',
        f'<text x="906" y="39" class="ac-s-val">{longest_num} days</text>',
        '<line x1="18" y1="54" x2="1002" y2="54" class="ac-rule"/>',
        # Main 3D Architectural Plinth Container (occupies majority of 3:1 canvas)
        f'<g clip-path="url(#ac-clip-{mode})">',
        f'<rect x="18" y="60" width="984" height="242" fill="url(#ac-tray-{mode})"/>',
        f'<rect x="18" y="60" width="984" height="242" fill="url(#ac-key-{mode})"/>',
    ]

    # Monolithic Recessed Deck Slab + Front Metallic Bevel
    d00 = project(-0.4, -0.25)
    d10 = project(num_weeks + 0.4, -0.25)
    d11 = project(num_weeks + 0.4, 7.25)
    d01 = project(-0.4, 7.25)
    b.append(
        f'<path d="{rounded_quad([d00, d10, d11, d01], 0.025)}" '
        f'fill="#12151B" stroke="#242934" stroke-width="1"/>'
    )
    # Front slab thickness bevel (3D plinth elevation)
    b.append(
        f'<path d="M{d01[0]:.1f} {d01[1]:.1f}L{d11[0]:.1f} {d11[1]:.1f}'
        f'L{d11[0]:.1f} {d11[1]+9.0:.1f}L{d01[0]:.1f} {d01[1]+9.0:.1f}Z" '
        f'fill="url(#ac-bevel-{mode})" stroke="#1E232C" stroke-width="0.7"/>'
    )
    b.append(
        f'<path d="M{d11[0]:.1f} {d11[1]:.1f}L{d10[0]:.1f} {d10[1]:.1f}'
        f'L{d10[0]:.1f} {d10[1]+9.0:.1f}L{d11[0]:.1f} {d11[1]+9.0:.1f}Z" '
        f'fill="#0B0D11" stroke="#1A1E26" stroke-width="0.6"/>'
    )

    # Pass 1: Recessed dark AO sockets + directional cast shadows on plinth bed
    sockets = []
    shadows = []
    for di in range(7):
        for wi in range(num_weeks):
            p00 = project(wi + 0.11, di + 0.12)
            p10 = project(wi + 0.89, di + 0.12)
            p11 = project(wi + 0.89, di + 0.88)
            p01 = project(wi + 0.11, di + 0.88)
            if not valid_grid[wi][di]:
                sockets.append(
                    f'<path d="{rounded_quad([p00, p10, p11, p01], 0.22)}" fill="#0D0F13" opacity="0.55"/>'
                )
                continue
            lv = lvl_grid[wi][di]
            cnt = cnt_grid[wi][di]
            if lv == 0:
                d_iso = date_grid[wi][di]
                tip = f"{d_iso} ({weekday_names[di]}) | 0 contributions | Level 0 (Flat)"
                sockets.append(
                    f'<path d="{rounded_quad([p00, p10, p11, p01], 0.22)}" '
                    f'fill="#161920" stroke="#21252E" stroke-width="0.55">'
                    f"<title>{esc(tip)}</title></path>"
                )
            else:
                # Grounded recessed AO socket under extruded prism
                sockets.append(
                    f'<path d="{rounded_quad([p00, p10, p11, p01], 0.22)}" fill="#08090C"/>'
                )
                eh = tile_height(lv, cnt)
                sx = eh * 0.22
                sy = eh * 0.13
                s_pts = [(pt[0] + sx, pt[1] + sy) for pt in (p00, p10, p11, p01)]
                shadows.append(f'<path d="{rounded_quad(s_pts, 0.20)}" fill="#000000" opacity="0.40"/>')

    b.append("".join(sockets))
    if shadows:
        b.append("".join(shadows))

    # Pass 2: 3D Extruded Rounded Architectural Prisms in exact painter's order (di=0..6, wi=0..num_weeks-1)
    prisms = []
    for di in range(7):
        for wi in range(num_weeks):
            if not valid_grid[wi][di]:
                continue
            lv = lvl_grid[wi][di]
            if lv == 0:
                continue
            cnt = cnt_grid[wi][di]
            d_iso = date_grid[wi][di]
            eh = tile_height(lv, cnt)
            top_fill, front_fill, side_fill, rim_stroke = mat_specs[lv]

            p00 = project(wi + 0.11, di + 0.12)
            p10 = project(wi + 0.89, di + 0.12)
            p11 = project(wi + 0.89, di + 0.88)
            p01 = project(wi + 0.11, di + 0.88)

            t00 = (p00[0], p00[1] - eh)
            t10 = (p10[0], p10[1] - eh)
            t11 = (p11[0], p11[1] - eh)
            t01 = (p01[0], p01[1] - eh)

            # Side wall (right face, shaded away from top-left directional light)
            side_d = (
                f"M{p11[0]:.1f} {p11[1]:.1f}L{p10[0]:.1f} {p10[1]:.1f}"
                f"L{t10[0]:.1f} {t10[1]:.1f}L{t11[0]:.1f} {t11[1]:.1f}Z"
            )
            # Front wall (slightly rounded bottom transition + AO vertical shading)
            front_d = (
                f"M{p01[0]:.1f} {p01[1]:.1f}L{p11[0]:.1f} {p11[1]:.1f}"
                f"L{t11[0]:.1f} {t11[1]:.1f}L{t01[0]:.1f} {t01[1]:.1f}Z"
            )
            top_d = rounded_quad([t00, t10, t11, t01], 0.22)
            # Subtle top-left directional specular bevel highlight
            spec_d = f"M{t01[0]+1.8:.1f} {t01[1]-1.2:.1f}L{t00[0]+1.8:.1f} {t00[1]+1.2:.1f}L{t10[0]-1.8:.1f} {t10[1]+1.2:.1f}"

            tip = f"{d_iso} ({weekday_names[di]}) | {cnt} contributions | Level {lv} ({level_names[lv]})"
            prisms.append(
                f"<g><title>{esc(tip)}</title>"
                f'<path d="{side_d}" fill="{side_fill}"/>'
                f'<path d="{front_d}" fill="{front_fill}"/>'
                f'<path d="{top_d}" fill="{top_fill}" stroke="{rim_stroke}" stroke-width="0.55"/>'
                f'<path d="{spec_d}" fill="none" stroke="{rim_stroke}" stroke-width="0.65" opacity="0.58"/>'
                f"</g>"
            )
    b.append("".join(prisms))

    # Subtle Weekday Labels (aligned along left plinth margin)
    for di in (0, 2, 4, 6):
        lx, ly = project(0.0, di + 0.55)
        b.append(f'<text x="{lx - 13.0:.1f}" y="{ly + 3.0:.1f}" text-anchor="end" class="ac-axis">{weekday_short[di]}</text>')

    # Clearly Readable Month Labels (along front architectural plinth deck)
    last_m = None
    last_mx = -999.0
    for wi, wk in enumerate(weeks):
        dt = datetime.date.fromisoformat(wk["start"])
        if wi == 0 and num_weeks > 1:
            next_dt = datetime.date.fromisoformat(weeks[1]["start"])
            if next_dt.month != dt.month:
                continue
        if dt.month != last_m:
            mx, _ = project(wi + 0.5, 7.0)
            if mx - last_mx >= 44.0:
                b.append(f'<text x="{mx:.1f}" y="294" text-anchor="middle" class="ac-month">{month_short[dt.month - 1]}</text>')
                last_mx = mx
            last_m = dt.month

    b.append("</g>")
    b.append('<rect x="18" y="60" width="984" height="242" rx="8" class="ac-tray-rim"/>')

    # Bottom Intensity Legend & Metadata Bar
    b.append(
        '<text x="22" y="325" class="ac-foot">'
        "53 x 7 calendar grid  /  Tile extrusion height mapped from verified daily commits"
        "</text>"
    )

    legend_items = [
        ("Level 0 Flat", "#161920", "#2E3440", 490),
        ("Level 1 Charcoal", "#2A2F38", "#48505F", 584),
        ("Level 2 Amber", "#BA6F14", "#DF983B", 698),
        ("Level 3 Orange", "#DF7212", "#F5A049", 802),
        ("Level 4 Golden", "#F9A91D", "#FFE08C", 906),
    ]
    for lbl, fill_c, rim_c, lx in legend_items:
        b.append(
            f'<rect x="{lx}" y="315" width="12" height="12" rx="2.8" '
            f'fill="{fill_c}" stroke="{rim_c}" stroke-width="0.9"/>'
        )
        b.append(f'<text x="{lx + 17}" y="325" class="ac-leg">{lbl}</text>')

    return svg_wrap(
        w,
        h,
        css,
        defs,
        "".join(b),
        f"365-Day 3D Architectural Contribution Visualization for N-AVTEJ: {total_str} contributions, {active_days} active days, {cur_num} day current streak, {longest_num} day longest streak",
    )


# Backward-compatible alias
build_fire_contributions = build_architectural_contributions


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
        arch_svg = build_architectural_contributions(mode, contrib_data)
        save(out_dir, f"stats/contributions-3d-{mode}.svg", arch_svg)
        save(out_dir, f"stats/fire-contributions-{mode}.svg", arch_svg)
        save(out_dir, f"footer/footer-{mode}.svg", build_footer(mode))
        count += 8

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
