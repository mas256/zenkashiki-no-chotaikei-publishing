# gen/（生成物・編集禁止）

このディレクトリは `scripts/tex-spacing.py` が原稿から生成します。直接編集しても次の生成で上書きされます。
原稿（`基本-new/`・`発展-new/`・`新解釈/`・`tex/`）を編集してください。

ここにある TeX ソースは、Python を使わずに素の upLaTeX＋dvipdfmx でコンパイルできます。

```bash
cd gen/発展-new
latexmk 漸化式の超体系的解説.tex   # A4版
latexmk mobile.tex                # スマホ版
```

`latexmk` を使わない場合は `uplatex` を参照が確定するまで（通常3回）実行し、`dvipdfmx` でPDFにします。
各ファイルの行番号は元原稿と一致します。`gen/X.tex` の N 行目に関するエラーは、`X.tex` の N 行目を直してください。
