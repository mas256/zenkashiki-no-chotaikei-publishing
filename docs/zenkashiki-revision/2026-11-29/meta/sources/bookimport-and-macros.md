# 現行 `\BookImport`・`tex/book-links.tex`・ビルド機構メモ（2026-11-29 調査）

## 1. `scripts/check-tex-inputs.py`（全276行）の現行仕様
* 全 `.tex` から `% BOOK-FILE-ID: <id>`（正規表現 `^[ \t]*%[ \t]*BOOK-FILE-ID:[ \t]*([A-Za-z0-9][A-Za-z0-9._-]*)[ \t]*$`）を収集。
* メイン TeX（`発展-new/漸化式の超体系的解説.tex`）から BFS で `\BookImport{id}` を辿り、`.book-import-map.tex` 以外の `\input` / `\include` / `\subimport` を禁止してエラー化。
* `.book-import-map.tex` を生成し、`\expandafter\def\csname BookImport@<id>\endcsname{{\import{<dir>}{<file>}}}` および `\BookImport` マクロを定義。
* 現行IDの例: `f-728762483022`（`tex/book-math.tex`）, `f-9e72811e699c`（`tex/book-links.tex`）, `f-283eff783aa4` 等（ランダム16進ハッシュで可読性が低い）。

## 2. `tex/book-links.tex` の現行マクロ
* `\booktag`, `\bookeqref`, `\bookeqbackref`: 式番号リンク・逆リンク
* `\bookblocklink{group}{from}{to}{label}`: 問題・解答・ヒント・解説間の見出しジャンプ
* `\bookitemlink{group}{from}{to}{label}`: `enumerate` 内の項目間ジャンプ
* `\bookproblemref{group}{num}{label}`: 本文から特定問題へのリンク
* `\bookterm`, `\booklinkcue`, `\booknavref`, `\booklinkmargin`
* ※ `https://mas256.github.io/math-textbooks/recurrence/` 等の外部 Web 演習システムへの専用リンクマクロはまだない。

## 3. `発展-new/漸化式の超体系的解説.tex` と `scripts/build-mobile.py`
* メイン TeX は `\usepackage{import}` と `\input{.book-import-map.tex}` を読み込み、本文で各章を `\BookImport{...}` で読み込む。
* `build-mobile.py` は `\def\BookMobile{1}`＋`\input{漸化式の超体系的解説.tex}` を生成して `latexmk` を実行。
* `scripts/verify-*.py` 系の検証スクリプト群が多数存在する（スタイル・レイアウト・用語初出・リンク余白など）。
