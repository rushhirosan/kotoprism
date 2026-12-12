"""ブラウザ検証（実Chrome）。AI応答はモック。Chromeが無ければskip。"""
import json
import threading

import pytest

pw = pytest.importorskip("playwright.sync_api")
from werkzeug.serving import make_server  # noqa: E402

from app import create_app  # noqa: E402
from conftest import MockClient, character  # noqa: E402

XSS = '<img src=x onerror="window.__xss=1">'


@pytest.fixture(scope="module")
def browser():
    with pw.sync_playwright() as p:
        try:
            b = p.chromium.launch(channel="chrome")
        except Exception as e:  # pragma: no cover
            pytest.skip(f"Chrome 起動不可: {e}")
        yield b
        b.close()


def serve(cfg, client):
    cfg.client_daily_limit = cfg.daily_limit = 1000
    srv = make_server("127.0.0.1", 0, create_app(cfg, client=client), threaded=True)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_port}"


@pytest.fixture
def site(cfg):
    srv, url = serve(cfg, MockClient(char_over={"interpretation": XSS, "action_icon": "share"}))
    yield url
    srv.shutdown()


def open_page(browser, url, width=375, **ctx):
    c = browser.new_context(viewport={"width": width, "height": 800}, **ctx)
    page = c.new_page()
    page.goto(url)
    return page


def no_hscroll(page):
    return page.evaluate("document.documentElement.scrollWidth <= document.documentElement.clientWidth")


def perform(page, text="金曜日15時までに3枚の資料をチーム全員にメールで送って"):
    page.fill("#text", text)
    page.click("#submit")
    page.wait_for_selector("#stage:not([hidden])")


def test_home_branding_and_notice(browser, site):
    page = open_page(browser, site)
    assert page.title() == "コトプリズム（KotoPrism）"
    assert "個人情報" in page.inner_text("#privacy-notice") and "AI" in page.inner_text("#privacy-notice")
    assert no_hscroll(page)
    html = page.content()
    assert "Misunderstanding" not in html
    for code in ("ISTJ", "INTJ"):  # 4文字コードを画面に表示しない
        assert code not in page.inner_text("body")
    assert page.locator(".chip").count() >= 6
    page.screenshot(path="/tmp/kp_home.png", full_page=True)


def test_cast_selection_limit_and_submit_gating(browser, site):
    page = open_page(browser, site)
    assert page.is_disabled("#submit")  # 文が空
    page.fill("#text", "あ" * 201)
    assert page.is_disabled("#submit")
    page.fill("#text", "あ")
    assert page.is_enabled("#submit")
    # 4人選択済み: 未選択はすべて無効
    assert page.locator("#cast input:not(:checked)").evaluate_all("els => els.every(e => e.disabled)")
    page.locator("#cast input:checked").first.uncheck()
    assert page.is_disabled("#submit")  # 3人


def test_four_acts_no_extra_api_and_no_overflow(browser, site):
    page = open_page(browser, site)
    reqs = []
    page.on("request", lambda r: reqs.append(r.url) if "/api/" in r.url else None)
    perform(page)
    assert len(reqs) == 1
    assert not page.is_visible("#input")  # 舞台の画面へ切り替わる
    titles = []
    for i in range(5):
        page.click(f"#tabs .tab >> nth={i}")
        titles.append(page.inner_text("#act-title"))
        assert no_hscroll(page)
        page.screenshot(path=f"/tmp/kp_act{i + 1}.png", full_page=True)
    assert titles[0].startswith("ACT1") and titles[3].startswith("ACT4") and titles[4] == "まとめ"
    assert len(reqs) == 1  # 幕の切替・答え合わせで追加APIなし
    assert page.locator(".row").count() == 4 and page.is_visible("#check")
    assert page.locator(".row .sum").count() == 16  # まとめの段では各行に受け取り方・気持ち・行動・結果
    assert page.locator("#act mark").count() == 0 and "引っかかった" not in page.inner_text("#stage")  # ADR-0010


def test_all_four_cards_visible_per_act(browser, site):
    page = open_page(browser, site)
    perform(page)
    assert page.locator(".row").count() == 4


def test_autoplay_advances_rows_and_act1_is_not_repeated_text(browser, site):
    """ADR-0008: 4人の行が並び、幕が自動で切り替わる。ACT1 は同じ文の吹き出しを出さない。"""
    page = open_page(browser, site, reduced_motion="no-preference")
    page.fill("#guess", "期限だけ見る")
    perform(page)
    assert page.inner_text("#act-title").startswith("ACT1")
    assert page.locator(".row .bubble.listening").count() == 4 and "お題を聞いています" not in page.inner_text("#act")
    assert "同じ言葉を受け取りました" in page.inner_text("#act-caption")
    assert "期限だけ見る" in page.inner_text("#act-caption .memo")
    page.wait_for_selector("#act-title:has-text('ACT2')", timeout=6000)
    assert page.locator(".row .bubble").count() == 4 and page.inner_text("#play").endswith("一時停止")
    page.click("#play")  # 一時停止すると進まない
    page.wait_for_timeout(300)
    assert page.inner_text("#play").endswith("再生")
    page.click("#skip")
    assert page.inner_text("#act-title") == "まとめ" and page.is_visible("#check")


def test_back_returns_to_input_and_browser_back_works(browser, site):
    page = open_page(browser, site)
    perform(page)
    page.click("#back")
    page.wait_for_selector("#input:not([hidden])")
    assert not page.is_visible("#stage") and page.is_visible("#to-stage")
    page.click("#to-stage")
    assert page.is_visible("#stage")
    page.go_back()
    page.wait_for_selector("#input:not([hidden])")


def test_reduced_motion_does_not_autoplay(browser, site):
    page = open_page(browser, site, reduced_motion="reduce")
    perform(page)
    page.wait_for_timeout(3200)
    assert page.inner_text("#act-title").startswith("ACT1") and page.inner_text("#play").endswith("再生")


def test_ai_output_is_text_not_html(browser, site):
    page = open_page(browser, site)
    perform(page)
    page.click("#tabs .tab >> nth=1")
    assert XSS in page.inner_text("#act")
    assert page.evaluate("window.__xss") is None and page.locator("#act img").count() == 0


def test_expressions_and_action_icons_render(browser, site):
    page = open_page(browser, site)
    perform(page)
    page.click("#tabs .tab >> nth=2")
    assert "共有する" in page.inner_text("#act")
    assert page.locator(".action-row svg").count() == 4
    page.click("#tabs .tab >> nth=0")
    assert "平常" in page.inner_text("#act")
    page.click("#tabs .tab >> nth=1")
    assert "集中" in page.inner_text("#act")  # モックの感情はfocused


def test_prediction_not_sent_and_double_click_single_request(browser, site):
    page = open_page(browser, site)
    bodies = []
    page.on("request", lambda r: bodies.append(r.post_data) if "/api/v1/perform" in r.url else None)
    page.fill("#guess", "私の秘密の予想メモ")
    page.fill("#text", "大丈夫だよ")
    page.dblclick("#submit")
    page.wait_for_selector("#stage:not([hidden])")
    assert len(bodies) == 1
    sent = json.loads(bodies[0])
    assert set(sent) == {"text", "context", "cast_ids"} and "予想メモ" not in bodies[0]


def test_error_keeps_input_and_previous_result(browser, cfg):
    from app.services.sakura import UpstreamError
    client = MockClient()
    srv, url = serve(cfg, client)
    try:
        page = open_page(browser, url)
        perform(page, "大丈夫だよ")
        before = page.inner_text("#quote")
        client.error = UpstreamError("UPSTREAM_LIMIT", "x")
        page.click("#back")
        page.fill("#text", "別の言葉")
        page.click("#submit")
        page.wait_for_selector("#status.error")
        assert "混み合って" in page.inner_text("#status")
        assert page.input_value("#text") == "別の言葉"  # 入力保持
        assert page.is_enabled("#submit")  # 手動再試行可
        page.click("#to-stage")  # 旧結果保持
        assert page.inner_text("#quote") == before and page.is_visible("#stage")
    finally:
        srv.shutdown()


def test_keyboard_arrow_navigation_and_focus(browser, site):
    page = open_page(browser, site)
    perform(page)
    page.focus("#stage-h")
    page.keyboard.press("ArrowRight")
    assert page.inner_text("#act-title").startswith("ACT2")
    page.keyboard.press("ArrowRight")
    assert page.inner_text("#act-title").startswith("ACT3")
    page.keyboard.press("ArrowLeft")
    assert page.inner_text("#act-title").startswith("ACT2")
    assert page.locator("#tabs .tab[aria-current=step]").inner_text().startswith("ACT2")
    assert page.inner_text("#play").endswith("再生")  # 手で動かしたら自動進行は止まる


def test_reduced_motion_disables_animation(browser, site):
    page = open_page(browser, site, reduced_motion="reduce")
    perform(page)
    assert page.evaluate("getComputedStyle(document.querySelector('.card')).animationName") == "none"
    page2 = open_page(browser, site, reduced_motion="no-preference")
    perform(page2)
    assert page2.evaluate("getComputedStyle(document.querySelector('.card')).animationName") != "none"


def test_csp_blocks_nothing_needed(browser, site):
    page = open_page(browser, site)
    errs = []
    page.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: errs.append(str(e)))
    perform(page)
    page.click("#tabs .tab >> nth=4")
    assert errs == []


def test_16_avatars_distinguishable_without_color(browser, site):
    page = open_page(browser, site)
    sigs = page.evaluate("""() => Array.from(document.querySelectorAll('#cast svg')).map(s => {
        const c = s.cloneNode(true);
        c.querySelectorAll('[fill]').forEach(e => { if (e.getAttribute('fill') !== 'none' && e.getAttribute('fill') !== '#1f2430') e.setAttribute('fill', '#000'); });
        c.removeAttribute('aria-label'); return c.innerHTML; })""")
    assert len(sigs) == 16 and len(set(sigs)) == 16
    colors = page.evaluate("Array.from(document.querySelectorAll('#cast svg .avatar-body > :first-child')).map(e => e.getAttribute('fill'))")
    assert len(set(colors)) == 16


def test_avatar_sheet_screenshot_all_emotions(browser, site):
    page = open_page(browser, site, width=800)
    page.evaluate("""() => {
      const root = document.createElement('div'); root.id = 'sheet'; document.body.prepend(root);
      const cast = JSON.parse(document.getElementById('cast-data').textContent);
      Object.keys(KP_Avatars.EMOTIONS).forEach(e => { const row = document.createElement('div'); row.style.display='flex';
        cast.forEach(p => row.appendChild(KP_Avatars.avatar(p, e, 48))); root.appendChild(row); });
      const r = document.createElement('div'); Object.keys(KP_Avatars.ACTIONS).forEach(a => r.appendChild(KP_Avatars.icon(a, 32))); root.appendChild(r); }""")
    page.locator("#sheet").screenshot(path="/tmp/kp_avatars.png")
    assert page.locator("#sheet svg").count() == 6 * 16 + 6


def test_busy_spinner_shown_while_generating(browser, cfg):
    import time

    class Slow(MockClient):
        def chat(self, system, user, timeout):
            time.sleep(0.4)
            return super().chat(system, user, timeout)

    srv, url = serve(cfg, Slow())
    try:
        page = open_page(browser, url)
        page.fill("#text", "大丈夫だよ")
        page.click("#submit")
        page.wait_for_selector("#status.busy")
        spin = "getComputedStyle(document.querySelector('#status'), '::before').animationName"
        assert page.evaluate(spin) == "spin"
        assert page.evaluate("getComputedStyle(document.querySelector('#replay-status'), '::before').content") == "none"
        page.wait_for_selector("#stage:not([hidden])")
        assert page.locator("#status.busy").count() == 0
    finally:
        srv.shutdown()


def test_pager_hidden_for_four_cast(browser, site):
    page = open_page(browser, site)
    perform(page)
    assert not page.is_visible("#pager") and not page.is_visible("#page-label")


# ---- T05: 発見・聞き直し (AC-013〜015, AC-028) ----
def test_answer_check_with_memo_no_extra_api_and_shows_reason(browser, site):
    """ADR-0010: 予想メモと比べて、近かった人・意外だった人を選ぶ。端末内のみ。"""
    page = open_page(browser, site)
    reqs = []
    page.on("request", lambda r: reqs.append(r.url) if "/api/" in r.url else None)
    page.fill("#guess", "私なら期限だけ見る")
    perform(page)
    page.click("#skip")
    check = page.locator("#check")
    assert "答え合わせ" in check.inner_text() and "私なら期限だけ見る" in check.locator(".memo").inner_text()
    near, surprise = check.locator(".check-q").all()
    assert near.locator(".pick").count() == 4 and surprise.locator(".pick").count() == 4
    btn = surprise.locator(".pick").nth(1)
    assert btn.get_attribute("aria-pressed") == "false"
    btn.click()
    assert btn.get_attribute("aria-pressed") == "true"
    assert "前提: 指示が具体的" in surprise.locator(".check-detail").inner_text()  # 生成済みの理由
    surprise.locator(".pick").nth(2).click()  # 1人だけ選べる
    assert surprise.locator(".pick[aria-pressed=true]").count() == 1
    page.click("#tabs .tab >> nth=1")
    page.click("#tabs .tab >> nth=4")  # 幕を戻っても選択は残る
    assert page.locator("#check .check-q >> nth=1").locator(".pick[aria-pressed=true]").count() == 1
    assert near.locator(".check-detail").inner_text() == ""
    assert no_hscroll(page)
    assert len(reqs) == 1


def test_answer_check_without_memo(browser, site):
    page = open_page(browser, site)
    perform(page)
    page.click("#skip")
    assert "予想メモはありません" in page.inner_text("#check")


def test_replay_sends_fingerprint_only_changes_text_and_keeps_history(browser, site):
    page = open_page(browser, site)
    bodies = []
    page.on("request", lambda r: bodies.append(json.loads(r.post_data)) if "/api/v1/perform" in r.url else None)
    perform(page, "なるべく早く対応して")
    page.fill("#replay-text", "明日の17時までに対応して")
    page.click("#replay-btn")
    page.wait_for_selector("#runs-wrap:not([hidden])")
    first, second = bodies
    assert second["text"] == "明日の17時までに対応して"
    assert second["context"] == first["context"] and second["cast_ids"] == first["cast_ids"]
    assert second["replay_fingerprint"] and "replay_fingerprint" not in first
    assert page.locator("#runs .tab").count() == 2
    assert "1回目 → 2回目" in page.inner_text("#diff") and "良し悪しは決まりません" in page.inner_text("#diff")
    assert no_hscroll(page)
    page.click("#runs .tab >> nth=0")  # 前の回を閲覧
    assert "なるべく早く対応して" in page.inner_text("#quote")
    assert page.locator("#diff h3").count() == 0
    page.screenshot(path="/tmp/kp_replay.png", full_page=True)


def test_replay_conditions_changed_is_not_called_replay_and_keeps_result(browser, cfg):
    client = MockClient()
    srv, url = serve(cfg, client)
    try:
        page = open_page(browser, url)
        perform(page, "大丈夫だよ")
        cfg.model = "other-model"  # 条件(指紋)が変わる
        page.fill("#replay-text", "大丈夫ですよ")
        page.click("#replay-btn")
        page.wait_for_selector("#replay-status.error")
        assert "新しい実験" in page.inner_text("#replay-status")
        assert page.is_visible("#stage") and "大丈夫だよ" in page.inner_text("#quote")
        assert not page.is_visible("#runs-wrap")  # 履歴（2回目）に混ぜない
        assert page.is_disabled("#replay-btn")
        # 新規実験として実行すると新しい条件で成功し、聞き直し可能に戻る
        page.click("#back")
        page.fill("#text", "大丈夫ですよ")
        page.click("#submit")
        page.wait_for_selector("#quote:has-text('ですよ')")
        page.fill("#replay-text", "大丈夫だね")
        assert page.is_enabled("#replay-btn")
    finally:
        srv.shutdown()
