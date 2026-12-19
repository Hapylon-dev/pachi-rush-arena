from src import spec
from src.simulation import run_million_simulation, count_rank_distribution
import numpy as np


def test_core_spec_values():
    assert spec.NORMAL_PROB_DENOM == 49
    assert spec.RUSH_PROB_DENOM == 32
    assert spec.ST_SPINS == 80
    assert len(spec.RUSH_PAYOUTS) == 10
    assert sum(spec.RUSH_PAYOUTS) / len(spec.RUSH_PAYOUTS) == 825
    assert len(spec.RANK_BORDERS) == 21
    assert spec.get_rank(52_200) == "SSS+"
    assert abs(sum(spec.normal_first_hit_band_probability(lo, hi) for lo, hi, _ in spec.NORMAL_FIRST_HIT_TABLE) - 1.0) < 1e-12


def test_normal_fish_cues_are_calibrated_to_documented_confidence():
    levels = [float(cue["confidence"]) for cue in spec.NORMAL_FISH_CUE_SPECS]
    assert levels == [0.05, 0.10, 0.25, 0.55, 0.80, 0.95]
    for mode in ("sakibare", "quick"):
        prior = spec.normal_reach_hit_confidence(mode)
        weights = spec.NORMAL_FISH_CUE_WEIGHTS[mode]
        assert abs(sum(weights["hit"]) - 1.0) < 1e-12
        assert abs(sum(weights["miss"]) - 1.0) < 1e-12
        marginal = [prior * hit + (1 - prior) * miss for hit, miss in zip(weights["hit"], weights["miss"])]
        posteriors = [prior * hit / mass for hit, mass in zip(weights["hit"], marginal)]
        assert np.allclose(posteriors, levels, atol=1e-12)
    assert round(spec.normal_red_cutin_confidence("sakibare") * 100, 1) == 21.1
    assert round(spec.normal_red_cutin_confidence("quick") * 100, 1) == 48.4
    assert spec.normal_red_cutin_confidence("sakibare", is_over_113=True) == 1.0
    for mode in ("sakibare", "quick"):
        assert abs(sum(spec.normal_fish_cue_appearance_probability(mode, i) for i in range(6)) - 1.0) < 1e-12
        assert all(spec.normal_fish_cue_appearance_probability(mode, i) > 0 for i in range(6))


def test_reserve_event_posterior_is_50_percent():
    p_hit = 1 / spec.RUSH_PROB_DENOM
    p_event_given_hit = spec.SPECIAL_EVENT_HIT_PROB
    p_event_given_miss = spec.SPECIAL_EVENT_MISS_PROB
    posterior = (p_hit * p_event_given_hit) / (
        p_hit * p_event_given_hit + (1 - p_hit) * p_event_given_miss
    )
    assert abs(posterior - 0.5) < 1e-12


def test_small_simulation_shape_and_rank_order():
    result = run_million_simulation(trials=2_000, seed=12345)
    assert result["trials"] == 2_000
    assert len(result["rank_labels"]) == 21
    assert len(result["rank_counts"]) == 21
    assert result["rank_labels"][0] == "F"
    assert result["rank_labels"][-1] == "SSS+"
    assert sum(result["rank_counts"]) == 2_000


def test_spec_chart_style_mobile_audio_and_luna_dialogue():
    from pathlib import Path

    app = Path(__file__).resolve().parents[1] / "app.py"
    source = app.read_text(encoding="utf-8")
    assert 'alt.X("RANK:N", sort=rank_order' in source
    assert 'alt.Y("件数:Q", scale=alt.Scale(domainMin=0)' in source
    assert 'div[data-testid="stTable"] td { color: #f8fafc !important; }' in source
    assert '[data-testid="stMetricLabel"] *' in source
    assert 'background="#0b1120"' in source
    assert '[data-testid="stTabs"] button[data-baseweb="tab"]' in source
    assert 'background: #172033 !important;' in source
    assert 'color: #f8fafc !important;' in source
    assert '-webkit-text-fill-color: #f8fafc !important;' in source
    assert '[data-testid="stExpander"] details > summary' in source
    theme = (app.parent / ".streamlit" / "config.toml").read_text(encoding="utf-8")
    assert 'base = "dark"' in theme and 'textColor = "#f8fafc"' in theme
    assert 'tab_titles = ["🎰 ゲームプレイ", "🏆 ランキング", "📊 スペック・シミュレーション", "📖 遊び方ガイド"]' in source
    assert 'st.subheader("🏆 オンラインランキング")' in source
    assert 'fetch_entries' in source and 'ランキング自動登録' in source and 'ログイン不要' in source
    ranking_module = (app.parent / "src" / "ranking_entries.py").read_text(encoding="utf-8")
    assert all(label in ranking_module for label in ("総獲得出玉", "RANK", "初当たり回転数", "連チャン数", "プレイ日時"))
    assert "← 前のページ" in source and "次のページ →" in source
    assert 'ranking_entries' in source and 'total_payout' in source and 'total_spins' in source
    assert '"確率（通常時）"' in source
    assert '"ルーレットの色"' not in source
    assert "RUSH_PAYOUT_COLORS" not in source.split("with tab_spec:", 1)[1].split("with tab_ranking:", 1)[0]
    assert source.count('.reserve-area { display:flex') == 1
    assert source.count('.reserve-dots { display:flex') == 1
    assert '.reserve-area { display:block' not in source
    update_hud = source.split("function updateHUD()", 1)[1].split("function renderReserves()", 1)[0]
    assert "else if (state.stRemaining <= 11)" not in update_hud
    retry = source.split("document.getElementById('retryBtn').addEventListener('click', () => {", 1)[1].split("sayLuna('restart')", 1)[0]
    assert retry.count("mainBtn.textContent = '🎰 START（通常抽選）';") == 1
    assert 'id="puchunOverlay"' in source and 'id="puchunFlash"' in source and 'id="puchunCaption"' in source
    assert '.puchun-overlay { position:absolute; inset:0; z-index:30;' in source
    assert '.puchun-flash { position:absolute; inset:0; z-index:31;' in source
    assert '.puchun-caption { position:absolute; inset:0; z-index:32;' in source
    assert "async function triggerPuchunBlackout(label = '777 神海皇降臨')" in source
    assert "playTone(1420, 'sawtooth'" in source and "playTone(110, 'sawtooth'" in source
    puchun_flow = source.split("const winDigit = is777 ? 7 : tenpaiNum;", 1)[1].split("state.totalPayout += payout", 1)[0]
    assert puchun_flow.index("setReels([winDigit, winDigit, winDigit], is777)") < puchun_flow.index("if (isOver113) await triggerPuchunBlackout") < puchun_flow.index("if (is777)")
    assert "function startFinalBgm()" in source and "if (!finalBgmActive) startFinalBgm()" in source
    assert "document.addEventListener('pointerdown', ensureAudio, true);" in source
    assert "document.addEventListener('touchstart', ensureAudio" in source
    assert "document.addEventListener('keydown', ensureAudio, true);" in source
    sakibare = source.split("function playSakibareSound()", 1)[1].split("// RUSH中のアップテンポ", 1)[0]
    assert "const vol = getSeVol();" in sakibare
    assert "setValueAtTime(5200, now)" in sakibare
    assert "exponentialRampToValueAtTime(3800, now + 0.16)" in sakibare
    assert "[0.02, 0.08, 0.14, 0.20]" in sakibare
    assert "createDynamicsCompressor()" in sakibare
    assert "limiter.connect(audioCtx.destination)" in sakibare
    assert "function sayLuna(context)" in source
    assert 'id="seVol" min="0" max="100" value="50"' in source
    assert 'id="bgmVol" min="0" max="100" value="50"' in source
    assert "pra.seVolume.v2" in source and "pra.bgmVolume.v2" in source
    assert 'id="testSakibareSoundBtn">🔊 先バレ音を試聴' in source
    assert "document.getElementById('testSakibareSoundBtn').addEventListener('click', () => {\n        ensureAudio();\n        SFX.sakibare();" in source
    assert "大当たり音を試聴" not in source
    assert "爆釣少女ルナ＆ST80・3種のRUSH振分演出搭載モデル" not in source
    assert "await sleep(2800);" in source
    assert "drumRoll: () =>" in source
    assert "SFX.drumRoll();\n        await sleep(750);\n        const finalPayout" in source
    assert "const resultSnapshot = {" in source and "prepareResultPng(resultDate, rank, resultSnapshot)" in source
    assert "TOTAL ${state.totalPayout.toLocaleString()}発｜RUSH ${state.rushHits}連｜RANK ${rank}" in source
    assert "https://pachi-rush-arena.streamlit.app/" in source
    assert ".main-hold-card::before" in source and "@keyframes holdElectric" in source
    manual_path = Path(__file__).resolve().parents[1] / "docs" / "USER_MANUAL.md"
    guide = manual_path.read_text(encoding="utf-8")
    assert 'manual_path = Path(__file__).resolve().parent / "docs" / "USER_MANUAL.md"' in source
    assert 'with st.expander(title.strip(), expanded=(index == 0))' in source
    assert "## 1. 最初に読むゲームフローとよくある疑問" in guide
    assert "## 4. RUSH保留チャージの操作" in guide
    assert "## 6. TOTAL出玉とRANK" in guide
    assert "## 8. 用語集" in guide
    assert "## 10. よくある質問" in guide
    assert "対象:** 0.3.2-dev 統合改修版" not in guide
    assert "暗転（プチュン）" in guide and "抽選結果と出玉はSTARTを押した時点で決まっており" in guide
    assert "ST残り11回以下" in guide and "ハートビートBGM" in guide
    assert "回転／変動" in guide and "信頼度／出現率" in guide
    assert "演出の強弱、モード選択、ボタンやフリックのタイミングで当否や出玉が書き換わることはありません" in guide
    assert "ST残り11回以下" in guide and "大当たりすると通常のRUSH用BGMに戻ります" in guide
    assert sum(line.startswith("## ") for line in guide.splitlines()) == 10
    assert "RUSH出玉だけ" in guide and "初当たり出玉は含まない" in guide
    assert "結果PNG | ブラウザー内Canvasで作成" in guide and "投稿は自動送信されず" in guide
    assert "ルーレットの色" not in source and "ルーレットの色" in guide
    assert "ダーツの色" not in source and "ダーツの色" not in guide
    assert "## 6. ルナのセリフ" not in guide
    assert "## 11. 実機参考資料とPRAとの違い" not in guide
    assert "起動方法と未確認事項" not in guide
    assert "幻影の巨大マグロ" in guide and "深海の幻影ジンベエザメ" in guide
    assert "赤カットイン" in guide and "虹の釣竿" in guide
    dialogue_block = source.split("const lunaLines = {", 1)[1].split("function sayLuna", 1)[0]
    assert dialogue_block.count("'「") >= 24
    assert "sayLuna(current.isHit ? 'rushHit' : 'rushMiss')" in source
    root = app.parents[0]
    spec = (root / "docs" / "SPECIFICATION.md").read_text(encoding="utf-8")
    readme = (root / "README.md").read_text(encoding="utf-8")
    changelog = (root / "CHANGELOG.md").read_text(encoding="utf-8")
    py_spec = (root / "src" / "spec.py").read_text(encoding="utf-8")
    assert '**版:** 0.3.6-dev' in spec and '0.3.6-dev' in readme.splitlines()[0]
    assert '0.3.5-dev' in changelog and 'PRA 0.3.4-dev 基本スペック' in py_spec


def test_rank_borders_and_negative_payout_exclusion():
    expected_borders = [
        (300, "F"), (600, "E"), (900, "D"), (1200, "C"), (1500, "CC"),
        (1800, "CCC"), (2700, "B"), (3600, "BB"), (4800, "BBB"),
        (6300, "A"), (8400, "A+"), (10500, "AA"), (12900, "AA+"),
        (15600, "AAA"), (18900, "AAA+"), (22500, "S"), (27000, "S+"),
        (32400, "SS"), (39900, "SS+"), (44700, "SSS"), (52200, "SSS+"),
    ]
    expected = [label for _, label in expected_borders]
    assert spec.RANK_BORDERS == expected_borders
    labels = [label for _, label in spec.RANK_BORDERS]
    assert labels == expected
    assert [spec.get_rank(border) for border, _ in spec.RANK_BORDERS] == expected


def test_supabase_leaderboard_is_read_only_and_uses_verified_rows(monkeypatch):
    import json
    from urllib.parse import parse_qs, urlsplit
    from src import leaderboard

    response_rows = [
        {"total_payout": 52_200, "initial_spins": 162, "rush_hits": 7, "played_at": "2026-12-19T00:00:00Z", "verification_status": "verified"},
        {"total_payout": 99_999, "initial_spins": 1, "rush_hits": 20, "played_at": "2026-12-19T00:00:00Z", "verification_status": "pending"},
        {"total_payout": -1, "initial_spins": 1, "rush_hits": 0, "played_at": "2026-12-19T00:00:00Z", "verification_status": "verified"},
        {"total_payout": 300, "rush_hits": 0, "played_at": "2026-12-19T00:00:00Z", "verification_status": "verified"},
    ]

    class FakeResponse:
        headers = {"Content-Range": "100-103/125"}
        def __enter__(self): return self
        def __exit__(self, *_): return False
        def read(self): return json.dumps(response_rows).encode("utf-8")

    def fake_urlopen(request, timeout):
        assert request.method == "GET"
        assert timeout == 5.0
        assert request.headers["Apikey"] == "anon-public-key"
        assert "service_role" not in request.headers["Authorization"]
        assert request.headers["Range"] == "100-149"
        assert request.headers["Range-unit"] == "items"
        assert request.headers["Prefer"] == "count=exact"
        query = parse_qs(urlsplit(request.full_url).query)
        assert query["verification_status"] == ["eq.verified"]
        assert query["select"] == ["total_payout,initial_spins,rush_hits,played_at,verification_status"]
        assert query["order"] == ["total_payout.desc,played_at.asc,id.asc"]
        assert query["limit"] == ["50"]
        return FakeResponse()

    monkeypatch.setattr(leaderboard, "urlopen", fake_urlopen)
    result = leaderboard.fetch_verified_rankings("https://example.supabase.co", "anon-public-key", page=3)
    assert result["total"] == 125 and result["page"] == 3 and result["page_size"] == 50
    assert result["rows"] == [{
        "順位": "101位",
        "総獲得出玉": "52,200発",
        "RANK": "SSS+",
        "初当たり回転数": "162回転",
        "連チャン数": "7連",
        "プレイ日時": "2026年12月19日 09:00 JST",
    }]


def test_supabase_leaderboard_rejects_service_role_keys():
    import base64
    import json
    import pytest
    from src.leaderboard import fetch_verified_rankings

    payload = base64.urlsafe_b64encode(json.dumps({"role": "service_role"}).encode()).decode().rstrip("=")
    token = f"header.{payload}.signature"
    with pytest.raises(ValueError, match="service_role"):
        fetch_verified_rankings("https://example.supabase.co", token)
    with pytest.raises(ValueError, match="Page"):
        fetch_verified_rankings("https://example.supabase.co", "public-key", page=0)
    with pytest.raises(ValueError, match="Page"):
        fetch_verified_rankings("https://example.supabase.co", "public-key", page=1.5)
    with pytest.raises(ValueError, match="Page"):
        fetch_verified_rankings("https://example.supabase.co", "public-key", page=10_001)
    with pytest.raises(ValueError, match="HTTPS"):
        fetch_verified_rankings("http://example.supabase.co", "public-key")
    counts = count_rank_distribution(np.array([-1, 0, 299, 300, 599, 600]))
    assert sum(counts) == 5
    assert counts[0] == 4
    assert counts[1] == 1


def test_streamlit_ranking_has_anonymous_submission_and_search(monkeypatch):
    import json
    from pathlib import Path
    from streamlit.testing.v1 import AppTest
    from src import ranking_entries

    requests = []

    class FakeResponse:
        def __init__(self, rows, headers):
            self.rows = rows
            self.headers = headers
        def __enter__(self): return self
        def __exit__(self, *_): return False
        def read(self): return json.dumps(self.rows).encode("utf-8")

    def fake_urlopen(request, timeout):
        requests.append(request.headers.get("Range", ""))
        rows = [{"id": "00000000-0000-0000-0000-000000000001", "total_payout": 9750,
                 "total_spins": 162, "created_at": "2026-12-19T06:22:00Z"}]
        return FakeResponse(rows, {"Content-Range": "0-49/1"})

    monkeypatch.setattr(ranking_entries, "urlopen", fake_urlopen)
    app = AppTest.from_file(Path(__file__).resolve().parents[1] / "app.py")
    app.secrets["supabase"] = {"url": "https://pagination-test.supabase.co", "publishable_key": "pagination-test-key"}
    app.run(timeout=60)
    assert not app.exception
    assert any("自分の記録を探す" in item.value for item in app.markdown)
    assert list(app.dataframe[0].value.columns) == ["出玉", "RANK", "総回転数", "登録日時"]
    assert requests == ["0-49"]
    assert any(button.key == "ranking_next" for button in app.button)


def test_normal_payout_boundaries_ver4():
    expected = {1: 300, 5: 300, 6: 600, 11: 600, 12: 900, 112: 2700, 113: 3000, 500: 3000}
    for spins, payout in expected.items():
        assert spec.get_normal_first_hit_payout(spins) == payout


def test_rush_payout_distribution_and_average():
    assert spec.RUSH_PAYOUTS == [150, 300, 450, 600, 750, 900, 1050, 1200, 1350, 1500]
    assert len(spec.RUSH_PAYOUTS) == 10
    assert sum(spec.RUSH_PAYOUTS) / 10 == 825


def test_reserve_weighted_hit_rate_is_one_over_32():
    weighted = sum(float(item["prob"]) * float(item["hit_rate"]) for item in spec.RESERVE_COLOR_SPECS)
    assert abs(weighted - (1 / spec.RUSH_PROB_DENOM)) < 1e-12


def test_reserve_confidence_tiers_match_requested_colors():
    assert [item["label"] for item in spec.RESERVE_COLOR_SPECS] == ["白", "青", "緑", "赤", "虹"]
    assert [item["hit_rate"] for item in spec.RESERVE_COLOR_SPECS] == [0.01, 0.15, 0.45, 0.90, 1.00]
    assert all(float(item["prob"]) > 0 for item in spec.RESERVE_COLOR_SPECS)
    assert abs(sum(float(item["prob"]) for item in spec.RESERVE_COLOR_SPECS) - 1.0) < 1e-12


def test_special_event_conditional_probability_is_50_percent():
    p_hit = 1 / spec.RUSH_PROB_DENOM
    p_event_hit = spec.SPECIAL_EVENT_HIT_PROB
    p_event_miss = spec.SPECIAL_EVENT_MISS_PROB
    posterior = p_hit * p_event_hit / (p_hit * p_event_hit + (1 - p_hit) * p_event_miss)
    assert abs(posterior - 0.5) < 1e-12


def test_push_tone_levels_are_calibrated_and_total_confidence_is_50_percent():
    assert [item["key"] for item in spec.PUSH_SIGNAL_LEVELS] == ["white", "red", "gold", "rainbow"]
    assert [item["confidence"] for item in spec.PUSH_SIGNAL_LEVELS] == [0.10, 0.30, 0.70, 0.90]
    hit_weights = spec.get_push_signal_tone_weights(is_hit=True)
    miss_weights = spec.get_push_signal_tone_weights(is_hit=False)
    assert abs(sum(hit_weights) - 1.0) < 1e-12
    assert abs(sum(miss_weights) - 1.0) < 1e-12
    # The trigger itself is P(signal|hit)=1/2 and P(signal|miss)=1/62.
    trigger_hit = spec.SPECIAL_EVENT_HIT_PROB
    trigger_miss = spec.SPECIAL_EVENT_MISS_PROB
    p_hit = 1 / spec.RUSH_PROB_DENOM
    trigger_rate = p_hit * trigger_hit + (1 - p_hit) * trigger_miss
    assert abs(trigger_rate - 1 / 32) < 1e-12
    assert abs(p_hit * trigger_hit / trigger_rate - 0.5) < 1e-12
    for level, p_tone_hit, p_tone_miss in zip(spec.PUSH_SIGNAL_LEVELS, hit_weights, miss_weights):
        posterior = trigger_hit * p_hit * p_tone_hit / (
            trigger_hit * p_hit * p_tone_hit + trigger_miss * (1 - p_hit) * p_tone_miss
        )
        assert abs(posterior - float(level["confidence"])) < 1e-12


def test_rush_payouts_remain_uniform_and_darts_are_the_only_minigame():
    rng = np.random.default_rng(20261213)
    payout_draws = rng.choice(np.asarray(spec.RUSH_PAYOUTS), size=100_000)
    payout_counts = np.array([(payout_draws == payout).sum() for payout in spec.RUSH_PAYOUTS])
    assert np.all(np.abs(payout_counts / 100_000 - 0.10) < 0.006)
    assert not hasattr(spec, "RUSH_MINIGAMES")


def test_app_removes_deleted_modes_reaches_and_minigames_and_keeps_surviving_flows():
    from pathlib import Path

    app = (Path(__file__).parents[1] / "app.py").read_text(encoding="utf-8")
    assert 'option value="premium"' not in app
    assert 'option value="dopagaki"' not in app
    assert "結果PNG保存" not in app
    normal_modes = app.split('<select id="normalMode">', 1)[1].split('</select>', 1)[0]
    rush_modes = app.split('<select id="rushMode">', 1)[1].split('</select>', 1)[0]
    assert 'value="kaigan"' not in normal_modes + rush_modes
    for removed in ("showKaigan", "kaiganOverlay", "showDiveReach", "dive-overlay", "miniGameOverlay", "bowling", "batting", "ボウリング", "バッティング", "ダイブリーチ", "開眼"):
        assert removed not in app
    assert 'id="mainHoldCard"' in app
    assert 'const stepDelay = 1150;' in app
    assert "await waitForPush(current.pushTone)" in app
    assert "await playDartRoulette(current.payout)" in app
    assert "prepareResultPng(resultDate, rank, resultSnapshot)" in app
    assert "RESERVE_HOLD_INTERVAL_MS" in app and spec.RESERVE_HOLD_INTERVAL_SEC == 0.12
    assert spec.RESERVE_HOLD_INTERVAL_SEC * 1000 < 240  # shortest non-interactive digest interval
    assert ".queued-hold { width:20px" in app
    assert "state.reserves.length + (state.activeReserve ? 1 : 0) >= MAX_RESERVES" in app
    assert spec.MAX_RESERVE == 8
    assert "function playSakibareSound()" in app and "function playJackpotSound()" in app
    assert "SFX.sakibare()" in app and "SFX.jackpot(is777)" in app
    assert "if (sakibare) {\n          SFX.sakibare();" in app
    assert "if (rMode === 'sakibare' && current.specialEvent) {\n          SFX.sakibare();" in app
    assert "SFX.kyuin" not in app
    result_logic = app.split("function prepareResultPng", 1)[1].split("function stopHold", 1)[0]
    assert "777 BONUS" not in result_logic
    assert "RUSHモード" not in result_logic
    assert result_logic.count("RUSH連チャン数") == 2
    assert "RUSH大当たり" not in result_logic and "最大連チャン" not in result_logic
    assert 'st.table([{"RANK": label, "ボーダー": f"{border:,} 発以上"} for border, label in RANK_BORDERS])' in app
