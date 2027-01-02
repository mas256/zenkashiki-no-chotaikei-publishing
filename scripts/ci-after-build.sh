#!/usr/bin/env bash
# CIがA4版を組んだ後に行う、スマホ版のビルドとこの本だけの検査。mas256/math-textbooks の共通ビルドから呼ばれる。
# out/ に置いたPDF(main.pdf と mobile.pdf)のフォントの検査と build-info.json の作成は共通側が行う。
set -euo pipefail

a4='gen/発展-new/漸化式の超体系的解説.pdf'
mobile=out/mobile/mobile.pdf

echo "== スマホ版のビルド"
python3 scripts/build-mobile.py --no-generate
cp "$mobile" out/mobile.pdf

echo "== 両版の組版ログ・目次・用紙寸法"
python3 scripts/verify-tex-layout.py "${a4%.pdf}.log" out/mobile/mobile.log
python3 tests/test-toc-layout.py
python3 scripts/verify-pdf-a4.py "$a4"
python3 scripts/verify-pdf-a4.py "$mobile" --width-mm 90 --height-mm 160

echo "== 学習の導線・例題・PDF内のリンク先"
node scripts/verify-learning-design.mjs --pdf "$a4"
node scripts/verify-learning-design.mjs --pdf "$mobile"
python3 tests/test-book-parts.py
python3 tests/test-mobile-publishing.py

echo "== 漸化式のつながりとガウス記号の問題(厳密計算)"
python3 scripts/verify-issue26-connections.py
python3 scripts/verify-gauss-patterns.py

echo "== 用語集と演習の導線"
python3 scripts/verify-reading-navigation.py --pdf "$a4"
python3 scripts/verify-reading-navigation.py --pdf "$mobile"

echo "== リンクの余白"
python3 scripts/verify-pdf-link-margins.py "$a4"
python3 scripts/verify-pdf-link-margins.py "$mobile" --header-height 26 --footer-height 12

echo "== 用語の初出の装飾"
python3 scripts/verify-term-first-use.py
