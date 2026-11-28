"""Generate real-time Dark Cyber GitHub Stats, Top Languages, & Header Badges SVGs from live GitHub API."""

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
    "Python": "#3572A5",
    "MQL5": "#00F5D4",
    "Java": "#B07219",
    "TypeScript": "#3178C6",
    "JavaScript": "#F1E05A",
    "Pine Script": "#7B2CBF",
    "CSS": "#563D7C",
    "HTML": "#E34C26",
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
    """
    Exact 1:1 rank formula from anuraghazra/github-readme-stats (src/calculateRank.js):
    - exponential_cdf(x) = 1 - 2^(-x) for commits/250 (w=2), prs/50 (w=3), issues/25 (w=1), reviews/2 (w=1)
    - log_normal_cdf(x)  = x / (1 + x) for stars/50 (w=4), followers/10 (w=1)
    Returns (grade, ring_progress_pct, top_percentile).
    """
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
    radius = 40
    circumference = 2.0 * math.pi * radius
    dash_offset = circumference * (1.0 - ring_pct / 100.0)
    safe_name = html.escape(display_name)
    return f"""<svg width="495" height="195" viewBox="0 0 495 195" fill="none" xmlns="http://www.w3.org/2000/svg">
  <rect x="0.5" y="0.5" width="494" height="194" rx="10" fill="#0D1117" stroke="#1F2937"/>
  <text x="25" y="34" fill="#00F5D4" font-family="Segoe UI, Ubuntu, sans-serif" font-size="18" font-weight="700">{safe_name}'s GitHub Stats</text>
  <circle cx="468" cy="28" r="4" fill="#27C93F"/>
  <text x="415" y="32" fill="#8B949E" font-family="Consolas, monospace" font-size="10">LIVE</text>

  <g font-family="Segoe UI, Ubuntu, sans-serif" font-size="13.5" font-weight="600" fill="#C9D1D9">
    <text x="25" y="66" fill="#8B949E">★</text>
    <text x="46" y="66">Total Stars Earned:</text>
    <text x="235" y="66" fill="#00F5D4" font-family="Consolas, monospace">{stars}</text>

    <text x="25" y="91" fill="#8B949E">◉</text>
    <text x="46" y="91">Followers:</text>
    <text x="235" y="91" fill="#00F5D4" font-family="Consolas, monospace">{followers}</text>

    <text x="25" y="116" fill="#8B949E">⟳</text>
    <text x="46" y="116">Total Commits:</text>
    <text x="235" y="116" fill="#00F5D4" font-family="Consolas, monospace">{commits}</text>

    <text x="25" y="141" fill="#8B949E">⑂</text>
    <text x="46" y="141">Total PRs:</text>
    <text x="235" y="141" fill="#00F5D4" font-family="Consolas, monospace">{prs}</text>

    <text x="25" y="166" fill="#8B949E">▣</text>
    <text x="46" y="166">Public Repositories:</text>
    <text x="235" y="166" fill="#00F5D4" font-family="Consolas, monospace">{repos}</text>
  </g>

  <g transform="translate(395, 108)">
    <circle cx="0" cy="0" r="{radius}" stroke="#1E293B" stroke-width="7" fill="none"/>
    <circle cx="0" cy="0" r="{radius}" stroke="#00F5D4" stroke-width="7" fill="none"
            stroke-dasharray="{circumference:.2f}" stroke-dashoffset="{dash_offset:.2f}"
            stroke-linecap="round" transform="rotate(-90)"/>
    <text x="0" y="9" text-anchor="middle" fill="#FFFFFF" font-family="Segoe UI, Ubuntu, sans-serif" font-size="26" font-weight="800">{grade}</text>
    <text x="0" y="58" text-anchor="middle" fill="#8B949E" font-family="Consolas, monospace" font-size="10">TOP {top_pct}%</text>
  </g>

  <text x="25" y="186" fill="#484F58" font-family="Consolas, monospace" font-size="9.5">Standard Rank Formula • Synced {updated_utc} UTC | Issues: {issues}</text>
</svg>
"""


def render_langs_svg(lang_bytes: dict[str, int], updated_utc: str) -> str:
    filtered = {k: v for k, v in lang_bytes.items() if k != "Gherkin" and v > 0}
    total = sum(filtered.values()) or 1
    top = sorted(filtered.items(), key=lambda kv: kv[1], reverse=True)[:6]

    bar_x = 25.0
    bar_w = 300.0
    bar_rects = []
    cur_x = bar_x
    for lang, b in top:
        w = max(3.0, (b / total) * bar_w)
        if cur_x + w > bar_x + bar_w:
            w = max(0.0, (bar_x + bar_w) - cur_x)
        col = LANG_COLORS.get(lang, "#8B949E")
        bar_rects.append(f'<rect x="{cur_x:.2f}" y="52" width="{w:.2f}" height="10" fill="{col}"/>')
        cur_x += w

    legend = []
    for idx, (lang, b) in enumerate(top):
        pct = b / total * 100.0
        col = LANG_COLORS.get(lang, "#8B949E")
        col_x = 25 if idx % 2 == 0 else 185
        row_y = 90 + (idx // 2) * 28
        legend.append(
            f'<circle cx="{col_x + 5}" cy="{row_y - 4}" r="5" fill="{col}"/>'
            f'<text x="{col_x + 16}" y="{row_y}" fill="#C9D1D9" font-family="Segoe UI, Ubuntu, sans-serif" font-size="12.5" font-weight="600">{lang} <tspan fill="#8B949E" font-weight="400">{pct:.1f}%</tspan></text>'
        )

    return f"""<svg width="350" height="195" viewBox="0 0 350 195" fill="none" xmlns="http://www.w3.org/2000/svg">
  <rect x="0.5" y="0.5" width="349" height="194" rx="10" fill="#0D1117" stroke="#1F2937"/>
  <text x="25" y="34" fill="#00F5D4" font-family="Segoe UI, Ubuntu, sans-serif" font-size="18" font-weight="700">Most Used Languages</text>
  <clipPath id="langClip"><rect x="25" y="52" width="300" height="10" rx="5"/></clipPath>
  <g clip-path="url(#langClip)">
    {"".join(bar_rects)}
  </g>
  {"".join(legend)}
  <text x="25" y="186" fill="#484F58" font-family="Consolas, monospace" font-size="9.5">Live Codebase Telemetry • {updated_utc} UTC</text>
</svg>
"""


def render_header_badges_svg(followers: int, stars: int, repos: int) -> str:
    return f"""<svg width="560" height="32" viewBox="0 0 560 32" fill="none" xmlns="http://www.w3.org/2000/svg">
  <g font-family="Consolas, Segoe UI, sans-serif" font-size="11" font-weight="700">
    <rect x="0" y="2" width="110" height="28" rx="4" fill="#21262D"/>
    <rect x="110" y="2" width="52" height="28" rx="4" fill="#7B2CBF"/>
    <text x="55" y="20" text-anchor="middle" fill="#C9D1D9">FOLLOWERS</text>
    <text x="136" y="20" text-anchor="middle" fill="#FFFFFF">{followers}</text>

    <rect x="176" y="2" width="84" height="28" rx="4" fill="#21262D"/>
    <rect x="260" y="2" width="54" height="28" rx="4" fill="#00F5D4"/>
    <text x="218" y="20" text-anchor="middle" fill="#C9D1D9">STARS</text>
    <text x="287" y="20" text-anchor="middle" fill="#0D1117">{stars}</text>

    <rect x="328" y="2" width="174" height="28" rx="4" fill="#21262D"/>
    <rect x="502" y="2" width="56" height="28" rx="4" fill="#00BBF9"/>
    <text x="415" y="20" text-anchor="middle" fill="#C9D1D9">PUBLIC REPOS</text>
    <text x="530" y="20" text-anchor="middle" fill="#0D1117">{repos}</text>
  </g>
</svg>
"""


def render_flagship_svg(
    title: str,
    subtitle: str,
    accent: str,
    tag1: str,
    tag2: str,
    m1_lbl: str,
    m1_val: str,
    m2_lbl: str,
    m2_val: str,
    m3_lbl: str,
    m3_val: str,
    stars: int,
) -> str:
    title = html.escape(title)
    subtitle = html.escape(subtitle)
    tag1 = html.escape(tag1)
    tag2 = html.escape(tag2)
    m1_lbl, m1_val = html.escape(m1_lbl), html.escape(m1_val)
    m2_lbl, m2_val = html.escape(m2_lbl), html.escape(m2_val)
    m3_lbl, m3_val = html.escape(m3_lbl), html.escape(m3_val)
    return f"""<svg width="840" height="118" viewBox="0 0 840 118" fill="none" xmlns="http://www.w3.org/2000/svg">
  <rect x="1" y="1" width="838" height="116" rx="12" fill="#0D1117" stroke="{accent}" stroke-opacity="0.45" stroke-width="1.5"/>
  <rect x="1" y="1" width="6" height="116" rx="3" fill="{accent}"/>

  <text x="26" y="34" fill="#FFFFFF" font-family="Segoe UI, Ubuntu, sans-serif" font-size="18" font-weight="800">{title}</text>
  <rect x="26" y="46" width="118" height="22" rx="5" fill="#161B22" stroke="{accent}" stroke-opacity="0.5"/>
  <text x="85" y="61" text-anchor="middle" fill="{accent}" font-family="Consolas, monospace" font-size="11" font-weight="700">{tag1}</text>
  <rect x="152" y="46" width="128" height="22" rx="5" fill="#161B22" stroke="#7B2CBF" stroke-opacity="0.6"/>
  <text x="216" y="61" text-anchor="middle" fill="#D8B4FE" font-family="Consolas, monospace" font-size="11" font-weight="700">{tag2}</text>

  <text x="26" y="95" fill="#8B949E" font-family="Segoe UI, Ubuntu, sans-serif" font-size="12.5">{subtitle}</text>

  <g transform="translate(465, 18)">
    <rect x="0" y="0" width="108" height="66" rx="8" fill="#161B22" stroke="#21262D"/>
    <text x="54" y="24" text-anchor="middle" fill="#8B949E" font-family="Consolas, monospace" font-size="10">{m1_lbl}</text>
    <text x="54" y="50" text-anchor="middle" fill="#27C93F" font-family="Consolas, monospace" font-size="17" font-weight="800">{m1_val}</text>

    <rect x="118" y="0" width="108" height="66" rx="8" fill="#161B22" stroke="#21262D"/>
    <text x="172" y="24" text-anchor="middle" fill="#8B949E" font-family="Consolas, monospace" font-size="10">{m2_lbl}</text>
    <text x="172" y="50" text-anchor="middle" fill="#00F5D4" font-family="Consolas, monospace" font-size="17" font-weight="800">{m2_val}</text>

    <rect x="236" y="0" width="118" height="66" rx="8" fill="#161B22" stroke="#21262D"/>
    <text x="295" y="24" text-anchor="middle" fill="#8B949E" font-family="Consolas, monospace" font-size="10">{m3_lbl}</text>
    <text x="295" y="50" text-anchor="middle" fill="#FFD166" font-family="Consolas, monospace" font-size="17" font-weight="800">{m3_val}</text>
  </g>

  <text x="816" y="104" text-anchor="end" fill="#8B949E" font-family="Consolas, monospace" font-size="11">★ {stars} LIVE</text>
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

        # Count commits on default branch via contributors endpoint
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
    print(f"Generated standard rank SVGs: Stars={total_stars} Followers={followers} Commits={total_commits} PRs={total_prs} Grade={grade} (Top {top_pct}%)")
    (out_dir / "live-langs.svg").write_text(render_langs_svg(lang_bytes, now_str), encoding="utf-8")
    (out_dir / "live-badges.svg").write_text(render_header_badges_svg(followers, total_stars, public_repos), encoding="utf-8")

    (out_dir / "flagship-scalper.svg").write_text(
        render_flagship_svg(
            title="⚡ xauusd-scalping-ea — QuantSMC v4.0 Institutional Engine",
            subtitle="7-Class OOP MQL5 • Tick Ring Buffer • Sweep + MSS + FVG/OB • Fractional Kelly • 3-Tier Scaling",
            accent="#00F5D4",
            tag1="MQL5 OOP",
            tag2="2,626 LOC",
            m1_lbl="WIN RATE (15M)",
            m1_val="61.00%",
            m2_lbl="PROFIT FACTOR",
            m2_val="1.736",
            m3_lbl="MAX DRAWDOWN",
            m3_val="3.33%",
            stars=repo_stars.get("xauusd-scalping-ea", 0),
        ),
        encoding="utf-8",
    )
    (out_dir / "flagship-quant.svg").write_text(
        render_flagship_svg(
            title="📈 quant-trade-engine — 5-Year XAUUSD Backtester & EA Suite",
            subtitle="5-Year D1 Swing & M5/M15/H1 Multi-Regime Stress Suite • 5%–50% Drawdown Guard",
            accent="#7B2CBF",
            tag1="PYTHON + MQL5",
            tag2="PYTEST CI",
            m1_lbl="5Y WIN RATE",
            m1_val="66.67%",
            m2_lbl="PROFIT FACTOR",
            m2_val="3.60",
            m3_lbl="5Y MAX DD",
            m3_val="2.97%",
            stars=repo_stars.get("quant-trade-engine", 0),
        ),
        encoding="utf-8",
    )
    (out_dir / "flagship-tv.svg").write_text(
        render_flagship_svg(
            title="📊 tv-smc-structure-pro — TradingView SMC & Strategy Suite",
            subtitle="MTF Trend Dashboard (M15–W1) • Auto Swing Trendlines • CHoCH / BoS • Demand & Supply Zones",
            accent="#00BBF9",
            tag1="PINE SCRIPT V5",
            tag2="TRADINGVIEW",
            m1_lbl="MTF MATRIX",
            m1_val="5 TFs",
            m2_lbl="SCALING TIERS",
            m2_val="3-TIER",
            m3_lbl="MAX RUNNER",
            m3_val="4.0R",
            stars=repo_stars.get("tv-smc-structure-pro", 0),
        ),
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
