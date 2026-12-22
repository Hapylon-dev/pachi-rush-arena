from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_user_manual_has_sleep_wake_steps():
    manual = (ROOT / "docs" / "USER_MANUAL.md").read_text(encoding="utf-8")
    for phrase in (
        "Yes, get this app back up!",
        "This will take just a sec! Your app is waking up!",
        "Hmm... looks like it's taking longer than normal.",
        "ページを再読み込み",
    ):
        assert phrase in manual


def test_user_manual_discloses_automatic_ranking_data():
    manual = (ROOT / "docs" / "USER_MANUAL.md").read_text(encoding="utf-8")
    assert "RUSH終了時" in manual
    assert "TOTAL出玉" in manual
    assert "Supabaseへ送信" in manual
    assert "ランキングにはゲーム結果と登録日時が表示" in manual


def test_user_manual_has_usage_and_liability_notice():
    manual = (ROOT / "docs" / "USER_MANUAL.md").read_text(encoding="utf-8")
    assert "## 12. 利用上の注意・免責事項・プライバシー" in manual
    assert "法令上認められる範囲" in manual
    assert "個人情報や機密情報" in manual


def test_deployment_guide_warns_against_blind_sql_reruns():
    guide = (ROOT / "docs" / "DEPLOYMENT_SECURITY.md").read_text(encoding="utf-8")
    assert "内容未確認のまま" in guide
    assert "TRUNCATE" in guide



def test_poster_is_embedded_in_guide_and_present():
    poster = ROOT / "docs" / "assets" / "poster.png"
    source = (ROOT / "app.py").read_text(encoding="utf-8")
    assert poster.is_file() and poster.stat().st_size > 100_000
    assert 'poster_path = manual_path.parent / "assets" / "poster.png"' in source


def test_manual_has_no_obsolete_777_references_or_removed_sections():
    manual = (ROOT / "docs" / "USER_MANUAL.md").read_text(encoding="utf-8")
    assert "777" not in manual
    assert "演出表示の補足（0.4.8ベース改修）" not in manual
    assert "### バトルリーチの対戦相手" not in manual
    assert "101位（3ページ目）" not in manual
    assert "## 13. 直近の画面・操作改善（Ver.0.4.16）" not in manual


def test_mobile_total_strip_and_page_aligned_ranking_bands():
    source = (ROOT / "app.py").read_text(encoding="utf-8")
    assert 'id="playTotalValue"' in source
    assert "playTotalValue.textContent" in source
    assert "page_start = ((max(rank_no, 1) - 1) // 50) * 50 + 1" in source
    assert 'return (f"{page_start:,}位〜", f"band-{page_start}")' in source


def test_readme_displays_the_project_poster():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "![PACHI RUSH ARENA ポスター](docs/assets/poster.png)" in readme
    assert (ROOT / "docs" / "assets" / "poster.png").is_file()


def test_app_and_ranking_module_share_service_role_validator():
    source = (ROOT / "app.py").read_text(encoding="utf-8")
    ranking = (ROOT / "src" / "ranking_entries.py").read_text(encoding="utf-8")
    assert "from src.ranking_entries import fetch_entries, is_service_role_key" in source
    assert "def is_service_role_key(" in ranking
    assert "is_service_role_key(key)" in source
