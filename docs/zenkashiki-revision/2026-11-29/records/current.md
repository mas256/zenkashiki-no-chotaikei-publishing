# 作業台帳: 漸化式の超体系的解説（改稿プロジェクト）

## 0. 基本情報
- 開始日: 2026-11-29
- 保存形式: zip（作業フォルダ管理・区切り/完了時にzip出力）
- 実行形態: サブエージェント（`doc-specs/agents/*.md` の各担当を別エージェントとして起動）
- 使用文体: `meta/author-style.md`（確定：全編常体・句読点「，．」・`AGENTS.md` 準拠）
- 現在の段: 教科書本体改稿（`\BookImport`・ディレクトリ設計完了 → 本文改稿の着手確認待ち）

## 1. 決定事項（承認済）
- [1]〜[10] 前回までの決定事項（保存形式・サブエージェント・全編常体・句読点「，．」・骨格A・フォルダ再編＋`\BookImport`改善・「特殊解」統一＋比喩「不動関数」・`recurrence/`改善）を継続。
- [11] [決定] [全員] [承認済] `\BookImport` は人間可読なスラッグID（`ch00-preface`, `sec02-01-characteristic` 等）＋旧 `f-...` エイリアス互換・循環/孤立検出・`--preview` 支援・Web連携マクロ（`\bookwebpractice` 等）へ改善する設計とした。

## 2. 未決・確認事項（Q / P）
- [12] [質問(Q)] [依頼者] [未決] 【要確認:Q-1】`deliverables/book-architecture/` の設計を承認した上で、具体的な本文改稿（LaTeX原稿作成・修正）はどこから着手するか（① 序章 0.1〜0.2、② 第1章 1.1〜1.3、③ 第2章 2.1〜2.2（既知誤植修正含む））。

## 3. 作業履歴（追記専用ログ・削除禁止）
- 2026-11-29 [開始前確認] 3リポジトリと全体章立て案を確認 → プロジェクト構造・台帳・要件定義書案・骨格比較案を作成
- 2026-11-29 [方針決定]〜[システム実装仕様・拡張設計] `recurrence/` 改善成果物を `zenkashiki-revision-step1.zip` として出力
- 2026-11-29 [教科書設計] 現行 `check-tex-inputs.py`・`book-links.tex`・`book.yml`・`build-mobile.py` を確認し、サブエージェントにより `\BookImport` 改善仕様・Web連携マクロ・骨格A完全対応の新物理ディレクトリ＆スラッグID一覧を作成 → `deliverables/book-architecture/` に保存

## 4. 成果物一覧
- `records/01-requirements.md`: 確定済
- `records/03-outline.md`: 骨格A（案A）確定済
- `records/recurrence-improvement-spec.md`: 確定済
- `deliverables/recurrence-system/`: 作成済
- `deliverables/book-architecture/bookimport-upgrade-spec.md`: 作成済
- `deliverables/book-architecture/directory-and-id-map.md`: 作成済
- `records/04-draft-v1.md`: 未作成
- `records/05-review.md`: 未作成
- `final.md`: 未作成
