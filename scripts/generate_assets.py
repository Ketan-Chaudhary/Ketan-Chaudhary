#!/usr/bin/env python3
"""Generate dark & light bespoke SVGs for Ketan Chaudhary's GitHub profile README.

Zero external dependencies (Python 3.11+ stdlib only).
Usage:
    python3 scripts/generate_assets.py --fetch   # Fetch live GitHub metrics & render SVGs
    python3 scripts/generate_assets.py           # Render SVGs from cached data/metrics.json
"""

from __future__ import annotations

import argparse
import html
import json
import os
import subprocess
import sys
import urllib.error
import urllib.request
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT / "assets"
DATA_PATH = ROOT / "data" / "metrics.json"
USERNAME = "Ketan-Chaudhary"

FONT_SANS = "-apple-system, BlinkMacSystemFont, 'Segoe UI', 'Helvetica Neue', Arial, sans-serif"
FONT_MONO = "ui-monospace, 'SFMono-Regular', 'JetBrains Mono', 'Fira Code', Menlo, Consolas, monospace"

THEMES: dict[str, dict[str, str]] = {
    "dark": {
        "bg": "#0d1117",
        "surface": "#11161d",
        "surface_alt": "#161b22",
        "inset": "#0a0e14",
        "border": "#262c36",
        "border_subtle": "#1d222b",
        "border_strong": "#3a424e",
        "grid_dot": "#262e3a",
        "ink": "#f0f6fc",
        "ink_secondary": "#9aa3ae",
        "ink_muted": "#6e7781",
        "accent": "#f59e0b",
        "accent_soft": "#2d210d",
        "accent_border": "#6b4710",
        "accent_text": "#fbbf24",
        "cyan": "#38bdf8",
        "cyan_soft": "#0c2233",
        "cyan_border": "#1b4d6e",
        "emerald": "#34d399",
        "emerald_soft": "#0c261d",
        "bar_muted": "#303a48",
        "bar_zero": "#21262d",
        "bar_top": "#f59e0b",
        "vpc_fill": "#0d141c",
        "vpc_stroke": "#2d3b4e",
        "pill_bg": "#151b23",
        "pill_border": "#262c36",
        "pill_ink": "#c9d1d9",
    },
    "light": {
        "bg": "#ffffff",
        "surface": "#f8fafc",
        "surface_alt": "#f1f5f9",
        "inset": "#f1f5f9",
        "border": "#d8dee4",
        "border_subtle": "#e5e9ee",
        "border_strong": "#afb8c1",
        "grid_dot": "#cfd7e0",
        "ink": "#1f2328",
        "ink_secondary": "#4b5563",
        "ink_muted": "#6e7781",
        "accent": "#d97706",
        "accent_soft": "#fef3c7",
        "accent_border": "#e5b566",
        "accent_text": "#b45309",
        "cyan": "#0284c7",
        "cyan_soft": "#f0f9ff",
        "cyan_border": "#60b9e8",
        "emerald": "#059669",
        "emerald_soft": "#d1fae5",
        "bar_muted": "#cbd5e1",
        "bar_zero": "#e2e8f0",
        "bar_top": "#d97706",
        "vpc_fill": "#f1f5f9",
        "vpc_stroke": "#94a3b8",
        "pill_bg": "#f6f8fa",
        "pill_border": "#d0d7de",
        "pill_ink": "#24292f",
    },
}

LANG_COLORS: dict[str, str] = {
    "Python": "#3b82f6",
    "JavaScript": "#eab308",
    "Java": "#c27848",
    "CSS": "#14b8a6",
    "Go": "#0ea5e9",
    "HCL": "#7c3aed",
    "HTML": "#e3623e",
    "SCSS": "#c6538c",
    "TypeScript": "#2563eb",
    "Shell": "#10b981",
    "Dockerfile": "#64748b",
    "Jupyter Notebook": "#e07a2f",
    "Other": "#6e7781",
}

LANG_DISPLAY_NAMES: dict[str, str] = {
    "Jupyter Notebook": "Jupyter",
}


def esc(value: object) -> str:
    return html.escape(str(value), quote=True)


def get_token() -> str | None:
    for env_key in ("GITHUB_TOKEN", "GH_TOKEN"):
        tok = os.environ.get(env_key)
        if tok:
            return tok.strip()
    try:
        out = subprocess.check_output(
            ["gh", "auth", "token"],
            stderr=subprocess.DEVNULL,
            text=True,
            timeout=5,
        ).strip()
        return out or None
    except Exception:
        return None


def gh_request(url: str, token: str | None, payload: dict[str, Any] | None = None) -> Any:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "ketan-profile-generator/1.0",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    if data is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_metrics() -> dict[str, Any]:
    token = get_token()
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    repos = gh_request(
        f"https://api.github.com/users/{USERNAME}/repos?per_page=100&type=owner&sort=updated",
        token,
    )
    non_forks = [r for r in repos if not r.get("fork")]
    forks = [r for r in repos if r.get("fork")]

    total_stars = sum(int(r.get("stargazers_count", 0)) for r in non_forks)
    total_forks = sum(int(r.get("forks_count", 0)) for r in non_forks)

    # Language bytes across owned non-fork repos (excluding profile repo itself).
    lang_bytes: dict[str, int] = defaultdict(int)
    for repo in non_forks:
        name = repo.get("name", "")
        if name == USERNAME:
            continue
        try:
            langs = gh_request(
                f"https://api.github.com/repos/{USERNAME}/{name}/languages",
                token,
            )
            for lang, count in langs.items():
                lang_bytes[lang] += int(count)
        except Exception:
            continue

    total_bytes = sum(lang_bytes.values()) or 1
    ordered_langs = sorted(lang_bytes.items(), key=lambda kv: -kv[1])
    top_keys = ["Python", "JavaScript", "Java", "CSS", "Go", "HCL"]
    languages: list[dict[str, Any]] = []
    used = 0
    for key in top_keys:
        if key in lang_bytes:
            val = lang_bytes[key]
            used += val
            languages.append(
                {
                    "name": key,
                    "bytes": val,
                    "pct": round(val / total_bytes * 100.0, 1),
                    "color": LANG_COLORS.get(key, LANG_COLORS["Other"]),
                }
            )
    # Include any unexpectedly large extra language ahead of "Other".
    for key, val in ordered_langs:
        if key not in top_keys and len(languages) < 6 and val / total_bytes >= 0.05:
            used += val
            languages.append(
                {
                    "name": key,
                    "bytes": val,
                    "pct": round(val / total_bytes * 100.0, 1),
                    "color": LANG_COLORS.get(key, LANG_COLORS["Other"]),
                }
            )
    languages.sort(key=lambda item: -int(item["bytes"]))
    other_bytes = max(0, total_bytes - used)
    if other_bytes > 0:
        languages.append(
            {
                "name": "Other",
                "bytes": other_bytes,
                "pct": round(other_bytes / total_bytes * 100.0, 1),
                "color": LANG_COLORS["Other"],
            }
        )

    # Contribution stats via GraphQL (falls back gracefully when token lacks read:user).
    contributions_total = 0
    commit_count = 0
    pr_count = 0
    monthly_counts: list[dict[str, Any]] = []
    if token:
        query = """
        query($login: String!) {
          user(login: $login) {
            contributionsCollection {
              totalCommitContributions
              totalPullRequestContributions
              contributionCalendar {
                totalContributions
                weeks {
                  contributionDays {
                    date
                    contributionCount
                  }
                }
              }
            }
          }
        }
        """
        try:
            gql = gh_request(
                "https://api.github.com/graphql",
                token,
                {"query": query, "variables": {"login": USERNAME}},
            )
            cc = gql["data"]["user"]["contributionsCollection"]
            contributions_total = int(cc["contributionCalendar"]["totalContributions"])
            commit_count = int(cc["totalCommitContributions"])
            pr_count = int(cc["totalPullRequestContributions"])

            bucket: dict[str, int] = defaultdict(int)
            for week in cc["contributionCalendar"]["weeks"]:
                for day in week["contributionDays"]:
                    bucket[day["date"][:7]] += int(day["contributionCount"])
            sorted_months = sorted(bucket.keys())[-12:]
            for ym in sorted_months:
                dt = datetime.strptime(ym, "%Y-%m")
                monthly_counts.append(
                    {
                        "ym": ym,
                        "label": dt.strftime("%b").upper()[0],
                        "month": dt.strftime("%b %Y").upper(),
                        "count": bucket[ym],
                    }
                )
        except Exception as exc:
            print(f"[warn] GraphQL contributions fetch failed: {exc}", file=sys.stderr)

    # Preserve cached contribution stats if GraphQL wasn't available in CI.
    cached: dict[str, Any] = {}
    if DATA_PATH.exists():
        try:
            cached = json.loads(DATA_PATH.read_text(encoding="utf-8"))
        except Exception:
            cached = {}

    if not monthly_counts and cached.get("monthly_counts"):
        monthly_counts = cached["monthly_counts"]
        contributions_total = int(cached.get("contributions_total", contributions_total))
        commit_count = int(cached.get("commit_count", commit_count))
        pr_count = int(cached.get("pr_count", pr_count))

    metrics = {
        "username": USERNAME,
        "updated": now_iso,
        "public_repos_owned": len(non_forks),
        "public_repos_forks": len(forks),
        "public_repos_total": len(non_forks) + len(forks),
        "total_stars": total_stars,
        "total_forks": total_forks,
        "contributions_total": contributions_total,
        "commit_count": commit_count,
        "pr_count": pr_count,
        "monthly_counts": monthly_counts,
        "languages": languages,
    }
    return metrics


def approx_text_width(text: str, font_size: float, mono: bool = False) -> float:
    factor = 0.615 if mono else 0.54
    return len(text) * font_size * factor


def svg_wrap(width: int, height: int, body: str, extra_css: str = "") -> str:
    style = f"""
    <style>
      .sans {{ font-family: {FONT_SANS}; }}
      .mono {{ font-family: {FONT_MONO}; }}
      @keyframes pulseDot {{
        0%, 100% {{ opacity: 1; }}
        50% {{ opacity: 0.35; }}
      }}
      @keyframes packetMove {{
        0% {{ opacity: 0; stroke-dashoffset: 36; }}
        10% {{ opacity: 0.9; }}
        85% {{ opacity: 0.9; }}
        100% {{ opacity: 0; stroke-dashoffset: -310; }}
      }}
      @keyframes packetMoveAlt {{
        0% {{ opacity: 0; stroke-dashoffset: 28; }}
        12% {{ opacity: 0.85; }}
        82% {{ opacity: 0.85; }}
        100% {{ opacity: 0; stroke-dashoffset: -170; }}
      }}
      .live-dot {{ animation: pulseDot 2.8s ease-in-out infinite; }}
      .flow-pulse {{ animation: packetMove 3.8s linear infinite; }}
      .flow-pulse-delay {{ animation: packetMoveAlt 3.8s linear infinite 1.9s; }}
      @media (prefers-reduced-motion: reduce) {{
        .live-dot, .flow-pulse, .flow-pulse-delay {{ animation: none; }}
      }}
      {extra_css}
    </style>"""
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" fill="none" role="img">\n'
        f"{style}\n"
        f"{body}\n"
        f"</svg>\n"
    )


def corner_ticks(x: float, y: float, w: float, h: float, color: str, size: float = 7) -> str:
    pts = [
        (x, y, 1, 1),
        (x + w, y, -1, 1),
        (x, y + h, 1, -1),
        (x + w, y + h, -1, -1),
    ]
    lines = []
    for px, py, dx, dy in pts:
        lines.append(
            f'<path d="M {px + dx * size} {py} H {px} V {py + dy * size}" '
            f'stroke="{color}" stroke-width="1.25" stroke-linecap="square" opacity="0.65"/>'
        )
    return "\n  ".join(lines)


def render_hero(theme_name: str, metrics: dict[str, Any]) -> str:
    t = THEMES[theme_name]
    w, h = 880, 260
    glow_opacity = "0.14" if theme_name == "dark" else "0.16"
    cyan_glow = "0.09" if theme_name == "dark" else "0.10"

    # Subtle 7x5 Swiss signal matrix on right side (decorative abstract infra topology)
    grid_x0, grid_y0 = 594, 58
    gx_step, gy_step = 40, 28
    lit_nodes = {
        (0, 3): t["cyan"],
        (1, 2): t["cyan"],
        (2, 2): t["accent"],
        (3, 1): t["accent"],
        (4, 1): t["accent"],
        (5, 0): t["emerald"],
        (6, 0): t["emerald"],
        (5, 2): t["emerald"],
    }
    matrix_dots = []
    for row in range(5):
        for col in range(7):
            cx = grid_x0 + col * gx_step
            cy = grid_y0 + row * gy_step
            if (col, row) in lit_nodes:
                color = lit_nodes[(col, row)]
                matrix_dots.append(
                    f'<circle cx="{cx}" cy="{cy}" r="6.5" fill="{color}" opacity="0.16"/>'
                    f'<circle cx="{cx}" cy="{cy}" r="2.9" fill="{color}"/>'
                )
            else:
                matrix_dots.append(
                    f'<circle cx="{cx}" cy="{cy}" r="1.45" fill="{t["grid_dot"]}" opacity="0.75"/>'
                )

    # Orthogonal connector lines linking the lit diagonal signal path
    trace_path = (
        f"M {grid_x0} {grid_y0 + 3 * gy_step} "
        f"H {grid_x0 + gx_step} V {grid_y0 + 2 * gy_step} "
        f"H {grid_x0 + 2 * gx_step} V {grid_y0 + 1 * gy_step} "
        f"H {grid_x0 + 4 * gx_step} V {grid_y0} "
        f"H {grid_x0 + 6 * gx_step}"
    )
    sub_trace = (
        f"M {grid_x0 + 4 * gx_step} {grid_y0 + 1 * gy_step} "
        f"V {grid_y0 + 3 * gy_step} H {grid_x0 + 5 * gx_step} V {grid_y0 + 2 * gy_step}"
    )

    body = f"""  <defs>
    <radialGradient id="heroAmber-{theme_name}" cx="82%" cy="18%" r="48%">
      <stop offset="0%" stop-color="{t['accent']}" stop-opacity="{glow_opacity}"/>
      <stop offset="100%" stop-color="{t['accent']}" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="heroCyan-{theme_name}" cx="68%" cy="88%" r="44%">
      <stop offset="0%" stop-color="{t['cyan']}" stop-opacity="{cyan_glow}"/>
      <stop offset="100%" stop-color="{t['cyan']}" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="topRule-{theme_name}" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="{t['accent']}" stop-opacity="0.95"/>
      <stop offset="45%" stop-color="{t['cyan']}" stop-opacity="0.5"/>
      <stop offset="100%" stop-color="{t['emerald']}" stop-opacity="0"/>
    </linearGradient>
    <clipPath id="heroClip-{theme_name}">
      <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="12"/>
    </clipPath>
  </defs>

  <g clip-path="url(#heroClip-{theme_name})">
    <rect x="0" y="0" width="{w}" height="{h}" fill="{t['surface']}"/>
    <rect x="0" y="0" width="{w}" height="{h}" fill="url(#heroAmber-{theme_name})"/>
    <rect x="0" y="0" width="{w}" height="{h}" fill="url(#heroCyan-{theme_name})"/>
    <rect x="0" y="216" width="{w}" height="44" fill="{t['inset']}" opacity="0.72"/>
    <rect x="0" y="0" width="380" height="2" fill="url(#topRule-{theme_name})"/>
  </g>
  <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="12" stroke="{t['border']}" stroke-width="1"/>

  <!-- Top chrome header -->
  <line x1="0" y1="36" x2="{w}" y2="36" stroke="{t['border_subtle']}" stroke-width="1"/>
  <circle cx="28" cy="18" r="4" fill="{t['emerald']}" opacity="0.22"/>
  <circle class="live-dot" cx="28" cy="18" r="2.5" fill="{t['emerald']}"/>
  <text x="40" y="21.5" class="mono" font-size="9.5" font-weight="600" letter-spacing="1.1" fill="{t['ink_secondary']}">KETAN-CHAUDHARY / README.MD</text>
  <text x="852" y="21.5" text-anchor="end" class="mono" font-size="9.5" letter-spacing="1.1" fill="{t['ink_muted']}">INDIA · UTC+05:30</text>

  <!-- LEFT: Clean editorial masthead -->
  <rect x="32" y="64" width="122" height="21" rx="5" fill="{t['accent_soft']}" stroke="{t['accent_border']}" stroke-width="0.9"/>
  <text x="93" y="77.8" text-anchor="middle" class="mono" font-size="9.2" font-weight="700" letter-spacing="1.15" fill="{t['accent_text']}">DEVOPS ENGINEER</text>

  <text x="31" y="131" class="sans" font-size="45" font-weight="700" letter-spacing="-1.5" fill="{t['ink']}">Ketan Chaudhary</text>

  <text x="32" y="164" class="sans" font-size="14.5" fill="{t['ink_secondary']}">Building automated cloud infrastructure, reliable delivery</text>
  <text x="32" y="186" class="sans" font-size="14.5" fill="{t['ink_secondary']}">pipelines, and practical tooling for production teams.</text>

  <!-- RIGHT: Minimal abstract signal matrix + compact runtime card -->
  <path d="{trace_path}" stroke="{t['border_strong']}" stroke-width="1.25" stroke-linejoin="round" fill="none" opacity="0.7"/>
  <path d="{sub_trace}" stroke="{t['border_strong']}" stroke-width="1.1" stroke-dasharray="3 3" fill="none" opacity="0.55"/>
  <path class="flow-pulse" d="{trace_path}" stroke="{t['accent']}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" stroke-dasharray="22 360" fill="none" opacity="0"/>
  {"".join(matrix_dots)}

  <!-- Subtle corner ticks framing the right motif -->
  {corner_ticks(572, 46, 282, 160, t['border_strong'], 6)}

  <!-- Minimal floating runtime status chip -->
  <rect x="622" y="138" width="220" height="58" rx="8" fill="{t['bg']}" stroke="{t['border']}" stroke-width="1"/>
  <line x1="622" y1="156" x2="842" y2="156" stroke="{t['border_subtle']}" stroke-width="1"/>
  <circle cx="634" cy="147" r="2.2" fill="{t['ink_muted']}" opacity="0.55"/>
  <circle cx="642" cy="147" r="2.2" fill="{t['ink_muted']}" opacity="0.55"/>
  <circle cx="650" cy="147" r="2.2" fill="{t['emerald']}"/>
  <text x="830" y="150" text-anchor="end" class="mono" font-size="7.8" letter-spacing="0.9" fill="{t['ink_muted']}">RUNTIME</text>
  <text x="634" y="171" class="mono" font-size="9" fill="{t['ink_secondary']}"><tspan fill="{t['accent_text']}" font-weight="600">focus</tspan>   cloud · iac · ci/cd</text>
  <text x="634" y="186" class="mono" font-size="9" fill="{t['ink_secondary']}"><tspan fill="{t['cyan']}" font-weight="600">status</tspan>  <tspan fill="{t['emerald']}">●</tspan> shipping reliable infra</text>

  <!-- Bottom focus rail -->
  <line x1="0" y1="216" x2="{w}" y2="216" stroke="{t['border_subtle']}" stroke-width="1"/>
  <text x="32" y="241" class="mono" font-size="9.5" font-weight="600" letter-spacing="0.85" fill="{t['ink_secondary']}">CLOUD INFRA</text>
  <circle cx="129" cy="237.5" r="1.6" fill="{t['border_strong']}"/>
  <text x="144" y="241" class="mono" font-size="9.5" font-weight="600" letter-spacing="0.85" fill="{t['ink_secondary']}">CI/CD AUTOMATION</text>
  <circle cx="284" cy="237.5" r="1.6" fill="{t['border_strong']}"/>
  <text x="299" y="241" class="mono" font-size="9.5" font-weight="600" letter-spacing="0.85" fill="{t['ink_secondary']}">CONTAINERS &amp; IAC</text>

  <text x="852" y="241" text-anchor="end" class="mono" font-size="9.5" letter-spacing="0.6" fill="{t['ink_muted']}">AT <tspan fill="{t['ink']}" font-weight="700">CEREBRONE.AI</tspan></text>"""
    return svg_wrap(w, h, body)


def render_nav_pill(theme_name: str, kind: str, label: str, width: int) -> str:
    t = THEMES[theme_name]
    h = 34
    icon_color = t["ink_secondary"]
    if kind == "portfolio":
        icon = (
            f'<circle cx="20" cy="17" r="6" stroke="{t["accent"]}" stroke-width="1.4"/>'
            f'<path d="M 14 17 H 26 M 20 11 C 22 13 22 21 20 23 M 20 11 C 18 13 18 21 20 23" '
            f'stroke="{t["accent"]}" stroke-width="1.1"/>'
        )
    elif kind == "linkedin":
        icon = (
            f'<rect x="14" y="11" width="12" height="12" rx="2.5" stroke="{icon_color}" stroke-width="1.35"/>'
            f'<path d="M 17.3 15.8 V 20.1 M 17.3 13.7 V 13.8 M 20 20.1 V 17.2 C 20 15.8 22.4 15.8 22.4 17.2 V 20.1" '
            f'stroke="{icon_color}" stroke-width="1.35" stroke-linecap="round"/>'
        )
    else:  # x
        icon = (
            f'<path d="M 15 11.5 L 25 22.5 M 24.5 11.5 L 15.5 22.5" stroke="{icon_color}" stroke-width="1.4" stroke-linecap="round"/>'
        )

    arrow_x = width - 17
    body = f"""  <rect x="0.5" y="0.5" width="{width - 1}" height="{h - 1}" rx="8" fill="{t['pill_bg']}" stroke="{t['pill_border']}" stroke-width="1"/>
  {icon}
  <text x="34" y="21" class="mono" font-size="11" font-weight="600" letter-spacing="0.2" fill="{t['pill_ink']}">{esc(label)}</text>
  <path d="M {arrow_x} 19.5 L {arrow_x + 5} 14.5 M {arrow_x + 1.2} 14.5 H {arrow_x + 5} V 18.3" stroke="{t['ink_muted']}" stroke-width="1.2" stroke-linecap="round" stroke-linejoin="round"/>"""
    return svg_wrap(width, h, body)


def render_section_header(theme_name: str, num: str, title: str, right_meta: str) -> str:
    t = THEMES[theme_name]
    w, h = 880, 36
    title_x = 34
    title_w = approx_text_width(title, 11.5, mono=True) + max(0, len(title) - 1) * 1.15
    right_w = approx_text_width(right_meta, 9.5, mono=True) + max(0, len(right_meta) - 1) * 0.85
    line_start = title_x + title_w + 14
    line_end = w - right_w - 14
    rule = ""
    if line_end > line_start + 24:
        rule = f'<line x1="{line_start:.0f}" y1="18" x2="{line_end:.0f}" y2="18" stroke="{t["border"]}" stroke-width="1"/>'

    body = f"""  <rect x="0" y="9" width="22" height="18" rx="4" fill="{t['accent_soft']}" stroke="{t['accent_border']}" stroke-width="0.9"/>
  <text x="11" y="21.5" text-anchor="middle" class="mono" font-size="9.5" font-weight="700" fill="{t['accent_text']}">{esc(num)}</text>
  <text x="{title_x}" y="22" class="mono" font-size="11.5" font-weight="700" letter-spacing="1.4" fill="{t['ink']}">{esc(title)}</text>
  {rule}
  <text x="{w}" y="21.5" text-anchor="end" class="mono" font-size="9.5" letter-spacing="1.05" fill="{t['ink_muted']}">{esc(right_meta)}</text>"""
    return svg_wrap(w, h, body)


def render_stats(theme_name: str, metrics: dict[str, Any]) -> str:
    t = THEMES[theme_name]
    w, h = 880, 314

    owned = int(metrics.get("public_repos_owned", 46))
    forks = int(metrics.get("public_repos_forks", 4))
    stars = int(metrics.get("total_stars", 95))
    contrib = int(metrics.get("contributions_total", 199))
    commits = int(metrics.get("commit_count", 88))
    prs = int(metrics.get("pr_count", 46))
    updated = str(metrics.get("updated", "2026-12-25"))
    monthly = list(metrics.get("monthly_counts", []))[-12:]
    languages = list(metrics.get("languages", []))

    kpis = [
        ("OWNED REPOS", str(owned), f"{owned + forks} public incl. {forks} forks"),
        ("STARS EARNED", str(stars), f"across {owned} owned repos"),
        ("CONTRIBUTIONS", str(contrib), f"last 12 months · {commits} commits"),
        ("PULL REQUESTS", str(prs), "opened in last 12 months"),
    ]

    kpi_parts = []
    col_w = w / 4
    for i, (label, value, sub) in enumerate(kpis):
        cx = i * col_w + 28
        if i > 0:
            kpi_parts.append(
                f'<line x1="{i * col_w:.0f}" y1="36" x2="{i * col_w:.0f}" y2="122" stroke="{t["border_subtle"]}" stroke-width="1"/>'
            )
        val_color = t["accent_text"] if i == 2 else t["ink"]
        kpi_parts.append(
            f'<text x="{cx:.0f}" y="61" class="mono" font-size="9.2" font-weight="600" letter-spacing="1.15" fill="{t["ink_muted"]}">{esc(label)}</text>'
            f'<text x="{cx:.0f}" y="94" class="sans" font-size="30" font-weight="700" letter-spacing="-0.8" fill="{val_color}">{esc(value)}</text>'
            f'<text x="{cx:.0f}" y="111" class="mono" font-size="9.4" fill="{t["ink_secondary"]}">{esc(sub)}</text>'
        )

    # Monthly bar chart (left bottom: x=28..480, y=156..244)
    chart_x = 46
    chart_y = 166
    chart_w = 424
    chart_h = 74
    max_val = max((int(m["count"]) for m in monthly), default=1) or 1
    peak_entry = max(monthly, key=lambda m: int(m["count"]), default={"month": "N/A", "count": 0})
    top_indices = {
        idx
        for idx, _ in sorted(
            enumerate(monthly), key=lambda pair: int(pair[1]["count"]), reverse=True
        )[:3]
        if int(monthly[idx]["count"]) > 0
    }

    bar_parts = []
    # Faint horizontal grid lines (0, 50%, 100%)
    for frac, tick_val in ((0.0, max_val), (0.5, round(max_val / 2)), (1.0, 0)):
        gy = chart_y + frac * chart_h
        dash = ' stroke-dasharray="2 3"' if frac < 1.0 else ""
        bar_parts.append(
            f'<line x1="{chart_x}" y1="{gy:.1f}" x2="{chart_x + chart_w}" y2="{gy:.1f}" stroke="{t["border_subtle"]}" stroke-width="1"{dash}/>'
            f'<text x="{chart_x - 8}" y="{gy + 3:.1f}" text-anchor="end" class="mono" font-size="8.2" fill="{t["ink_muted"]}">{tick_val}</text>'
        )

    if monthly:
        slot = chart_w / len(monthly)
        bar_w = min(22.0, slot * 0.62)
        for idx, m in enumerate(monthly):
            cnt = int(m["count"])
            bx = chart_x + idx * slot + (slot - bar_w) / 2
            cx_label = chart_x + idx * slot + slot / 2
            if cnt == 0:
                bar_parts.append(
                    f'<rect x="{bx:.1f}" y="{chart_y + chart_h - 3:.1f}" width="{bar_w:.1f}" height="3" rx="1.5" fill="{t["bar_zero"]}"/>'
                )
            else:
                bh = max(5.0, (cnt / max_val) * chart_h)
                by = chart_y + chart_h - bh
                is_top = idx in top_indices
                fill = t["bar_top"] if is_top else t["bar_muted"]
                bar_parts.append(
                    f'<rect x="{bx:.1f}" y="{by:.1f}" width="{bar_w:.1f}" height="{bh:.1f}" rx="3" fill="{fill}"/>'
                )
                if is_top:
                    bar_parts.append(
                        f'<text x="{cx_label:.1f}" y="{by - 5:.1f}" text-anchor="middle" class="mono" font-size="8.3" font-weight="600" fill="{t["accent_text"]}">{cnt}</text>'
                    )
            bar_parts.append(
                f'<text x="{cx_label:.1f}" y="{chart_y + chart_h + 15:.1f}" text-anchor="middle" class="mono" font-size="8.8" fill="{t["ink_muted"]}">{esc(m["label"])}</text>'
            )

    # Language stacked bar + legend (right bottom: x=524..852)
    lx = 524
    lw = 328
    seg_bar_y = 166
    seg_bar_h = 11
    total_pct = sum(float(l["pct"]) for l in languages) or 100.0
    gap = 2.0
    usable_w = lw - gap * max(0, len(languages) - 1)
    cursor_x = float(lx)
    seg_parts = []
    for idx, lang in enumerate(languages):
        frac = float(lang["pct"]) / total_pct
        color = LANG_COLORS.get(lang["name"], lang.get("color", LANG_COLORS["Other"]))
        sw = max(4.0, frac * usable_w)
        if idx == len(languages) - 1:
            sw = max(4.0, lx + lw - cursor_x)
        seg_parts.append(
            f'<rect x="{cursor_x:.1f}" y="{seg_bar_y}" width="{sw:.1f}" height="{seg_bar_h}" fill="{color}"/>'
        )
        cursor_x += sw + gap

    legend_parts = []
    for idx, lang in enumerate(languages[:8]):
        col = idx % 2
        row = idx // 2
        px = lx + col * 172
        py = 200 + row * 20
        color = LANG_COLORS.get(lang["name"], lang.get("color", LANG_COLORS["Other"]))
        display_name = LANG_DISPLAY_NAMES.get(lang["name"], lang["name"])
        legend_parts.append(
            f'<circle cx="{px + 4}" cy="{py - 3}" r="3.6" fill="{color}"/>'
            f'<text x="{px + 14}" y="{py}" class="mono" font-size="10" fill="{t["ink"]}">{esc(display_name)}</text>'
            f'<text x="{px + 152}" y="{py}" text-anchor="end" class="mono" font-size="10" font-weight="600" fill="{t["ink_secondary"]}">{float(lang["pct"]):.1f}%</text>'
        )

    body = f"""  <defs>
    <clipPath id="stClip-{theme_name}">
      <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="12"/>
    </clipPath>
    <clipPath id="langBarClip-{theme_name}">
      <rect x="{lx}" y="{seg_bar_y}" width="{lw}" height="{seg_bar_h}" rx="5.5"/>
    </clipPath>
  </defs>

  <g clip-path="url(#stClip-{theme_name})">
    <rect x="0" y="0" width="{w}" height="{h}" fill="{t['surface']}"/>
    <rect x="0" y="284" width="{w}" height="30" fill="{t['inset']}"/>
  </g>
  <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="12" stroke="{t['border']}" stroke-width="1"/>

  <!-- Top chrome header -->
  <line x1="0" y1="36" x2="{w}" y2="36" stroke="{t['border_subtle']}" stroke-width="1"/>
  <text x="28" y="21.5" class="mono" font-size="9.5" font-weight="600" letter-spacing="1.3" fill="{t['ink_secondary']}">TELEMETRY · @{USERNAME.upper()}</text>
  <text x="{w - 28}" y="21.5" text-anchor="end" class="mono" font-size="9.2" letter-spacing="1.05" fill="{t['ink_muted']}">PUBLIC GITHUB SNAPSHOT</text>

  <!-- KPI strip -->
  {"".join(kpi_parts)}
  <line x1="0" y1="122" x2="{w}" y2="122" stroke="{t['border_subtle']}" stroke-width="1"/>

  <!-- Bottom vertical divider -->
  <line x1="496" y1="122" x2="496" y2="284" stroke="{t['border_subtle']}" stroke-width="1"/>

  <!-- Bottom Left: Monthly Contribution Cadence -->
  <text x="28" y="147" class="mono" font-size="9.5" font-weight="600" letter-spacing="1.2" fill="{t['ink_muted']}">MONTHLY ACTIVITY CADENCE</text>
  <text x="470" y="147" text-anchor="end" class="mono" font-size="9" font-weight="600" letter-spacing="0.6" fill="{t['accent_text']}">PEAK: {esc(peak_entry["count"])} · {esc(peak_entry["month"])}</text>
  {"".join(bar_parts)}

  <!-- Bottom Right: Language Composition -->
  <text x="{lx}" y="147" class="mono" font-size="9.5" font-weight="600" letter-spacing="1.2" fill="{t['ink_muted']}">LANGUAGE MIX (BY BYTES)</text>
  <text x="{lx + lw}" y="147" text-anchor="end" class="mono" font-size="9" letter-spacing="0.6" fill="{t['ink_muted']}">NON-FORK REPOS</text>
  <rect x="{lx}" y="{seg_bar_y}" width="{lw}" height="{seg_bar_h}" rx="5.5" fill="{t['border_subtle']}"/>
  <g clip-path="url(#langBarClip-{theme_name})">
    {"".join(seg_parts)}
  </g>
  {"".join(legend_parts)}

  <!-- Footer bar -->
  <line x1="0" y1="284" x2="{w}" y2="284" stroke="{t['border_subtle']}" stroke-width="1"/>
  <text x="28" y="302.5" class="mono" font-size="9" letter-spacing="0.8" fill="{t['ink_muted']}">GENERATED BY SCRIPTS/GENERATE_ASSETS.PY · GITHUB ACTIONS</text>
  <text x="{w - 28}" y="302.5" text-anchor="end" class="mono" font-size="9" letter-spacing="0.8" fill="{t['ink_muted']}">SYNCED {esc(updated)} UTC</text>"""
    return svg_wrap(w, h, body)


def render_footer(theme_name: str, metrics: dict[str, Any]) -> str:
    t = THEMES[theme_name]
    w, h = 880, 56
    updated = str(metrics.get("updated", "2026-12-25"))
    body = f"""  <line x1="0" y1="12" x2="{w}" y2="12" stroke="{t['border']}" stroke-width="1"/>
  <rect x="0" y="10" width="48" height="4" rx="2" fill="{t['accent']}"/>
  <text x="0" y="37" class="mono" font-size="9.5" font-weight="600" letter-spacing="1.2" fill="{t['ink_secondary']}">KETAN CHAUDHARY</text>
  <text x="148" y="37" class="mono" font-size="9.2" letter-spacing="0.6" fill="{t['ink_muted']}">·  INFRASTRUCTURE · AUTOMATION · RELIABILITY</text>
  <text x="{w}" y="37" text-anchor="end" class="mono" font-size="9.2" letter-spacing="0.8" fill="{t['ink_muted']}">INDIA  ·  REV {esc(updated)}</text>"""
    return svg_wrap(w, h, body)


def write_svg(filename: str, content: str) -> None:
    path = ASSETS_DIR / filename
    path.write_text(content, encoding="utf-8")


def generate_all(metrics: dict[str, Any]) -> None:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)

    navs = [
        ("nav-portfolio", "portfolio", "Portfolio", 122),
        ("nav-linkedin", "linkedin", "LinkedIn", 114),
        ("nav-x", "x", "@KETAN_POONIA_", 162),
    ]

    for theme in ("dark", "light"):
        write_svg(f"hero-{theme}.svg", render_hero(theme, metrics))
        write_svg(
            f"section-telemetry-{theme}.svg",
            render_section_header(theme, "01", "LIVE TELEMETRY", "AUTO-UPDATED DAILY"),
        )
        write_svg(f"stats-{theme}.svg", render_stats(theme, metrics))
        write_svg(f"footer-{theme}.svg", render_footer(theme, metrics))
        for slug, kind, label, nw in navs:
            write_svg(f"{slug}-{theme}.svg", render_nav_pill(theme, kind, label, nw))

    print(f"Generated {len(list(ASSETS_DIR.glob('*.svg')))} SVG assets in {ASSETS_DIR}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate GitHub profile README SVGs.")
    parser.add_argument("--fetch", action="store_true", help="Fetch live metrics from GitHub API.")
    args = parser.parse_args()

    if args.fetch:
        metrics = fetch_metrics()
        DATA_PATH.parent.mkdir(parents=True, exist_ok=True)
        DATA_PATH.write_text(json.dumps(metrics, indent=2) + "\n", encoding="utf-8")
        print(f"Saved live metrics to {DATA_PATH}")
    else:
        if not DATA_PATH.exists():
            raise SystemExit(f"Missing {DATA_PATH}; run with --fetch first.")
        metrics = json.loads(DATA_PATH.read_text(encoding="utf-8"))

    generate_all(metrics)


if __name__ == "__main__":
    main()
