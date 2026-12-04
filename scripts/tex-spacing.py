#!/usr/bin/env python3
"""Generate gen/, the TeX tree that plain upLaTeX compiles, from the clean manuscripts.

The manuscripts never contain the thin spaces after punctuation; this script
writes a copy with those spaces into gen/, mirroring the repository layout so
that every relative \\input, \\import, and import-map path stays valid. Each
line of a generated file matches the same line of its manuscript, so a TeX
message about gen/X.tex:N refers to X.tex:N.
"""
import argparse
import importlib.util
import os
from pathlib import Path
import re
import stat
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location('book_imports', ROOT / 'scripts/check-tex-inputs.py')
imports = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(imports)

GENERATED = 'gen'
BOOKS = ('基本-new', '発展-new', '新解釈')
NOTICE = '% 生成物：{source} から scripts/tex-spacing.py が生成。編集は元原稿で行う。\n'
PLAIN_LATEXMKRC = """\
# 生成物：scripts/tex-spacing.py が生成。Pythonを使わずに素の upLaTeX で組む。
$latex      = 'uplatex -halt-on-error -interaction=nonstopmode -file-line-error %O %S';
$bibtex     = 'upbibtex %O %B';
$makeindex  = 'upmendex %O -o %D %S';
$dvipdf     = 'dvipdfmx %O -o %D %S';
$pdf_mode   = 3;   # dvi -> pdf (dvipdfmx)
$max_repeat = 5;
"""
README = """\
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
"""


def main_tex(book):
    """Return the top-level TeX document, independent of its filename."""
    candidates = sorted(path for path in book.glob('*.tex') if path.name != imports.GENERATED_MAP)
    masters = []
    for path in candidates:
        source = path.read_text(encoding='utf-8')
        if re.search(r'\\begin\s*\{document\}', imports_skip_comments(source)):
            masters.append(path)
    if len(masters) != 1:
        raise ValueError(f'Expected one top-level TeX document in {book}, found {len(masters)}')
    return masters[0].resolve()


def imports_skip_comments(text):
    return re.sub(r'\\(?:[A-Za-z@]+|.)|%[^\n]*',
                  lambda match: ' ' * len(match[0]) if match[0].startswith('%') else match[0], text)


MATH_ENVIRONMENTS = {
    'math', 'displaymath', 'equation', 'equation*', 'align', 'align*',
    'alignat', 'alignat*', 'aligned', 'gather', 'gather*', 'multline', 'multline*',
    'array', 'cases', 'matrix', 'pmatrix', 'bmatrix', 'split', 'eqnarray', 'eqnarray*',
}
LITERAL_ENVIRONMENTS = {'verbatim', 'verbatim*', 'Verbatim', 'lstlisting', 'minted', 'comment', 'tikzpicture'}
LITERAL_ARGUMENTS = {
    'url', 'nolinkurl', 'path', 'href', 'label', 'ref', 'pageref', 'eqref',
    'autoref', 'sectionref', 'chapterref', 'headingref', 'input', 'include',
    'includegraphics', 'bookeqref', 'bookeqbackref', 'BookImport', 'ensuremath',
}
COMMAND = re.compile(r'\\(?:[a-zA-Z@]+|.)', re.S)
REFERENCE = re.compile(r'\\(?:ref|sectionref|chapterref|headingref)\*?\s*(?=\{)')
MANUAL_GAP = re.compile(r'[ \t]*(?:\\,[ \t]*)+')
# \BookMathLayout{A4}{mobile} typesets only one argument. After punctuation,
# each edition is judged by its own argument, or by what follows the command
# when that argument is empty, and gets its gap inside that argument.
LAYOUT = re.compile(r'\\BookMathLayout(?![A-Za-z@])')
LINE_CONTINUATION = re.compile(r'%[^\n]*\n[ \t]*')


def spacing_target(text, position, punctuation):
    """Keep decimal points, digit group separators, and display math intact."""
    following = text[position:position + 1]
    inline = (following == '$' and not text.startswith('$$', position)) or text.startswith(r'\(', position)
    reference = REFERENCE.match(text, position)
    digit = bool(following) and following in '0123456789'
    previous = text[punctuation - 1:punctuation]
    numeric = bool(previous) and previous in '0123456789'
    decimal = digit and text[punctuation] == '.' and numeric
    thousands = digit and text[punctuation] == ',' and numeric and re.match(r'[0-9]{3}(?![0-9])', text[position:])
    return bool(inline or reference or (digit and not decimal and not thousands))


def group_end(text, start, *, comments=True):
    """Skip a balanced argument, including nested braces and escaped delimiters."""
    pairs = {'{': '}', '[': ']'}
    stack = [pairs[text[start]]]
    i = start + 1
    while i < len(text) and stack:
        if text[i] == '\\':
            match = COMMAND.match(text, i)
            i = match.end() if match else i + 1
            continue
        if comments and text[i] == '%':
            end = text.find('\n', i)
            i = len(text) if end < 0 else end + 1
            continue
        if text[i] in pairs:
            stack.append(pairs[text[i]])
        elif text[i] == stack[-1]:
            stack.pop()
        i += 1
    return i


def layout_gaps(text, position, punctuation, *, insert, clean):
    """Apply the punctuation gap inside each edition's \\BookMathLayout argument."""
    command = LAYOUT.match(text, position)
    if not command:
        return text
    arguments = []
    end = command.end()
    for _ in range(2):
        end = imports.skip_space_and_comments(text, end)
        if end >= len(text) or text[end] != '{':
            return text
        start, end = end + 1, group_end(text, end)
        arguments.append((start, end - 1))
    continuation = LINE_CONTINUATION.match(text, end)
    after = continuation.end() if continuation else end
    edits = []
    for start, stop in arguments:
        gap = MANUAL_GAP.match(text, start, stop) if clean else None
        body = gap.end() if gap else start
        if spacing_target(text, body if body < stop else after, punctuation):
            if gap:
                spaces = gap[0].replace(r'\,', '')
                edits.append((start, gap.end(), spaces or (r'\,' if insert else '')))
            elif insert:
                edits.append((start, start, r'\,'))
    for start, stop, replacement in reversed(edits):
        text = text[:start] + replacement + text[stop:]
    return text


def rewrite(text, *, insert=True, clean=False):
    """Handle text punctuation while preserving math, URLs, options, and diagrams."""
    output = []
    math_end = None
    i = 0
    while i < len(text):
        if text[i] == '%':
            end = text.find('\n', i)
            end = len(text) if end < 0 else end
            output.append(text[i:end])
            i = end
            continue
        if math_end and text.startswith(math_end, i):
            output.append(math_end)
            i += len(math_end)
            math_end = None
            continue
        if text[i] == '\\':
            match = COMMAND.match(text, i)
            if not match:
                output.append(text[i])
                i += 1
                continue
            command = match[0][1:]
            end = match.end()
            if not math_end and command in ['[', '(']:
                math_end = r'\]' if command == '[' else r'\)'
            elif not math_end and command == 'balign':
                math_end = r'\ealigin'
            elif not math_end and command == 'begin':
                start = imports.skip_space_and_comments(text, end)
                if start < len(text) and text[start] == '{':
                    end = group_end(text, start)
                    name = text[start + 1:end - 1]
                    if name in MATH_ENVIRONMENTS:
                        math_end = r'\end{' + name + '}'
                    elif name in LITERAL_ENVIRONMENTS:
                        closing = r'\end{' + name + '}'
                        last = text.find(closing, end)
                        end = len(text) if last < 0 else last + len(closing)
            elif not math_end and command in LITERAL_ARGUMENTS:
                if end < len(text) and text[end] == '*':
                    end += 1
                while end < len(text) and text[end].isspace():
                    end += 1
                while end < len(text) and text[end] == '[':
                    end = group_end(text, end)
                    while end < len(text) and text[end].isspace():
                        end += 1
                if end < len(text) and text[end] == '{':
                    end = group_end(text, end, comments=command not in {'url', 'nolinkurl', 'href', 'path'})
            elif command == 'verb' and end < len(text):
                if text[end] == '*':
                    end += 1
                delimiter = text[end:end + 1]
                last = text.find(delimiter, end + 1) if delimiter else -1
                end = len(text) if last < 0 else last + 1
            output.append(text[i:end])
            i = end
            continue
        if not math_end and text[i] == '$':
            math_end = '$$' if text.startswith('$$', i) else '$'
            output.append(math_end)
            i += len(math_end)
            continue
        if not math_end and text[i] == '[':
            end = group_end(text, i)
            output.append(text[i:end])
            i = end
            continue
        output.append(text[i])
        if not math_end and text[i] in ',.':
            text = layout_gaps(text, i + 1, i, insert=insert, clean=clean)
            gap = MANUAL_GAP.match(text, i + 1) if clean else None
            if gap and spacing_target(text, gap.end(), i):
                spaces = gap[0].replace(r'\,', '')
                output.append(spaces)
                if insert and not spaces:
                    output.append(r'\,')
                i = gap.end()
                continue
            if insert and spacing_target(text, i + 1, i):
                output.append(r'\,')
        i += 1
    return ''.join(output)




def id_index(repository):
    return dict(imports.file_id_index(repository))


def input_target(command, directory, value, source, book, index):
    if command == 'bookimport':
        paths = index.get(value, [])
        if len(paths) != 1:
            raise ValueError(f'{source}: unknown or ambiguous BOOK-FILE-ID {value!r}')
        return paths[0]
    if command == 'input' and Path(value).name == imports.GENERATED_MAP:
        return book / imports.GENERATED_MAP
    if '#' in value or '#' in directory:
        raise ValueError(f'{source}: dynamic TeX input cannot be resolved: {value!r}')
    relative = Path(directory) / value
    if not relative.suffix:
        relative = relative.with_suffix('.tex')
    bases = [source.parent, book] if command == 'subimport' else [book, source.parent]
    for base in bases:
        candidate = (base / relative).resolve()
        if candidate.is_file():
            return candidate
    raise ValueError(f'{source}: imported TeX source not found: {relative}')


def source_files(book):
    """Follow the actual import graph, including stable IDs and legacy inputs."""
    book = book.resolve()
    index = id_index(book.parent)
    found = {}

    def visit(path):
        path = path.resolve()
        if not path.is_relative_to(book.parent):
            raise ValueError(f'Imported TeX source escapes the repository: {path}')
        if path in found or path.name == imports.GENERATED_MAP:
            return
        text = path.read_bytes().decode('utf-8')
        found[path] = text
        for _, command, directory, value, _ in imports.references(text):
            visit(input_target(command, directory, value, path, book, index))

    visit(main_tex(book))
    return found, index


def rewrite_source(text, path, book, main, **options):
    """Typesetting code and diagram definitions do not contain prose to fix."""
    if not path.is_relative_to(book) or 'figures' in path.relative_to(book).parts or path.name == 'preamble.tex':
        return text
    if path == main:
        marker = re.search(r'\\begin\s*\{document\}', imports_skip_comments(text))
        if not marker:
            return text
        return text[:marker.end()] + rewrite(text[marker.end():], **options)
    return rewrite(text, **options)


def uses_import_map(main):
    """Books that read the generated map opt in to stable IDs only."""
    text = imports_skip_comments(main.read_text(encoding='utf-8'))
    return re.search(r'\\input\s*\{\s*' + re.escape(imports.GENERATED_MAP) + r'\s*\}', text) is not None


def book_files(book):
    """Return {repository-relative path: content} that gen/ needs for BOOK."""
    book = book.resolve()
    repository = book.parent
    main = main_tex(book)
    if uses_import_map(main) and imports.validate(book, None):
        raise ValueError(f'{book.name}: TeX import IDs are inconsistent')
    sources, index = source_files(book)
    files = {}
    for path, text in sources.items():
        body = rewrite_source(text, path, book, main)
        if body.count('\n') != text.count('\n'):
            raise AssertionError(f'{path}: generation must keep every line in place')
        if not body.endswith('\n'):
            body += '\n'
        relative = path.relative_to(repository)
        files[relative] = body + NOTICE.format(source=relative.as_posix())
    # Other entry points beside the main file, e.g. the smartphone wrapper.
    for path in sorted(book.glob('*.tex')):
        path = path.resolve()
        if path not in sources and path.name != imports.GENERATED_MAP:
            text = path.read_text(encoding='utf-8')
            relative = path.relative_to(repository)
            files[relative] = text + ('' if text.endswith('\n') else '\n') + NOTICE.format(source=relative.as_posix())
    if uses_import_map(main):
        used = {identifier: paths for identifier, paths in index.items()
                if len(paths) == 1 and paths[0] in sources}
        files[book.relative_to(repository) / imports.GENERATED_MAP] = imports.render_map(used, book)
    files[book.relative_to(repository) / '.latexmkrc'] = PLAIN_LATEXMKRC
    return files


def generated_files(repository=ROOT, books=BOOKS):
    """All of gen/, keyed by path relative to gen/. Shared inputs must agree."""
    files = {Path('README.md'): README}
    for name in books:
        for relative, content in book_files(repository / name).items():
            if files.setdefault(relative, content) != content:
                raise AssertionError(f'{relative}: books generate different content')
    return files


def make_writable(path):
    if path.exists():
        path.chmod(path.stat().st_mode | stat.S_IWUSR)


def atomic_write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        temporary = Path(stream.name)
        stream.write(data)
    try:
        make_writable(path)
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def owned(path):
    """Files this script writes; build outputs left in gen/ by readers are kept."""
    return path.suffix == '.tex' or path.name in {'.latexmkrc', 'README.md'}


def sync(files, target, *, check=False):
    """Write FILES under TARGET read-only and remove stale ones. Return differences."""
    expected = {target / relative: content.encode('utf-8') for relative, content in files.items()}
    present = {path for path in target.rglob('*') if path.is_file() and owned(path)} if target.exists() else set()
    differences = []
    for path, data in sorted(expected.items()):
        if not path.exists():
            differences.append(f'missing: {path.relative_to(target.parent)}')
        elif path.read_bytes() != data:
            differences.append(f'outdated: {path.relative_to(target.parent)}')
        if not check:
            if not path.exists() or path.read_bytes() != data:
                atomic_write(path, data)
            # Editing gen/ by mistake is the likeliest error; make it fail loudly.
            path.chmod(stat.S_IREAD | stat.S_IRGRP | stat.S_IROTH)
    for path in sorted(present - set(expected)):
        differences.append(f'stale: {path.relative_to(target.parent)}')
        if not check:
            make_writable(path)
            path.unlink()
    if not check:
        for directory in sorted((p for p in target.rglob('*') if p.is_dir()), reverse=True):
            if not any(directory.iterdir()):
                directory.rmdir()
    return differences


def generate(repository=ROOT, *, check=False):
    return sync(generated_files(repository), repository / GENERATED, check=check)


def clean_sources(book, *, check=False):
    book = book.resolve()
    sources, _ = source_files(book)
    main = main_tex(book)
    count = files = 0
    for path, source in sources.items():
        cleaned = rewrite_source(source, path, book, main, insert=False, clean=True)
        if cleaned != source:
            files += 1
            count += source.count(r'\,') - cleaned.count(r'\,')
            if check:
                print(f'{path}: manual punctuation spacing can be removed', file=sys.stderr)
            else:
                atomic_write(path, cleaned.encode('utf-8'))
    if not check:
        print(f'{book.name}: removed {count} manual gaps from {files} files')
    return bool(files)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='fail if gen/ is not up to date')
    parser.add_argument('--book', type=Path, action='append',
                        help='manuscript directory for --clean / --check-clean (repeatable)')
    parser.add_argument('--clean', action='store_true', help='remove manual gaps covered by automatic spacing')
    parser.add_argument('--check-clean', action='store_true', help='reject redundant manual punctuation gaps')
    args = parser.parse_args()
    if sum((args.check, args.clean, args.check_clean)) > 1:
        parser.error('Choose only one of --check, --clean, --check-clean')
    if args.clean or args.check_clean:
        found = False
        for book in args.book or [ROOT / name for name in BOOKS]:
            found |= clean_sources(book, check=args.check_clean)
        return int(args.check_clean and found)
    differences = generate(check=args.check)
    if args.check:
        for difference in differences:
            print(f'gen/ {difference}', file=sys.stderr)
        if differences:
            print('Run: python3 scripts/tex-spacing.py', file=sys.stderr)
        return int(bool(differences))
    return 0


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except (OSError, ValueError) as error:
        print(f'tex-spacing: {error}', file=sys.stderr)
        raise SystemExit(1)
