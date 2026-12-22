# リポジトリ一次情報メモ（2026-11-29 取得）

## 1. `zenkashiki-no-chotaikei-publishing`（`発展-new/` および規約）

### 組版・記法・リンク規約（`AGENTS.md` / `docs/chapter-order-and-reference-links-2026-10-28.md`）
- 独立数式は `\[ ... \]` または `\begin{align*} ... \end{align*}`（`$$ ... $$`・番号付き数式禁止）。
- 手書き `\,` 禁止（`scripts/tex-spacing.py` が自動補完）。分数は `\frac`、繁分数は `\cfrac`。
- 独自マクロ: `\begin{bookpoint}`, `\bookblocklink`, `\bookitemlink`, `\bookterm`, `\chapterref`, `\sectionref`, `\bookproblemref`, `\booknavref`, `\balign...\ealigin` 等。
- `% BOOK-FILE-ID: f-...` を維持する。
- 文体の現状:
  - `第1章 はじめに/はじめに.tex`: 常体（「〜である」「〜した」「〜してほしい」）、句読点「、」「。」。
  - `第2章/.../01_等差型.tex`: 地の文・POINT・【解法】は常体（「〜表される．」）、【方針】のみ敬体（「〜用います．」）、句読点「，」「．」。

### 現行 `発展-new/` の章・節ファイル一覧
- **第1章 はじめに**: `はじめに.tex`
- **第2章 漸化式の解法**:
  - `01_漸化式を解く前に/`: `01_数列と漸化式.tex`, `02_各パターンの立ち位置.tex`, `03_目指す形.tex`
  - `02_基本パターン/`: `01_等差型.tex`, `02_等比型.tex`, `03_階差型.tex`, `04_階比型.tex`
  - `03_定数数列.tex`, `03a_補助数列.tex`
  - `04_応用パターン/`: `01_特性方程式型.tex`, `02_階差等比複合型.tex`, `03_対数型.tex`, `04_分数型/` (`01_逆数型.tex`, `02_一次分数型.tex`), `05_隣接3項型.tex`, `06_総和型.tex`, `07_連立型.tex`
  - `05_発展的な解法/`: `01_変数係数の一次型.tex`, `02_ガウス記号を含む式/` (整数部分確定, 群にまとめる, 余りと周期, 丸め誤差, 添字を分ける), `03_隣接多項式.tex` (規約で「隣接多項型」へ改称), `04_特性根が虚数の場合.tex`, `05_非隣接2項型.tex`
  - `06_式の構造を使う/`: `01_導入.tex`, `02_対称式を使う.tex`, `03_三角関数型.tex`, `04_ニュートン法.tex`
  - `07_解法の分類.tex`
- **第3章 解法の選択と演習**:
  - `01_解法を選ぶ/` (`01_操作を選ぶ練習.tex`), `02_行き詰まったとき.tex`, `03_答えの形を見通す.tex`, `03_計算と検算.tex`
  - `04_演習/`: `01_演習の進め方.tex`, `02_標準.tex`, `03_応用.tex`, `04_発展入門.tex`, `05_発展.tex`, `06_発展・特殊型.tex`, `07_ガウス記号の関連問題.tex`, `08_解法のつながり.tex`
- **第4章 解法の背景と広がり**:
  - `01_行列の基本.tex`, `02_漸化式と行列/` (`01_整数から作る近似分数.tex`, `01_二回分の更新.tex`), `02a_虚数解型の別解と解釈/` (`複素平面で見る.tex`), `03_和と差から微積分へ/` (`01_二項係数で多項式を表す.tex`, `02_二方向の階差.tex`, `03_差分で線形漸化式を解く.tex`), `04_数列をまとめて見る.tex`, `04a_虚数解型を母関数で解く.tex`, `05_演習を別の視点から.tex`, `06_本書の解法を見渡す.tex`
  - `旧付録/`: `01_まえがき`, `03_反復としての漸化式と力学系`, `04_離散と連続を結ぶ`, `06_線形漸化式と線形代数`, `07_チェビシェフ多項式`, `08_特殊関数の広がり`, `09_母関数`, `11_漸近解析`, `13_漸化式と数論`, `15_付録の地図を閉じる`
- **第5章 用語と公式**: `01_用語一覧.tex`, `03_シグマの計算.tex`〜`12_複素平面と極形式.tex`
- **第6章 参考文献**: `参考文献.tex`

## 2. `math-textbooks/recurrence` の仕様

### 現行URLパラメータ (`app.js`)
- `?problem=<ID>`: 単一問題表示
- `?batch=<ID1,ID2,...>`: 14問バッチ復元（`BATCH_COUNTS = {1:2, 2:2, 3:3, 4:3, 5:2, 6:2}`）
- `?level=<1..6>`: 初期レベル指定（デフォルト `2`、`0` は全レベルだがURL初期化時は `1..6` のみ受理）
- ※ `state.family`（`'all'`, `family` キー, `'authored:' + category.id`）は内部状態として実装済みだが、URLパラメータ解析は未実装。

### `bank/problems.json` の `families` 全42種
- 基本・2項間系: `arithmetic`, `geometric`, `affine`, `arithmetic_difference`, `polynomial_difference`, `polynomial_forcing`
- 階比・正規化・総和系: `factorial_ratio`, `ratio_power`, `scaled_constant`, `scaled_affine`, `shifted_scaled`, `difference_scaled`, `pure_sum`, `pure_sum_scaled`, `sum_relation`, `weighted_sum`
- 3項間・対数・1次分数・逆数系: `second_order`, `forced_second`, `scaled_second_order`, `multiplicative_second`, `mobius`, `reciprocal_affine`, `reciprocal_forcing`, `reciprocal_scaled`
- 連立系: `coupled_forced`, `coupled_scaled`, `coupled_symmetric`, `coupled_weighted`
- 場合分け系 (`cases_*`): `cases_constant`, `cases_arithmetic`, `cases_geometric`, `cases_affine`, `cases_affine_fixed`, `cases_reset`, `cases_exponential_forcing`, `cases_logarithmic`, `cases_shifted_logarithmic`, `cases_second_distinct`, `cases_second_forced`, `cases_second_repeated`, `cases_second_single_mode`, `cases_second_zero`
- Lv.6 (`authored/level6.json`): 固定問題60問（ガウス型・隣接4項間・非隣接型・ニュートン法など、`authored:<id>` カテゴリ）
