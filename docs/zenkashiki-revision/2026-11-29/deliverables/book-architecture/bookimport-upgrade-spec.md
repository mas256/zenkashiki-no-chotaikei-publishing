# `\BookImport` 仕組み改善仕様および実装案

## 1. 人間可読なスラッグIDへの移行規則と後方互換

### 1.1 スラッグID命名規則（kebab-case・ゼロ埋め2桁）
現行のランダムハッシュ（`f-283eff783aa4` 等）から、種別と階層が一目でわかるスラッグIDへ移行する。

| 種別 | 命名パターン | 例 |
| :--- | :--- | :--- |
| メインファイル | `book-main` | `book-main` |
| 共通スタイル・マクロ | `tex-<name>` | `tex-book-math`, `tex-book-links`, `tex-book-toc` |
| 序章・各章ドライバ | `ch<NN>-<slug>` | `ch00-preface`, `ch02-linear-two-term` |
| 節ファイル | `sec<NN>-<MM>-<slug>` | `sec02-01-characteristic`, `sec04-04-floor-function` |
| 付録 | `app-<a\|b\|c>-<slug>` | `app-a-glossary`, `app-b-formulas`, `app-c-references` |

### 1.2 後方互換と段階的移行支援
1. **旧 `f-...` 形式の継続受理と非推奨警告**：`f-[0-9a-f]{12}` も有効IDとして解決しつつ、標準エラー出力と `.book-import-manifest.json` に警告を出す（`--strict-ids` 指定時はエラー終了）。
2. **エイリアス（二重解決）**：ヘッダに `% BOOK-FILE-ID-ALIAS: f-283eff783aa4` を併記でき、未更新ファイルからの旧ID参照も一時的に新スラッグ実体へ解決する。

---

## 2. `scripts/check-tex-inputs.py` 機能拡張仕様

現行の ID収集・禁止 `\input`/`\include`/`\subimport` 検査・`.book-import-map.tex` 生成に加え、以下を統合する。

1. **循環参照検出（DFS）**：バックエッジ検出時に循環パスを出力して終了コード `1` で停止。
2. **孤立（未参照）`.tex` ファイル検出**：メイン TeX から到達不能なファイルを警告（`--fail-on-orphan` でエラー化）。
3. **階層ツリー表示（`--tree`）＆ `.book-import-manifest.json` 出力**：他スクリプト（`verify-*.py` / `build-mobile.py`）との連携用。
4. **章・節単位の独立プレビュー支援（`--preview <id>` / `--mobile`）**：メイン TeX のプリアンブルを抽出して対象 `\BookImport{<id>}` のみを展開する一時ラッパー `.book-preview-<id>.tex` を生成（`build-mobile.py` と競合しない）。

*(※ 実装用の Python コード本体は `scripts/check-tex-inputs.py` 拡張案として `subagent` 出力仕様に基づきそのまま適用可能。)*

---

## 3. `tex/book-links.tex` への Web 問題生成システム連携マクロ追加案

`family` 名に含まれるアンダースコア `_` が TeX の数式下付き文字として誤解釈されないよう、`xparse`（`\NewDocumentCommand`）＋ `\detokenize` で URL 文字列を安全に組み立てる（`AGENTS.md` 規約準拠）。

```latex
% ============================================================
% Web 問題生成システム (math-textbooks/recurrence) 連携マクロ
% ベースURLの一元管理と安全なクエリパラメータ組み立て
% ============================================================
\usepackage{xparse}

\newcommand{\BookRecurrenceBaseURL}{https://mas256.github.io/math-textbooks/recurrence/}

\NewDocumentCommand{\bookwebhref}{m m}{%
  \href{\BookRecurrenceBaseURL?\detokenize{#1}}{#2}%
}

% 1. \bookwebpractice[level][from]{family}{label}
%    標準の型指定演習リンク（level省略時は 0 = 全レベル）
\NewDocumentCommand{\bookwebpractice}{O{0} O{} m m}{%
  \IfBlankTF{#2}{%
    \bookwebhref{level=#1&family=#3}{#4}%
  }{%
    \bookwebhref{level=#1&family=#3&from=#2}{#4}%
  }%
}

% 2. \bookwebblind[level][from]{family}{label}
%    型判別（ブラインド）モード（?blind=1 を自動付与）
\NewDocumentCommand{\bookwebblind}{O{0} O{} m m}{%
  \IfBlankTF{#2}{%
    \bookwebhref{level=#1&family=#3&blind=1}{#4}%
  }{%
    \bookwebhref{level=#1&family=#3&blind=1&from=#2}{#4}%
  }%
}

% 3. \bookwebbatch[level][from]{family}{label}
%    14問まとめ演習モード（?mode=batch を自動付与）
\NewDocumentCommand{\bookwebbatch}{O{0} O{} m m}{%
  \IfBlankTF{#2}{%
    \bookwebhref{level=#1&family=#3&mode=batch}{#4}%
  }{%
    \bookwebhref{level=#1&family=#3&mode=batch&from=#2}{#4}%
  }%
}

% 4. \bookwebseed[from]{problem_id}{label}
%    特定の固定シード問題を開く（?problem=<id>）
\NewDocumentCommand{\bookwebseed}{O{} m m}{%
  \IfBlankTF{#1}{%
    \bookwebhref{problem=#2}{#3}%
  }{%
    \bookwebhref{problem=#2&from=#1}{#3}%
  }%
}
```
