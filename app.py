from __future__ import annotations
import textwrap
import json
import re
from pathlib import Path
import streamlit as st
import streamlit.components.v1 as components
import altair as alt

from src.spec import (
    NORMAL_PROB_DENOM,
    RUSH_PROB_DENOM,
    ST_SPINS,
    NORMAL_FISH_CUE_SPECS,
    NORMAL_FISH_CUE_WEIGHTS,
    normal_red_cutin_confidence,
    ST_CONTINUATION_RATE,
    EXPECTED_RUSH_HITS,
    THEORETICAL_NORMAL_AVG,
    THEORETICAL_RUSH_AVG,
    THEORETICAL_TOTAL_AVG,
    NORMAL_FIRST_HIT_TABLE,
    RUSH_PAYOUTS,
    MAX_RESERVE,
    RESERVE_HOLD_INTERVAL_SEC,
    RANK_BORDERS,
    PUSH_SIGNAL_LEVELS,
    RESERVE_COLOR_SPECS,
    normal_first_hit_band_probability,
)
from src.simulation import run_million_simulation
from src.ranking_entries import fetch_entries, is_service_role_key


def get_supabase_config() -> tuple[str, str]:
    """公開用のSupabase URLとPublishable/anon keyのみを取得する。"""
    try:
        cfg = st.secrets.get("supabase", {})
        url = str(cfg.get("url", "")).strip().rstrip("/")
        key = str(cfg.get("publishable_key", cfg.get("anon_key", ""))).strip()
    except Exception:
        return "", ""
    # These credentials are injected into the browser iframe. Reject both
    # modern secret keys and legacy service_role JWTs before client exposure.
    if not url.startswith("https://") or not key or is_service_role_key(key):
        return "", ""
    return url, key

st.set_page_config(
    page_title="PACHI RUSH ARENA",
    page_icon="🎣",
    layout="wide",
    initial_sidebar_state="collapsed",
)

st.markdown(
    """
    <style>
    .stApp {
        background: radial-gradient(circle at top, #131b3a 0%, #070913 70%);
        color: #f8fafc;
    }
    header[data-testid="stHeader"] { background: transparent; }
    .block-container { padding-top: 1.0rem; padding-bottom: 2rem; max-width: 1120px; }
    [data-testid="stTabs"] [role="tablist"],
    [data-testid="stTabs"] [data-baseweb="tab-list"] {
        gap: .45rem;
        border-bottom: 1px solid #64748b;
    }
    [data-testid="stTabs"] button[role="tab"],
    [data-testid="stTabs"] button[data-baseweb="tab"],
    [data-testid="stTabs"] [data-baseweb="tab"] {
        font-weight: 800 !important;
        font-size: 1rem !important;
        color: #f8fafc !important;
        -webkit-text-fill-color: #f8fafc !important;
        background: #172033 !important;
        border: 1px solid #64748b !important;
        border-bottom: 3px solid transparent !important;
        border-radius: 10px 10px 0 0 !important;
        opacity: 1 !important;
        white-space: nowrap;
    }
    [data-testid="stTabs"] button[role="tab"] *,
    [data-testid="stTabs"] button[data-baseweb="tab"] *,
    [data-testid="stTabs"] [data-baseweb="tab"] * {
        color: #f8fafc !important;
        -webkit-text-fill-color: #f8fafc !important;
        opacity: 1 !important;
    }
    [data-testid="stTabs"] button[aria-selected="true"],
    [data-testid="stTabs"] [data-baseweb="tab"][aria-selected="true"] {
        background: #334155 !important;
        border-bottom: 3px solid #facc15 !important;
    }
    [data-testid="stTabs"] button[aria-selected="true"] *,
    [data-testid="stTabs"] [data-baseweb="tab"][aria-selected="true"] * {
        color: #fde047 !important;
        -webkit-text-fill-color: #fde047 !important;
    }
    [data-testid="stTabs"] button[role="tab"]:focus-visible,
    [data-testid="stTabs"] [data-baseweb="tab"]:focus-visible {
        outline: 3px solid #38bdf8 !important;
        outline-offset: 2px;
    }
    [data-testid="stExpander"] details,
    [data-testid="stExpander"] details > summary {
        background: #172033 !important;
        border-color: #64748b !important;
        color: #f8fafc !important;
    }
    [data-testid="stExpander"] details > summary *,
    [data-testid="stExpander"] details > summary p {
        color: #f8fafc !important;
        -webkit-text-fill-color: #f8fafc !important;
        opacity: 1 !important;
        font-weight: 700 !important;
    }
    @media (max-width: 640px) {
        [data-testid="stTabs"] button[role="tab"], [data-testid="stTabs"] [data-baseweb="tab"] { font-size: .88rem !important; padding-inline: .55rem !important; }
    }
    .stMarkdown, .stMarkdown p, .stMarkdown li, .stMarkdown td, .stMarkdown th,
    div[data-testid="stMetricLabel"], div[data-testid="stMetricValue"], div[data-testid="stMetricDelta"] {
        color: #f8fafc !important;
    }
    [data-testid="stMetricLabel"], [data-testid="stMetricLabel"] *,
    [data-testid="stMetricLabel"] p,
    [data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] *,
    [data-testid="stCaptionContainer"] p {
        color: #e2e8f0 !important;
        opacity: 1 !important;
    }
    [data-testid="stMetricDelta"] {
        color: #a7f3d0 !important;
        background: rgba(6, 78, 59, .82) !important;
        border-radius: 999px !important;
        padding: 2px 8px !important;
        opacity: 1 !important;
    }
    [data-testid="stMetricDelta"] * { color: #a7f3d0 !important; opacity: 1 !important; }
    div[data-testid="stVegaLiteChart"] svg text { fill: #f8fafc !important; }
    .stMarkdown h3, .stMarkdown h4 { color: #facc15 !important; }
    .stMarkdown strong { color: #67e8f9 !important; }
    /* st.table は Markdown の子要素ではないため、表セルにも明示的に高コントラスト色を適用 */
    div[data-testid="stTable"] table,
    div[data-testid="stTable"] thead,
    div[data-testid="stTable"] tbody,
    div[data-testid="stTable"] tr,
    div[data-testid="stTable"] th,
    div[data-testid="stTable"] td,
    table, thead, tbody, tr, th, td {
        color: #f8fafc !important;
    }
    div[data-testid="stTable"] th { color: #fde68a !important; font-weight: 800 !important; }
    div[data-testid="stTable"] td { color: #f8fafc !important; }
    div[data-testid="stTable"] tbody tr:nth-child(odd) { background-color: rgba(30, 41, 59, .72) !important; }
    div[data-testid="stTable"] tbody tr:nth-child(even) { background-color: rgba(15, 23, 42, .92) !important; }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_data(show_spinner="100万試行シミュレーションを自動演算中...")
def get_cached_simulation():
    return run_million_simulation(trials=1_000_000, seed=20261210)


@st.cache_data(ttl=20, show_spinner=False)
def get_cached_rankings(supabase_url: str, anon_key: str, page: int = 1, payout=None, played_on=None):
    return fetch_entries(supabase_url, anon_key, page=page, payout=payout, played_on=played_on)


GAME_HTML = textwrap.dedent(
    """
    <!DOCTYPE html>
    <html lang="ja">
    <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no" />
    <style>
      :root {
        --bg-panel: #0f172a;
        --neon-cyan: #38bdf8;
        --neon-pink: #f43f5e;
        --neon-gold: #facc15;
        --neon-green: #4ade80;
      }
      * { box-sizing: border-box; -webkit-tap-highlight-color: transparent; }
      .cabinet, .lcd-screen, .reels-wrap, .reserve-area, .action-area, .dart-overlay, .flick-pad,
      .main-btn, .push-button {
        user-select:none; -webkit-user-select:none; -webkit-touch-callout:none;
      }
      .lcd-screen, .dart-overlay, .flick-pad, .main-btn { touch-action:none; }
      .charge-pulse { animation: chargePulse .32s ease-out; }
      @keyframes chargePulse { 0%{filter:brightness(1);box-shadow:0 0 0 0 rgba(56,189,248,.0)} 45%{filter:brightness(1.8);box-shadow:0 0 0 13px rgba(56,189,248,.22)} 100%{filter:brightness(1);box-shadow:0 0 0 0 rgba(56,189,248,0)} }
      .final-stage { border-color:#f87171 !important; background:linear-gradient(90deg,rgba(127,29,29,.7),rgba(15,23,42,.92),rgba(127,29,29,.7)) !important; animation:finalPulse .75s ease-in-out infinite alternate; }
      @keyframes finalPulse { from{filter:brightness(.8)} to{filter:brightness(1.45)} }
      .lcd-screen.final-judgement { animation: finalFlash .7s steps(2,end) infinite; }
      @keyframes finalFlash { 0%,100%{filter:brightness(.62) saturate(1.2)} 50%{filter:brightness(1.2) saturate(1.8)} }
      .divine-777 { position:absolute; inset:0; z-index:24; display:none; flex-direction:column; align-items:center; justify-content:center; text-align:center; background:radial-gradient(circle,#fff7ad 0%,#b45309 35%,#090d16 78%); color:#fff; text-shadow:0 0 16px #facc15,0 0 32px #fff; }
      .divine-777.active { display:flex; animation:divineReveal 1.1s ease-out both; }
      .divine-777 strong { font-size:clamp(34px,8vw,68px); color:#fff7ad; }
      .divine-777 span { font-size:clamp(18px,4vw,30px); font-weight:1000; }
      @keyframes divineReveal { 0%{opacity:0;transform:scale(1.5);filter:brightness(3)} 100%{opacity:1;transform:scale(1);filter:brightness(1)} }
      .puchun-overlay { position:absolute; inset:0; z-index:30; display:none; align-items:center; justify-content:center; overflow:hidden; background:#000; pointer-events:none; }
      .puchun-overlay.active { display:flex; animation:puchunCollapse .28s cubic-bezier(.15,.85,.3,1) forwards; }
      @keyframes puchunCollapse {
        0% { background:radial-gradient(circle,#fff 0%,#000 100%); clip-path:ellipse(100% 100% at 50% 50%); }
        35% { background:radial-gradient(circle,#fff 35%,#000 100%); clip-path:ellipse(100% 7% at 50% 50%); }
        75% { background:#fff; clip-path:ellipse(6px 6px at 50% 50%); }
        100% { background:#000; clip-path:ellipse(0 0 at 50% 50%); }
      }
      .puchun-flash { position:absolute; inset:0; z-index:31; display:none; background:#fff; pointer-events:none; }
      .puchun-flash.active { display:block; animation:puchunWhiteout 1.15s cubic-bezier(.1,.8,.2,1) forwards; }
      @keyframes puchunWhiteout { 0%{opacity:1;filter:brightness(2.2)} 25%{opacity:.95} 100%{opacity:0} }
      .puchun-caption { position:absolute; inset:0; z-index:32; display:none; align-items:center; justify-content:center; color:#fde047; font-size:clamp(24px,5vw,40px); font-weight:950; text-align:center; text-shadow:0 0 18px #ff0055,0 0 36px #fff; pointer-events:none; }
      .puchun-caption.active { display:flex; animation:puchunCaptionPulse .35s ease-in-out infinite alternate; }
      .puchun-caption.revival {
        color: transparent;
        font-size: clamp(64px, 14vw, 110px);
        font-weight: 1000;
        letter-spacing: 0.12em;
        background: linear-gradient(
          90deg,
          #ff0000 0%,
          #ff8c00 14%,
          #ffff00 28%,
          #00ff66 42%,
          #00e5ff 56%,
          #3155ff 70%,
          #b000ff 84%,
          #ff1493 100%
        );
        background-size: 300% 100%;
        background-clip: text;
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        filter:
          drop-shadow(0 0 5px #ffffff)
          drop-shadow(0 0 12px #fff000)
          drop-shadow(0 0 25px #ff00ff)
          drop-shadow(0 0 45px #00eaff);
      }

      .puchun-caption.revival.active {
        animation:
          puchunCaptionPulse .35s ease-in-out infinite alternate,
          revivalRainbow 1s linear infinite;
      }

      @keyframes revivalRainbow {
        to {
          background-position: 300% 0;
        }
      }

      @keyframes puchunCaptionPulse { from{transform:scale(.95)} to{transform:scale(1.08)} }
      body {
        margin: 0;
        font-family: 'Hiragino Kaku Gothic ProN', 'Yu Gothic', system-ui, sans-serif;
        background: transparent;
        color: #f8fafc;
        overflow-x: hidden;
      }
      .cabinet {
        width: 100%;
        max-width: 780px;
        margin: 0 auto;
        background: linear-gradient(160deg, #1e1b4b 0%, #090d16 55%, #1f102c 100%);
        border: 3px solid #facc15;
        border-radius: 24px;
        box-shadow: 0 0 35px rgba(250, 204, 21, 0.25), inset 0 0 25px rgba(56, 189, 248, 0.2);
        padding: 14px;
        position: relative;
        transition: transform 0.05s;
      }
      .cabinet.shake {
        animation: cabinetShake 0.48s cubic-bezier(.36,.07,.19,.97) both;
        filter: saturate(1.45) brightness(1.12);
      }
      @keyframes cabinetShake {
        10%, 90% { transform: translate3d(-7px, -5px, 0) rotate(-1deg); }
        20%, 80% { transform: translate3d(9px, 6px, 0) rotate(1deg); }
        30%, 50%, 70% { transform: translate3d(-12px, -7px, 0) rotate(-1.5deg); }
        40%, 60% { transform: translate3d(12px, 7px, 0) rotate(1.5deg); }
      }
      .rainbow-flash {
        animation: rainbowBg 0.42s linear infinite !important;
      }
      @keyframes rainbowBg {
        0% { box-shadow: 0 0 55px #ff0055, inset 0 0 40px #ff0055; border-color: #ff0055; }
        20% { box-shadow: 0 0 55px #ff8800, inset 0 0 40px #ff8800; border-color: #ff8800; }
        40% { box-shadow: 0 0 55px #facc15, inset 0 0 40px #facc15; border-color: #facc15; }
        60% { box-shadow: 0 0 55px #22c55e, inset 0 0 40px #22c55e; border-color: #22c55e; }
        80% { box-shadow: 0 0 55px #38bdf8, inset 0 0 40px #38bdf8; border-color: #38bdf8; }
        100% { box-shadow: 0 0 55px #e879f9, inset 0 0 40px #e879f9; border-color: #e879f9; }
      }

      /* 上部ステータスバー */
      .hud-sticky {
        position: sticky;
        top: 0;
        z-index: 60;
        padding: 8px 0 2px;
        background: linear-gradient(180deg, rgba(7,9,19,.98), rgba(7,9,19,.92));
        backdrop-filter: blur(12px);
      }
      .hud {
        display: grid;
        grid-template-columns: repeat(4, 1fr);
        gap: 8px;
        margin-bottom: 10px;
      }
      .hud-card {
        background: rgba(15, 23, 42, 0.9);
        border: 1px solid rgba(148, 163, 184, 0.35);
        border-radius: 12px;
        padding: 6px 8px;
        text-align: center;
      }
      .hud-label { font-size: 11px; color: #94a3b8; font-weight: 700; }
      .hud-val { font-size: 18px; font-weight: 900; color: #facc15; margin-top: 2px; }
      .hud-val.rush-active { color: #fb7185; text-shadow: 0 0 12px #fb7185; }
      .rank-progress { margin:0 0 12px; padding:9px 12px; border:1px solid rgba(250,204,21,.48); border-radius:12px; background:linear-gradient(100deg,rgba(30,41,59,.96),rgba(30,27,75,.9)); }
      .rank-progress-head { display:flex; justify-content:space-between; gap:10px; font-size:12px; font-weight:900; color:#fde68a; }
      .rank-progress-track { height:8px; margin-top:7px; overflow:hidden; border-radius:99px; background:#334155; }
      .rank-progress-fill { height:100%; width:0%; border-radius:99px; background:linear-gradient(90deg,#38bdf8,#a78bfa,#facc15); transition:width .35s ease; box-shadow:0 0 12px #facc15; }
      .milestone-overlay { position:absolute; inset:0; z-index:35; display:none; align-items:center; justify-content:center; flex-direction:column; gap:10px; text-align:center; padding:18px; background:radial-gradient(circle at center,rgba(88,28,135,.96),rgba(2,6,23,.97) 72%); pointer-events:none; }
      .milestone-overlay.active { display:flex; animation:milestoneIn .42s cubic-bezier(.16,1,.3,1) both; }
      .milestone-title { font-size:clamp(30px,7vw,58px); font-weight:1000; color:#fef08a; text-shadow:0 0 12px #facc15,0 0 32px #f97316; }
      .milestone-sub { font-size:clamp(16px,3.5vw,25px); font-weight:900; color:#fff; }
      .milestone-note { font-size:13px; color:#bae6fd; font-weight:800; }
      .over-milestone-overlay { position:absolute; inset:0; z-index:36; display:none; align-items:center; justify-content:center; flex-direction:column; gap:12px; text-align:center; padding:18px; background:radial-gradient(circle at center,rgba(30,41,90,.97),rgba(2,6,23,.98) 72%); pointer-events:none; }
      .over-milestone-overlay.active { display:flex; animation:milestoneIn .42s cubic-bezier(.16,1,.3,1) both; }
      .over-milestone-title { font-size:clamp(38px,9vw,76px); line-height:1.12; font-weight:1000; letter-spacing:.02em; background:linear-gradient(100deg,#ff3b3b 0%,#ff9f1c 16%,#fff23b 32%,#43e66b 48%,#38d9ff 64%,#6675ff 80%,#ed55ff 100%); background-size:250% 100%; background-clip:text; -webkit-background-clip:text; color:transparent; -webkit-text-fill-color:transparent; filter:drop-shadow(0 0 10px rgba(255,255,255,.55)) drop-shadow(0 0 24px rgba(168,85,247,.8)); animation:rainbowSweep 1.6s linear infinite; }
      .over-milestone-sub { color:#fff; font-size:clamp(16px,3.8vw,26px); font-weight:900; text-shadow:0 0 12px #38bdf8,0 0 24px #a855f7; }
      @keyframes rainbowSweep { to { background-position:250% 0; } }
      @keyframes milestoneIn { from{opacity:0;transform:scale(.55);filter:brightness(2.5)} to{opacity:1;transform:scale(1);filter:brightness(1)} }

      /* モード・音量バー */
      /* PC・スマホ共通の文字コントラスト */
      .stMarkdown, .stMarkdown p, .stMarkdown li, .stMarkdown strong,
      div[data-testid="stMetricLabel"], div[data-testid="stMetricValue"],
      div[data-testid="stMetricDelta"] { color: #f8fafc !important; }
      div[data-testid="stDataFrame"], div[data-testid="stTable"] { color: #f8fafc !important; }
    [data-testid="stMarkdownContainer"] p, [data-testid="stMarkdownContainer"] li,
    [data-testid="stMarkdownContainer"] h1, [data-testid="stMarkdownContainer"] h2,
    [data-testid="stMarkdownContainer"] h3 { color: #f8fafc !important; }
      .control-bar {
        display: flex;
        flex-wrap: wrap;
        gap: 8px;
        align-items: center;
        justify-content: space-between;
        background: rgba(15, 23, 42, 0.8);
        border-radius: 12px;
        padding: 8px 10px;
        margin-bottom: 10px;
        font-size: 12px;
      }
      select {
        background: #1e293b;
        color: #f8fafc;
        border: 1px solid #38bdf8;
        border-radius: 8px;
        padding: 4px 6px;
        font-weight: 700;
        font-size: 12px;
      }
      .sound-test-btn {
        background: linear-gradient(90deg, #ec4899, #8b5cf6);
        color: #fff;
        border: none;
        border-radius: 8px;
        padding: 4px 10px;
        font-size: 11px;
        font-weight: 800;
        cursor: pointer;
      }

      /* 液晶ステージ */
      .lcd-screen {
        position: relative;
        height: 390px;
        border-radius: 18px;
        background: radial-gradient(circle at 50% 35%, #1d4ed8 0%, #090d16 80%);
        border: 2px solid #38bdf8;
        overflow: hidden;
        display: flex;
        flex-direction: column;
        justify-content: space-between;
        padding: 12px;
      }
      .lcd-screen.rush-bg {
        background: radial-gradient(circle at 50% 35%, #be123c 0%, #170614 82%);
        border-color: #fb7185;
      }

      /* キャラクター「爆釣少女ルナ」エリア */
      .char-banner {
        display: flex;
        align-items: center;
        justify-content: space-between;
        background: rgba(2, 6, 23, 0.72);
        border: 1px solid rgba(56, 189, 248, 0.45);
        border-radius: 12px;
        padding: 6px 12px;
        z-index: 3;
      }
      .char-avatar {
        font-size: 28px;
        filter: drop-shadow(0 0 8px #38bdf8);
      }
      .char-serif {
        font-size: 13px;
        font-weight: 800;
        color: #e0f2fe;
        flex: 1;
        margin-left: 10px;
      }
      .stage-badge {
        background: linear-gradient(90deg, #0284c7, #6366f1);
        padding: 3px 10px;
        border-radius: 999px;
        font-size: 11px;
        font-weight: 900;
        white-space: nowrap;
      }

      /* 3連デジタル図柄 */
      .reels-wrap {
        display: flex;
        justify-content: center;
        align-items: center;
        gap: 14px;
        margin: auto 0;
        z-index: 3;
      }
      .reel {
        width: 98px;
        height: 122px;
        background: linear-gradient(180deg, #020617 0%, #1e293b 50%, #020617 100%);
        border: 3px solid #94a3b8;
        border-radius: 16px;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 64px;
        font-weight: 900;
        color: #38bdf8;
        text-shadow: 0 0 18px rgba(56, 189, 248, 0.85);
        box-shadow: inset 0 0 18px rgba(0,0,0,0.9);
        transition: transform 0.12s, border-color 0.2s;
      }
      .reel.digit-1 { color:#fb7185; text-shadow:0 0 18px #fb7185; }
      .reel.digit-2 { color:#fb923c; text-shadow:0 0 18px #fb923c; }
      .reel.digit-3 { color:#facc15; text-shadow:0 0 18px #facc15; }
      .reel.digit-4 { color:#4ade80; text-shadow:0 0 18px #4ade80; }
      .reel.digit-5 { color:#38bdf8; text-shadow:0 0 18px #38bdf8; }
      .reel.digit-6 { color:#818cf8; text-shadow:0 0 18px #818cf8; }
      .reel.digit-7 { color:#f0abfc; text-shadow:0 0 18px #f0abfc; }
      .reel.digit-8 { color:#2dd4bf; text-shadow:0 0 18px #2dd4bf; }
      .reel.digit-9 { color:#e2e8f0; text-shadow:0 0 18px #e2e8f0; }
      .reel.seven {
        color: #facc15;
        border-color: #facc15;
        text-shadow: 0 0 26px #ef4444, 0 0 12px #facc15;
      }
      .reel.spinning {
        filter: blur(1.5px);
        transform: scale(0.97);
      }

      /* 釣りバトルリーチ画面 */
      .fishing-overlay {
        position: absolute;
        inset: 0;
        background: linear-gradient(180deg, rgba(6, 18, 42, 0.95) 0%, rgba(3, 45, 78, 0.97) 100%);
        z-index: 10;
        display: none;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        padding: 14px;
        text-align: center;
      }
      .fishing-overlay.active { display: flex; }
      .fish-stars { font-size: 22px; color: #facc15; letter-spacing: 3px; margin-bottom: 4px; }
      .fish-title { font-size: 20px; font-weight: 900; color: #fff; text-shadow: 0 0 12px #38bdf8; }
      .fish-visual { font-size: 66px; margin: 8px 0; animation: fishSwim 0.45s ease-in-out infinite alternate; }
      .fish-confidence { margin:6px 0 2px; padding:7px 14px; border:1px solid #67e8f9; border-radius:999px; background:#082f49; color:#ecfeff; font-size:16px; font-weight:1000; line-height:1.25; box-shadow:0 0 14px rgba(34,211,238,.35); }
      .fish-confidence:empty { display:none; }
      @keyframes fishSwim {
        from { transform: translateX(-14px) rotate(-6deg); }
        to { transform: translateX(14px) rotate(6deg); }
      }
      .cutin-badge {
        display: inline-block;
        padding: 3px 12px;
        border-radius: 999px;
        font-size: 12px;
        font-weight: 900;
        margin-bottom: 6px;
        background: #334155;
        color: #e2e8f0;
      }
      .cutin-badge.red { background: #dc2626; color: #fff; box-shadow: 0 0 12px #ef4444; }
      .cutin-badge.rainbow {
        background: linear-gradient(90deg, #ff0055, #facc15, #22c55e, #38bdf8, #e879f9);
        color: #090d16;
        box-shadow: 0 0 16px #fff;
      }
      .tension-bar-bg {
        width: 82%;
        height: 16px;
        background: #0f172a;
        border-radius: 999px;
        border: 2px solid #38bdf8;
        overflow: hidden;
        margin-top: 6px;
      }
      .tension-bar-fill {
        height: 100%;
        width: 0%;
        background: linear-gradient(90deg, #22c55e, #facc15, #ef4444);
        transition: width 0.22s;
      }

      /* フリック投擲ルーレット式・円形ルーレット */
      .dart-overlay {
        position: absolute;
        inset: 0;
        background: rgba(5, 8, 20, 0.96);
        z-index: 20;
        display: none;
        flex-direction: column;
        align-items: center;
        justify-content: space-between;
        padding: 10px;
        touch-action: none;
      }
      .dart-overlay.active { display: flex; }
      .dart-header {
        font-size: 15px;
        font-weight: 900;
        color: #facc15;
        text-shadow: 0 0 10px #f43f5e;
      }
      .wheel-stage {
        position: relative;
        width: 215px;
        height: 215px;
        display: flex;
        align-items: center;
        justify-content: center;
      }
      canvas#rouletteCanvas {
        width: 215px;
        height: 215px;
        border-radius: 50%;
        box-shadow: 0 0 28px rgba(250, 204, 21, 0.6);
      }
      .dart-pin {
        position: absolute;
        top: -8px;
        left: 50%;
        transform: translateX(-50%);
        font-size: 30px;
        filter: drop-shadow(0 4px 6px #000);
        transition: top 0.16s cubic-bezier(.17,.89,.32,1.49);
        z-index: 5;
      }
      .dart-pin.stuck { top: 28px; }
      .flick-pad {
        width: 92%;
        padding: 10px;
        border-radius: 14px;
        border: 2px dashed #facc15;
        background: rgba(250, 204, 21, 0.14);
        text-align: center;
        font-size: 13px;
        font-weight: 900;
        color: #fef08a;
        cursor: pointer;
        user-select: none;
      }

      /* サプライズ＆大当たりレインボー祝福オーバーレイ */
      .surprise-popup {
        position: absolute;
        inset: 0;
        display: none;
        align-items: center;
        justify-content: center;
        gap: clamp(4px,3vw,26px);
        background: radial-gradient(circle,#7f1d1d 0%,rgba(0,0,0,.96) 72%);
        z-index: 15;
        pointer-events: none;
      }
      .surprise-eye { width:min(47vw,270px); filter:drop-shadow(0 0 22px #ef4444); animation:eyeJolt .18s steps(2,end) infinite; }
      .surprise-hand { width:min(40vw,230px); filter:drop-shadow(0 0 18px #f8fafc); animation:handStrike .5s cubic-bezier(.12,.84,.24,1) both; }
      @keyframes eyeJolt { 50%{transform:translate(4px,-3px) scale(1.05)} }
      @keyframes handStrike { from{transform:translate(80px,120px) rotate(20deg) scale(.45);opacity:.2} to{transform:translate(0,0) rotate(0) scale(1);opacity:1} }
      .surprise-popup.active { display: flex; animation: surpriseStrike .72s cubic-bezier(.1,.9,.2,1) both; }
      @keyframes surpriseStrike {
        0% { opacity:0; transform:scale(2.8) rotate(-18deg); filter:brightness(3); }
        18% { opacity:1; transform:scale(.82) rotate(5deg); filter:brightness(1.8); }
        35% { transform:scale(1.18) rotate(-3deg); }
        100% { opacity:1; transform:scale(1) rotate(0); filter:brightness(1); }
      }

      .jackpot-banner {
        position: absolute;
        inset: 0;
        display: none;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        z-index: 25;
        text-align: center;
        pointer-events: none;
        overflow: hidden;
      }
      .jackpot-banner.active { display: flex; }

      /* 液晶全面レインボー回転サンバースト背景 */
      .rainbow-sunburst {
        position: absolute;
        inset: -50%;
        background: conic-gradient(
          from 0deg,
          rgba(255, 0, 85, 0.72),
          rgba(255, 153, 0, 0.72),
          rgba(250, 204, 21, 0.75),
          rgba(34, 197, 94, 0.72),
          rgba(56, 189, 248, 0.75),
          rgba(168, 85, 247, 0.75),
          rgba(255, 0, 85, 0.72)
        );
        animation: spinSunburst 2.2s linear infinite;
        z-index: 1;
      }
      @keyframes spinSunburst {
        from { transform: rotate(0deg) scale(1.2); }
        to { transform: rotate(360deg) scale(1.2); }
      }
      .jackpot-content {
        position: relative;
        z-index: 3;
        background: rgba(2, 6, 23, 0.72);
        border: 3px solid #fff;
        border-radius: 22px;
        padding: 16px 26px;
        box-shadow: 0 0 35px #fff, 0 0 60px #facc15;
        animation: popCelebrate 0.35s cubic-bezier(.17,.89,.32,1.49);
      }
      @keyframes popCelebrate {
        from { transform: scale(0.4); opacity: 0; }
        to { transform: scale(1); opacity: 1; }
      }
      .jackpot-big {
        font-size: 58px;
        font-weight: 900;
        background: linear-gradient(90deg, #ff5588, #facc15, #4ade80, #38bdf8, #f0abfc);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        filter: drop-shadow(0 2px 10px rgba(255,255,255,0.85));
      }
      .sparkle-particle {
        position: absolute;
        z-index: 2;
        font-size: 24px;
        animation: floatSparkle 1.4s ease-out forwards;
      }
      @keyframes floatSparkle {
        0% { transform: translate(0, 0) scale(0.4) rotate(0deg); opacity: 1; }
        100% { transform: translate(var(--dx), var(--dy)) scale(1.5) rotate(240deg); opacity: 0; }
      }

      /* RUSH: 画面中央の大保留1個＋残り保留の小さな予告列 */
      .reserve-area { display:flex; flex-direction:column; align-items:center; justify-content:center; gap:6px; min-height:146px; padding:10px 12px; z-index:4; }
      .reserve-label { display:block; color:#fef3c7 !important; font-size:12px; font-weight:1000; letter-spacing:.16em; }
      .main-hold-card { --hold-color:#94a3b8; position:relative; isolation:isolate; overflow:visible; width:min(230px,62vw); height:120px; display:flex; flex-direction:column; align-items:center; justify-content:center; gap:2px; border:3px solid rgba(255,255,255,.98); border-radius:19px; color:#101827; background:linear-gradient(145deg,#f8fafc,#cbd5e1); box-shadow:0 0 30px var(--hold-color),inset 0 0 14px rgba(255,255,255,.8); transform:perspective(120px) rotateX(4deg); transition:background .2s,box-shadow .2s; }
      .main-hold-card::before { content:""; position:absolute; inset:-8px; z-index:-1; border:2px solid var(--hold-color); border-radius:26px; opacity:.78; pointer-events:none; animation:holdElectric 1.25s ease-out infinite; }
      @keyframes holdElectric { 0%{transform:scale(.98);opacity:.8;box-shadow:0 0 8px var(--hold-color)} 100%{transform:scale(1.08);opacity:.12;box-shadow:0 0 24px var(--hold-color)} }
      .main-hold-card small { font-size:13px; font-weight:900; letter-spacing:.06em; }
      .main-hold-card strong { font-size:clamp(36px,9vw,54px); line-height:1; font-weight:1000; text-shadow:0 1px 0 rgba(255,255,255,.65); }
      .main-hold-card span { font-size:13px; font-weight:1000; }
      .main-hold-card.hold-idle { color:#cbd5e1; background:linear-gradient(145deg,#1e293b,#0f172a); border-style:dashed; box-shadow:inset 0 0 18px #000; }
      .main-hold-card.hold-white { --hold-color:#e2e8f0; background:linear-gradient(145deg,#fff,#cbd5e1); }
      .main-hold-card.hold-blue { --hold-color:#38bdf8; background:linear-gradient(145deg,#bae6fd,#38bdf8); }
      .main-hold-card.hold-green { --hold-color:#4ade80; background:linear-gradient(145deg,#bbf7d0,#4ade80); }
      .main-hold-card.hold-red { --hold-color:#fb7185; background:linear-gradient(145deg,#fecdd3,#fb7185); }
      .main-hold-card.hold-rainbow { --hold-color:#facc15; background:linear-gradient(110deg,#fb7185,#facc15,#4ade80,#38bdf8,#c084fc); animation:rainbowHold .8s linear infinite alternate; }
      @keyframes rainbowHold { to{filter:hue-rotate(35deg) brightness(1.16);transform:perspective(120px) rotateX(-4deg) scale(1.04)} }
      .reserve-dots { display:flex; justify-content:center; align-items:center; flex-wrap:wrap; gap:7px; min-height:32px; max-width:280px; width:100%; margin:0 auto; }
      .queued-hold { width:20px; height:20px; flex:0 0 20px; border:2px solid rgba(255,255,255,.98); border-radius:50%; box-shadow:0 0 12px currentColor,inset 0 0 5px rgba(255,255,255,.7); }
      .res-dot {
        width: 27px;
        height: 27px;
        border-radius: 8px;
        border: 2px solid rgba(255,255,255,0.82);
        box-shadow: inset 0 2px 3px rgba(255,255,255,.65), inset 0 -4px 6px rgba(0,0,0,.42), 0 0 12px currentColor;
        transform: perspective(70px) rotateX(8deg);
        animation: popIn 0.14s ease-out;
        position: relative;
      }
      .res-dot::after {
        content: "";
        position: absolute;
        inset: 3px 5px auto;
        height: 5px;
        border-radius: 99px;
        background: rgba(255,255,255,.5);
      }
      .res-dot.current { outline: 2px solid #fff; outline-offset: 3px; }
      .push-overlay { position:absolute; inset:0; z-index:22; display:none; align-items:center; justify-content:center; background:rgba(3,7,18,.55); }
      .push-overlay.active { display:flex; }
      .push-button { width:190px; min-height:110px; border-radius:28px; border:5px solid #fff; color:#fff; font-size:34px; font-weight:1000; padding:10px 14px; display:flex; flex-direction:column; align-items:center; justify-content:center; gap:2px; touch-action:manipulation;
        text-shadow:0 3px 8px #000; box-shadow:0 0 25px currentColor, inset 0 0 22px rgba(255,255,255,.55);
        animation:pushPulse .42s ease-in-out infinite alternate; }
      .push-confidence { font-size:14px; line-height:1.2; font-weight:900; color:inherit; text-shadow:0 1px 4px rgba(0,0,0,.9); }
      .push-button.red { background:linear-gradient(145deg,#fb7185,#b91c1c); }
      .push-button.white { background:linear-gradient(145deg,#fff,#94a3b8); color:#111827; text-shadow:none; }
      .push-button.gold { background:linear-gradient(145deg,#fde047,#b45309); }
      .push-button.rainbow { background:linear-gradient(110deg,#fb7185,#facc15,#4ade80,#38bdf8,#c084fc); }
      @keyframes pushPulse { from { transform:scale(.94); filter:brightness(1); } to { transform:scale(1.06); filter:brightness(1.45); } }
      .res-dot.special { animation: reservePulse .75s ease-in-out infinite alternate; }
      @keyframes reservePulse { from { filter:brightness(1); transform:perspective(70px) rotateX(8deg) scale(1); } to { filter:brightness(1.8); transform:perspective(70px) rotateX(8deg) scale(1.12); } }
      @keyframes popIn {
        from { transform: scale(0.3); }
        to { transform: scale(1); }
      }

      /* 操作ボタン（スマホ長押し文字選択抑止・高速連打対応） */
      .action-area {
        margin-top: 12px;
        display: grid;
        grid-template-columns: 1fr;
        gap: 10px;
      }
      .main-btn {
        width: 100%;
        padding: 16px;
        border: none;
        border-radius: 16px;
        font-size: 20px;
        font-weight: 900;
        color: #090d16;
        background: linear-gradient(135deg, #facc15 0%, #f59e0b 100%);
        box-shadow: 0 6px 20px rgba(245, 158, 11, 0.45);
        cursor: pointer;
        user-select: none;
        -webkit-user-select: none;
        -webkit-touch-callout: none;
        touch-action: manipulation;
      }
      .main-btn.rush-mode {
        color: #fff;
        background: linear-gradient(135deg, #f43f5e 0%, #be123c 100%);
        box-shadow: 0 6px 22px rgba(244, 63, 94, 0.55);
      }
      .main-btn:active { transform: scale(0.98); }

      /* 結果サマリーパネル */
      .result-card {
        display: none;
        margin-top: 12px;
        background: rgba(15, 23, 42, 0.96);
        border: 2px solid #facc15;
        border-radius: 16px;
        padding: 14px;
      }
      .result-card.active { display: block; }
      .result-grid {
        display: grid;
        grid-template-columns: repeat(2, 1fr);
        gap: 8px;
        margin: 10px 0;
        font-size: 13px;
      }
      .res-item {
        background: #1e293b;
        padding: 8px 10px;
        border-radius: 10px;
        display: flex;
        justify-content: space-between;
      }
      .share-row {
        display: flex;
        gap: 8px;
        margin-top: 8px;
      }
      .sub-btn {
        flex: 1;
        padding: 10px;
        border-radius: 10px;
        border: none;
        font-weight: 800;
        cursor: pointer;
        text-align: center;
        text-decoration: none;
        font-size: 13px;
      }
      .btn-png { background: linear-gradient(90deg, #facc15, #f59e0b); color: #090d16; }
      .btn-x { background: #000; color: #fff; border: 1px solid #475569; }
      .btn-retry { background: #38bdf8; color: #090d16; }
      .st-stage {
        display:none; margin:8px 0; padding:7px 10px; border-radius:10px;
        background:linear-gradient(90deg,rgba(251,113,133,.25),rgba(250,204,21,.12));
        border:1px solid rgba(251,113,133,.55); color:#fff; text-align:center;
        font-size:12px; font-weight:900; letter-spacing:.04em;
      }
      .st-stage.active { display:block; }
      .reserve-label { color:#e2e8f0 !important; }
      @media (max-width: 560px) {
        .cabinet { padding:8px; border-radius:16px; }
        .hud { grid-template-columns:repeat(2,minmax(0,1fr)); }
        .hud-val { font-size:16px; }
        .control-bar { justify-content:flex-start; }
        .lcd-screen { height:360px; padding:8px; }
        .char-serif { font-size:11px; margin-left:6px; }
        .char-avatar { font-size:22px; }
        .jackpot-big { font-size:38px; }
        .fish-stars { font-size:19px; }
        .fish-title { max-width:92%; font-size:17px; line-height:1.25; }
        .fish-visual { font-size:48px; margin:3px 0; }
        .fish-confidence { font-size:15px; padding:7px 12px; }
        .fishing-overlay { padding:10px; }
        .push-button { width:min(82vw,320px); min-height:112px; font-size:32px; }
        .push-confidence { font-size:15px; }
        .reels-wrap { gap:7px; }
        .reel { width:27vw; max-width:88px; height:108px; font-size:54px; }
        .reserve-area { min-height:128px; gap:2px; }
        .main-hold-card { height:92px; }
        .reserve-dots { gap:7px; min-height:44px; }
        .queued-hold { width:21px; height:21px; flex-basis:21px; }
        .share-row { flex-wrap:wrap; }
        .sub-btn { min-width:30%; }
      }
    </style>
    </head>
    <body>
    <div class="cabinet" id="cabinet">
      <div class="hud-sticky">
      <!-- HUD -->
      <div class="hud">
        <div class="hud-card">
          <div class="hud-label">状態 / ST残</div>
          <div class="hud-val" id="hudState">通常時</div>
        </div>
        <div class="hud-card">
          <div class="hud-label">回転数</div>
          <div class="hud-val" id="hudSpins">0</div>
        </div>
        <div class="hud-card">
          <div class="hud-label">RUSH連チャン</div>
          <div class="hud-val" id="hudHits">0 回</div>
        </div>
        <div class="hud-card">
          <div class="hud-label">TOTAL出玉</div>
          <div class="hud-val" id="hudTotal">0 発</div>
        </div>
      </div>
      <div class="rank-progress" aria-live="polite">
        <div class="rank-progress-head"><span id="rankProgressLabel">現在のRANK：F</span><span id="rankProgressRemaining">次のランクまで 300発</span></div>
        <div class="rank-progress-track"><div class="rank-progress-fill" id="rankProgressFill"></div></div>
      </div>
      </div>

      <!-- モード＆サウンド -->
      <div class="control-bar">
        <div>
          通常:
          <select id="normalMode">
            <option value="sakibare">先バレ (信頼度50%)</option>
            <option value="quick">クイック (高速消化)</option>
          </select>
        </div>
        <div>
          RUSH:
          <select id="rushMode">
            <option value="sakibare">先バレ (告知50%)</option>
            <option value="push">プッシュ (信頼度50%)</option>
            <option value="vibe">バイブ (信頼度50%)</option>
            <option value="surprise">サプライズ (信頼度50%)</option>
          </select>
        </div>
        <div style="display:flex;align-items:center;gap:6px;">
          <span>🔊SE:</span>
          <input type="range" id="seVol" min="0" max="100" value="50" style="width:55px;">
          <span>🎵BGM:</span>
          <input type="range" id="bgmVol" min="0" max="100" value="50" style="width:50px;">
          <button type="button" class="sound-test-btn" id="testSakibareSoundBtn">🔊 先バレ音を試聴</button>
        </div>
      </div>

      <!-- 液晶画面 -->
      <div class="lcd-screen" id="lcdScreen">
        <div class="char-banner">
          <div class="char-avatar" id="charAvatar">🎣👧</div>
          <div class="char-serif" id="charSerif">「爆釣少女ルナ、出航！大物を釣り上げてRUSH突入だっ！」</div>
          <div class="stage-badge" id="stageBadge">通常 1/49</div>
        </div>

        <div class="reels-wrap">
          <div class="reel" id="reel0">3</div>
          <div class="reel" id="reel1">7</div>
          <div class="reel" id="reel2">5</div>
        </div>

        <div class="reserve-area" id="reserveArea" style="visibility:hidden;" aria-live="polite">
          <span class="reserve-label">消化対象保留</span>
          <div class="main-hold-card hold-idle" id="mainHoldCard"><small>保留待機中</small><strong>—</strong><span>チャージで保留追加</span></div>
          <div class="reserve-dots" id="reserveDots" aria-label="待機中の保留"></div>
        </div>

        <div style="text-align:center;font-size:12px;color:#cbd5e1;font-weight:700;z-index:3;" id="subPrompt">
          STARTボタンを押して抽選開始！
        </div>

        <!-- 釣りバトルリーチ画面 -->
        <div class="fishing-overlay" id="fishingOverlay">
          <div class="cutin-badge" id="fishCutinBadge">標準タックル</div>
          <div class="fish-stars" id="fishStars">★★★☆☆</div>
          <div class="fish-title" id="fishTitle">深海のダイオウイカ 出現！</div>
          <div class="fish-confidence" id="fishConfidence" aria-live="polite"></div>
          <div class="fish-visual" id="fishVisual">🦑</div>
          <div style="font-size:13px;color:#bae6fd;font-weight:800;" id="fishStepText">ルナが竿を構えた…！</div>
          <div class="tension-bar-bg"><div class="tension-bar-fill" id="tensionFill"></div></div>
        </div>

        <div class="divine-777" id="divine777"><strong>神海皇降臨</strong><span>777 BONUS · 3,000発</span><span>全回転・究極の大当たり</span></div>

        <!-- サプライズ演出（文字・確認ボタンなし） -->
        <div class="surprise-popup" id="surprisePopup" aria-label="サプライズ演出">
          <svg class="surprise-eye" viewBox="0 0 300 180" aria-hidden="true"><defs><radialGradient id="redEye"><stop stop-color="#fff"/><stop offset=".18" stop-color="#fca5a5"/><stop offset=".43" stop-color="#ef4444"/><stop offset="1" stop-color="#450a0a"/></radialGradient></defs><path d="M12 90Q150-36 288 90 150 216 12 90Z" fill="#f8fafc" stroke="#ef4444" stroke-width="10"/><ellipse cx="150" cy="90" rx="44" ry="68" fill="url(#redEye)"/><ellipse cx="150" cy="90" rx="14" ry="45" fill="#090d16"/><circle cx="164" cy="66" r="9" fill="#fff"/></svg>
          <svg class="surprise-hand" viewBox="0 0 180 240" aria-hidden="true"><defs><linearGradient id="ghostHand" x2="0" y2="1"><stop stop-color="#fff"/><stop offset="1" stop-color="#94a3b8"/></linearGradient></defs><path d="M58 226Q37 217 39 192L27 112Q26 96 38 94q11-2 15 12l8 37-9-93Q51 32 64 31q13 0 15 18l8 76-2-103Q85 5 99 5q14 0 15 18l2 99 6-77q2-17 15-15 13 2 12 20l-1 82q14-22 27-12 12 9 1 29l-31 73q-9 20-30 20Z" fill="url(#ghostHand)" stroke="#fff" stroke-width="5"/></svg>
        </div>
        <div class="push-overlay" id="pushOverlay"><button class="push-button red" id="pushButton" type="button" aria-describedby="pushConfidence"><span>押せ！</span><small class="push-confidence" id="pushConfidence"></small></button></div>

        <!-- 大当たりレインボー祝福オーバーレイ（液晶全面サンバースト＋キラキラ） -->
        <div class="jackpot-banner" id="jackpotBanner">
          <div class="rainbow-sunburst"></div>
          <div id="sparkleLayer" style="position:absolute;inset:0;z-index:2;"></div>
          <div class="jackpot-content">
            <div class="jackpot-big" id="jackpotTitle">BIG HIT!!</div>
            <div style="font-size:24px;font-weight:900;color:#fff;margin-top:6px;text-shadow:0 2px 8px #000;" id="jackpotSub">+1,500 発</div>
          </div>
        </div>

        <!-- フレンドパーク風 ルーレット式円形ルーレット -->
        <div class="dart-overlay" id="dartOverlay">
          <div class="dart-header">🎯 高速ルーレット！タップまたは上へフリック！</div>
          <div class="wheel-stage">
            <div class="dart-pin" id="dartPin">🎯</div>
            <canvas id="rouletteCanvas" width="215" height="215"></canvas>
          </div>
          <div class="flick-pad" id="flickPad">
            👆 ここを上にフリック（またはタップ）してダーツを投げよう！
          </div>
        </div>

        <div class="puchun-overlay" id="puchunOverlay" aria-hidden="true"></div>
        <div class="puchun-flash" id="puchunFlash" aria-hidden="true"></div>
        <div class="puchun-caption" id="puchunCaption" aria-hidden="true">777 神海皇降臨</div>
        <div class="milestone-overlay" id="milestoneOverlay" aria-live="assertive">
          <div class="milestone-title" id="milestoneTitle">10連達成！</div>
          <div class="milestone-sub" id="milestoneSub">爆釣マスター</div>
          <div class="milestone-note" id="milestoneNote">この勢いで、さらなる高みへ！</div>
        </div>
        <div class="over-milestone-overlay" id="overMilestoneOverlay" aria-live="assertive">
          <div class="over-milestone-title" id="overMilestoneTitle">1万発OVER!!</div>
          <div class="over-milestone-sub" id="overMilestoneSub">大台突破！さらなる高みへ！</div>
        </div>
      </div>

      <div class="st-stage" id="stStage">ST 前半戦</div>

      <!-- メイン操作ボタン -->
      <div class="action-area">
        <button class="main-btn" id="mainBtn">🎰 START（通常抽選）</button>
      </div>

      <!-- RUSH終了後リザルト -->
      <div class="result-card" id="resultCard">
        <div style="display:flex;justify-content:space-between;align-items:center;">
          <span style="font-size:18px;font-weight:900;color:#facc15;">🏆 RUSH RESULT</span>
          <span style="font-size:22px;font-weight:900;color:#38bdf8;" id="resRank">RANK: S</span>
        </div>
        <div class="result-grid" id="resGrid"></div>
        <div style="margin:12px 0;padding:12px;border:1px solid #475569;border-radius:12px;background:#111c32;">
          <div style="font-size:14px;font-weight:900;color:#facc15;text-align:center;">🏆 ランキング自動登録</div>
          <div id="rankingSubmitStatus" role="status" aria-live="polite" style="margin-top:8px;font-size:13px;color:#cbd5e1;text-align:center;">リザルト表示後、この遊技結果を自動登録します。</div>
        </div>
        <div class="share-row">
          <a class="sub-btn btn-png" id="pngLinkBtn" href="#" download="pachi_rush_arena_result.png" aria-disabled="true">PNGを準備中…</a>
          <a class="sub-btn btn-x" id="xShareBtn" href="#" target="_blank" rel="noopener">𝕏 結果をポスト</a>
          <button class="sub-btn btn-retry" id="retryBtn">🔄 もう一度プレイ</button>
        </div>
        <img id="resultPreview" alt="今回のプレイ結果PNGプレビュー" style="display:none;width:min(100%,360px);margin:12px auto 0;border-radius:12px;border:1px solid #475569;" />
      </div>
    </div>

    <script>
    (() => {
      // --- WebAudio 効果音（先バレ通知・大当たり告知・ファンファーレ・BGM） ---
      let audioCtx = null;
      let bgmTimer = null;
      let bgmStep = 0;
      let finalBgmActive = false;

      function ensureAudio() {
        if (!audioCtx) {
          const AC = window.AudioContext || window.webkitAudioContext;
          if (AC) audioCtx = new AC();
        }
        if (audioCtx && audioCtx.state === 'suspended') {
          // モバイルでは resume() が Promise なので、拒否時もゲーム操作を止めない。
          const resumed = audioCtx.resume();
          if (resumed && typeof resumed.catch === 'function') resumed.catch(() => {});
        }
      }
      // iframe内の最初の実タッチ/クリックでAudioContextを有効化する。
      // BGM開始まで待つとユーザー操作の許可が失効するモバイルブラウザに対応。
      document.addEventListener('pointerdown', ensureAudio, true);
      document.addEventListener('touchstart', ensureAudio, { capture: true, passive: true });
      document.addEventListener('keydown', ensureAudio, true);
      // 音量設定を同一ブラウザに保存（初回操作時に復元）
      const seVolEl = document.getElementById('seVol');
      const bgmVolEl = document.getElementById('bgmVol');
      try {
        const savedSe = localStorage.getItem('pra.seVolume.v2');
        const savedBgm = localStorage.getItem('pra.bgmVolume.v2');
        if (savedSe !== null) seVolEl.value = String(Math.max(0, Math.min(100, Number(savedSe))));
        if (savedBgm !== null) bgmVolEl.value = String(Math.max(0, Math.min(100, Number(savedBgm))));
      } catch (_) { /* プライベートモード等で保存できない場合もゲームは継続 */ }
      seVolEl.addEventListener('input', () => { try { localStorage.setItem('pra.seVolume.v2', seVolEl.value); } catch (_) {} });
      bgmVolEl.addEventListener('input', () => { try { localStorage.setItem('pra.bgmVolume.v2', bgmVolEl.value); } catch (_) {} });
      function getSeVol() { return (Number(seVolEl.value) || 0) / 100; }
      function getBgmVol() { return (Number(bgmVolEl.value) || 0) / 100; }

      function playTone(freq, type, dur, delay = 0, slideTo = null, customGain = null) {
        const vol = customGain !== null ? customGain : getSeVol() * 0.28;
        if (vol <= 0.001) return;
        ensureAudio();
        if (!audioCtx) return;
        const now = audioCtx.currentTime + delay;
        const osc = audioCtx.createOscillator();
        const gain = audioCtx.createGain();
        osc.type = type;
        osc.frequency.setValueAtTime(freq, now);
        if (slideTo) osc.frequency.exponentialRampToValueAtTime(slideTo, now + dur);
        gain.gain.setValueAtTime(0.0005, now);
        gain.gain.linearRampToValueAtTime(vol, now + 0.015);
        gain.gain.exponentialRampToValueAtTime(0.0001, now + dur);
        osc.connect(gain);
        gain.connect(audioCtx.destination);
        osc.start(now);
        osc.stop(now + dur + 0.03);
      }

      // プチュン暗転・覚醒音。既存のAudioContext、playTone、SE音量設定を利用する。
      function playPuchunSound() {
        const base = getSeVol();
        if (base <= 0.001) return;
        ensureAudio();
        playTone(1420, 'sawtooth', 0.12, 0, 280, base * 0.30);
        playTone(2600, 'square', 0.11, 0, 90, base * 0.18);
        playTone(52, 'sine', 0.24, 0.52, 34, base * 0.32);
      }

      function playPuchunAwakeSound() {
        const base = getSeVol();
        if (base <= 0.001) return;
        ensureAudio();
        playTone(110, 'sawtooth', 0.55, 0, 32, base * 0.32);
        [0, 0.06, 0.12].forEach((delay, index) => {
          playTone(980 + index * 240, 'sine', 0.42, delay, 3135.96, base * 0.22 * Math.pow(0.75, index));
        });
      }

      async function triggerPuchunBlackout(label = '777 神海皇降臨') {
        const overlay = document.getElementById('puchunOverlay');
        const flash = document.getElementById('puchunFlash');
        const caption = document.getElementById('puchunCaption');
        if (!overlay || !flash || !caption) return;

        caption.textContent = label;
        caption.classList.toggle('revival', label === '復活');
        overlay.classList.remove('active');
        flash.classList.remove('active');
        caption.classList.remove('active');
        void overlay.offsetWidth;
        playPuchunSound();
        overlay.classList.add('active');

        await sleep(1250);
        overlay.classList.remove('active');
        void flash.offsetWidth;
        playPuchunAwakeSound();
        flash.classList.add('active');
        caption.classList.add('active');
        triggerShake(false);

        await sleep(1100);
        flash.classList.remove('active');
        caption.classList.remove('active', 'revival');
      }

      // 大当たり確定時だけ鳴らす従来の「キュイーン」告知音。
      function playJackpotSound() {
        const base = getSeVol();
        if (base <= 0) return;
        ensureAudio();
        if (!audioCtx) return;

        // 1. 重低音インパクト（ドォン！）
        playTone(130, 'sawtooth', 0.45, 0.00, 38, base * 0.42);
        playTone(85, 'sine', 0.50, 0.00, 32, base * 0.45);

        // 2. メインの「キュイ〜ン！」（ピッチ急上昇＋高音サステイン＋残響エコー）
        const echoDelays = [0.02, 0.14, 0.26];
        echoDelays.forEach((d, idx) => {
          const decay = Math.pow(0.55, idx);
          playTone(980, 'sine', 0.36, d, 2349.32, base * 0.34 * decay);
          playTone(1480, 'triangle', 0.34, d + 0.01, 3135.96, base * 0.20 * decay);
        });
      }

      // gemini-code-1797567035886.js の先バレ「ポキューン」音を既存のSE音量とAudioContextへ統合。
      function playSakibareSound() {
        const vol = getSeVol();
        if (vol <= 0.01) return;
        ensureAudio();
        if (!audioCtx) return;

        const now = audioCtx.currentTime;
        const output = audioCtx.createGain();
        const limiter = audioCtx.createDynamicsCompressor();
        output.gain.setValueAtTime(0.78, now);
        limiter.threshold.setValueAtTime(-12, now);
        limiter.knee.setValueAtTime(10, now);
        limiter.ratio.setValueAtTime(12, now);
        limiter.attack.setValueAtTime(0.003, now);
        limiter.release.setValueAtTime(0.18, now);
        output.connect(limiter);
        limiter.connect(audioCtx.destination);

        // 低音インパクト
        const subOsc = audioCtx.createOscillator();
        const subGain = audioCtx.createGain();
        subOsc.type = 'sawtooth';
        subOsc.frequency.setValueAtTime(42, now);
        subOsc.frequency.exponentialRampToValueAtTime(180, now + 0.12);
        subGain.gain.setValueAtTime(vol * 0.85, now);
        subGain.gain.exponentialRampToValueAtTime(0.0001, now + 0.35);
        subOsc.connect(subGain);
        subGain.connect(output);
        subOsc.start(now);
        subOsc.stop(now + 0.38);

        // 低音インパクトと同期する4kHz超の短いインパルスで初速を強化。
        const impactOsc = audioCtx.createOscillator();
        const impactGain = audioCtx.createGain();
        impactOsc.type = 'square';
        impactOsc.frequency.setValueAtTime(5200, now);
        impactOsc.frequency.exponentialRampToValueAtTime(3400, now + 0.055);
        impactGain.gain.setValueAtTime(vol * 0.28, now);
        impactGain.gain.exponentialRampToValueAtTime(0.0001, now + 0.065);
        impactOsc.connect(impactGain);
        impactGain.connect(output);
        impactOsc.start(now);
        impactOsc.stop(now + 0.07);

        // 上昇するレーザースイープ
        const sweepOsc1 = audioCtx.createOscillator();
        const sweepOsc2 = audioCtx.createOscillator();
        const sweepGain = audioCtx.createGain();
        sweepOsc1.type = 'sawtooth';
        sweepOsc1.frequency.setValueAtTime(360, now);
        sweepOsc1.frequency.exponentialRampToValueAtTime(3800, now + 0.16);
        sweepOsc2.type = 'square';
        sweepOsc2.frequency.setValueAtTime(760, now);
        sweepOsc2.frequency.exponentialRampToValueAtTime(5400, now + 0.14);
        sweepOsc2.frequency.linearRampToValueAtTime(4200, now + 0.48);
        sweepGain.gain.setValueAtTime(0.001, now);
        sweepGain.gain.linearRampToValueAtTime(vol * 0.70, now + 0.015);
        sweepGain.gain.exponentialRampToValueAtTime(0.0001, now + 0.52);
        sweepOsc1.connect(sweepGain);
        sweepOsc2.connect(sweepGain);
        sweepGain.connect(output);
        sweepOsc1.start(now);
        sweepOsc1.stop(now + 0.55);
        sweepOsc2.start(now);
        sweepOsc2.stop(now + 0.60);

        // 高音の追撃エコー
        [0.02, 0.08, 0.14, 0.20].forEach((delay, idx) => {
          const decay = Math.pow(0.72, idx);
          const chimeOsc = audioCtx.createOscillator();
          const chimeGain = audioCtx.createGain();
          chimeOsc.type = 'sine';
          chimeOsc.frequency.setValueAtTime(1200 + idx * 300, now + delay);
          chimeOsc.frequency.exponentialRampToValueAtTime(4200, now + delay + 0.25);
          chimeGain.gain.setValueAtTime(0.001, now + delay);
          chimeGain.gain.linearRampToValueAtTime(vol * 0.45 * Math.pow(0.75, idx), now + delay + 0.01);
          chimeGain.gain.exponentialRampToValueAtTime(0.0001, now + delay + 0.32);
          chimeOsc.connect(chimeGain);
          chimeGain.connect(output);
          chimeOsc.start(now + delay);
          chimeOsc.stop(now + delay + 0.35);
        });

        // 高周波の余韻
        const ringOsc = audioCtx.createOscillator();
        const ringGain = audioCtx.createGain();
        ringOsc.type = 'sine';
        ringOsc.frequency.setValueAtTime(2950, now + 0.15);
        ringOsc.frequency.linearRampToValueAtTime(3050, now + 0.60);
        ringGain.gain.setValueAtTime(0.001, now + 0.15);
        ringGain.gain.linearRampToValueAtTime(vol * 0.30, now + 0.20);
        ringGain.gain.exponentialRampToValueAtTime(0.0001, now + 1.10);
        ringOsc.connect(ringGain);
        ringGain.connect(output);
        ringOsc.start(now + 0.15);
        ringOsc.stop(now + 1.15);
        setTimeout(() => { try { output.disconnect(); limiter.disconnect(); } catch (_) {} }, 1300);
      }

      // RUSH中のアップテンポ・シンセBGMループ
      function startRushBgm() {
        stopBgm();
        bgmStep = 0;
        const bassNotes = [146.83, 146.83, 174.61, 196.00, 220.00, 220.00, 196.00, 174.61];
        const leadNotes = [587.33, 0, 698.46, 783.99, 880.00, 1046.50, 880.00, 783.99];
        bgmTimer = setInterval(() => {
          const bVol = getBgmVol();
          if (bVol <= 0 || state.phase !== 'RUSH') return;
          const idx = bgmStep % bassNotes.length;
          playTone(bassNotes[idx], 'sawtooth', 0.14, 0, null, bVol * 0.12);
          if (leadNotes[idx] > 0) {
            playTone(leadNotes[idx], 'triangle', 0.15, 0, null, bVol * 0.10);
          }
          bgmStep++;
        }, 175);
      }

      function startFinalBgm() {
        stopBgm(); finalBgmActive = true;
        bgmTimer = setInterval(() => {
          if (state.phase !== 'RUSH' || getBgmVol() <= 0) return;
          SFX.heartbeat();
          playTone(73.42, 'sine', .42, .12, 55, getBgmVol() * .10);
        }, 920);
      }
      function stopBgm() {
        if (bgmTimer) { clearInterval(bgmTimer); bgmTimer = null; }
        finalBgmActive = false;
      }

      const SFX = {
        spin: () => playTone(520, 'triangle', 0.08, 0, 820),
        reserve: () => playTone(920, 'sine', 0.09, 0, 1480),
        sakibare: playSakibareSound,
        vibe: () => {
          playTone(62, 'sawtooth', 0.45, 0, 36);
          playTone(95, 'square', 0.40, 0.04, 44);
        },
        surprise: () => {
          playTone(58, 'sawtooth', 0.22, 0, 24);
          playTone(196, 'square', 0.28, 0.02, 54);
          playTone(920, 'sawtooth', 0.12, 0.09, 95);
        },
        heartbeat: () => { playTone(58,'sine',.20,0,42,.28); playTone(48,'sine',.22,.34,36,.24); },
        drumRoll: () => {
          for (let i = 0; i < 12; i++) playTone(180 + i * 14, 'sawtooth', 0.055, i * 0.055, null, getSeVol() * 0.10);
          playTone(880, 'triangle', 0.22, 0.68, 1568, getSeVol() * 0.18);
        },
        reach: () => {
          [440, 554.37, 659.25, 880].forEach((f, i) => playTone(f, 'sawtooth', 0.18, i * 0.08));
        },
        dartThrow: () => playTone(1250, 'triangle', 0.16, 0, 260),
        dartStick: () => {
          playTone(170, 'square', 0.13, 0, 75);
          playTone(1046.5, 'sine', 0.28, 0.03);
        },
        jackpot: (is777) => {
          // 大当たり専用告知音＋重層レインボーファンファーレ
          playJackpotSound();
          const fanfare = is777
            ? [523.25, 659.25, 783.99, 1046.5, 1318.51, 1567.98, 2093.0, 2637.02]
            : [523.25, 659.25, 783.99, 1046.5, 1318.51, 1567.98];
          fanfare.forEach((n, idx) => {
            const t = 0.22 + idx * 0.085;
            playTone(n, 'sawtooth', 0.42, t);
            playTone(n * 1.5, 'sine', 0.48, t + 0.03);
            playTone(n * 0.5, 'triangle', 0.42, t);
          });
        }
      };

      // 同じ文言の連続を避け、場面ごとにルナの台詞を選ぶ。
      const lunaLines = {
        idle: ['「爆釣少女ルナ、出航！大物を釣り上げてRUSH突入だっ！」', '「今日はどんな大物に会えるかな？ルナに任せて！」', '「潮の流れはばっちり！一緒に釣り上げようねっ！」', '「ルナの釣り勘がビビッときたよ！いくよーっ！」'],
        miss: ['「あれれ、今のは小魚だったみたい…次こそ！」', '「潮が変わったかな？気を取り直してもう一投！」', '「まだまだこれから！大物の気配を探すよっ！」', '「うーん、惜しい！ルナの竿はまだ折れてないよ！」'],
        reach: ['「ウキが沈んだ！大物かも…集中してね！」', '「来た来たっ！この引き、ただものじゃないよ！」', '「糸が走ってる！ルナと一緒に引き上げよう！」', '「水面がざわついてる…大チャンスだよっ！」'],
        win: ['「やったぁ！大物ゲット！ルナたちの勝利だよっ！」', '「見て見て！伝説級の大物を釣り上げたよ！」', '「大当たり！この勢いでRUSHも楽しもうねっ！」', '「すごい引きだったね！ルナ、最高にうれしいっ！」'],
        rush: ['「RUSH突入！保留を溜めて、どんどん連チャンだよっ！」', '「ここからが本番！ルナと一緒に大物ラッシュ！」', '「波に乗ってるよ！保留を集めてチャンスをつかもう！」', '「大海原へ出発！目指せ、最高の連チャン！」'],
        rushHit: ['「大当たり！この調子でまだまだ行くよっ！」', '「大物が来たよ！ルナの勢い、止まらないっ！」', '「やったね！次のチャンスも一緒につかもう！」', '「ナイスヒット！RUSHの波に乗っていこう！」'],
        rushMiss: ['「あっ、逃げられちゃった…次の保留に期待だよ！」', '「今のは空振り！でもチャンスはまだ続くよっ！」', '「お魚も手ごわいね…次こそ釣り上げよう！」', '「大丈夫、ルナはまだまだあきらめないよ！」'],
        restart: ['「ルナ、再出航！次の大物を狙おう！」', '「準備OK！新しい釣りの旅へ出発だよっ！」', '「次はもっと大きな大物を釣り上げようね！」', '「潮風が呼んでるよ！もう一度いってみよう！」']
      };
      function sayLuna(context) {
        const lines = lunaLines[context] || lunaLines.idle;
        charSerif.textContent = lines[Math.floor(Math.random() * lines.length)];
      }

      document.getElementById('testSakibareSoundBtn').addEventListener('click', () => {
        ensureAudio();
        SFX.sakibare();
      });
      document.getElementById('pushButton').addEventListener('click', () => {
        ensureAudio();
        playTone(260, 'square', 0.12, 0, 95);
        const b = document.getElementById('pushButton');
        b.style.transform = 'scale(.88)';
        setTimeout(() => { b.style.transform = ''; }, 150);
        if (pendingPushResolve) pendingPushResolve();
      });

      // --- ゲーム状態（直列制御・多重発火防止） ---
      const PAYOUTS = __PAYOUTS__;
      const WHEEL_COLORS = [
        '#9b59b6', '#ff6b9d', '#2ecc71', '#3498db', '#f39c12',
        '#f1c40f', '#1abc9c', '#3f51b5', '#6c3483', '#ff1744'
      ];
      const RESERVE_SPECS = __RESERVE_SPECS__;
      // 押せ演出の色は、表示された場合の期待度になるよう条件付きで割り当てる。
      // 10/30/70/90%を等頻度にし、演出全体の事後信頼度は50%を維持する。
      const PUSH_TONES = __PUSH_TONES__;
      const RESERVE_HOLD_INTERVAL_MS = __RESERVE_HOLD_INTERVAL_MS__;
      const MAX_RESERVES = __MAX_RESERVES__;
      const NORMAL_FISH_CUES = __NORMAL_FISH_CUES__;
      const NORMAL_FISH_CUE_WEIGHTS = __NORMAL_FISH_CUE_WEIGHTS__;
      const NORMAL_RED_CUTIN_CONFIDENCE = __NORMAL_RED_CUTIN_CONFIDENCE__;

      function sampleNormalFishCue(mode, isHit) {
        const key = mode === 'quick' ? 'quick' : 'sakibare';
        const weights = NORMAL_FISH_CUE_WEIGHTS[key][isHit ? 'hit' : 'miss'];
        let draw = Math.random();
        for (let i = 0; i < weights.length; i++) {
          draw -= weights[i];
          if (draw <= 0) return NORMAL_FISH_CUES[i];
        }
        return NORMAL_FISH_CUES[NORMAL_FISH_CUES.length - 1];
      }

      let state = {
        phase: 'NORMAL',
        busy: false,
        normalSpins: 0,
        firstPayout: 0,
        stRemaining: 0,
        rushSpins: 0,
        rushHits: 0,
        sevenCount: 0,
        rush1500Count: 0,
        rushPayout: 0,
        totalPayout: 0,
        reserves: [],
        activeReserve: null,
        nextReserveId: 1,
        holdTimer: null,
        rankingSubmissionId: null,
        rankingSubmissionStarted: false,
      };
      let pendingPushResolve = null;
      let highestOverMilestoneShown = 0;
      let overMilestoneQueue = Promise.resolve();

      const cabinet = document.getElementById('cabinet');
      const lcdScreen = document.getElementById('lcdScreen');
      const hudState = document.getElementById('hudState');
      const hudSpins = document.getElementById('hudSpins');
      const hudHits = document.getElementById('hudHits');
      const hudTotal = document.getElementById('hudTotal');
      const charSerif = document.getElementById('charSerif');
      const stageBadge = document.getElementById('stageBadge');
      const subPrompt = document.getElementById('subPrompt');
      const reels = [0,1,2].map(i => document.getElementById('reel' + i));
      const mainBtn = document.getElementById('mainBtn');
      const reserveArea = document.getElementById('reserveArea');
      const reserveDots = document.getElementById('reserveDots');
      const mainHoldCard = document.getElementById('mainHoldCard');

      const RANK_THRESHOLDS = [
        [300,'F'],[600,'E'],[900,'D'],[1200,'C'],[1500,'CC'],[1800,'CCC'],
        [2700,'B'],[3600,'BB'],[4800,'BBB'],[6300,'A'],[8400,'A+'],[10500,'AA'],
        [12900,'AA+'],[15600,'AAA'],[18900,'AAA+'],[22500,'S'],[27000,'S+'],
        [32400,'SS'],[39900,'SS+'],[44700,'SSS'],[52200,'SSS+']
      ];

      function updateRankProgress() {
        const current = Math.max(0, state.totalPayout);
        const index = RANK_THRESHOLDS.findIndex(([border]) => current < border);
        const label = document.getElementById('rankProgressLabel');
        const remaining = document.getElementById('rankProgressRemaining');
        const fill = document.getElementById('rankProgressFill');
        const currentRank = getRankLabel(current);
        label.textContent = `現在のRANK：${currentRank}`;
        if (index === -1) {
          remaining.textContent = '最高ランク SSS+ 到達！';
          fill.style.width = '100%';
          return;
        }
        const [nextBorder, nextRank] = RANK_THRESHOLDS[index];
        const previousBorder = index === 0 ? 0 : RANK_THRESHOLDS[index - 1][0];
        const needed = Math.max(0, nextBorder - current);
        const progress = Math.max(0, Math.min(100, ((current - previousBorder) / (nextBorder - previousBorder)) * 100));
        remaining.textContent = `次のランク ${nextRank} まで あと ${needed.toLocaleString()}発`;
        fill.style.width = `${progress}%`;
      }

      function queueOverMilestone(payout) {
        // 10万発までの演出に限定し、それ以上で同じ演出を繰り返さない。
        const reached = Math.min(10, Math.floor(payout / 10000));
        if (reached <= highestOverMilestoneShown) return;
        const milestones = [];
        for (let level = highestOverMilestoneShown + 1; level <= reached; level++) milestones.push(level);
        highestOverMilestoneShown = reached;
        milestones.forEach(level => {
          overMilestoneQueue = overMilestoneQueue.then(async () => {
            const overlay = document.getElementById('overMilestoneOverlay');
            document.getElementById('overMilestoneTitle').textContent = `${level}万発OVER!!`;
            document.getElementById('overMilestoneSub').textContent = level === 10 ? '10万発到達！！前人未到の領域へ！' : '大台突破！さらなる高みへ！';
            overlay.classList.add('active');
            cabinet.classList.add('rainbow-flash');
            SFX.drumRoll();
            await sleep(1700);
            overlay.classList.remove('active');
            cabinet.classList.remove('rainbow-flash');
          });
        });
      }

      function updateHUD() {
        if (state.phase === 'NORMAL') {
          hudState.textContent = '通常時';
          hudState.classList.remove('rush-active');
          hudSpins.textContent = state.normalSpins;
          stageBadge.textContent = '通常 1/49';
        } else if (state.phase === 'RUSH') {
          hudState.textContent = `ST残 ${state.stRemaining}`;
          hudState.classList.add('rush-active');
          hudSpins.textContent = state.rushSpins;
          stageBadge.textContent = 'RUSH 1/32';
        } else {
          hudState.textContent = '終了';
          hudState.classList.remove('rush-active');
        }
        hudHits.textContent = `${state.rushHits} 回`;
        hudTotal.textContent = `${state.totalPayout.toLocaleString()} 発`;
        queueOverMilestone(state.totalPayout);
        updateRankProgress();
        const stage = document.getElementById('stStage');
        if (state.phase === 'RUSH') {
          let label = 'ST 前半戦';
          const finalStage = state.stRemaining <= 11;
          stage.classList.toggle('final-stage', finalStage);
          lcdScreen.classList.toggle('final-judgement', finalStage);
          if (finalStage) label = 'FINAL JUDGEMENT｜最後の勝負！';
          else if (state.stRemaining <= 20) label = 'ST 終盤戦';
          else if (state.stRemaining <= 50) label = 'ST 中盤戦';
          stage.textContent = `${label}　残り ${state.stRemaining} 回`;
          stage.classList.add('active');
        } else {
          stage.classList.remove('active', 'final-stage');
          lcdScreen.classList.remove('final-judgement');
        }
      }

      function renderReserves() {
        reserveDots.innerHTML = '';
        const main = state.activeReserve || state.reserves[0] || null;
        if (!main) {
          mainHoldCard.className = 'main-hold-card hold-idle';
          mainHoldCard.innerHTML = '<small>保留待機中</small><strong>—</strong><span>チャージで保留追加</span>';
          return;
        }
        const confidence = Math.round(main.hitRate * 100);
        mainHoldCard.className = `main-hold-card hold-${main.key}`;
        mainHoldCard.dataset.reserveId = String(main.id);
        mainHoldCard.title = `${main.label}保留・信頼度 ${confidence}%`;
        mainHoldCard.innerHTML = `<small>${state.activeReserve ? '消化中の保留' : '次に消化する保留'}</small><strong>${confidence}%</strong><span>${main.label}保留</span>`;
        const queue = state.activeReserve ? state.reserves : state.reserves.slice(1);
        queue.forEach((item, index) => {
          const dot = document.createElement('span');
          dot.className = 'queued-hold';
          dot.style.background = item.hex;
          dot.style.color = item.hex;
          dot.title = `待機保留${index + 1}・${item.label}・信頼度 ${Math.round(item.hitRate * 100)}%`;
          reserveDots.appendChild(dot);
        });
      }

      function triggerShake(withSound = true) {
        cabinet.classList.remove('shake');
        void cabinet.offsetWidth;
        cabinet.classList.add('shake');
        if (withSound) SFX.vibe();
      }

      function getNormalFirstPayout(spins) {
        const table = [
          [5,300],[11,600],[17,900],[24,1200],[33,1500],
          [44,1800],[58,2100],[78,2400],[112,2700],[999999,3000]
        ];
        for (const [maxS, pay] of table) {
          if (spins <= maxS) return pay;
        }
        return 3000;
      }

      function getRankLabel(pt) {
        const borders = [
          [300,'F'],[600,'E'],[900,'D'],[1200,'C'],[1500,'CC'],[1800,'CCC'],
          [2700,'B'],[3600,'BB'],[4800,'BBB'],[6300,'A'],[8400,'A+'],[10500,'AA'],
          [12900,'AA+'],[15600,'AAA'],[18900,'AAA+'],[22500,'S'],[27000,'S+'],
          [32400,'SS'],[39900,'SS+'],[44700,'SSS'],[52200,'SSS+']
        ];
        let r = 'F';
        for (const [b, l] of borders) if (pt >= b) r = l;
        return r;
      }

      const sleep = ms => new Promise(res => setTimeout(res, ms));

      function setReels(nums, isSeven = false) {
        nums.forEach((n, i) => {
          reels[i].textContent = n;
          for (let d = 1; d <= 9; d++) reels[i].classList.remove(`digit-${d}`);
          const numeric = Number(n);
          if (Number.isInteger(numeric) && numeric >= 1 && numeric <= 9) {
            reels[i].classList.add(`digit-${numeric}`);
          }
          reels[i].classList.toggle('seven', isSeven && numeric === 7);
        });
      }

      function randomSymbols() {
        const nums = Array.from({ length: 3 }, () => Math.floor(Math.random() * 9) + 1);
        if (nums[0] === nums[1] && nums[1] === nums[2]) nums[2] = (nums[2] % 9) + 1;
        return nums;
      }

      function choosePushTone(isHit) {
        const weights = PUSH_TONES.map(t => isHit ? t.confidence / 2 : (1 - t.confidence) / 2);
        let roll = Math.random();
        for (let i = 0; i < PUSH_TONES.length; i++) {
          roll -= weights[i];
          if (roll <= 0) return PUSH_TONES[i];
        }
        return PUSH_TONES[PUSH_TONES.length - 1];
      }

      function waitForPush(tone) {
        return new Promise(resolve => {
          const overlay = document.getElementById('pushOverlay');
          const button = document.getElementById('pushButton');
          button.className = `push-button ${tone.key}`;
          document.getElementById('pushConfidence').textContent = `信頼度 ${Math.round(tone.confidence * 100)}%`;
          button.title = `${tone.label}ボタン・期待度 ${Math.round(tone.confidence * 100)}%`;
          button.setAttribute('aria-label', `押せ、${tone.label}ボタン、期待度 ${Math.round(tone.confidence * 100)}パーセント`);
          overlay.classList.add('active');
          SFX.reach();
          pendingPushResolve = () => {
            pendingPushResolve = null;
            overlay.classList.remove('active');
            resolve();
          };
        });
      }

      // キラキラ粒子を液晶内に散布
      function spawnSparkles(count = 26) {
        const layer = document.getElementById('sparkleLayer');
        layer.innerHTML = '';
        const icons = ['✨', '🌟', '💎', '🌈', '⭐'];
        for (let i = 0; i < count; i++) {
          const sp = document.createElement('div');
          sp.className = 'sparkle-particle';
          sp.textContent = icons[i % icons.length];
          sp.style.left = `${45 + (Math.random() * 10 - 5)}%`;
          sp.style.top = `${45 + (Math.random() * 10 - 5)}%`;
          const angle = (Math.PI * 2 * i) / count + Math.random() * 0.3;
          const dist = 120 + Math.random() * 220;
          sp.style.setProperty('--dx', `${Math.cos(angle) * dist}px`);
          sp.style.setProperty('--dy', `${Math.sin(angle) * dist}px`);
          sp.style.animationDelay = `${Math.random() * 0.25}s`;
          layer.appendChild(sp);
        }
      }

      // 大当たり確定後のレインボー祝福演出
      async function showJackpotCelebration(title, sub, is777) {
        cabinet.classList.add('rainbow-flash');
        if (is777) triggerShake();
        SFX.jackpot(is777);
        spawnSparkles(is777 ? 36 : 24);

        const jb = document.getElementById('jackpotBanner');
        document.getElementById('jackpotTitle').textContent = title;
        document.getElementById('jackpotSub').textContent = sub;
        jb.classList.add('active');

        await sleep(2800);
        jb.classList.remove('active');
        cabinet.classList.remove('rainbow-flash');
      }

      // --- 通常時抽選 ---
      async function spinNormal() {
        if (state.phase !== 'NORMAL' || state.busy) return;
        state.busy = true;
        sayLuna('idle');
        ensureAudio();
        SFX.spin();

        state.normalSpins += 1;
        updateHUD();

        const mode = document.getElementById('normalMode').value;
        const isHit = Math.random() < (1 / 49);
        const isOver113 = isHit && state.normalSpins >= 113;
        // 通常時大当たりの20%を復活演出に割り当てる。113回転以上の777確定演出は対象外。
        const isRevival = isHit && !isOver113 && Math.random() < 0.20;

        // 先バレ：P(告知|当たり)=50%、P(告知|ハズレ)=1/96 → 発生時信頼度50%
        let sakibare = false;
        if (mode === 'sakibare') {
          if (isHit && Math.random() < 0.5) sakibare = true;
          if (!isHit && Math.random() < (1 / 96)) sakibare = true;
        }

        if (sakibare) {
          SFX.sakibare();
          cabinet.style.borderColor = '#ff1744';
          sayLuna('reach');
          setTimeout(() => { if (!cabinet.classList.contains('rainbow-flash')) cabinet.style.borderColor = '#facc15'; }, 800);
        }

        reels.forEach(r => r.classList.add('spinning'));
        const spinTime = mode === 'quick' ? 170 : 390;
        await sleep(spinTime);

        let goReach = isHit || (!isHit && Math.random() < (mode === 'quick' ? 0.04 : 0.14));

        if (!goReach) {
          reels.forEach(r => r.classList.remove('spinning'));
          setReels(randomSymbols(), false);
          sayLuna('miss');
          subPrompt.textContent = `ハズレ（${state.normalSpins}回転目）`;
          state.busy = false;
          return;
        }

        // テンパイ停止 -> 釣りバトルリーチ演出
        const tenpaiNum = isOver113 ? 7 : (isHit ? [1,3,5,7][Math.floor(Math.random()*4)] : Math.floor(Math.random()*7)+1);
        reels[0].classList.remove('spinning');
        reels[2].classList.remove('spinning');
        setReels([tenpaiNum, '?', tenpaiNum], tenpaiNum === 7);
        SFX.reach();
        sayLuna('reach');

        const fishingOverlay = document.getElementById('fishingOverlay');
        const cutinBadge = document.getElementById('fishCutinBadge');
        const fishStars = document.getElementById('fishStars');
        const fishTitle = document.getElementById('fishTitle');
        const fishVisual = document.getElementById('fishVisual');
        const fishStepText = document.getElementById('fishStepText');
        const fishConfidence = document.getElementById('fishConfidence');
        const tensionFill = document.getElementById('tensionFill');

        let enemy;
        if (isOver113) {
          enemy = { name: '伝説のヌシ・神海皇（113回転超確定）', icon: '👑🐋', stars: '★★★★★' };
          fishStepText.textContent = '海が割れる……神海皇、降臨！！';
        } else {
          // 復活演出は最後までハズレに見せるため、ハズレ時の敵・信頼度テーブルを使用する。
          enemy = sampleNormalFishCue(mode, isHit && !isRevival);
        }

        cutinBadge.className = 'cutin-badge';
        cutinBadge.textContent = '標準タックル';
        fishStars.textContent = enemy.stars;
        fishTitle.textContent = `${enemy.name} 出現！`;
        fishConfidence.textContent = `信頼度 ${isOver113 ? 100 : Math.round(enemy.confidence * 100)}%`;
        fishVisual.textContent = enemy.icon;
        tensionFill.style.width = '20%';
        fishingOverlay.classList.add('active');

        const stepDelay = 1150;
        fishStepText.textContent = 'ルナ「ウキが沈んだ！全力で巻き上げるよっ！」';
        await sleep(stepDelay);

        // チャンスアップ演出（赤タイトル / 虹竿変化）
        tensionFill.style.width = '68%';
        await sleep(Math.round(stepDelay * 0.55));
        if (!isRevival && isHit && Math.random() < 0.55) {
          cutinBadge.className = 'cutin-badge rainbow';
          cutinBadge.textContent = '🌈 ルナ覚醒・虹の釣竿！！ 信頼度 100%';
          fishConfidence.textContent = '虹の釣竿 信頼度 100%';
          triggerShake();
        } else if (!isRevival && (isHit || Math.random() < 0.25)) {
          cutinBadge.className = 'cutin-badge red';
          const redConfidence = isOver113 ? 1 : NORMAL_RED_CUTIN_CONFIDENCE[mode];
          cutinBadge.textContent = `🔥 赤カットイン発生！！ 信頼度 ${Math.round(redConfidence * 1000) / 10}%`;
          fishConfidence.textContent = `赤カットイン 信頼度 ${Math.round(redConfidence * 1000) / 10}%`;
          if (mode === 'sakibare') triggerShake();
        }
        fishStepText.textContent = '竿が限界までしなる…！！最終ジャッジ！！';
        await sleep(stepDelay + 250);

        // 復活時は最終ゲージもハズレ相当で止め、MAX到達を見せない。
        tensionFill.style.width = isRevival ? '42%' : (isHit ? '100%' : '42%');
        await sleep(stepDelay + 450);
        fishingOverlay.classList.remove('active');

        reels[1].classList.remove('spinning');

        // 復活演出：一度ハズレ目を停止し、プチューン暗転後に虹色の「復活」を告知。
        if (isRevival) {
          const fakeNum = (tenpaiNum % 8) + 1;
          setReels([tenpaiNum, fakeNum, tenpaiNum], false);
          sayLuna('miss');
          subPrompt.textContent = 'ハズレ…！？';
          await sleep(650);
          await triggerPuchunBlackout('復活');
          triggerShake();
          sayLuna('win');
        } else if (!isHit) {
          const missNum = (tenpaiNum % 8) + 1;
          setReels([tenpaiNum, missNum, tenpaiNum], false);
          sayLuna('miss');
          subPrompt.textContent = 'リーチハズレ…もう一度START！';
          state.busy = false;
          return;
        }

        // 3図柄揃い停止 -> その後レインボー祝福演出へ
        const payout = getNormalFirstPayout(state.normalSpins);
        const is777 = payout === 3000;
        const winDigit = is777 ? 7 : tenpaiNum;
        setReels([winDigit, winDigit, winDigit], is777);

        state.firstPayout = payout;
        // 113回転以上の当たりも同じブラックアウトを使用。復活選択時は「復活」告知を優先し、二重暗転を防ぐ。
        if (isOver113 && !isRevival) await triggerPuchunBlackout('777 神海皇降臨');
        if (is777) {
          const divine = document.getElementById('divine777');
          divine.classList.add('active');
          triggerShake();
          await sleep(2400);
          divine.classList.remove('active');
          state.sevenCount += 1;
        }
        state.totalPayout += payout;
        updateHUD();

        await showJackpotCelebration(
          is777 ? '777 神海皇降臨!!' : '爆釣大当たり!!',
          `初当たり ${payout.toLocaleString()} 発 ＋ RUSH突入！`,
          is777
        );

        enterRush();
      }

      // --- RUSHモード制御 ---
      function enterRush() {
        state.phase = 'RUSH';
        state.stRemaining = 80;
        state.reserves = [];
        lcdScreen.classList.add('rush-bg');
        reserveArea.style.visibility = 'visible';
        mainBtn.textContent = '⚡ 保留チャージ（長押し）';
        mainBtn.classList.add('rush-mode');
        sayLuna('rush');
        subPrompt.textContent = 'ST80回転・大当たり確率 1/32（残保留抽選なし）';
        state.busy = false;
        updateHUD();
        renderReserves();
        startRushBgm();
      }

      function enqueueReserve() {
        if (state.phase !== 'RUSH') return;
        if (state.reserves.length + (state.activeReserve ? 1 : 0) >= MAX_RESERVES) return;
        if (state.reserves.length >= state.stRemaining) return;

        ensureAudio();
        SFX.reserve();

        const r = Math.random();
        let acc = 0;
        let spec = RESERVE_SPECS[0];
        for (const s of RESERVE_SPECS) {
          acc += s.prob;
          if (r <= acc) { spec = s; break; }
        }
        const isHit = Math.random() < spec.hitRate;
        const payout = isHit ? PAYOUTS[Math.floor(Math.random() * PAYOUTS.length)] : 0;
        const is777 = isHit && payout === 1500 && Math.random() < 0.5;
        const specialEvent = isHit ? (Math.random() < 0.5) : (Math.random() < (1 / 62));
        const pushTone = specialEvent ? choosePushTone(isHit) : null;

        const item = {
          id: state.nextReserveId++,
          label: spec.label,
          hex: spec.hex,
          key: spec.key,
          hitRate: spec.hitRate,
          isHit,
          payout,
          is777,
          specialEvent,
          pushTone
        };
        state.reserves.push(item);
        mainBtn.classList.remove('charge-pulse'); void mainBtn.offsetWidth; mainBtn.classList.add('charge-pulse');
        renderReserves();

        scheduleNextDigest();
      }

      function scheduleNextDigest() {
        if (state.phase !== 'RUSH' || state.busy || state.reserves.length === 0) return;
        digestOneReserve();
      }

      async function digestOneReserve() {
        if (state.phase !== 'RUSH' || state.busy || state.reserves.length === 0) return;
        state.busy = true;

        const current = state.reserves.shift();
        state.activeReserve = current;
        renderReserves();

        state.rushSpins += 1;
        state.stRemaining = Math.max(0, state.stRemaining - 1);
        updateHUD();

        const rMode = document.getElementById('rushMode').value;
        const speedMap = { sakibare: 240, push: 260, vibe: 270, surprise: 260 };
        const finalJudgement = state.stRemaining <= 11;
        const dur = finalJudgement ? Math.max(520, (speedMap[rMode] || 500) * 2.2) : (speedMap[rMode] || 500);
        if (finalJudgement) { if (!finalBgmActive) startFinalBgm(); cabinet.classList.add('shake'); SFX.heartbeat(); setTimeout(() => SFX.heartbeat(), 520); }

        if (rMode === 'sakibare' && current.specialEvent) {
          SFX.sakibare();
          sayLuna(current.isHit ? 'rushHit' : 'rushMiss');
        }

        if (current.specialEvent) {
          if (rMode === 'vibe') {
            triggerShake();
          } else if (rMode === 'surprise') {
            const sp = document.getElementById('surprisePopup');
            sp.classList.add('active');
            SFX.surprise();
            setTimeout(() => sp.classList.remove('active'), 1100);
          } else if (rMode === 'push') {
            await waitForPush(current.pushTone);
          }
        }

        reels.forEach(r => r.classList.add('spinning'));
        await sleep(dur);
        reels.forEach(r => r.classList.remove('spinning'));

        if (!current.isHit) {
          setReels(randomSymbols(), false);
          sayLuna('rushMiss');
          subPrompt.textContent = `RUSH ${state.rushSpins}回転目（ST残り ${state.stRemaining}回）`;

          if (state.stRemaining <= 0) {
            state.reserves = [];
            state.activeReserve = null;
            renderReserves();
            finishRush();
            return;
          }
          state.activeReserve = null;
          renderReserves();
          state.busy = false;
          scheduleNextDigest();
          return;
        }

        // --- RUSH大当たり ---
        const d = current.is777 ? 7 : [1,3,5,9][Math.floor(Math.random()*4)];
        setReels([d, d, d], current.is777);

        // 図柄揃いを見せてから大当たり祝福、その後にルーレットへ移行
        await showJackpotCelebration('🌈 大当たり!! 🌈', current.is777 ? '777 BONUS！1,500発確定！' : 'RUSH大当たり！振分演出へ！', current.is777);
        SFX.drumRoll();
        await sleep(750);
        const finalPayout = await playDartRoulette(current.payout);

        state.rushHits += 1;
        if (current.is777) state.sevenCount += 1;
        if (finalPayout === 1500) state.rush1500Count += 1;
        state.rushPayout += finalPayout;
        state.totalPayout += finalPayout;
        state.stRemaining = 80;
        state.activeReserve = null;
        if (finalBgmActive) startRushBgm();
        updateHUD();
        await showRushMilestone(state.rushHits);

        let streakTitle = current.is777 ? '777 RUSH BONUS!!' : 'RUSH HIT!!';
        if (state.rushHits === 10) streakTitle = '🎊 10連達成・爆釣マスター!!';
        else if (state.rushHits === 20) streakTitle = '👑 20連達成・海神降臨!!';
        else if (state.rushHits === 30) streakTitle = '🌊 30連達成・覇海の支配者!!';
        else if (state.rushHits === 50) streakTitle = '✨ 50連達成・神話級!!';
        else if (state.rushHits === 100) streakTitle = '🏆 100連達成・PRA LEGEND!!';

        subPrompt.textContent = `${streakTitle} +${finalPayout.toLocaleString()}発！ST80回再セット！`;
        SFX.dartStick();

        state.busy = false;
        renderReserves();
        scheduleNextDigest();
      }

      // --- フリック投擲ルーレット式・円形ルーレット ---
      function playDartRoulette(targetPayout) {
        return new Promise((resolve) => {
          const overlay = document.getElementById('dartOverlay');
          const canvas = document.getElementById('rouletteCanvas');
          const ctx = canvas.getContext('2d');
          const dartPin = document.getElementById('dartPin');
          const flickPad = document.getElementById('flickPad');

          dartPin.classList.remove('stuck');
          overlay.classList.add('active');

          let angle = 0;
          let spinSpeed = 2.70;
          let spinning = true;
          let thrown = false;
          let animId = null;

          function drawWheel() {
            const cx = 107.5, cy = 107.5, radius = 100;
            ctx.clearRect(0, 0, 215, 215);
            const slice = (Math.PI * 2) / 10;
            for (let i = 0; i < 10; i++) {
              const start = angle + i * slice;
              const end = start + slice;
              ctx.beginPath();
              ctx.moveTo(cx, cy);
              ctx.arc(cx, cy, radius, start, end);
              ctx.closePath();
              ctx.fillStyle = WHEEL_COLORS[i];
              ctx.fill();
              ctx.strokeStyle = '#0f172a';
              ctx.lineWidth = 2;
              ctx.stroke();

              ctx.save();
              ctx.translate(cx, cy);
              ctx.rotate(start + slice / 2);
              ctx.fillStyle = '#fff';
              ctx.font = 'bold 12px sans-serif';
              ctx.textAlign = 'right';
              ctx.fillText(PAYOUTS[i], radius - 10, 4);
              ctx.restore();
            }
            ctx.beginPath();
            ctx.arc(cx, cy, 18, 0, Math.PI * 2);
            ctx.fillStyle = '#facc15';
            ctx.fill();
          }

          function loop() {
            if (spinning) {
              // 目押し不能な高速回転。抽選結果は保留作成時点で確定済み。
              angle = (angle + spinSpeed) % (Math.PI * 2);
            }
            drawWheel();
            animId = requestAnimationFrame(loop);
          }
          loop();

          function throwDart() {
            if (thrown) return;
            thrown = true;
            SFX.dartThrow();

            const targetIdx = PAYOUTS.indexOf(targetPayout);
            const slice = (Math.PI * 2) / 10;
            const desiredAngle = -Math.PI / 2 - (targetIdx + 0.5) * slice;

            // 結果は保留作成時に確定済み。投擲後は一度高速回転を維持し、着弾直前だけ減速。
            let slowTicks = 0;
            const slowTimer = setInterval(() => {
              if (slowTicks >= 12) { clearInterval(slowTimer); return; }
              spinSpeed = Math.max(0.035, spinSpeed * 0.78);
              slowTicks += 1;
            }, 55);
            setTimeout(() => {
              spinning = false;
              angle = desiredAngle;
              if (targetPayout === 1500) cabinet.classList.add('shake');
              dartPin.classList.add('stuck');
              SFX.dartStick();
              flickPad.textContent = `🎯 ${targetPayout.toLocaleString()} 発に命中！！`;

              setTimeout(() => {
                cancelAnimationFrame(animId);
                overlay.classList.remove('active');
                flickPad.textContent = '👆 ここを上にフリック（またはタップ）してルーレットを回そう！';
                resolve(targetPayout);
              }, 800);
            }, 620);
          }

          let startY = null;
          flickPad.onpointerdown = (e) => { startY = e.clientY; };
          flickPad.onpointerup = (e) => {
            if (startY !== null && (startY - e.clientY > 18 || Math.abs(startY - e.clientY) < 10)) {
              throwDart();
            }
            startY = null;
          };
          flickPad.onclick = () => throwDart();
        });
      }

      async function showRushMilestone(streak) {
        const milestones = {
          10: ['10連達成！','爆釣マスター','まだまだここから！'],
          20: ['20連達成！！','海神降臨','伝説への扉が開いた！'],
          30: ['30連達成！！！','覇海の支配者','限界を超えて、頂点を目指せ！'],
          50: ['50連達成！！！！','神話級の大連チャン','もはや誰にも止められない！'],
          100: ['100連達成！！！！','PRA LEGEND','前人未到の領域へ到達！']
        };
        const message = milestones[streak];
        if (!message) return;
        const overlay = document.getElementById('milestoneOverlay');
        document.getElementById('milestoneTitle').textContent = message[0];
        document.getElementById('milestoneSub').textContent = message[1];
        document.getElementById('milestoneNote').textContent = message[2];
        overlay.classList.add('active');
        cabinet.classList.add('rainbow-flash');
        SFX.drumRoll();
        await sleep(streak >= 50 ? 2100 : 1600);
        overlay.classList.remove('active');
        cabinet.classList.remove('rainbow-flash');
      }

      function buildTitles() {
        const titles = [];

        // 連チャン数は到達した最上位の称号だけを表示する。
        if (state.rushHits >= 100) titles.push('100連達成');
        else if (state.rushHits >= 50) titles.push('50連達成');
        else if (state.rushHits >= 30) titles.push('30連達成');
        else if (state.rushHits >= 20) titles.push('20連達成');
        else if (state.rushHits >= 10) titles.push('10連達成');

        // RUSH獲得出玉も最上位の到達称号だけを表示する。
        if (state.rushPayout >= 30000) titles.push('RUSH3万発突破');
        else if (state.rushPayout >= 20000) titles.push('RUSH2万発突破');
        else if (state.rushPayout >= 10000) titles.push('RUSH1万発突破');

        // 個別の達成条件は重複しないため、そのまま表示する。
        if (state.normalSpins >= 113) titles.push('777直撃');
        if (state.rush1500Count > 0) titles.push('RUSH1,500発獲得');

        // RANKも到達した最上位だけを表示する。
        if (state.totalPayout >= 52200) titles.push('RANK SSS+');
        else if (state.totalPayout >= 32400) titles.push('RANK SS');
        else if (state.totalPayout >= 22500) titles.push('RANK S');

        return titles.length ? titles : ['称号なし'];
      }

      function prepareResultPng(resultDate, rank, result) {
        const canvas = document.createElement('canvas');
        canvas.width = 1080; canvas.height = 1350;
        const ctx = canvas.getContext('2d');
        const roundedRect = (x, y, w, h, r) => {
          const radius = Math.min(r, w / 2, h / 2);
          ctx.beginPath(); ctx.moveTo(x + radius, y); ctx.lineTo(x + w - radius, y);
          ctx.quadraticCurveTo(x + w, y, x + w, y + radius); ctx.lineTo(x + w, y + h - radius);
          ctx.quadraticCurveTo(x + w, y + h, x + w - radius, y + h); ctx.lineTo(x + radius, y + h);
          ctx.quadraticCurveTo(x, y + h, x, y + h - radius); ctx.lineTo(x, y + radius);
          ctx.quadraticCurveTo(x, y, x + radius, y); ctx.closePath();
        };
        const bg = ctx.createLinearGradient(0, 0, 0, canvas.height);
        bg.addColorStop(0, '#111b3b'); bg.addColorStop(1, '#070913');
        ctx.fillStyle = bg; ctx.fillRect(0, 0, canvas.width, canvas.height);
        ctx.strokeStyle = '#facc15'; ctx.lineWidth = 7; roundedRect(34, 34, 1012, 1282, 30); ctx.stroke();
        ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
        ctx.fillStyle = '#67e8f9'; ctx.font = 'bold 48px sans-serif'; ctx.fillText('PACHI RUSH ARENA', 540, 112);
        ctx.fillStyle = '#facc15'; ctx.font = 'bold 34px sans-serif'; ctx.fillText(`RANK  ${rank}`, 540, 188);
        ctx.fillStyle = '#f472b6'; ctx.font = 'bold 32px sans-serif'; ctx.fillText('TOTAL 出玉', 540, 285);
        ctx.fillStyle = '#fde047'; ctx.font = 'bold 76px sans-serif'; ctx.fillText(`${result.totalPayout.toLocaleString()} 発`, 540, 370);
        const rows = [
          ['通常時回転数', `${result.normalSpins.toLocaleString()} 回転`],
          ['初当たり出玉', `${result.firstPayout.toLocaleString()} 発`],
          ['RUSH連チャン数', `${result.rushHits.toLocaleString()} 連`],
          ['RUSH総回転数', `${result.rushSpins.toLocaleString()} 回転`],
          ['RUSH獲得出玉', `${result.rushPayout.toLocaleString()} 発`],
          ['称号', result.titles || '称号なし'],
          ['プレイ日時', resultDate],
        ];
        const rowTop = 475;
        const rowHeight = 64;
        const rowGap = rows.length > 7 ? 72 : 82;
        const fitText = (text, maxWidth, startSize, minSize = 16) => {
          let size = startSize;
          while (size > minSize) {
            ctx.font = `bold ${size}px sans-serif`;
            if (ctx.measureText(String(text)).width <= maxWidth) break;
            size -= 1;
          }
          return size;
        };
        rows.forEach(([label, value], i) => {
          const y = rowTop + i * rowGap;
          ctx.fillStyle = '#17233d'; roundedRect(88, y, 904, rowHeight, 13); ctx.fill();
          ctx.textBaseline = 'middle';
          ctx.textAlign = 'left'; ctx.fillStyle = '#cbd5e1';
          ctx.font = `bold ${fitText(label, 280, 25, 19)}px sans-serif`;
          ctx.fillText(label, 118, y + rowHeight / 2, 280);
          ctx.textAlign = 'right'; ctx.fillStyle = '#fff';
          ctx.font = `bold ${fitText(value, 610, 25, 16)}px sans-serif`;
          ctx.fillText(value, 960, y + rowHeight / 2, 610);
        });
        ctx.textAlign = 'center'; ctx.fillStyle = '#67e8f9'; ctx.font = 'bold 24px sans-serif'; ctx.fillText('#PACHIRUSHARENA #パチラッシュアリーナ', 540, 1265);
        const png = canvas.toDataURL('image/png');
        const link = document.getElementById('pngLinkBtn');
        link.href = png;
        link.download = `pachi_rush_arena_${result.totalPayout}pt.png`;
        link.textContent = '📥 結果PNGを保存';
        link.removeAttribute('aria-disabled');
        const preview = document.getElementById('resultPreview');
        preview.src = png; preview.style.display = 'block';
      }

      function finishRush() {
        stopBgm();
        state.phase = 'ENDED';
        state.busy = false;
        lcdScreen.classList.remove('rush-bg');
        reserveArea.style.visibility = 'hidden';
        mainBtn.style.display = 'none';

        const rank = getRankLabel(state.totalPayout);
        charSerif.textContent = `「お疲れさま！TOTAL ${state.totalPayout.toLocaleString()} 発・RANK ${rank} 達成だよっ！」`;
        subPrompt.textContent = 'ST80回転終了！結果を確認しよう！';

        document.getElementById('resRank').textContent = `RANK: ${rank}`;
        const grid = document.getElementById('resGrid');
        const resultDate = new Intl.DateTimeFormat('ja-JP', { dateStyle: 'long', timeStyle: 'short', timeZone: 'Asia/Tokyo' }).format(new Date()) + ' JST';
        const rows = [
          ['TOTAL出玉', `${state.totalPayout.toLocaleString()} 発`],
          ['通常時回転数', `${state.normalSpins.toLocaleString()} 回転`],
          ['初当たり出玉', `${state.firstPayout.toLocaleString()} 発`],
          ['RUSH連チャン数', `${state.rushHits.toLocaleString()} 連`],
          ['RUSH総回転数', `${state.rushSpins.toLocaleString()} 回転`],
          ['RUSH獲得出玉', `${state.rushPayout.toLocaleString()} 発`],
          ['称号', buildTitles().join(' / ')],
          ['プレイ日時', resultDate],
        ];
        grid.innerHTML = rows.map(([k, v]) =>
          `<div class="res-item"><span style="color:#94a3b8;">${k}</span><strong>${v}</strong></div>`
        ).join('');

        // 最終演出後の値を同期スナップショットにしてその場でPNGを生成し、非同期同期ズレを防ぐ。
        const resultSnapshot = {
          totalPayout: state.totalPayout,
          normalSpins: state.normalSpins,
          firstPayout: state.firstPayout,
          rushHits: state.rushHits,
          rushSpins: state.rushSpins,
          rushPayout: state.rushPayout,
          titles: buildTitles().join(' / '),
        };
        prepareResultPng(resultDate, rank, resultSnapshot);
        const submitStatus = document.getElementById('rankingSubmitStatus');
        // リザルトカードを表示した後に自動登録する。1遊技につき1つのIDを使い、
        // 通信再試行や二重イベントでも同じ記録が重複登録されないようにする。
        state.rankingSubmissionId = (window.crypto && typeof window.crypto.randomUUID === 'function')
          ? window.crypto.randomUUID()
          : `${Date.now()}-${Math.random().toString(16).slice(2)}-${Math.random().toString(16).slice(2)}`;
        state.rankingSubmissionStarted = false;
        const submitRankingAutomatically = async () => {
          if (state.rankingSubmissionStarted) return;
          state.rankingSubmissionStarted = true;
          const config = window.PRA_SUPABASE || {};
          if (!config.url || !config.key) {
            submitStatus.textContent = '⚠️ ランキング接続設定がありません。この結果は登録されていません。';
            return;
          }
          submitStatus.textContent = '⏳ ランキングに自動登録しています…';
          const payload = {
            submission_id: state.rankingSubmissionId,
            total_payout: resultSnapshot.totalPayout,
            // 現行Edge Functionとの互換性を優先し、従来どおり通常時回転数を送信する。
            // 総回転数へ変更する場合は、サーバー側の検証・保存仕様との照合が必要。
            total_spins: resultSnapshot.normalSpins,
            rush_hits: resultSnapshot.rushHits
          };
          const endpoint = `${config.url}/functions/v1/pra-submit-ranking`;
          // 投稿はEdge Function経由。DBへの匿名INSERTはブラウザーから直接行わない。
          for (let attempt = 1; attempt <= 3; attempt++) {
            try {
              const response = await fetch(endpoint, {
                method: 'POST',
                headers: {
                  'apikey': config.key,
                  'Authorization': `Bearer ${config.key}`,
                  'Content-Type': 'application/json'
                },
                body: JSON.stringify(payload)
              });
              let result = {};
              try { result = await response.json(); } catch (_) { result = {}; }
              if (response.ok && result.ok === true && result.reason === 'submitted') {
                submitStatus.textContent = '✅ ランキングに自動登録しました。ランキングタブで確認できます。';
                return;
              }
              if (response.ok && result.ok === true && result.reason === 'duplicate') {
                submitStatus.textContent = '✅ この遊技結果は登録済みです。ランキングタブで確認できます。';
                return;
              }
              if (response.status === 429 || result.reason === 'rate_limited') {
                submitStatus.textContent = '⚠️ 投稿回数の上限に達しました。時間をおいてください。';
                return;
              }
              if (response.status === 400 || result.reason === 'invalid_input') {
                submitStatus.textContent = '❌ 投稿データを確認できませんでした。この結果は登録されていません。';
                return;
              }
              throw new Error(`HTTP ${response.status}: ${result.reason || 'unknown'}`);
            } catch (error) {
              if (attempt < 3) {
                submitStatus.textContent = `⏳ 登録を再試行しています… (${attempt}/3)`;
                await new Promise(resolve => setTimeout(resolve, 700 * attempt));
              } else {
                submitStatus.textContent = '❌ 自動登録できませんでした。通信環境を確認して、運営にお問い合わせください。';
              }
            }
          }
        };
        const tweetText = encodeURIComponent(
          `PACHI RUSH ARENA 結果🎣\nTOTAL ${state.totalPayout.toLocaleString()}発｜RUSH ${state.rushHits}連｜RANK ${rank}\n${resultDate}\nhttps://pachi-rush-arena.streamlit.app/\n#パチンコ #パチラッシュアリーナ #PACHIRUSHARENA`
        );
        document.getElementById('xShareBtn').href = `https://x.com/intent/tweet?text=${tweetText}`;
        document.getElementById('resultCard').classList.add('active');
        // リザルトが画面に描画されてから登録処理を開始する。
        requestAnimationFrame(() => setTimeout(submitRankingAutomatically, 50));
        updateHUD();
      }

      function stopHold() {
        if (state.holdTimer) {
          clearInterval(state.holdTimer);
          state.holdTimer = null;
        }
      }

      mainBtn.addEventListener('contextmenu', e => e.preventDefault());
      document.getElementById('flickPad').addEventListener('contextmenu', e => e.preventDefault());
      document.getElementById('lcdScreen').addEventListener('selectstart', e => e.preventDefault());
      mainBtn.addEventListener('pointerdown', (e) => {
        e.preventDefault();
        ensureAudio();
        if (state.phase === 'NORMAL') {
          spinNormal();
        } else if (state.phase === 'RUSH') {
          enqueueReserve();
          stopHold();
          state.holdTimer = setInterval(() => {
            if (state.phase === 'RUSH') enqueueReserve();
            else stopHold();
          }, RESERVE_HOLD_INTERVAL_MS);
        }
      });
      ['pointerup', 'pointerleave', 'pointercancel', 'lostpointercapture'].forEach(ev => {
        mainBtn.addEventListener(ev, stopHold);
      });
      window.addEventListener('blur', stopHold);
      document.addEventListener('visibilitychange', () => {
        if (document.hidden) stopHold();
      });

      document.getElementById('retryBtn').addEventListener('click', () => {
        stopHold();
        stopBgm();
        state = {
          phase: 'NORMAL', busy: false, normalSpins: 0, firstPayout: 0,
          stRemaining: 0, rushSpins: 0, rushHits: 0, sevenCount: 0, rush1500Count: 0, rushPayout: 0, totalPayout: 0,
          reserves: [], activeReserve: null, nextReserveId: 1, holdTimer: null,
          rankingSubmissionId: null, rankingSubmissionStarted: false
        };
        pendingPushResolve = null;
        highestOverMilestoneShown = 0;
        overMilestoneQueue = Promise.resolve();
        document.getElementById('overMilestoneOverlay').classList.remove('active');
        document.getElementById('resultCard').classList.remove('active');
        mainBtn.style.display = 'block';
        mainBtn.textContent = '🎰 START（通常抽選）';
        mainBtn.classList.remove('rush-mode');
        sayLuna('restart');
        subPrompt.textContent = 'STARTボタンを押して抽選開始！';
        setReels([3, 7, 5], false);
        document.getElementById('resultPreview').style.display = 'none';
        updateHUD();
      });

      updateHUD();
    })();
    </script>
    </body>
    </html>
    """
)

GAME_HTML = (
    GAME_HTML
    .replace("__PAYOUTS__", json.dumps(RUSH_PAYOUTS))
    .replace("__NORMAL_FISH_CUES__", json.dumps(NORMAL_FISH_CUE_SPECS, ensure_ascii=False))
    .replace("__NORMAL_FISH_CUE_WEIGHTS__", json.dumps(NORMAL_FISH_CUE_WEIGHTS))
    .replace("__NORMAL_RED_CUTIN_CONFIDENCE__", json.dumps({mode: normal_red_cutin_confidence(mode) for mode in ("sakibare", "quick")}))
    .replace("__RESERVE_SPECS__", json.dumps([
        {"key": item["key"], "label": item["label"], "hex": item["hex"], "prob": item["prob"], "hitRate": item["hit_rate"]}
        for item in RESERVE_COLOR_SPECS
    ]))
    .replace("__PUSH_TONES__", json.dumps(PUSH_SIGNAL_LEVELS, ensure_ascii=False))
    .replace("__RESERVE_HOLD_INTERVAL_MS__", str(round(RESERVE_HOLD_INTERVAL_SEC * 1000)))
    .replace("__MAX_RESERVES__", str(MAX_RESERVE))
)

# 公開用キーのみをゲームiframeへ渡す。Secret/service_roleキーは拒否する。
_sb_url, _sb_key = get_supabase_config()
if _sb_url and _sb_key:
    GAME_HTML = GAME_HTML.replace("</head>", "<script>window.PRA_SUPABASE = " + json.dumps({"url": _sb_url, "key": _sb_key}) + ";</script></head>")
else:
    GAME_HTML = GAME_HTML.replace("</head>", "<script>window.PRA_SUPABASE = {};</script></head>")

# --- メイン画面タイトル＆タブ ---
st.markdown(
    "<h2 style='text-align:center;margin-bottom:0.2rem;color:#facc15;'>🎣 PACHI RUSH ARENA</h2>",
    unsafe_allow_html=True,
)

tab_titles = ["🎰 ゲームプレイ", "🏆 ランキング", "📊 スペック・シミュレーション", "📖 遊び方ガイド"]
tab_game, tab_ranking, tab_spec, tab_guide = st.tabs(tab_titles)

with tab_game:
    components.html(GAME_HTML, height=1120, scrolling=True)

with tab_spec:
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("通常時確率", f"1/{NORMAL_PROB_DENOM}", "RUSH突入 100%")
    col2.metric("RUSH確率 / ST", f"1/{RUSH_PROB_DENOM} / {ST_SPINS}回", f"継続率 {ST_CONTINUATION_RATE*100:.2f}%")
    col3.metric("RUSH期待出玉", f"約{THEORETICAL_RUSH_AVG:,.0f}発", f"平均 {EXPECTED_RUSH_HITS:.2f}連")
    col4.metric("総獲得期待出玉", f"約{THEORETICAL_TOTAL_AVG:,.0f}発", f"初当たり平均 {THEORETICAL_NORMAL_AVG:,.0f}発")

    st.divider()
    st.subheader("⚡ 100万試行 モンテカルロ自動シミュレーション（F → SSS+ 全21階級）")
    sim = get_cached_simulation()

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("試行件数 / シード", f"{sim['trials']:,}件", f"Seed: {sim['seed']}")
    m2.metric("平均総獲得出玉", f"{sim['avg_total_payout']:,.2f}発")
    m3.metric("平均RUSH当たり", f"{sim['avg_rush_hits']:.4f}回", f"1万発突破率 {sim['over_10k_rate']:.2f}%")
    m4.metric("最大出玉記録", f"{sim['max_total_payout']:,}発", sim["executed_at"])

    # RANKはF→SSS+の順序を固定し、負値・不正値を描画しない
    rank_order = ["F", "E", "D", "C", "CC", "CCC", "B", "BB", "BBB", "A", "A+", "AA", "AA+", "AAA", "AAA+", "S", "S+", "SS", "SS+", "SSS", "SSS+"]
    rank_count_map = {label: max(0, int(count)) for label, count in zip(sim["rank_labels"], sim["rank_counts"])}
    chart_data = {"RANK": rank_order, "件数": [rank_count_map.get(label, 0) for label in rank_order]}
    chart_rows = [{"RANK": label, "件数": chart_data["件数"][i]} for i, label in enumerate(rank_order)]
    rank_chart = (
        alt.Chart(alt.Data(values=chart_rows))
        .mark_bar(color="#facc15")
        .encode(
            x=alt.X("RANK:N", sort=rank_order, axis=alt.Axis(title="RANK", labelAngle=-40)),
            y=alt.Y("件数:Q", scale=alt.Scale(domainMin=0), axis=alt.Axis(title="試行件数")),
            tooltip=[alt.Tooltip("RANK:N", title="RANK"), alt.Tooltip("件数:Q", title="件数", format=",")],
        )
        .properties(height=360)
        .configure(
            background="#0b1120",
            axis=alt.AxisConfig(
                labelColor="#e2e8f0", titleColor="#f8fafc", labelFontSize=12,
                titleFontSize=14, domainColor="#64748b", tickColor="#64748b",
                gridColor="#334155",
            ),
            view=alt.ViewConfig(stroke="#334155"),
        )
    )
    st.altair_chart(rank_chart, width="stretch")
    st.caption("RANKボーダー（21段階）")
    st.table([{"RANK": label, "ボーダー": f"{border:,} 発以上"} for border, label in RANK_BORDERS])

    c_left, c_right = st.columns(2)
    with c_left:
        st.markdown("**通常時回転数帯別・初当たり出玉（113回転以上は777確定）**")
        st.table(
            [
                {
                    "回転数帯": f"{lo}〜{hi}回転" if hi < 99999 else "113回転以上 (777確定)",
                    "初当たり出玉": f"{pay:,}発",
                    "確率（通常時）": f"{normal_first_hit_band_probability(lo, hi) * 100:.1f}%",
                }
                for lo, hi, pay in NORMAL_FIRST_HIT_TABLE
            ]
        )
    with c_right:
        st.markdown("**RUSH出玉振分け（各10%均等 / 1,500発の半分は777）**")
        st.table(
            [
                {"出玉": f"{pay:,}発", "振分け": "10%"}
                for pay in RUSH_PAYOUTS
            ]
        )

with tab_ranking:
    st.subheader("🏆 オンラインランキング")
    st.caption("ユーザー登録・ログイン不要。プレイ結果は自動で投稿されます。")
    supabase_url, supabase_anon_key = get_supabase_config()

    if not supabase_url or not supabase_anon_key:
        st.info("Supabase接続設定が未完了です。運営者は .streamlit/secrets.toml にURLとPublishable API Keyを設定してください。")
    else:
        refresh_col, note_col = st.columns([1, 3])
        with refresh_col:
            if st.button("🔄 ランキングを最新に更新", use_container_width=True, key="ranking_refresh"):
                get_cached_rankings.clear()
                st.rerun()
        with note_col:
            st.caption("表示が最新でない場合は、更新ボタンを押してください。")
        st.markdown("#### 🔎 自分の記録を探す")
        st.caption("ログイン機能がないため、登録日時と出玉の組み合わせで記録を照合します。")
        f1, f2, f3 = st.columns([1, 1, 1])
        with f1:
            search_date = st.date_input("登録日（日本時間）", value=None, key="ranking_search_date")
        with f2:
            search_payout_enabled = st.checkbox("出玉で絞り込む", value=False, key="ranking_search_payout_enabled")
            search_payout = st.number_input(
                "出玉（発）",
                min_value=300,
                max_value=100000000,
                value=300,
                step=100,
                disabled=not search_payout_enabled,
                key="ranking_search_payout",
            )
            st.caption("出玉検索はゲーム仕様に合わせて300発以上です。")
        with f3:
            st.write("")
            st.write("")
            search_clicked = st.button("この条件で検索", use_container_width=True, key="ranking_search_button")
        if search_clicked:
            st.session_state["ranking_filter_date"] = search_date
            st.session_state["ranking_filter_payout"] = int(search_payout) if search_payout_enabled else None
            st.session_state["ranking_page"] = 1
        filter_date = st.session_state.get("ranking_filter_date")
        filter_payout = st.session_state.get("ranking_filter_payout")
        if filter_date or filter_payout:
            st.info("検索条件：" + (f"{filter_date} " if filter_date else "") + (f"出玉 {filter_payout:,}発" if filter_payout else ""))
            if st.button("検索条件を解除", key="ranking_clear_filter"):
                st.session_state.pop("ranking_filter_date", None)
                st.session_state.pop("ranking_filter_payout", None)
                st.session_state["ranking_page"] = 1
                st.rerun()
        try:
            ranking_page = max(int(st.session_state.get("ranking_page", 1)), 1)
            page_result = get_cached_rankings(supabase_url, supabase_anon_key, ranking_page, filter_payout, filter_date)
        except Exception:
            page_result = None
            st.error("ランキングを読み込めませんでした。Supabaseのテーブル名・RLS設定・接続キーを確認してください。")
        if page_result is not None:
            total_rows = page_result["total"]
            total_pages = max(1, (total_rows + 49) // 50)
            if ranking_page > total_pages:
                ranking_page = total_pages
                st.session_state["ranking_page"] = ranking_page
                page_result = get_cached_rankings(supabase_url, supabase_anon_key, ranking_page, filter_payout, filter_date)
            st.caption(f"{total_rows:,}件 / 全{total_rows:,}件　・　50件 / ページ　・　{ranking_page:,}/{total_pages:,}ページ")
            prev_col, page_col, next_col = st.columns([1, 1, 1])
            with prev_col:
                if st.button("← 前のページ", disabled=ranking_page <= 1, use_container_width=True, key="ranking_prev"):
                    st.session_state["ranking_page"] = ranking_page - 1
                    st.rerun()
            with page_col:
                st.write(f"ページ {ranking_page:,} / {total_pages:,}")
            with next_col:
                if st.button("次のページ →", disabled=ranking_page >= total_pages, use_container_width=True, key="ranking_next"):
                    st.session_state["ranking_page"] = ranking_page + 1
                    st.rerun()
            if page_result["rows"]:
                first_rank = (ranking_page - 1) * 50 + 1
                last_rank = min(ranking_page * 50, total_rows)
                st.subheader(f"{first_rank:,}位〜{last_rank:,}位")
                st.dataframe(page_result["rows"], hide_index=True, width="stretch")
            else:
                st.info("条件に一致する記録はありません。")
            st.caption("同じ日時・出玉の記録が複数ある場合、本人の記録を一意に特定できないことがあります。")

with tab_guide:
    manual_path = Path(__file__).resolve().parent / "docs" / "USER_MANUAL.md"
    if not manual_path.exists():
        st.error("遊び方ガイドのファイル（docs/USER_MANUAL.md）が見つかりません。リポジトリ内の配置を確認してください。")
    else:
        poster_path = manual_path.parent / "assets" / "poster.png"
        if poster_path.exists():
            st.image(str(poster_path), caption="PACHI RUSH ARENA", use_container_width=True)
        manual_text = manual_path.read_text(encoding="utf-8")
        guide_parts = re.split(r"(?m)^## ", manual_text)
        intro = guide_parts[0].split("\n", 1)
        if len(intro) > 1:
            st.markdown(intro[1].strip())
        st.markdown("**目次:** 章ごとの見出しを開いて、ゲームの流れ・信頼度・出玉・保存方法を確認できます。")
        for index, section in enumerate(guide_parts[1:]):
            title, _, body = section.partition("\n")
            with st.expander(title.strip(), expanded=(index == 0)):
                st.markdown(body.strip())
                if title.strip().startswith("2. 基本スペックと通常時"):
                    image_paths = [
                        manual_path.parent / "assets" / "payout_tokutei1.png",
                        manual_path.parent / "assets" / "payout_tokutei2.png",
                    ]
                    existing_images = [path for path in image_paths if path.exists()]
                    if existing_images:
                        captions = [
                            "特図1（通常時）｜初当たり回転数帯ごとの出玉振り分け" if path.name == "payout_tokutei1.png" else "特図2（RUSH時）｜出玉10種類・各10%"
                            for path in existing_images
                        ]
                        st.image([str(path) for path in existing_images], caption=captions, use_container_width=True)
                    else:
                        st.warning("出玉振分けのガイド画像が見つかりません。docs/assets/ の配置を確認してください。")
