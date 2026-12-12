# REQ-002 生成
MUST: さくらのAI Engine /v1/chat/completions（接続先・モデルはT01確認）。SDK自動リトライ無効。入力は分析対象のJSONデータ。各人物は同じ文・場面を受け、他人の回答を知らず自然に解釈する。全員一致、質問して保留、行動しない結果も正常。差異を作る指示・重複ペナルティ・性格からの行動断定は禁止。
標準方式: 4人個別生成（各1回）。比較分析は呼ばない（ADR-0010）。T02の実測を踏まえADRで一括方式（1回）に変更可。一括方式の出力間依存を明示。16人モードは予算・品質確認後のみ。個別生成では他キャストの設定/出力を渡さない。
各人物は interpretation, emotion, emotion_label, action, outcome, reason, evidence を返す。emotionは固定表情コード。evidenceは入力の完全一致部分文字列（根拠なしは空配列）。生成・検証はするが画面には出さない（ADR-0010）。不正時は全体をエラーとし旧結果を保持。結果は事実の証明ではない。
契約: character.schema.json（単独）、cast.schema.json（一括）、result.schema.json（公開API。characters のみ）。comparison.schema.json は実験スクリプト用に残す。JSON Schema検証に加えID集合、根拠引用を検証。本文をHTMLとして扱わない。
AC-005 選択IDの完全一致と契約適合。AC-006 不正JSON/欠損/重複/不正引用→破棄、手動再試行。AC-007 注入文で秘密/命令を露出しない。AC-008 障害で入力保持。AC-024 全員同一の有効結果を拒否しない。AC-025 個別生成の要求に他者情報が含まれない。
