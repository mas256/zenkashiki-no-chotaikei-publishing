#!/usr/bin/env bash
# CIがA4版を組む前に行う、この本だけの検査。mas256/math-textbooks の共通ビルドから呼ばれる。
set -euo pipefail

echo "== 原稿の数式表記"
python3 tests/test-math-style.py
python3 scripts/verify-math-style.py

echo "== 句読点後の空白の自動挿入と、コミット済みの gen/"
python3 tests/test-texlex.py
python3 tests/test-tex-spacing.py
python3 scripts/tex-spacing.py --check-clean
python3 scripts/tex-spacing.py --check

echo "== 共通の数式コマンド"
mkdir -p out/math-style
uplatex -halt-on-error -interaction=nonstopmode -file-line-error -output-directory=out/math-style tests/tex/book-math.tex
