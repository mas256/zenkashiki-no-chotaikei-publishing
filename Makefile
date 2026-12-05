# 軽量ローカルビルド用 Makefile(試作)
#
#   make            A4版PDFを作る          -> out/make/a4/漸化式の超体系的解説.pdf
#   make mobile     スマホ版PDFを作る       -> out/make/mobile/mobile.pdf
#   make map        .book-import-map.tex だけ生成
#   make check-ids  BOOK-FILE-ID の重複・参照切れを検査
#   make clean      out/make を削除
#
# 位置づけ: Python と latexmk を使わずに uplatex + dvipdfmx だけで回す「手元用」の経路。
#   - 句読点後の薄い空白 \, の自動挿入(scripts/tex-spacing.py)は行わない。
#     そのため CI が作る正式PDFと、読点直後の数式まわりの空白が少し異なる。
#   - 各種の検査(verify-*.py)は行わない。正式版の検査と公開は従来どおり CI の latexmk 経路が担当。
#
# 必要なもの: GNU make, bash, uplatex, dvipdfmx(TeX Live)。Windows は Git Bash / MSYS2 / WSL。

SHELL    := bash
.SHELLFLAGS := -eu -o pipefail -c

BOOK     := 発展-new
MAIN     := 漸化式の超体系的解説
OUT      := out/make
ENGINE   := uplatex
TEXFLAGS := -halt-on-error -interaction=nonstopmode -file-line-error
MAXPASS  := 5

MAP      := $(BOOK)/.book-import-map.tex

.PHONY: all a4 mobile map check-ids clean

all: a4

# ファイル名に空白(例: 第2章 漸化式の解法)があり make の依存関係に載せにくいので、
# 再生成が必要かどうかは map ターゲット内の find -newer で判定する。
map:
	@if [ ! -f '$(MAP)' ] || [ -n "$$(find '$(BOOK)' tex -name '*.tex' -newer '$(MAP)' -print -quit 2>/dev/null)" ]; then \
	  echo "generate $(MAP)"; \
	  bash scripts/gen-import-map.sh '$(BOOK)' > '$(MAP).tmp' && mv '$(MAP).tmp' '$(MAP)'; \
	else echo "$(MAP) is up to date"; fi

# $(1)=BOOKから見た .tex のパス  $(2)=BOOKから見た出力先  $(3)=ジョブ名
# aux/toc/out の内容が変わらなくなるまで最大 MAXPASS 回 uplatex を回し、最後に dvipdfmx を1回。
define build
cd '$(BOOK)' && \
mkdir -p '$(2)' && \
for i in $$(seq 1 $(MAXPASS)); do \
  before=$$(cat '$(2)/$(3).aux' '$(2)/$(3).toc' '$(2)/$(3).out' 2>/dev/null | md5sum); \
  echo "[pass $$i] $(ENGINE) $(1)"; \
  max_print_line=1000 $(ENGINE) $(TEXFLAGS) -output-directory='$(2)' '$(1)' >/dev/null \
    || { echo '--- ログ末尾 ---'; tail -n 40 '$(2)/$(3).log'; exit 1; }; \
  after=$$(cat '$(2)/$(3).aux' '$(2)/$(3).toc' '$(2)/$(3).out' 2>/dev/null | md5sum); \
  if [ "$$before" = "$$after" ]; then break; fi; \
done && \
dvipdfmx -q -o '$(2)/$(3).pdf' '$(2)/$(3).dvi' && \
echo "=> $(OUT)/$(subst ../$(OUT)/,,$(2))/$(3).pdf"
endef

a4: map
	@$(call build,$(MAIN).tex,../$(OUT)/a4,$(MAIN))

# scripts/build-mobile.py と同じ方式: \BookMobile を定義して A4 の入口を \input するだけの薄い入口を作る。
mobile: map
	@mkdir -p '$(OUT)/mobile'
	@printf '%% Generated from the A4 entry point; do not edit.\n\\def\\BookMobile{1}\n\\input{$(MAIN).tex}\n' > '$(OUT)/mobile/mobile.tex'
	@$(call build,../$(OUT)/mobile/mobile.tex,../$(OUT)/mobile,mobile)

# BOOK-FILE-ID の簡易検査(scripts/check-tex-inputs.py の主な検査のうち、重複と参照切れ)。
check-ids: map
	@defined=$$(grep -oE 'BookImport@[A-Za-z0-9][A-Za-z0-9._-]*' '$(MAP)' | sed 's/BookImport@//' | sort); \
	dups=$$(printf '%s\n' "$$defined" | uniq -d); \
	used=$$( { grep -rhoE --include='*.tex' '\\BookImport\{[^}]+\}' '$(BOOK)' tex 2>/dev/null || true; } \
	         | sed -E 's/\\BookImport\{(.*)\}/\1/' | grep -v '^#1$$' | sort -u ); \
	missing=$$(comm -13 <(printf '%s\n' "$$defined" | sort -u) <(printf '%s\n' "$$used")); \
	[ -z "$$dups" ]    || { echo "重複ID:"; echo "$$dups"; }; \
	[ -z "$$missing" ] || { echo "参照切れID:"; echo "$$missing"; }; \
	if [ -z "$$dups" ] && [ -z "$$missing" ]; then \
	  echo "OK: $$(printf '%s\n' "$$defined" | wc -l) 個のIDが定義され、重複・参照切れはありません"; \
	else exit 1; fi

clean:
	rm -rf '$(OUT)'
