# ADR-0010 比較分析・根拠表示の廃止と、しるしから答え合わせへの変更
状態: Accepted / 2026-12-12（所有者承認済み）。ADR-0009 の比較表示を置き換える。

背景:
- 比較（軸×意味グループ）は、各行のまとめ（受け取り方・行動・結果）と同じ内容の言い換えになっていた。比較 v0.3 は細かく分けすぎて1人1グループになりやすく、重複でしかないことが多かった（ADR-0009 既知の課題）。
- 「根拠:」（入力文に evidence をマーカー表示）は、AI がほぼ文全体を選ぶため、入力をもう一度出しているだけに見えた。人数分くり返す価値もなかった。
- しるし（REQ-004「意外な視点を任意選択し、生成済み理由を表示」）は、つけても下に集まるだけで使い道がなかった。

決定:
- 比較分析の呼出をやめる。生成1回 = 個別4呼出（16人個別は16）。予約枠もこれに合わせる。
- 公開API `result` は `characters` のみにする（`result.schema.json` から `comparison` を削除）。
- `PROMPT_VERSION` を `char-v0.3` にする（fingerprint が変わる）。
- 画面から比較と根拠（evidence のハイライト・「根拠なし」表示）をなくす。最後の幕は「まとめ」。
- しるしを「答え合わせ」に置き換える。まとめの幕で予想メモ（任意）を示し、「予想にいちばん近かった人」「いちばん意外だった人」をそれぞれ1人選ぶ。選ぶと、その人の受け取り方と生成済みの前提（reason）を出す。端末内のみ・追加APIなし。
- 入力の呼び名を「お題」から「伝えるメッセージ」にする（表示文言のみ）。

維持:
- 個別生成の契約・プロンプト（v0.3）は変えない。evidence は引き続き生成・検証する（入力の完全一致部分文字列、表示はしない）。
- `prompts/comparison.md` と `contracts/comparison.schema.json`、`validate_comparison` は実験スクリプト（`scripts/t02_comparison_probe.py`）用に残す。本番では使わない。
- 差異を強制しない。全員一致も正常。ランキング・一致率の採点はしない。

影響する仕様: SPEC MUST「比較マトリクス・根拠箇所」を削除。03-theater の比較マトリクスと AC-027 を答え合わせ（まとめ）に置き換え。04-discovery の意外な視点を答え合わせに置き換え、前後比較は同じ人物の受け取り方の並置のみ。05-operations の呼出数（標準4）。02-generation の標準方式。

検証: tests/test_perform.py（4呼出・`characters` のみ・予算）、tests/browser/test_ui.py `test_answer_check_with_memo_no_extra_api_and_shows_reason`, `test_answer_check_without_memo`, `test_four_acts_no_extra_api_and_no_overflow`。
