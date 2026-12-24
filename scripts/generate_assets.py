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

    # Flagship repository snapshots.
    featured_specs = [
        ("dockerdash", f"{USERNAME}/dockerdash"),
        ("log_aggregator", f"{USERNAME}/log_aggregator"),
        ("deci-engine", f"{USERNAME}/deci-engine"),
    ]
    repo_map = {r["name"]: r for r in non_forks}
    featured_meta: dict[str, dict[str, Any]] = {}
    for name, full_name in featured_specs:
        if full_name.startswith(f"{USERNAME}/") and name in repo_map:
            r = repo_map[name]
        else:
            try:
                r = gh_request(f"https://api.github.com/repos/{full_name}", token)
            except Exception:
                r = {}
        pushed = str(r.get("pushed_at", ""))[:10]
        pushed_short = ""
        if pushed:
            try:
                pushed_short = datetime.strptime(pushed, "%Y-%m-%d").strftime("%b %Y")
            except ValueError:
                pushed_short = pushed
        lic = r.get("license") or {}
        spdx = lic.get("spdx_id") if isinstance(lic, dict) else None
        if spdx == "NOASSERTION":
            spdx = None
        entry: dict[str, Any] = {
            "stars": int(r.get("stargazers_count", 0)),
            "forks": int(r.get("forks_count", 0)),
            "language": r.get("language") or "",
            "license": spdx or "",
            "pushed": pushed,
            "pushed_short": pushed_short,
            "release": "",
        }
        if name == "dockerdash":
            try:
                rel = gh_request(
                    f"https://api.github.com/repos/{full_name}/releases/latest",
                    token,
                )
                entry["release"] = str(rel.get("tag_name") or "")
            except Exception:
                pass
        featured_meta[name] = entry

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
        "featured": featured_meta,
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
    w, h = 880, 286
    rel = metrics.get("featured", {}).get("dockerdash", {}).get("release", "")
    status_note = f"DOCKDASH {rel.upper()}" if rel else "ACTIVE · AWS / IAC"

    body = f"""  <defs>
    <pattern id="dotGrid-{theme_name}" x="0" y="0" width="18" height="18" patternUnits="userSpaceOnUse">
      <circle cx="1.5" cy="1.5" r="0.95" fill="{t['grid_dot']}"/>
    </pattern>
    <linearGradient id="accentFade-{theme_name}" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="{t['accent']}" stop-opacity="0.9"/>
      <stop offset="60%" stop-color="{t['cyan']}" stop-opacity="0.35"/>
      <stop offset="100%" stop-color="{t['cyan']}" stop-opacity="0"/>
    </linearGradient>
    <clipPath id="cardClip-{theme_name}">
      <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="12"/>
    </clipPath>
    <clipPath id="rightClip-{theme_name}">
      <rect x="524" y="38" width="{w - 525}" height="{h - 39}"/>
    </clipPath>
  </defs>

  <g clip-path="url(#cardClip-{theme_name})">
    <!-- Base canvas -->
    <rect x="0" y="0" width="{w}" height="{h}" fill="{t['surface']}"/>
    <!-- Right blueprint panel tint + subtle dot grid -->
    <rect x="524" y="38" width="{w - 524}" height="{h - 38}" fill="{t['inset']}"/>
    <rect x="524" y="38" width="{w - 524}" height="{h - 38}" fill="url(#dotGrid-{theme_name})" opacity="0.65"/>
    <!-- Subtle top accent rule -->
    <rect x="0" y="0" width="260" height="2" fill="url(#accentFade-{theme_name})"/>
  </g>

  <!-- Outer hairline border -->
  <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="12" stroke="{t['border']}" stroke-width="1"/>

  <!-- Top chrome header strip -->
  <line x1="0" y1="38" x2="{w}" y2="38" stroke="{t['border_subtle']}" stroke-width="1"/>
  <circle cx="28" cy="19" r="4" fill="{t['emerald']}" opacity="0.22"/>
  <circle class="live-dot" cx="28" cy="19" r="2.6" fill="{t['emerald']}"/>
  <text x="40" y="22.5" class="mono" font-size="9.5" font-weight="600" letter-spacing="1.35" fill="{t['ink_secondary']}">CONTROL PLANE · {esc(status_note)}</text>
  <text x="852" y="22.5" text-anchor="end" class="mono" font-size="9.5" letter-spacing="1.2" fill="{t['ink_muted']}">INDIA · UTC+05:30 · FIG. 01</text>

  <!-- Center vertical divider -->
  <line x1="524" y1="38" x2="524" y2="{h}" stroke="{t['border_subtle']}" stroke-width="1"/>

  <!-- LEFT: Typographic Masthead -->
  <text x="32" y="84" class="mono" font-size="10.5" font-weight="600" letter-spacing="1.35" fill="{t['accent_text']}">DEVOPS ENGINEER</text>
  <text x="31" y="132" class="sans" font-size="41" font-weight="700" letter-spacing="-1.25" fill="{t['ink']}">Ketan Chaudhary</text>

  <text x="32" y="168" class="sans" font-size="14.5" fill="{t['ink_secondary']}">Designing resilient AWS infrastructure, Terraform modules,</text>
  <text x="32" y="191" class="sans" font-size="14.5" fill="{t['ink_secondary']}">automated CI/CD pipelines, and reliable systems built to</text>
  <text x="32" y="214" class="sans" font-size="14.5" fill="{t['ink_secondary']}">stay boring in production.</text>

  <!-- Left metadata footer rail -->
  <line x1="32" y1="238" x2="492" y2="238" stroke="{t['border_subtle']}" stroke-width="1"/>
  <text x="32" y="261" class="mono" font-size="10" letter-spacing="0.8" fill="{t['ink_muted']}">NOW AT</text>
  <text x="80" y="261" class="mono" font-size="10" font-weight="600" letter-spacing="0.4" fill="{t['ink']}">CEREBRONE.AI</text>
  <circle cx="176" cy="257.5" r="1.5" fill="{t['border_strong']}"/>
  <text x="188" y="261" class="mono" font-size="10" letter-spacing="0.5" fill="{t['ink_secondary']}">REMOTE, USA</text>
  <text x="492" y="261" text-anchor="end" class="mono" font-size="10" letter-spacing="0.4" fill="{t['ink_muted']}">@Ketan-Chaudhary</text>

  <!-- RIGHT: Bespoke Cloud Architecture Schematic -->
  <g clip-path="url(#rightClip-{theme_name})">
    <!-- VPC / Private Subnet dashed enclosure -->
    <rect x="556" y="114" width="286" height="106" rx="10" fill="{t['vpc_fill']}" stroke="{t['vpc_stroke']}" stroke-width="1.15" stroke-dasharray="4 3"/>
    <rect x="568" y="106" width="136" height="15" rx="3" fill="{t['inset']}"/>
    <text x="575" y="117" class="mono" font-size="8.2" font-weight="600" letter-spacing="1.0" fill="{t['ink_muted']}">VPC · PRIVATE SUBNET</text>

    <!-- Connector paths (orthogonal hairline engineering diagram) -->
    <!-- CI/CD -> ECS -->
    <path d="M 616 86 V 136" stroke="{t['border_strong']}" stroke-width="1.3"/>
    <!-- Terraform -> VPC top right -->
    <path d="M 782 86 V 114" stroke="{t['border_strong']}" stroke-width="1.15" stroke-dasharray="3 3"/>
    <!-- ECS <-> Lambda/SQS -->
    <path d="M 678 164 H 718" stroke="{t['border_strong']}" stroke-width="1.3"/>
    <!-- Lambda -> Observe -->
    <path d="M 780 190 V 214 Q 780 226 780 232" stroke="{t['border_strong']}" stroke-width="1.3"/>
    <!-- ECS -> Observe bus -->
    <path d="M 616 190 V 248 H 712" stroke="{t['border_strong']}" stroke-width="1.2"/>

    <!-- Subtle animated telemetry signal traveling along main flow -->
    <path class="flow-pulse" d="M 616 86 V 164 H 780 V 232" stroke="{t['accent']}" stroke-width="1.8" stroke-linecap="round" stroke-dasharray="18 360" fill="none" opacity="0"/>
    <path class="flow-pulse-delay" d="M 616 190 V 248 H 712" stroke="{t['cyan']}" stroke-width="1.6" stroke-linecap="round" stroke-dasharray="14 220" fill="none" opacity="0"/>

    <!-- Small port dots at junctions -->
    <circle cx="616" cy="136" r="2.5" fill="{t['accent']}"/>
    <circle cx="678" cy="164" r="2.3" fill="{t['cyan']}"/>
    <circle cx="718" cy="164" r="2.3" fill="{t['cyan']}"/>
    <circle cx="780" cy="232" r="2.5" fill="{t['emerald']}"/>
    <circle cx="712" cy="248" r="2.3" fill="{t['cyan']}"/>

    <!-- Node 1: CI/CD -->
    <rect x="556" y="54" width="120" height="32" rx="7" fill="{t['surface']}" stroke="{t['border']}" stroke-width="1.1"/>
    <circle cx="571" cy="70" r="3" fill="{t['emerald']}"/>
    <text x="581" y="68" class="mono" font-size="9.5" font-weight="600" fill="{t['ink']}">CI/CD</text>
    <text x="581" y="79" class="mono" font-size="7.8" fill="{t['ink_muted']}">Actions · Jenkins</text>

    <!-- Node 2: Terraform IaC -->
    <rect x="722" y="54" width="120" height="32" rx="7" fill="{t['surface']}" stroke="{t['border']}" stroke-width="1.1"/>
    <rect x="733" y="66.5" width="7" height="7" rx="1.5" fill="{t['accent']}"/>
    <text x="747" y="68" class="mono" font-size="9.5" font-weight="600" fill="{t['ink']}">Terraform</text>
    <text x="747" y="79" class="mono" font-size="7.8" fill="{t['ink_muted']}">IaC · Terragrunt</text>

    <!-- Node 3: ECS / Docker (primary emphasized node) -->
    <rect x="568" y="136" width="110" height="54" rx="8" fill="{t['accent_soft']}" stroke="{t['accent_border']}" stroke-width="1.25"/>
    <text x="580" y="156" class="mono" font-size="8" font-weight="600" letter-spacing="0.8" fill="{t['accent_text']}">COMPUTE</text>
    <text x="580" y="173" class="sans" font-size="11.5" font-weight="700" fill="{t['ink']}">ECS · Docker</text>
    <text x="580" y="184" class="mono" font-size="7.6" fill="{t['ink_muted']}">ALB · Auto-scale</text>

    <!-- Node 4: Lambda / SQS / PrivateLink -->
    <rect x="718" y="136" width="112" height="54" rx="8" fill="{t['surface']}" stroke="{t['cyan_border']}" stroke-width="1.15"/>
    <text x="730" y="156" class="mono" font-size="8" font-weight="600" letter-spacing="0.8" fill="{t['cyan']}">ASYNC / NET</text>
    <text x="730" y="173" class="sans" font-size="11.5" font-weight="700" fill="{t['ink']}">Lambda · SQS</text>
    <text x="730" y="184" class="mono" font-size="7.6" fill="{t['ink_muted']}">PrivateLink</text>

    <!-- Node 5: Log Shipper pill -->
    <rect x="556" y="232" width="112" height="32" rx="7" fill="{t['surface']}" stroke="{t['border']}" stroke-width="1.1"/>
    <circle cx="570" cy="248" r="3" fill="{t['cyan']}"/>
    <text x="579" y="246.5" class="mono" font-size="9.2" font-weight="600" fill="{t['ink']}">Log Agents</text>
    <text x="579" y="257" class="mono" font-size="7.6" fill="{t['ink_muted']}">Logs · Automation</text>

    <!-- Node 6: Observability -->
    <rect x="712" y="232" width="130" height="32" rx="7" fill="{t['surface']}" stroke="{t['border']}" stroke-width="1.1"/>
    <circle cx="726" cy="248" r="3" fill="{t['emerald']}"/>
    <text x="736" y="246.5" class="mono" font-size="9.2" font-weight="600" fill="{t['ink']}">Observability</text>
    <text x="736" y="257" class="mono" font-size="7.6" fill="{t['ink_muted']}">Grafana · OpenSearch</text>

    <!-- Subtle coordinate corner crosshairs inside right panel -->
    {corner_ticks(540, 48, 322, 224, t['border_strong'], 6)}
  </g>"""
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
    elif kind == "resume":
        icon = (
            f'<path d="M 15.5 11 H 21.5 L 24.5 14 V 23 H 15.5 Z" stroke="{icon_color}" stroke-width="1.35" stroke-linejoin="round"/>'
            f'<path d="M 18 16.5 H 22 M 18 19.5 H 21.2" stroke="{icon_color}" stroke-width="1.2" stroke-linecap="round"/>'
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


def render_system_row(
    theme_name: str,
    index: str,
    category: str,
    owner: str,
    title: str,
    line1: str,
    line2: str,
    tags: list[str],
    badge: str,
    accent_key: str,
    is_first: bool = False,
    is_last: bool = False,
) -> str:
    t = THEMES[theme_name]
    w, h = 880, 108
    accent = t[accent_key]
    badge_w = int(approx_text_width(badge, 9.2, mono=True) + len(badge) * 0.35 + 18)
    badge_x = w - 28 - badge_w

    title_block = (
        f'<text x="72" y="55" class="mono" font-size="11.5" fill="{t["ink_muted"]}">{esc(owner)} /</text>'
        f'<text x="72" y="75" class="sans" font-size="17" font-weight="700" letter-spacing="-0.3" fill="{t["ink"]}">{esc(title)}</text>'
        if owner
        else f'<text x="72" y="67" class="sans" font-size="17.5" font-weight="700" letter-spacing="-0.35" fill="{t["ink"]}">{esc(title)}</text>'
    )
    cat_y = 35 if owner else 43

    # Subtle monochrome inline tag pills beneath the description
    tag_parts = []
    tx = 304
    for tag in tags:
        tw = int(round(len(tag) * 5.35 + 12))
        tag_parts.append(
            f'<rect x="{tx}" y="70" width="{tw}" height="19" rx="4.5" fill="{t["inset"]}" stroke="{t["border_subtle"]}" stroke-width="0.9"/>'
            f'<text x="{tx + tw / 2:.1f}" y="82.6" text-anchor="middle" class="mono" font-size="8.6" font-weight="600" fill="{t["ink_secondary"]}">{esc(tag)}</text>'
        )
        tx += tw + 5

    # Clean vertical column guides (subtle hairlines align all 3 rows into one crisp table)
    body = f"""  <defs>
    <clipPath id="srClip-{theme_name}-{esc(index)}">
      <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="11"/>
    </clipPath>
  </defs>
  <g clip-path="url(#srClip-{theme_name}-{esc(index)})">
    <rect x="0" y="0" width="{w}" height="{h}" fill="{t['surface']}"/>
    <rect x="0" y="24" width="3" height="60" rx="1.5" fill="{accent}"/>
  </g>
  <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="11" stroke="{t['border']}" stroke-width="1"/>

  <!-- Column 1: Index + Repo Identity -->
  <rect x="24" y="42" width="32" height="24" rx="5.5" fill="{t['inset']}" stroke="{t['border_subtle']}" stroke-width="1"/>
  <text x="40" y="57.5" text-anchor="middle" class="mono" font-size="10" font-weight="700" fill="{t['ink_secondary']}">{esc(index)}</text>
  <text x="72" y="{cat_y}" class="mono" font-size="8.8" font-weight="600" letter-spacing="1.05" fill="{t['ink_muted']}">{esc(category)}</text>
  {title_block}

  <!-- Column divider 1 -->
  <line x1="280" y1="22" x2="280" y2="{h - 22}" stroke="{t['border_subtle']}" stroke-width="1"/>

  <!-- Column 2: Summary + Stack tags -->
  <text x="304" y="38" class="sans" font-size="12.6" fill="{t['ink_secondary']}">{esc(line1)}</text>
  <text x="304" y="56" class="sans" font-size="12.6" fill="{t['ink_secondary']}">{esc(line2)}</text>
  {"".join(tag_parts)}

  <!-- Column divider 2 -->
  <line x1="696" y1="22" x2="696" y2="{h - 22}" stroke="{t['border_subtle']}" stroke-width="1"/>

  <!-- Column 3: Status badge + Action -->
  <rect x="{badge_x}" y="28" width="{badge_w}" height="21" rx="5" fill="{t['inset']}" stroke="{t['border_subtle']}" stroke-width="1"/>
  <text x="{badge_x + badge_w / 2:.1f}" y="41.8" text-anchor="middle" class="mono" font-size="9.1" font-weight="600" letter-spacing="0.3" fill="{t['ink_secondary']}">{esc(badge)}</text>
  <text x="{w - 28}" y="79" text-anchor="end" class="mono" font-size="10" font-weight="600" fill="{t['accent_text']}">Inspect repo →</text>"""
    return svg_wrap(w, h, body)


def render_oss_card(theme_name: str) -> str:
    t = THEMES[theme_name]
    w, h = 880, 92
    body = f"""  <defs>
    <clipPath id="ossClip-{theme_name}">
      <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="11"/>
    </clipPath>
  </defs>
  <g clip-path="url(#ossClip-{theme_name})">
    <rect x="0" y="0" width="{w}" height="{h}" fill="{t['surface']}"/>
    <rect x="0" y="20" width="3" height="52" rx="1.5" fill="{t['emerald']}"/>
  </g>
  <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="11" stroke="{t['border']}" stroke-width="1"/>

  <!-- PR icon badge -->
  <rect x="24" y="28" width="36" height="36" rx="8" fill="{t['emerald_soft']}" stroke="{t['emerald']}" stroke-width="1" stroke-opacity="0.5"/>
  <g transform="translate(34, 38)" stroke="{t['emerald']}" stroke-width="1.5" fill="none" stroke-linecap="round">
    <circle cx="3" cy="3" r="2.2"/>
    <circle cx="3" cy="13" r="2.2"/>
    <circle cx="13" cy="13" r="2.2"/>
    <path d="M 3 5.2 V 10.8 M 13 10.8 V 6 C 13 4.2 11.8 3 10 3 H 8.2"/>
  </g>

  <!-- Repo + PR title -->
  <text x="76" y="37" class="mono" font-size="9.2" font-weight="600" letter-spacing="0.9" fill="{t['ink_muted']}">JENKINSCI / JENKINS · PR #28225</text>
  <text x="76" y="59" class="sans" font-size="14.5" font-weight="700" fill="{t['ink']}">Deduplicate repeated symbol SVGs per response using &lt;template&gt;</text>

  <!-- Right status pill + CTA -->
  <rect x="752" y="21" width="100" height="21" rx="5" fill="{t['emerald_soft']}" stroke="{t['emerald']}" stroke-width="0.9" stroke-opacity="0.6"/>
  <circle cx="766" cy="31.5" r="2.7" fill="{t['emerald']}"/>
  <text x="776" y="34.8" class="mono" font-size="9" font-weight="700" letter-spacing="0.6" fill="{t['emerald']}">OPEN PR</text>
  <text x="852" y="65" text-anchor="end" class="mono" font-size="10" font-weight="600" fill="{t['accent_text']}">View PR →</text>"""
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


def render_experience(theme_name: str) -> str:
    t = THEMES[theme_name]
    w, h = 880, 276
    split_x = 456

    roles = [
        (True, "DevOps Engineer", "JAN 2026 — PRESENT", "Cerebrone.ai · Remote, USA"),
        (False, "DevOps Engineer Trainee", "JUL — SEP 2025", "Underpin Services · New Delhi"),
        (False, "DevOps Engineer Intern", "JAN — JUN 2025", "Qtiminds Pvt. Ltd. · Hyderabad"),
    ]

    role_parts = []
    role_parts.append(
        f'<line x1="34" y1="80" x2="34" y2="220" stroke="{t["border_strong"]}" stroke-width="1.2"/>'
    )
    for i, (active, title, period, company) in enumerate(roles):
        ry = 80 + i * 70
        if active:
            role_parts.append(
                f'<circle cx="34" cy="{ry}" r="8" fill="{t["accent_soft"]}"/>'
                f'<circle cx="34" cy="{ry}" r="4" fill="{t["accent"]}"/>'
            )
            period_color = t["accent_text"]
        else:
            role_parts.append(
                f'<circle cx="34" cy="{ry}" r="4" fill="{t["surface"]}" stroke="{t["border_strong"]}" stroke-width="1.5"/>'
            )
            period_color = t["ink_muted"]
        if i < len(roles) - 1:
            role_parts.append(
                f'<line x1="53" y1="{ry + 38}" x2="{split_x - 24}" y2="{ry + 38}" stroke="{t["border_subtle"]}" stroke-width="1"/>'
            )
        role_parts.append(
            f'<text x="53" y="{ry + 4}" class="sans" font-size="14" font-weight="700" fill="{t["ink"]}">{esc(title)}</text>'
            f'<text x="{split_x - 24}" y="{ry + 3}" text-anchor="end" class="mono" font-size="8.6" font-weight="600" letter-spacing="0.55" fill="{period_color}">{esc(period)}</text>'
            f'<text x="53" y="{ry + 22.5}" class="mono" font-size="9.8" fill="{t["ink_secondary"]}">{esc(company)}</text>'
        )

    groups = [
        ("CLOUD", ["AWS", "EC2", "ECS", "Lambda", "VPC", "S3", "RDS", "SQS"]),
        ("IAC / CI", ["Terraform", "Terragrunt", "Docker", "Jenkins", "GH Actions"]),
        ("OBSERVE", ["Prometheus", "Grafana", "CloudWatch", "OpenSearch"]),
        ("SYSTEMS", ["Go", "Python", "Bash", "Linux", "Nginx", "Java"]),
        ("WEB / DB", ["TypeScript", "React", "Node.js", "Postgres", "MySQL", "Redis"]),
    ]

    stack_parts = []
    sx = split_x + 22
    label_col = 56
    max_x = w - 22
    cursor_y = 60
    for gi, (label, items) in enumerate(groups):
        if gi > 0:
            stack_parts.append(
                f'<line x1="{sx}" y1="{cursor_y - 11.5}" x2="{max_x}" y2="{cursor_y - 11.5}" stroke="{t["border_subtle"]}" stroke-width="1"/>'
            )
        stack_parts.append(
            f'<text x="{sx}" y="{cursor_y + 12}" class="mono" font-size="8.5" font-weight="700" letter-spacing="0.7" fill="{t["ink_muted"]}">{esc(label)}</text>'
        )
        px = sx + label_col
        row_y = cursor_y
        for item in items:
            pw = int(round(len(item) * 5.35 + 11))
            if px + pw > max_x and px > sx + label_col:
                px = sx + label_col
                row_y += 24
            is_core = item in ("AWS", "Terraform", "Docker", "Go")
            fill = t["accent_soft"] if is_core else t["pill_bg"]
            stroke = t["accent_border"] if is_core else t["pill_border"]
            ink = t["accent_text"] if is_core else t["pill_ink"]
            stack_parts.append(
                f'<rect x="{px}" y="{row_y - 1}" width="{pw}" height="21" rx="4.5" fill="{fill}" stroke="{stroke}" stroke-width="0.9"/>'
                f'<text x="{px + pw / 2:.1f}" y="{row_y + 12.2}" text-anchor="middle" class="mono" font-size="8.6" font-weight="600" fill="{ink}">{esc(item)}</text>'
            )
            px += pw + 4
        cursor_y = row_y + 42

    final_h = max(h, cursor_y + 6)
    body = f"""  <defs>
    <clipPath id="expClip-{theme_name}">
      <rect x="0.5" y="0.5" width="{w - 1}" height="{final_h - 1}" rx="12"/>
    </clipPath>
  </defs>
  <g clip-path="url(#expClip-{theme_name})">
    <rect x="0" y="0" width="{w}" height="{final_h}" fill="{t['surface']}"/>
    <rect x="{split_x}" y="36" width="{w - split_x}" height="{final_h - 36}" fill="{t['inset']}"/>
  </g>
  <rect x="0.5" y="0.5" width="{w - 1}" height="{final_h - 1}" rx="12" stroke="{t['border']}" stroke-width="1"/>

  <!-- Top chrome header -->
  <line x1="0" y1="36" x2="{w}" y2="36" stroke="{t['border_subtle']}" stroke-width="1"/>
  <text x="28" y="21.5" class="mono" font-size="9.5" font-weight="600" letter-spacing="1.3" fill="{t['ink_secondary']}">EXPERIENCE TIMELINE</text>
  <text x="{sx}" y="21.5" class="mono" font-size="9.5" font-weight="600" letter-spacing="1.3" fill="{t['ink_secondary']}">CAPABILITY MATRIX</text>
  <text x="{w - 22}" y="21.5" text-anchor="end" class="mono" font-size="9" letter-spacing="0.8" fill="{t['accent_text']}">■ CORE</text>

  <!-- Center divider -->
  <line x1="{split_x}" y1="0" x2="{split_x}" y2="{final_h}" stroke="{t['border_subtle']}" stroke-width="1"/>

  <!-- Roles -->
  {"".join(role_parts)}

  <!-- Capability matrix -->
  {"".join(stack_parts)}"""
    return svg_wrap(w, final_h, body)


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
    featured = metrics.get("featured", {})

    dd = featured.get("dockerdash", {})
    dd_badge = dd.get("release") or (dd.get("pushed_short") or "Active")
    if dd.get("license"):
        dd_badge = f"{dd_badge} · {dd['license']}"

    la = featured.get("log_aggregator", {})
    la_badge = la.get("pushed_short") or "Active"
    if la.get("license"):
        la_badge = f"{la_badge} · {la['license']}"

    deci = featured.get("deci-engine", {})
    deci_stars = int(deci.get("stars", 1))
    deci_pushed = deci.get("pushed_short") or "May 2025"
    deci_badge = f"★ {deci_stars} · {deci_pushed}" if deci_stars else deci_pushed

    systems = [
        (
            "card-dockerdash",
            "01",
            "TERMINAL UI",
            "",
            "dockerdash",
            "Keyboard-driven Docker management dashboard with live",
            "log streaming, compose workflows, and multi-OS releases.",
            ["Textual", "Docker", "CLI"],
            dd_badge,
            "accent",
        ),
        (
            "card-log-aggregator",
            "02",
            "SYSTEMS AGENT",
            "",
            "log_aggregator",
            "Concurrent log shipping daemon with structured parsing,",
            "offset tracking, dead-letter queue, and graceful shutdown.",
            ["Elasticsearch", "JSON", "DLQ"],
            la_badge,
            "cyan",
        ),
        (
            "card-deci-engine",
            "03",
            "ML INFERENCE API",
            "",
            "deci-engine",
            "Flask RESTful API for real-time handwritten digit recognition",
            "using a TensorFlow CNN trained on MNIST, deployed on EC2.",
            ["Flask", "TensorFlow", "AWS EC2"],
            deci_badge,
            "emerald",
        ),
    ]

    navs = [
        ("nav-portfolio", "portfolio", "Portfolio", 122),
        ("nav-linkedin", "linkedin", "LinkedIn", 114),
        ("nav-resume", "resume", "Resume PDF", 130),
        ("nav-x", "x", "@KETAN_POONIA_", 162),
    ]

    sections = [
        ("section-work", "01", "SELECTED SYSTEMS", "3 FLAGSHIP REPOSITORIES"),
        ("section-telemetry", "02", "LIVE TELEMETRY", "AUTO-UPDATED DAILY"),
        ("section-experience", "03", "EXPERIENCE & STACK", "CAREER TIMELINE · CAPABILITIES"),
        ("section-oss", "04", "OPEN SOURCE", "UPSTREAM CONTRIBUTION"),
    ]

    for theme in ("dark", "light"):
        write_svg(f"hero-{theme}.svg", render_hero(theme, metrics))
        write_svg(f"stats-{theme}.svg", render_stats(theme, metrics))
        write_svg(f"experience-{theme}.svg", render_experience(theme))
        write_svg(f"oss-jenkins-{theme}.svg", render_oss_card(theme))
        write_svg(f"footer-{theme}.svg", render_footer(theme, metrics))
        for slug, kind, label, nw in navs:
            write_svg(f"{slug}-{theme}.svg", render_nav_pill(theme, kind, label, nw))
        for slug, num, title, right_meta in sections:
            write_svg(f"{slug}-{theme}.svg", render_section_header(theme, num, title, right_meta))
        for slug, idx, cat, owner, title, l1, l2, tags, badge, accent_key in systems:
            write_svg(
                f"{slug}-{theme}.svg",
                render_system_row(
                    theme, idx, cat, owner, title, l1, l2, tags, badge, accent_key
                ),
            )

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
