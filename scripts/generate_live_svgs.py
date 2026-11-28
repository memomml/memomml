"""Generate animated Cyberpunk Quant HUD SVGs (Stats, Languages, Header Pills, & 3 Flagship Cards) from live GitHub API."""

from __future__ import annotations

import html
import json
import math
import os
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

USERNAME = os.environ.get("GH_USER", "memomml")
TOKEN = os.environ.get("GITHUB_TOKEN", "")

LANG_COLORS = {
    "MQL5": "#00F5D4",
    "Python": "#3B82F6",
    "Java": "#F59E0B",
    "TypeScript": "#8B5CF6",
    "JavaScript": "#FACC15",
    "Pine Script": "#EC4899",
    "CSS": "#06B6D4",
    "HTML": "#F97316",
}


def gh_get(path_or_url: str, accept: str = "application/vnd.github+json") -> dict | list:
    url = path_or_url if path_or_url.startswith("http") else f"https://api.github.com{path_or_url}"
    headers = {
        "Accept": accept,
        "User-Agent": "memomml-realtime-profile",
    }
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def compute_standard_rank(
    commits: int,
    prs: int,
    issues: int,
    reviews: int,
    stars: int,
    followers: int,
) -> tuple[str, float, float]:
    """Exact 1:1 rank formula from anuraghazra/github-readme-stats (calculateRank.js)."""
    exp_cdf = lambda x: 1.0 - (2.0 ** (-x))
    log_cdf = lambda x: x / (1.0 + x)

    weighted_sum = (
        2.0 * exp_cdf(commits / 250.0)
        + 3.0 * exp_cdf(prs / 50.0)
        + 1.0 * exp_cdf(issues / 25.0)
        + 1.0 * exp_cdf(reviews / 2.0)
        + 4.0 * log_cdf(stars / 50.0)
        + 1.0 * log_cdf(followers / 10.0)
    )
    rank = 1.0 - (weighted_sum / 12.0)
    top_pct = round(rank * 100.0, 1)
    ring_pct = round((1.0 - rank) * 100.0, 1)

    thresholds = [
        (1.0, "S"),
        (12.5, "A+"),
        (25.0, "A"),
        (37.5, "A-"),
        (50.0, "B+"),
        (62.5, "B"),
        (75.0, "B-"),
        (87.5, "C+"),
        (100.0, "C"),
    ]
    grade = next((g for t, g in thresholds if (rank * 100.0) <= t), "C")
    return grade, ring_pct, top_pct


def render_header_badges_svg(followers: int, stars: int, repos: int, prs: int) -> str:
    return f"""<svg width="720" height="42" viewBox="0 0 720 42" fill="none" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <linearGradient id="hbGrad1" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#7B2CBF"/>
      <stop offset="100%" stop-color="#9D4EDD"/>
    </linearGradient>
    <linearGradient id="hbGrad2" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#00F5D4"/>
      <stop offset="100%" stop-color="#00BBF9"/>
    </linearGradient>
  </defs>

  <g font-family="Consolas, Segoe UI, sans-serif" font-size="11" font-weight="700">
    <!-- Pill 1: Followers -->
    <rect x="4" y="5" width="166" height="32" rx="6" fill="#0D1117" stroke="#7B2CBF" stroke-opacity="0.7"/>
    <circle cx="18" cy="21" r="3.5" fill="#9D4EDD">
      <animate attributeName="opacity" values="0.3;1;0.3" dur="1.8s" repeatCount="indefinite"/>
    </circle>
    <text x="30" y="25" fill="#C9D1D9">FOLLOWERS</text>
    <rect x="118" y="9" width="48" height="24" rx="4" fill="url(#hbGrad1)"/>
    <text x="142" y="25" text-anchor="middle" fill="#FFFFFF">{followers}</text>

    <!-- Pill 2: Stars -->
    <rect x="184" y="5" width="156" height="32" rx="6" fill="#0D1117" stroke="#00F5D4" stroke-opacity="0.7"/>
    <circle cx="198" cy="21" r="3.5" fill="#00F5D4">
      <animate attributeName="opacity" values="1;0.3;1" dur="1.8s" repeatCount="indefinite"/>
    </circle>
    <text x="210" y="25" fill="#C9D1D9">STARS</text>
    <rect x="284" y="9" width="52" height="24" rx="4" fill="url(#hbGrad2)"/>
    <text x="310" y="25" text-anchor="middle" fill="#071018">{stars}</text>

    <!-- Pill 3: Merged PRs -->
    <rect x="354" y="5" width="172" height="32" rx="6" fill="#0D1117" stroke="#00BBF9" stroke-opacity="0.7"/>
    <circle cx="368" cy="21" r="3.5" fill="#00BBF9">
      <animate attributeName="opacity" values="0.3;1;0.3" dur="2.2s" repeatCount="indefinite"/>
    </circle>
    <text x="380" y="25" fill="#C9D1D9">TOTAL PRs</text>
    <rect x="470" y="9" width="52" height="24" rx="4" fill="#00BBF9"/>
    <text x="496" y="25" text-anchor="middle" fill="#071018">{prs}</text>

    <!-- Pill 4: Public Repos -->
    <rect x="540" y="5" width="176" height="32" rx="6" fill="#0D1117" stroke="#27C93F" stroke-opacity="0.7"/>
    <circle cx="554" cy="21" r="3.5" fill="#27C93F">
      <animate attributeName="opacity" values="1;0.3;1" dur="2.2s" repeatCount="indefinite"/>
    </circle>
    <text x="566" y="25" fill="#C9D1D9">REPOSITORIES</text>
    <rect x="660" y="9" width="52" height="24" rx="4" fill="#27C93F"/>
    <text x="686" y="25" text-anchor="middle" fill="#071018">{repos}</text>
  </g>
</svg>
"""


def render_stats_svg(
    display_name: str,
    stars: int,
    followers: int,
    commits: int,
    prs: int,
    issues: int,
    repos: int,
    grade: str,
    ring_pct: float,
    top_pct: float,
    updated_utc: str,
) -> str:
    radius = 42
    circumference = 2.0 * math.pi * radius
    dash_offset = circumference * (1.0 - ring_pct / 100.0)
    safe_name = html.escape(display_name)

    w_stars = min(80, int(80 * min(1.0, stars / 60.0)))
    w_foll = min(80, int(80 * min(1.0, followers / 15.0)))
    w_comm = min(80, int(80 * min(1.0, commits / 250.0)))
    w_prs = min(80, int(80 * min(1.0, prs / 60.0)))
    w_rep = min(80, int(80 * min(1.0, repos / 20.0)))

    return f"""<svg width="495" height="205" viewBox="0 0 495 205" fill="none" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <pattern id="stGrid" width="20" height="20" patternUnits="userSpaceOnUse">
      <path d="M 20 0 L 0 0 0 20" fill="none" stroke="#00F5D4" stroke-opacity="0.04" stroke-width="1"/>
    </pattern>
    <linearGradient id="stScan" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#00F5D4" stop-opacity="0"/>
      <stop offset="50%" stop-color="#00F5D4" stop-opacity="0.9"/>
      <stop offset="100%" stop-color="#7B2CBF" stop-opacity="0"/>
    </linearGradient>
    <linearGradient id="ringGrad" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#00F5D4"/>
      <stop offset="100%" stop-color="#7B2CBF"/>
    </linearGradient>
    <clipPath id="stCardClip">
      <rect x="1" y="1" width="493" height="203" rx="12"/>
    </clipPath>
  </defs>

  <g clip-path="url(#stCardClip)">
    <rect x="1" y="1" width="493" height="203" rx="12" fill="#090D16"/>
    <rect x="1" y="1" width="493" height="203" fill="url(#stGrid)"/>
    <rect x="-180" y="1" width="180" height="2.5" fill="url(#stScan)">
      <animate attributeName="x" values="-180;500" dur="3.8s" repeatCount="indefinite"/>
    </rect>
  </g>
  <rect x="1" y="1" width="493" height="203" rx="12" stroke="#00F5D4" stroke-opacity="0.35" stroke-width="1.2"/>

  <text x="24" y="34" fill="#00F5D4" font-family="Segoe UI, Ubuntu, sans-serif" font-size="17" font-weight="800">{safe_name}'s GitHub Telemetry</text>
  <circle cx="468" cy="28" r="3.5" fill="#27C93F"/>
  <circle cx="468" cy="28" r="3.5" stroke="#27C93F" fill="none">
    <animate attributeName="r" values="3.5;10" dur="1.8s" repeatCount="indefinite"/>
    <animate attributeName="opacity" values="0.9;0" dur="1.8s" repeatCount="indefinite"/>
  </circle>
  <text x="425" y="32" fill="#8B949E" font-family="Consolas, monospace" font-size="10" font-weight="700">LIVE</text>

  <g font-family="Segoe UI, Ubuntu, sans-serif" font-size="13" font-weight="600" fill="#C9D1D9">
    <text x="24" y="66">Total Stars Earned</text>
    <rect x="180" y="57" width="80" height="6" rx="3" fill="#161B22"/>
    <rect x="180" y="57" width="{w_stars}" height="6" rx="3" fill="#00F5D4"/>
    <text x="275" y="66" fill="#00F5D4" font-family="Consolas, monospace" font-weight="700">{stars}</text>

    <text x="24" y="92">Followers</text>
    <rect x="180" y="83" width="80" height="6" rx="3" fill="#161B22"/>
    <rect x="180" y="83" width="{max(6, w_foll)}" height="6" rx="3" fill="#9D4EDD"/>
    <text x="275" y="92" fill="#D8B4FE" font-family="Consolas, monospace" font-weight="700">{followers}</text>

    <text x="24" y="118">Total Commits</text>
    <rect x="180" y="109" width="80" height="6" rx="3" fill="#161B22"/>
    <rect x="180" y="109" width="{w_comm}" height="6" rx="3" fill="#00BBF9"/>
    <text x="275" y="118" fill="#00BBF9" font-family="Consolas, monospace" font-weight="700">{commits}</text>

    <text x="24" y="144">Pull Requests</text>
    <rect x="180" y="135" width="80" height="6" rx="3" fill="#161B22"/>
    <rect x="180" y="135" width="{w_prs}" height="6" rx="3" fill="#27C93F"/>
    <text x="275" y="144" fill="#27C93F" font-family="Consolas, monospace" font-weight="700">{prs}</text>

    <text x="24" y="170">Public Repositories</text>
    <rect x="180" y="161" width="80" height="6" rx="3" fill="#161B22"/>
    <rect x="180" y="161" width="{w_rep}" height="6" rx="3" fill="#FFD166"/>
    <text x="275" y="170" fill="#FFD166" font-family="Consolas, monospace" font-weight="700">{repos}</text>
  </g>

  <g transform="translate(405, 112)">
    <circle cx="0" cy="0" r="50" stroke="#00F5D4" stroke-opacity="0.12" stroke-width="1" stroke-dasharray="4 4" fill="none">
      <animateTransform attributeName="transform" type="rotate" from="0" to="360" dur="18s" repeatCount="indefinite"/>
    </circle>
    <circle cx="0" cy="0" r="{radius}" stroke="#161B22" stroke-width="8" fill="none"/>
    <circle cx="0" cy="0" r="{radius}" stroke="url(#ringGrad)" stroke-width="8" fill="none"
            stroke-dasharray="{circumference:.2f}" stroke-dashoffset="{dash_offset:.2f}"
            stroke-linecap="round" transform="rotate(-90)">
      <animate attributeName="stroke-dashoffset" from="{circumference:.2f}" to="{dash_offset:.2f}" dur="1.4s" fill="freeze"/>
    </circle>
    <text x="0" y="9" text-anchor="middle" fill="#FFFFFF" font-family="Segoe UI, Ubuntu, sans-serif" font-size="26" font-weight="800">{grade}</text>
    <text x="0" y="64" text-anchor="middle" fill="#8B949E" font-family="Consolas, monospace" font-size="10">TOP {top_pct}%</text>
  </g>

  <text x="24" y="194" fill="#484F58" font-family="Consolas, monospace" font-size="9.5">Standard Formula • Synced {updated_utc} UTC • Issues: {issues}</text>
</svg>
"""


def render_langs_svg(lang_bytes: dict[str, int], updated_utc: str) -> str:
    filtered = {k: v for k, v in lang_bytes.items() if k != "Gherkin" and v > 0}
    total = sum(filtered.values()) or 1
    top = sorted(filtered.items(), key=lambda kv: kv[1], reverse=True)[:6]

    bar_x = 24.0
    bar_w = 302.0
    bar_rects = []
    cur_x = bar_x
    for lang, b in top:
        w = max(4.0, (b / total) * bar_w)
        if cur_x + w > bar_x + bar_w:
            w = max(0.0, (bar_x + bar_w) - cur_x)
        col = LANG_COLORS.get(lang, "#8B949E")
        bar_rects.append(f'<rect x="{cur_x:.2f}" y="54" width="{w:.2f}" height="12" fill="{col}"/>')
        cur_x += w

    legend = []
    for idx, (lang, b) in enumerate(top):
        pct = b / total * 100.0
        col = LANG_COLORS.get(lang, "#8B949E")
        col_x = 24 if idx % 2 == 0 else 186
        row_y = 96 + (idx // 2) * 30
        safe_lang = html.escape(lang)
        legend.append(
            f'<circle cx="{col_x + 6}" cy="{row_y - 4}" r="5" fill="{col}">'
            f'<animate attributeName="opacity" values="0.65;1;0.65" dur="{2.0 + idx * 0.3:.1f}s" repeatCount="indefinite"/>'
            f'</circle>'
            f'<text x="{col_x + 18}" y="{row_y}" fill="#C9D1D9" font-family="Segoe UI, Ubuntu, sans-serif" font-size="12.5" font-weight="600">{safe_lang} <tspan fill="#8B949E" font-weight="400">{pct:.1f}%</tspan></text>'
        )

    return f"""<svg width="350" height="205" viewBox="0 0 350 205" fill="none" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <pattern id="lgGrid" width="20" height="20" patternUnits="userSpaceOnUse">
      <path d="M 20 0 L 0 0 0 20" fill="none" stroke="#7B2CBF" stroke-opacity="0.05" stroke-width="1"/>
    </pattern>
    <clipPath id="langClip"><rect x="24" y="54" width="302" height="12" rx="6"/></clipPath>
  </defs>
  <rect x="1" y="1" width="348" height="203" rx="12" fill="#090D16" stroke="#7B2CBF" stroke-opacity="0.4" stroke-width="1.2"/>
  <rect x="1" y="1" width="348" height="203" rx="12" fill="url(#lgGrid)"/>
  <text x="24" y="34" fill="#00F5D4" font-family="Segoe UI, Ubuntu, sans-serif" font-size="17" font-weight="800">Codebase Languages</text>
  <g clip-path="url(#langClip)">
    {"".join(bar_rects)}
  </g>
  {"".join(legend)}
  <text x="24" y="194" fill="#484F58" font-family="Consolas, monospace" font-size="9.5">Linguist MQL5 Enabled • {updated_utc} UTC</text>
</svg>
"""


def render_flagship_svg(
    uid: str,
    repo_slug: str,
    headline: str,
    accent: str,
    accent2: str,
    tag1: str,
    tag2: str,
    tag3: str,
    m1_lbl: str,
    m1_val: str,
    m1_sub: str,
    m1_pct: int,
    m2_lbl: str,
    m2_val: str,
    m2_sub: str,
    m2_pct: int,
    m3_lbl: str,
    m3_val: str,
    m3_sub: str,
    m3_pct: int,
    curve_pts: str,
    end_x: int,
    end_y: int,
    stars: int,
) -> str:
    repo_slug = html.escape(repo_slug)
    headline = html.escape(headline)
    tag1, tag2, tag3 = html.escape(tag1), html.escape(tag2), html.escape(tag3)
    m1_lbl, m1_val, m1_sub = html.escape(m1_lbl), html.escape(m1_val), html.escape(m1_sub)
    m2_lbl, m2_val, m2_sub = html.escape(m2_lbl), html.escape(m2_val), html.escape(m2_sub)
    m3_lbl, m3_val, m3_sub = html.escape(m3_lbl), html.escape(m3_val), html.escape(m3_sub)

    b1 = int(94 * max(0.15, min(1.0, m1_pct / 100.0)))
    b2 = int(94 * max(0.15, min(1.0, m2_pct / 100.0)))
    b3 = int(94 * max(0.15, min(1.0, m3_pct / 100.0)))

    return f"""<svg width="860" height="176" viewBox="0 0 860 176" fill="none" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <pattern id="grid_{uid}" width="24" height="24" patternUnits="userSpaceOnUse">
      <path d="M 24 0 L 0 0 0 24" fill="none" stroke="{accent}" stroke-opacity="0.05" stroke-width="1"/>
    </pattern>
    <linearGradient id="bg_{uid}" x1="0" y1="0" x2="860" y2="176" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#070B14"/>
      <stop offset="55%" stop-color="#0D1322"/>
      <stop offset="100%" stop-color="#090D18"/>
    </linearGradient>
    <linearGradient id="scan_{uid}" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="{accent}" stop-opacity="0"/>
      <stop offset="50%" stop-color="{accent}" stop-opacity="0.95"/>
      <stop offset="100%" stop-color="{accent2}" stop-opacity="0"/>
    </linearGradient>
    <linearGradient id="area_{uid}" x1="0" y1="112" x2="0" y2="162" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="{accent}" stop-opacity="0.28"/>
      <stop offset="100%" stop-color="{accent}" stop-opacity="0.0"/>
    </linearGradient>
    <clipPath id="clip_{uid}">
      <rect x="1" y="1" width="858" height="174" rx="14"/>
    </clipPath>
  </defs>

  <!-- Main Card Body & Cyber Grid -->
  <g clip-path="url(#clip_{uid})">
    <rect x="1" y="1" width="858" height="174" rx="14" fill="url(#bg_{uid})"/>
    <rect x="1" y="1" width="858" height="174" fill="url(#grid_{uid})"/>

    <!-- Top Animated Laser Scanline -->
    <rect x="-260" y="1" width="260" height="3" fill="url(#scan_{uid})">
      <animate attributeName="x" values="-260;880" dur="3.6s" repeatCount="indefinite"/>
    </rect>

    <!-- Bottom Reverse Laser Scanline -->
    <rect x="880" y="172" width="220" height="2" fill="url(#scan_{uid})">
      <animate attributeName="x" values="880;-240" dur="4.4s" repeatCount="indefinite"/>
    </rect>

    <!-- Pulsing Left Neon Core Bar -->
    <rect x="1" y="18" width="5" height="140" rx="2.5" fill="{accent}">
      <animate attributeName="opacity" values="0.45;1;0.45" dur="2.2s" repeatCount="indefinite"/>
    </rect>
  </g>

  <!-- Outer Frame & Corner HUD Reticles -->
  <rect x="1" y="1" width="858" height="174" rx="14" stroke="{accent}" stroke-opacity="0.38" stroke-width="1.3"/>
  <path d="M 1 22 L 1 8 Q 1 1 8 1 L 24 1" stroke="{accent}" stroke-width="2.2" fill="none"/>
  <path d="M 836 1 L 852 1 Q 859 1 859 8 L 859 22" stroke="{accent}" stroke-width="2.2" fill="none"/>
  <path d="M 1 154 L 1 168 Q 1 175 8 175 L 24 175" stroke="{accent2}" stroke-width="2.2" fill="none"/>
  <path d="M 836 175 L 852 175 Q 859 175 859 168 L 859 154" stroke="{accent2}" stroke-width="2.2" fill="none"/>

  <!-- ZONE 1: LEFT TERMINAL HEADER & EQUITY SPARKLINE (x=24..430, strictly bounded!) -->
  <!-- Custom Vector Quant Node Icon -->
  <rect x="24" y="18" width="28" height="28" rx="7" fill="#131B2E" stroke="{accent}" stroke-opacity="0.7"/>
  <path d="M 30 37 L 35 30 L 39 34 L 46 24" stroke="{accent}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>
  <circle cx="46" cy="24" r="2.2" fill="#FFFFFF">
    <animate attributeName="r" values="1.8;3.2;1.8" dur="1.6s" repeatCount="indefinite"/>
  </circle>

  <!-- Repo Title (short & crisp, never overlaps x=444!) -->
  <text x="62" y="38" fill="#FFFFFF" font-family="Segoe UI, Ubuntu, sans-serif" font-size="18" font-weight="800">{repo_slug}</text>

  <!-- Pulsing Radar LIVE Pill + Stars at x=335..428 -->
  <rect x="336" y="20" width="92" height="22" rx="11" fill="#111827" stroke="{accent}" stroke-opacity="0.45"/>
  <circle cx="350" cy="31" r="3" fill="#27C93F"/>
  <circle cx="350" cy="31" r="3" stroke="#27C93F" fill="none">
    <animate attributeName="r" values="3;8.5" dur="1.7s" repeatCount="indefinite"/>
    <animate attributeName="opacity" values="0.9;0" dur="1.7s" repeatCount="indefinite"/>
  </circle>
  <text x="362" y="35" fill="#E5E7EB" font-family="Consolas, monospace" font-size="10.5" font-weight="700">★ {stars} LIVE</text>

  <!-- Subtitle -->
  <text x="24" y="62" fill="#9CA3AF" font-family="Segoe UI, Ubuntu, sans-serif" font-size="12">{headline}</text>

  <!-- 3 Cyber Tech Pills -->
  <g font-family="Consolas, monospace" font-size="10.5" font-weight="700">
    <rect x="24" y="73" width="112" height="22" rx="5" fill="#111827" stroke="{accent}" stroke-opacity="0.55"/>
    <text x="80" y="88" text-anchor="middle" fill="{accent}">{tag1}</text>

    <rect x="144" y="73" width="116" height="22" rx="5" fill="#111827" stroke="{accent2}" stroke-opacity="0.65"/>
    <text x="202" y="88" text-anchor="middle" fill="#E9D5FF">{tag2}</text>

    <rect x="268" y="73" width="160" height="22" rx="5" fill="#111827" stroke="#27C93F" stroke-opacity="0.55"/>
    <text x="348" y="88" text-anchor="middle" fill="#86EFAC">{tag3}</text>
  </g>

  <!-- Animated Mini Candlesticks + Self-Drawing Equity Curve Box (x=24..428, y=105..160) -->
  <rect x="24" y="105" width="404" height="54" rx="8" fill="#0A0F1C" stroke="#1F2937"/>
  <text x="34" y="120" fill="#6B7280" font-family="Consolas, monospace" font-size="9.5">EQUITY TELEMETRY WAVEFORM</text>

  <!-- Mini Animated Candlesticks on Left -->
  <g transform="translate(36, 126)">
    <line x1="4" y1="2" x2="4" y2="24" stroke="#00F5D4" stroke-width="1.2"/>
    <rect x="1.5" y="8" width="5" height="11" rx="1" fill="#00F5D4">
      <animate attributeName="opacity" values="0.5;1;0.5" dur="1.9s" repeatCount="indefinite"/>
    </rect>
    <line x1="14" y1="5" x2="14" y2="26" stroke="#FF4D6D" stroke-width="1.2"/>
    <rect x="11.5" y="10" width="5" height="9" rx="1" fill="#FF4D6D"/>
    <line x1="24" y1="1" x2="24" y2="22" stroke="#00F5D4" stroke-width="1.2"/>
    <rect x="21.5" y="5" width="5" height="12" rx="1" fill="#00F5D4">
      <animate attributeName="opacity" values="1;0.45;1" dur="2.1s" repeatCount="indefinite"/>
    </rect>
  </g>

  <!-- Animated Equity Curve Path -->
  <path d="{curve_pts} L {end_x} 156 L 82 156 Z" fill="url(#area_{uid})"/>
  <path d="{curve_pts}" fill="none" stroke="{accent}" stroke-width="2.3" stroke-linecap="round"
        stroke-dasharray="360" stroke-dashoffset="360">
    <animate attributeName="stroke-dashoffset" values="360;0;0" keyTimes="0;0.65;1" dur="4.2s" repeatCount="indefinite"/>
  </path>
  <circle cx="{end_x}" cy="{end_y}" r="3.5" fill="#FFFFFF" stroke="{accent}" stroke-width="2">
    <animate attributeName="r" values="2.5;5;2.5" dur="1.5s" repeatCount="indefinite"/>
  </circle>

  <!-- ZONE 2: TACTICAL DIVIDER WITH MOVING DATA PULSE (x=444) -->
  <line x1="444" y1="18" x2="444" y2="158" stroke="#1F2937" stroke-width="1.5" stroke-dasharray="4 4"/>
  <circle cx="444" cy="24" r="3" fill="{accent}">
    <animate attributeName="cy" values="22;154;22" dur="3.8s" repeatCount="indefinite"/>
  </circle>

  <!-- ZONE 3: 3 FUTURISTIC HUD METRIC PODS (x=460..838) -->
  <!-- Pod 1 -->
  <g transform="translate(460, 20)">
    <rect x="0" y="0" width="118" height="136" rx="10" fill="#0E1525" stroke="#1E293B"/>
    <rect x="24" y="0" width="70" height="3" rx="1.5" fill="#27C93F"/>
    <text x="59" y="28" text-anchor="middle" fill="#9CA3AF" font-family="Consolas, monospace" font-size="10" font-weight="700">{m1_lbl}</text>
    <text x="59" y="68" text-anchor="middle" fill="#27C93F" font-family="Consolas, monospace" font-size="22" font-weight="800">{m1_val}</text>
    <text x="59" y="92" text-anchor="middle" fill="#6B7280" font-family="Consolas, monospace" font-size="9.5">{m1_sub}</text>
    <rect x="12" y="112" width="94" height="6" rx="3" fill="#161F33"/>
    <rect x="12" y="112" width="{b1}" height="6" rx="3" fill="#27C93F">
      <animate attributeName="width" from="0" to="{b1}" dur="1.3s" fill="freeze"/>
    </rect>
  </g>

  <!-- Pod 2 -->
  <g transform="translate(589, 20)">
    <rect x="0" y="0" width="118" height="136" rx="10" fill="#0E1525" stroke="#1E293B"/>
    <rect x="24" y="0" width="70" height="3" rx="1.5" fill="{accent}"/>
    <text x="59" y="28" text-anchor="middle" fill="#9CA3AF" font-family="Consolas, monospace" font-size="10" font-weight="700">{m2_lbl}</text>
    <text x="59" y="68" text-anchor="middle" fill="{accent}" font-family="Consolas, monospace" font-size="22" font-weight="800">{m2_val}</text>
    <text x="59" y="92" text-anchor="middle" fill="#6B7280" font-family="Consolas, monospace" font-size="9.5">{m2_sub}</text>
    <rect x="12" y="112" width="94" height="6" rx="3" fill="#161F33"/>
    <rect x="12" y="112" width="{b2}" height="6" rx="3" fill="{accent}">
      <animate attributeName="width" from="0" to="{b2}" dur="1.5s" fill="freeze"/>
    </rect>
  </g>

  <!-- Pod 3 -->
  <g transform="translate(718, 20)">
    <rect x="0" y="0" width="118" height="136" rx="10" fill="#0E1525" stroke="#1E293B"/>
    <rect x="24" y="0" width="70" height="3" rx="1.5" fill="#FFD166"/>
    <text x="59" y="28" text-anchor="middle" fill="#9CA3AF" font-family="Consolas, monospace" font-size="10" font-weight="700">{m3_lbl}</text>
    <text x="59" y="68" text-anchor="middle" fill="#FFD166" font-family="Consolas, monospace" font-size="22" font-weight="800">{m3_val}</text>
    <text x="59" y="92" text-anchor="middle" fill="#6B7280" font-family="Consolas, monospace" font-size="9.5">{m3_sub}</text>
    <rect x="12" y="112" width="94" height="6" rx="3" fill="#161F33"/>
    <rect x="12" y="112" width="{b3}" height="6" rx="3" fill="#FFD166">
      <animate attributeName="width" from="0" to="{b3}" dur="1.7s" fill="freeze"/>
    </rect>
  </g>
</svg>
"""


def main() -> None:
    user = gh_get(f"/users/{USERNAME}")
    repos = gh_get(f"/users/{USERNAME}/repos?per_page=100&type=owner")

    followers = int(user.get("followers", 0))
    public_repos = int(user.get("public_repos", 0))
    display_name = user.get("name") or USERNAME

    total_stars = 0
    repo_stars: dict[str, int] = {}
    lang_bytes: dict[str, int] = {}
    total_commits = 0

    for r in repos:
        st = int(r.get("stargazers_count", 0))
        total_stars += st
        repo_stars[r["name"]] = st
        if r.get("fork"):
            continue
        rname = r["name"]
        langs = gh_get(f"/repos/{USERNAME}/{rname}/languages")
        for k, v in langs.items():
            lang_bytes[k] = lang_bytes.get(k, 0) + int(v)

        try:
            contribs = gh_get(f"/repos/{USERNAME}/{rname}/contributors?per_page=100")
            if isinstance(contribs, list):
                for c in contribs:
                    if str(c.get("login", "")).lower() == USERNAME.lower():
                        total_commits += int(c.get("contributions", 0))
        except Exception:
            pass

    q_prs = urllib.parse.quote(f"is:pr author:{USERNAME}")
    total_prs = int(gh_get(f"/search/issues?q={q_prs}").get("total_count", 0))

    q_iss = urllib.parse.quote(f"is:issue author:{USERNAME}")
    total_issues = int(gh_get(f"/search/issues?q={q_iss}").get("total_count", 0))

    q_rev = urllib.parse.quote(f"is:pr reviewed-by:{USERNAME} -author:{USERNAME}")
    total_reviews = int(gh_get(f"/search/issues?q={q_rev}").get("total_count", 0))

    grade, ring_pct, top_pct = compute_standard_rank(
        commits=total_commits,
        prs=total_prs,
        issues=total_issues,
        reviews=total_reviews,
        stars=total_stars,
        followers=followers,
    )

    now_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M")
    out_dir = Path("dist")
    out_dir.mkdir(parents=True, exist_ok=True)

    (out_dir / "live-stats.svg").write_text(
        render_stats_svg(
            display_name=display_name,
            stars=total_stars,
            followers=followers,
            commits=total_commits,
            prs=total_prs,
            issues=total_issues,
            repos=public_repos,
            grade=grade,
            ring_pct=ring_pct,
            top_pct=top_pct,
            updated_utc=now_str,
        ),
        encoding="utf-8",
    )
    (out_dir / "live-langs.svg").write_text(render_langs_svg(lang_bytes, now_str), encoding="utf-8")
    (out_dir / "live-badges.svg").write_text(render_header_badges_svg(followers, total_stars, public_repos, total_prs), encoding="utf-8")

    (out_dir / "flagship-scalper.svg").write_text(
        render_flagship_svg(
            uid="scalp",
            repo_slug="xauusd-scalping-ea",
            headline="QuantSMC v4.0 Institutional 7-Class MQL5 HFT Scalper",
            accent="#00F5D4",
            accent2="#7B2CBF",
            tag1="MQL5 OOP",
            tag2="2,626 LOC",
            tag3="3-TIER + KELLY",
            m1_lbl="WIN RATE",
            m1_val="61.00%",
            m1_sub="OANDA 15M",
            m1_pct=68,
            m2_lbl="PROFIT FACTOR",
            m2_val="1.736",
            m2_sub="100 TRADES",
            m2_pct=74,
            m3_lbl="MAX DRAWDOWN",
            m3_val="3.33%",
            m3_sub="ULTRA LOW",
            m3_pct=88,
            curve_pts="M 82 150 L 118 145 L 150 148 L 188 138 L 222 140 L 260 129 L 298 131 L 340 121 L 378 123 L 414 114",
            end_x=414,
            end_y=114,
            stars=repo_stars.get("xauusd-scalping-ea", 0),
        ),
        encoding="utf-8",
    )
    (out_dir / "flagship-quant.svg").write_text(
        render_flagship_svg(
            uid="quant",
            repo_slug="quant-trade-engine",
            headline="5-Year XAUUSD Backtester, Stress Suite & MT5 Swing EA",
            accent="#A855F7",
            accent2="#00F5D4",
            tag1="PYTHON + MQL5",
            tag2="5Y XAUUSD",
            tag3="5-50% DD GUARD",
            m1_lbl="5Y WIN RATE",
            m1_val="66.67%",
            m1_sub="2021-2026 D1",
            m1_pct=75,
            m2_lbl="PROFIT FACTOR",
            m2_val="3.60",
            m2_sub="SHARPE 3.35",
            m2_pct=90,
            m3_lbl="5Y MAX DD",
            m3_val="2.97%",
            m3_sub="1% RISK/TRADE",
            m3_pct=92,
            curve_pts="M 82 151 L 122 147 L 160 142 L 196 144 L 236 134 L 274 128 L 312 130 L 352 120 L 386 116 L 414 112",
            end_x=414,
            end_y=112,
            stars=repo_stars.get("quant-trade-engine", 0),
        ),
        encoding="utf-8",
    )
    (out_dir / "flagship-tv.svg").write_text(
        render_flagship_svg(
            uid="tv",
            repo_slug="tv-smc-structure-pro",
            headline="TradingView SMC Multi-TF Matrix, CHoCH/BoS & DZ/SZ",
            accent="#00BBF9",
            accent2="#EC4899",
            tag1="PINE SCRIPT V5",
            tag2="M15 - W1 HUD",
            tag3="SUPPLY / DEMAND",
            m1_lbl="MTF MATRIX",
            m1_val="5 TFs",
            m1_sub="LIVE TABLE",
            m1_pct=85,
            m2_lbl="SCALING",
            m2_val="3-TIER",
            m2_sub="1.2R/2.5R/4R",
            m2_pct=82,
            m3_lbl="STRUCTURE",
            m3_val="BOS+OB",
            m3_sub="AUTO ZONES",
            m3_pct=88,
            curve_pts="M 82 149 L 116 143 L 154 146 L 192 135 L 230 137 L 268 126 L 306 129 L 344 119 L 380 121 L 414 113",
            end_x=414,
            end_y=113,
            stars=repo_stars.get("tv-smc-structure-pro", 0),
        ),
        encoding="utf-8",
    )
    print(f"Generated animated HUD SVGs: Stars={total_stars} Followers={followers} Commits={total_commits} PRs={total_prs} Grade={grade} (Top {top_pct}%)")

    # Update cache-busting query token (?v=...) in README.md ONLY when live metrics change
    state_tag = f"f{followers}-s{total_stars}-p{total_prs}-r{public_repos}-c{total_commits}-i{total_issues}-v2"
    readme_path = Path("README.md")
    if readme_path.exists():
        import re
        old_txt = readme_path.read_text(encoding="utf-8")
        new_txt = re.sub(
            r"(https://raw\.githubusercontent\.com/[^/]+/[^/]+/output/[a-z0-9\-]+\.svg)(?:\?v=[A-Za-z0-9_\-\.]+)?",
            rf"\1?v={state_tag}",
            old_txt,
        )
        if new_txt != old_txt:
            readme_path.write_text(new_txt, encoding="utf-8")
            print(f"Updated README.md cache-buster to ?v={state_tag}")


if __name__ == "__main__":
    main()
