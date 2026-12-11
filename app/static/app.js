(function () {
  "use strict";
  var A = window.KP_Avatars;
  var CAST = JSON.parse(document.getElementById("cast-data").textContent);
  var BY_ID = {};
  CAST.forEach(function (c) { BY_ID[c.id] = c; });
  var DEFAULT_CAST = ["INTJ", "INFP", "ISTJ", "ESTP"];
  var TOPICS = [
    "なるべく早く対応して", "明日までに確認して", "自由に仕事をして", "適当に夕飯を作って",
    "大丈夫だよ", "普通にして", "もっと主体的に", "いい感じに作って", "好きに使っていいよ",
    "無理しないで", "幸せに暮らしたい"
  ];
  var EXPLICIT_TOPIC = "金曜日15時までに3枚の資料をチーム全員にメールで送って";
  var CONTEXT_LABEL = { none: "指定なし", work: "仕事", daily: "日常", family: "家庭" };
  var ACTS = ["聞く", "解釈", "行動", "結果", "比較"];
  var ERRORS = {
    INVALID_INPUT: "入力を確認してください。",
    RATE_LIMIT: "本日の利用回数の上限に達しました。明日またお試しください。",
    BUDGET_EXCEEDED: "ただいま混み合っています。時間をおいてお試しください。",
    UPSTREAM_LIMIT: "AIサービスが混み合っています。数分待ってから、もう一度お試しください。",
    UPSTREAM_TIMEOUT: "AIの応答に時間がかかりすぎました。もう一度お試しください。",
    UPSTREAM_FAILURE: "AIサービスの呼び出しに失敗しました。もう一度お試しください。",
    INVALID_AI_OUTPUT: "AIの出力を正しく受け取れませんでした。もう一度お試しください。",
    CONDITIONS_CHANGED: "条件が変わったため、新しい実験として実行してください。"
  };

  var $ = function (id) { return document.getElementById(id); };
  var textEl = $("text"), guessEl = $("guess"), ctxEl = $("context"), submit = $("submit"), statusEl = $("status");
  var state = { result: null, text: "", context: "none", act: 0, page: 0, busy: false, fingerprint: null,
    runs: [], cur: 0, ids: [], marks: {} };

  function len(s) { return Array.from(s.trim()).length; }
  function node(tag, cls, text) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text !== undefined) e.textContent = text;  // AI出力は常にtextContent
    return e;
  }

  // ---- 入力フォーム ----
  function topicChip(t, tag) {
    var b = node("button", "chip");
    b.type = "button";
    if (tag) {
      b.appendChild(node("span", "chip-tag", tag));
      b.setAttribute("aria-label", tag + "の例: " + t);
    }
    b.appendChild(document.createTextNode(t));
    b.addEventListener("click", function () { textEl.value = t; refresh(); textEl.focus(); });
    $("topics").appendChild(b);
  }
  TOPICS.forEach(function (t) { topicChip(t); });
  topicChip(EXPLICIT_TOPIC, "明確な指示");

  (function () {
    var strip = $("topics"), wrap = $("topics-wrap"), prev = $("topics-prev"), next = $("topics-next");
    function update() {
      var max = strip.scrollWidth - strip.clientWidth;
      var left = strip.scrollLeft > 2, right = strip.scrollLeft < max - 2;
      wrap.classList.toggle("can-left", left);
      wrap.classList.toggle("can-right", right);
      wrap.classList.toggle("scrollable", max > 2);
      $("topics-hint").hidden = max <= 2;
    }
    function page(dir) {
      var smooth = !window.matchMedia("(prefers-reduced-motion: reduce)").matches;
      strip.scrollBy({ left: dir * strip.clientWidth * 0.8, behavior: smooth ? "smooth" : "auto" });
    }
    prev.addEventListener("click", function () { page(-1); });
    next.addEventListener("click", function () { page(1); });
    strip.addEventListener("scroll", update, { passive: true });
    window.addEventListener("resize", update);
    update();
  })();

  CAST.forEach(function (c) {
    var label = node("label", "cast-option");
    var cb = document.createElement("input");
    cb.type = "checkbox"; cb.value = c.id; cb.checked = DEFAULT_CAST.indexOf(c.id) >= 0;
    cb.addEventListener("change", refresh);
    label.appendChild(cb);
    var a = A.avatar(c, "neutral", 44);
    a.setAttribute("aria-hidden", "true"); a.removeAttribute("role");
    label.appendChild(a);
    label.appendChild(node("span", "cast-name", c.display_name));
    $("cast").appendChild(label);
  });

  function selected() {
    return Array.prototype.filter.call($("cast").querySelectorAll("input"), function (i) { return i.checked; })
      .map(function (i) { return i.value; });
  }

  function refresh() {
    var n = len(textEl.value), sel = selected();
    $("count").textContent = n + " / 200";
    $("count").classList.toggle("over", n > 200);
    $("cast-count").textContent = sel.length + " / 4";
    Array.prototype.forEach.call($("cast").querySelectorAll("input"), function (i) {
      i.disabled = !i.checked && sel.length >= 4;
    });
    submit.disabled = state.busy || n < 1 || n > 200 || sel.length !== 4;
  }
  textEl.addEventListener("input", refresh);
  refresh();

  function setStatus(msg, isError) {
    statusEl.textContent = msg;
    statusEl.classList.toggle("error", !!isError);
  }

  $("form").addEventListener("submit", function (ev) {
    ev.preventDefault();
    if (state.busy || submit.disabled) return;  // 連打防止
    perform();
  });

  // 生成の要求。送信するのは text/context/cast_ids と（聞き直し時のみ）条件の指紋。予想メモは送らない。
  function request(payload, setMsg) {
    state.busy = true; submit.setAttribute("aria-busy", "true"); $("replay-btn").disabled = true; refresh();
    var ctl = new AbortController();
    var timer = setTimeout(function () { ctl.abort(); }, 100000);
    return fetch("/api/v1/perform", {
      method: "POST", headers: { "Content-Type": "application/json" }, signal: ctl.signal,
      body: JSON.stringify(payload)
    }).then(function (r) {
      return r.json().then(function (j) { return { ok: r.ok, body: j }; }, function () { return { ok: false, body: null }; });
    }).then(function (res) {
      if (!res.ok || !res.body || !res.body.result) {
        var code = res.body && res.body.error && res.body.error.code;
        var err = new Error(ERRORS[code] || "うまくいきませんでした。もう一度お試しください。");
        err.code = code;
        throw err;
      }
      return res.body;
    }).catch(function (e) {
      // 入力と直前の結果は保持したまま、エラーを表示
      var msg = e.name === "AbortError" ? ERRORS.UPSTREAM_TIMEOUT : e.message;
      setMsg(msg + "（入力と直前の結果はそのまま残っています）", true);
      throw e;
    }).finally(function () {
      clearTimeout(timer);
      state.busy = false; submit.removeAttribute("aria-busy"); refresh(); refreshReplay();
    });
  }

  function perform() {
    var text = textEl.value.trim(), context = ctxEl.value, ids = selected();
    setStatus("みんなに聞いています…（選んだ人数分をAIが描くため、最大90秒ほどかかります）");
    request({ text: text, context: context, cast_ids: ids }, setStatus).then(function (b) {
      // 新しい実験: これまでの結果の履歴を入れ替える
      state.runs = [{ text: text, result: b.result }];
      state.ids = ids; state.context = context; state.fingerprint = b.conditions_fingerprint; state.marks = {};
      setStatus("みんなの受け取り方がそろいました。");
      try { showRun(0); } catch (e) {
        setStatus("舞台を表示できませんでした。ページを再読み込みしてください。（入力はそのまま残っています）", true);
        throw e;
      }
    }, function () {});
  }

  // ---- 画面の切り替え（入力 ⇄ 舞台）。ブラウザの戻るでも入力へ戻れる ----
  function showStage(push) {
    $("input").hidden = true; $("to-stage").hidden = true;
    $("stage").hidden = false; $("extras").hidden = false;
    if (push && !(history.state && history.state.stage)) history.pushState({ stage: true }, "");
    $("stage").scrollIntoView({ block: "start" });  // ヘッダーを外して4人を1画面に収める
    $("stage-h").focus({ preventScroll: true });
  }
  function showInput() {
    pause();
    $("stage").hidden = true; $("extras").hidden = true;
    $("input").hidden = false; $("to-stage").hidden = !state.result;
    window.scrollTo(0, 0);
  }
  $("back").addEventListener("click", function () {
    if (history.state && history.state.stage) history.back(); else showInput();
  });
  $("to-stage").addEventListener("click", function () { showStage(true); });
  window.addEventListener("popstate", function (e) {
    if (e.state && e.state.stage && state.result) showStage(false); else showInput();
  });

  function showRun(i) {
    state.cur = i; state.result = state.runs[i].result; state.text = state.runs[i].text;
    state.page = 0; state.act = -1;
    clearTimeout(play.timer);
    play.on = !REDUCE;  // 動きを減らす設定では自動で進めない
    renderStage(); renderExtras();
    showStage(true);
  }

  // ---- 聞き直し ----
  function setReplayStatus(msg, isError) {
    $("replay-status").textContent = msg;
    $("replay-status").classList.toggle("error", !!isError);
  }
  function refreshReplay() {
    var n = len($("replay-text").value);
    $("replay-count").textContent = n + " / 200";
    $("replay-count").classList.toggle("over", n > 200);
    $("replay-btn").disabled = state.busy || !state.fingerprint || n < 1 || n > 200;
  }
  $("replay-text").addEventListener("input", refreshReplay);
  $("replay-btn").addEventListener("click", function () {
    if (state.busy || $("replay-btn").disabled) return;
    var text = $("replay-text").value.trim();
    setReplayStatus("聞き直しています…（最大90秒ほどかかります）");
    request({ text: text, context: state.context, cast_ids: state.ids, replay_fingerprint: state.fingerprint }, setReplayStatus)
      .then(function (b) {
        state.runs.push({ text: text, result: b.result });
        showRun(state.runs.length - 1);
        setReplayStatus("聞き直した結果を追加しました。");
      }, function (e) {
        if (e.code === "CONDITIONS_CHANGED") {
          // 条件が変わったので「同条件の聞き直し」とは呼ばない。新規実験は上のフォームから。
          state.fingerprint = null; refreshReplay();
          setReplayStatus("条件が変わったため、同じ条件では聞き直せません。上のフォームから新しい実験として実行してください。（これまでの結果はそのまま残っています）", true);
        }
      });
  });

  // ---- 発見（しるし） ----
  function markSet() { return state.marks[state.cur] || (state.marks[state.cur] = {}); }
  function renderMarks() {
    var ul = $("marks"); ul.textContent = "";
    var set = markSet(), any = false;
    state.result.characters.forEach(function (ch) {
      if (!set[ch.id]) return;
      any = true;
      var p = BY_ID[ch.id], li = node("li", "mark-item");
      li.appendChild(A.avatar(p, ch.emotion, 40));
      var t = node("div", "cell-text");
      t.appendChild(node("strong", "", p.display_name));
      t.appendChild(node("div", "", ch.interpretation));
      t.appendChild(node("div", "sub", "前提: " + ch.reason));
      li.appendChild(t); ul.appendChild(li);
    });
    if (!any) ul.appendChild(node("li", "empty", "まだありません。"));
  }

  function renderExtras() {
    renderMarks();
    var guess = guessEl.value.trim(), memo = $("memo");
    memo.hidden = !guess;
    memo.textContent = guess ? "あなたのメモ（端末内のみ）: " + guess : "";
    if (!$("replay-text").value) $("replay-text").value = state.text;
    refreshReplay();
    var wrap = $("runs-wrap"); wrap.hidden = state.runs.length < 2;
    var runs = $("runs"); runs.textContent = "";
    state.runs.forEach(function (r, i) {
      var b = node("button", "tab", (i + 1) + "回目");
      b.type = "button";
      if (i === state.cur) b.setAttribute("aria-current", "step");
      b.addEventListener("click", function () { showRun(i); });
      runs.appendChild(b);
    });
    renderDiff();
  }

  function axisMap(result) {
    var m = {};
    result.comparison.axes.forEach(function (a) { m[a.key] = a; });
    return m;
  }
  // 前の回との並置。軸名・グループ名は別生成で変わり得るため、同じ軸keyだけを並べ、意味の同一は断定しない。
  function renderDiff() {
    var d = $("diff"); d.textContent = "";
    if (state.cur === 0) return;
    var prev = state.runs[state.cur - 1], now = state.runs[state.cur];
    d.appendChild(node("h3", "", (state.cur) + "回目 → " + (state.cur + 1) + "回目"));
    d.appendChild(node("p", "small", "前の回と今回の結果を並べています。グループ名は別々の生成で付けられるため、同じ名前でも意味が同じとは限りません。違いが多い・少ないで良し悪しは決まりません。"));
    d.appendChild(node("p", "small", "前: 「" + prev.text + "」 / 今回: 「" + now.text + "」"));
    var list = node("ul", "cells");
    now.result.characters.forEach(function (ch) {
      var before = prev.result.characters.filter(function (c) { return c.id === ch.id; })[0];
      var li = node("li", "cell");
      li.appendChild(A.avatar(BY_ID[ch.id], ch.emotion, 40));
      var t = node("div", "cell-text");
      t.appendChild(node("strong", "", BY_ID[ch.id].display_name));
      t.appendChild(node("div", "", "前: " + (before ? before.interpretation : "（なし）")));
      t.appendChild(node("div", "", "今回: " + ch.interpretation));
      li.appendChild(t); list.appendChild(li);
    });
    d.appendChild(list);
    var a = axisMap(prev.result), b = axisMap(now.result);
    var keys = Object.keys(b).concat(Object.keys(a).filter(function (k) { return !b[k]; }));
    if (!keys.length) { d.appendChild(node("p", "empty", "比べられる軸はどちらにもありませんでした。")); return; }
    keys.forEach(function (k) {
      var sec = node("section", "axis");
      var ax = b[k] || a[k];
      sec.appendChild(node("h4", "", ax.label));
      if (!a[k]) sec.appendChild(node("span", "tag", "今回のみ"));
      else if (!b[k]) sec.appendChild(node("span", "tag", "前回のみ"));
      else {
        var ul = node("ul", "cells");
        b[k].cells.forEach(function (c) {
          var pc = a[k].cells.filter(function (x) { return x.id === c.id; })[0];
          function lab(x) { return !x ? "なし" : (x.state === "known" ? x.group : (x.state === "unknown" ? "不明" : "該当なし")); }
          var li = node("li", "cell");
          li.appendChild(node("strong", "", BY_ID[c.id].display_name));
          li.appendChild(node("span", "", "　前: " + lab(pc) + " → 今回: " + lab(c)));
          ul.appendChild(li);
        });
        sec.appendChild(ul);
      }
      d.appendChild(sec);
    });
  }

  // ---- 舞台 ----
  function highlight(parent, text, evidences) {
    var ranges = [];
    evidences.forEach(function (e) {
      var i = text.indexOf(e);
      if (i >= 0) ranges.push([i, i + e.length]);
    });
    ranges.sort(function (a, b) { return a[0] - b[0]; });
    var merged = [];
    ranges.forEach(function (r) {
      var last = merged[merged.length - 1];
      if (last && r[0] <= last[1]) last[1] = Math.max(last[1], r[1]); else merged.push(r.slice());
    });
    var pos = 0;
    merged.forEach(function (r) {
      if (r[0] > pos) parent.appendChild(document.createTextNode(text.slice(pos, r[0])));
      parent.appendChild(node("mark", "", text.slice(r[0], r[1])));
      pos = r[1];
    });
    if (pos < text.length) parent.appendChild(document.createTextNode(text.slice(pos)));
  }

  function evidenceBlock(evidences) {
    var d = node("div", "evidence");
    if (!evidences.length) { d.appendChild(node("span", "guess", "根拠なし（推測）")); return d; }
    d.appendChild(node("span", "ev-label", "根拠: "));
    highlight(d, state.text, evidences);
    return d;
  }

  function renderQuote() {
    var q = $("quote");
    q.textContent = "";
    q.appendChild(node("span", "ev-label", "お題（" + CONTEXT_LABEL[state.context] + "）: "));
    q.appendChild(node("span", "quote-text", "「" + state.text + "」"));
  }

  // 舞台: 選んだ人物が縦に並び、各行の吹き出しが幕ごとに切り替わる（ADR-0008）
  function markButton(ch) {
    var mb = node("button", "mark-btn", "意外な視点としてしるしをつける");
    mb.type = "button";
    mb.setAttribute("aria-pressed", markSet()[ch.id] ? "true" : "false");
    mb.addEventListener("click", function () {
      var set = markSet(); set[ch.id] = !set[ch.id];
      mb.setAttribute("aria-pressed", set[ch.id] ? "true" : "false");
      renderMarks();
    });
    return mb;
  }

  function summaryLine(label, text) {
    var d = node("div", "sum");
    d.appendChild(node("span", "sum-label", label));
    d.appendChild(node("span", "", text));
    return d;
  }

  function rowContent(ch, i) {
    var box = node("div", "row-content");
    if (i === 0) {
      var dots = node("div", "bubble listening");
      dots.setAttribute("role", "img");
      dots.setAttribute("aria-label", "聞いています");
      for (var k = 0; k < 3; k++) dots.appendChild(node("span", "dot"));
      box.appendChild(dots);
    } else if (i === 1) {
      box.appendChild(node("div", "bubble", ch.interpretation));
    } else if (i === 2) {
      box.appendChild(node("div", "bubble", ch.action));
      var row = node("div", "action-row");
      row.appendChild(A.icon(ch.action_icon, 28));
      row.appendChild(node("span", "", "行動: " + (A.ACTIONS[ch.action_icon] || A.ACTIONS.other)));
      box.appendChild(row);
    } else if (i === 3) {
      box.appendChild(node("div", "bubble", ch.outcome));
    } else {
      box.appendChild(summaryLine("受け取り方", ch.interpretation));
      box.appendChild(summaryLine("気持ち", ch.emotion_label));
      box.appendChild(evidenceBlock(ch.evidence));
      box.appendChild(summaryLine("行動", ch.action));
      box.appendChild(node("div", "sub", "前提: " + ch.reason));
      box.appendChild(summaryLine("結果", ch.outcome));
      box.appendChild(markButton(ch));
    }
    return box;
  }

  function comparisonView() {
    var cmp = state.result.comparison, root = node("div", "comparison");
    if (!cmp.axes.length) {
      root.appendChild(node("p", "empty", "この言葉からは、比べられる軸が見つかりませんでした。"));
      return root;
    }
    cmp.axes.forEach(function (axis) {
      var sec = node("section", "axis");
      sec.appendChild(node("h4", "", axis.label));
      var known = axis.cells.filter(function (c) { return c.state === "known"; });
      var groups = {};
      known.forEach(function (c) { groups[c.group] = true; });
      if (known.length === axis.cells.length && Object.keys(groups).length === 1) {
        sec.appendChild(node("p", "same", "この軸では、全員が同じ解釈でした。"));
      }
      sec.appendChild(evidenceBlock(axis.evidence));
      var ul = node("ul", "cells");
      axis.cells.forEach(function (c) {
        var p = BY_ID[c.id], li = node("li", "cell");
        var a = A.avatar(p, "neutral", 40);
        li.appendChild(a);
        var t = node("div", "cell-text");
        t.appendChild(node("strong", "", p.display_name));
        t.appendChild(node("div", "", c.value));
        var tag = c.state === "known" ? "グループ: " + c.group : (c.state === "unknown" ? "不明" : "該当なし");
        t.appendChild(node("span", "tag tag-" + c.state, tag));
        li.appendChild(t);
        ul.appendChild(li);
      });
      sec.appendChild(ul);
      root.appendChild(sec);
    });
    return root;
  }

  function chunk() {
    var chars = state.result.characters;
    return chars.slice(state.page * 4, state.page * 4 + 4);
  }

  function actName(i) { return (i < 4 ? "ACT" + (i + 1) + " " : "") + ACTS[i]; }
  var LAST = ACTS.length - 1;
  var REDUCE = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  var STAGGER = 0.45;  // 行ごとの切り替えのずれ（秒）
  var CAPTIONS = [null, "それぞれの受け取り方", "それぞれが次にとる行動", "AIが描いた仮想の結果", "受け取り方を比べる"];
  var FIELDS = [null, "interpretation", "action", "outcome"];
  var rowEls = [];
  var play = { on: false, timer: null, start: 0, ms: 0, from: 0, left: 0, pct: 0 };

  function renderStage() {
    if (!state.result) return;
    renderQuote();
    var tabs = $("tabs"); tabs.textContent = "";
    ACTS.forEach(function (name, i) {
      var b = node("button", "tab");
      b.type = "button";
      b.appendChild(node("span", "tab-label", actName(i)));
      var bar = node("span", "bar");
      bar.appendChild(node("span", "fill"));
      b.appendChild(bar);
      b.addEventListener("click", function () { pause(); setPhase(i, false); });
      tabs.appendChild(b);
    });
    var total = state.result.characters.length, pages = Math.ceil(total / 4);
    $("pager").hidden = pages <= 1;
    $("page-label").textContent = (state.page + 1) + " / " + pages + " ページ（4人ずつ）";
    $("page-prev").disabled = state.page === 0;
    $("page-next").disabled = state.page >= pages - 1;

    var act = $("act");
    act.textContent = ""; rowEls = [];
    chunk().forEach(function (ch) {
      var p = BY_ID[ch.id];
      var row = node("article", "card row");
      row.setAttribute("aria-label", p.display_name);
      var who = node("div", "who"), face = node("div", "face"), emo = node("span", "emo");
      who.appendChild(face);
      who.appendChild(node("strong", "name", p.display_name));
      who.appendChild(emo);
      var line = node("div", "line");
      row.appendChild(who); row.appendChild(line);
      act.appendChild(row);
      rowEls.push({ ch: ch, p: p, row: row, face: face, emo: emo, line: line, emotion: null });
    });
    var at = Math.max(0, state.act);
    state.act = -1;
    setPhase(at, false);
  }

  function retrigger(el, cls, delay) {
    el.classList.remove(cls);
    void el.offsetWidth;  // アニメーションを最初から再生させる
    el.style.animationDelay = delay + "s";
    el.classList.add(cls);
  }

  function setPhase(i, auto) {
    i = Math.max(0, Math.min(LAST, i));
    clearTimeout(play.timer); play.left = 0;
    var first = state.act < 0;
    state.act = i;
    $("act-title").textContent = actName(i);
    var cap = $("act-caption");
    cap.textContent = "";
    if (i === 0) {
      cap.appendChild(node("span", "", rowEls.length + "人が、同じ言葉を受け取りました。"));
      var guess = guessEl.value.trim();
      if (guess) cap.appendChild(node("span", "memo", "あなたのメモ（端末内のみ）: " + guess));
    } else {
      cap.textContent = CAPTIONS[i];
    }
    Array.prototype.forEach.call($("tabs").children, function (b, k) {
      b.classList.toggle("done", k < i);
      if (k === i) b.setAttribute("aria-current", "step"); else b.removeAttribute("aria-current");
      fillTo(b.querySelector(".fill"), k < i ? 100 : 0, 0);
    });
    rowEls.forEach(function (r, idx) {
      var delay = auto && !REDUCE ? idx * STAGGER : 0;
      var emotion = i === 0 ? "neutral" : r.ch.emotion;
      if (emotion !== r.emotion) {
        r.face.textContent = "";
        r.face.appendChild(A.avatar(r.p, emotion, 52));
        r.emo.textContent = "表情: " + A.EMOTIONS[emotion];
        r.emotion = emotion;
        if (!first) retrigger(r.face, "pop", delay);
      }
      r.line.textContent = "";
      r.line.appendChild(rowContent(r.ch, i));
      r.row.classList.toggle("listening", i === 0);
      r.row.classList.toggle("summary", i === LAST);
      if (!first) retrigger(r.line, "swap", delay);
    });
    var cmp = $("compare");
    cmp.textContent = "";
    cmp.hidden = i !== LAST;
    if (i === LAST) {
      cmp.appendChild(node("h3", "", "比較"));
      cmp.appendChild(comparisonView());
      retrigger(cmp, "swap", auto && !REDUCE ? rowEls.length * STAGGER : 0);
      play.on = false;
    }
    refreshPlay();
    if (play.on) schedule(durFor(i), 0);
  }

  // 幕の長さ: 読む量に合わせる（いちばん長い台詞の文字数）
  function durFor(i) {
    if (i === 0) return 2600;
    var max = 0;
    rowEls.forEach(function (r) { max = Math.max(max, Array.from(r.ch[FIELDS[i]]).length); });
    return Math.min(12000, Math.max(4500, 2000 + rowEls.length * STAGGER * 1000 + max * 80));
  }

  function curFill() { var b = $("tabs").children[state.act]; return b && b.querySelector(".fill"); }
  function fillTo(el, pct, ms) {
    if (!el) return;
    el.style.transition = ms ? "width " + ms + "ms linear" : "none";
    el.style.width = pct + "%";
  }
  function schedule(ms, from) {
    clearTimeout(play.timer);
    play.start = Date.now(); play.ms = ms; play.from = from;
    var f = curFill();
    fillTo(f, from, 0);
    if (f) void f.offsetWidth;
    fillTo(f, 100, ms);
    play.timer = setTimeout(function () { setPhase(state.act + 1, true); }, ms);
  }
  function pause() {
    if (!play.on) return;
    play.on = false;
    clearTimeout(play.timer);
    var elapsed = Date.now() - play.start;
    play.left = Math.max(0, play.ms - elapsed);
    play.pct = play.from + (100 - play.from) * Math.min(1, elapsed / play.ms);
    fillTo(curFill(), play.pct, 0);
    refreshPlay();
  }
  function resume() {
    play.on = true;
    if (state.act === LAST) { setPhase(0, true); return; }
    refreshPlay();
    if (play.left > 0) schedule(play.left, play.pct); else schedule(durFor(state.act), 0);
    play.left = 0;
  }
  function refreshPlay() {
    $("play").textContent = play.on ? "⏸ 一時停止" : (state.act === LAST ? "↻ もう一度見る" : "▶ 再生");
    $("skip").hidden = state.act === LAST;
  }

  $("play").addEventListener("click", function () { if (play.on) pause(); else resume(); });
  $("skip").addEventListener("click", function () { pause(); setPhase(LAST, false); });
  $("page-prev").addEventListener("click", function () { state.page--; renderStage(); });
  $("page-next").addEventListener("click", function () { state.page++; renderStage(); });
  $("stage").addEventListener("keydown", function (e) {
    if (e.target.tagName === "TEXTAREA" || e.target.tagName === "BUTTON") return;
    if (e.key === "ArrowLeft") { e.preventDefault(); pause(); setPhase(state.act - 1, false); }
    else if (e.key === "ArrowRight") { e.preventDefault(); pause(); setPhase(state.act + 1, false); }
  });
})();
