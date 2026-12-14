# 実装タスク v0.3（旧パックのTODOを継承、実進捗は要確認）
| ID | 内容 | 完了条件 | 状態 |
|---|---|---|---|
| T01 | さくらAI Engine疎通・モデル仕様確認 | 実APIで単独JSON、実モデル/料金/制限記録 | DONE（T01-C: gpt-oss-120b 単独JSON成功。json_object可 / json_schemaは400。詳細 EVIDENCE） |
| T02 | 一括/個別・対照・反復・文変更実験 | AC-032〜034、ADRで方式確定 | IN PROGRESS（lens 旧/新: T02-LENS、個別プロンプト v0.2/v0.3: T02-PROMPT、比較プロンプト v0.2/v0.3: T02-COMPARISON。比較分析は ADR-0010 で廃止。反復・lensなし対照・一括比較は未） |
| T03 | Flask・入力・生成・契約 | AC-001〜008,023〜025 | IN PROGRESS（バックエンド＋入力UI＋連打防止＋予想非送信はモックで検証済。実API結果は未） |
| T04 | 16SVG・表情・4幕・まとめ/答え合わせUI | AC-009〜012,026〜027,029〜031、BR-001 | IN PROGRESS（実装＋実Chrome(モックAI)検証済。実機スマホ・スクリーンリーダー・最終デザインは未） |
| T05 | 発見・同条件での聞き直し | AC-013〜015,028 | IN PROGRESS（UI＋409処理＋前後並置をモックで検証済。実APIでの聞き直しは未） |
| T06 | 予算・安全・障害 | AC-017〜022,035 | IN PROGRESS（予算/ログ/same-origin/CSP/障害をモックで検証。HTTPS・実運用ログ・出力安全フィルタ・JST境界は未） |
| T07 | 任意共有・試用 | AC-016（実装時）、試用記録 | TODO |
| T08 | さくらVPS/HTTPS公開 | release gate、BR-002 | IN PROGRESS（deploy/雛形のみ。2026-12-09 release gate NO-GO / 未出荷。VPS・BR-002未） |
| T09 | Zenn記事 | 実測・再現手順・公開URL・条件確認 | IN PROGRESS（`docs/article-draft.md` 草稿。`docs/media/` にモックUIデモ画像・GIF配置済。Zennアップロード・HTTPS・BR-002・公開承認は未） |
2026-12-05時点の暫定計画（未着手の場合）: 12/5〜6 T01-02、12/7〜10 T03-05、12/11〜12 T06、12/13〜14 T07-08、12/15 T09。期限12/16は要再確認。日程は見積案であり完了を保証しない。SHOULDを削って必須に集中。名称確認は公開に先立ち実施。
