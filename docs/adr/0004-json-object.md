# ADR-0004 Chat Completions の json_object
状態: Accepted / 2026-12-09。根拠: EVIDENCE T01-C（P3 `response_format=json_object` = 200、P2 `json_schema` = 400）。

決定: 上流 Chat Completions に `response_format: {"type": "json_object"}` を付ける。クライアント側の JSON パースと契約検証は維持する。`json_schema` は使わない（`uniqueItems` 未実装で 400）。

理由: 実APIで個別生成の `content` が `[]` など非オブジェクトになり、上演全体が `INVALID_AI_OUTPUT` になる事例を観測した。オブジェクト強制で形状のばらつきを抑える。自動リトライは行わない。

代償: モデルが json_object 非対応だと上流失敗になる。T01-C の `gpt-oss-120b` では受理済み。プロンプト版（v0.2）と公開契約スキーマは変更しない。
