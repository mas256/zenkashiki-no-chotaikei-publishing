#!/usr/bin/env python3
"""Build the smartphone PDF from gen/, the same generated sources as the A4 edition."""
import argparse
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BOOK = ROOT / "gen/発展-new"
ENTRY = "mobile.tex"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", type=Path, default=ROOT / "out/mobile")
    parser.add_argument("--no-generate", action="store_true",
                        help="compile gen/ as committed instead of regenerating it first")
    args = parser.parse_args()
    if not args.no_generate:
        subprocess.run([sys.executable, str(ROOT / "scripts/tex-spacing.py")], check=True)
    output = args.out_dir.resolve()
    output.mkdir(parents=True, exist_ok=True)
    # gen/ carries its own plain latexmkrc; -cd- keeps relative inputs rooted at BOOK.
    subprocess.run(
        ["latexmk", "-cd-", f"-outdir={output.as_posix()}",
         f"-auxdir={output.as_posix()}", ENTRY], cwd=BOOK, check=True,
        env={**os.environ, "max_print_line": "1000"},
    )
    print(f"Smartphone PDF: {output / 'mobile.pdf'}")


if __name__ == "__main__":
    main()
