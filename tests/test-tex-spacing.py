#!/usr/bin/env python3
"""Regression checks for punctuation spacing, stable imports, and source navigation."""
import importlib.util
from pathlib import Path
import subprocess
import shutil
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location('tex_spacing', ROOT / 'scripts/tex-spacing.py')
spacing = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(spacing)
ENGINE = shutil.which('uplatex')


class PunctuationSpacingTests(unittest.TestCase):
    def test_inline_math_digits_and_references(self):
        for target in (r'$x$', r'\(x\)', '2つ', r'\ref{key}', r'\sectionref*{key}',
                       r'\chapterref{key}', r'\headingref* {key}'):
            for punctuation in ',.':
                with self.subTest(target=target, punctuation=punctuation):
                    source = 'Text' + punctuation + target
                    expected = 'Text' + punctuation + r'\,' + target
                    self.assertEqual(spacing.rewrite(source), expected)
                    self.assertEqual(spacing.rewrite(expected), expected)

    def test_clean_only_removes_gaps_covered_by_automatic_spacing(self):
        source = r'Text,\,$x$.\,\,2つ,\,\ref{key} $a,\,b$ 著者,\,『書名』 別の\,$y$'
        cleaned = r'Text,$x$.2つ,\ref{key} $a,\,b$ 著者,\,『書名』 別の\,$y$'
        self.assertEqual(spacing.rewrite(source, insert=False, clean=True), cleaned)
        self.assertEqual(spacing.rewrite(cleaned), source.replace(r'\,\,', r'\,'))
        self.assertEqual(spacing.rewrite(source, clean=True), source.replace(r'\,\,', r'\,'))

    def test_explicit_spaces_and_numeric_punctuation_are_preserved(self):
        source = r'0.5と1,000. 例えば, $x$と, 2つ,~\ref{key}と,\quad$x$'
        self.assertEqual(spacing.rewrite(source), source)
        self.assertEqual(spacing.rewrite(r'Text, \, $x$', insert=False, clean=True), r'Text,  $x$')

    def test_math_and_aliases_are_protected(self):
        source = (r'$a,b.2,\,c$ $$a,b.2$$ \[a,b.2\] \(a,b.2\) '
                  r'\begin{align*}a,b.2,\,c\end{align*} '
                  r'\begin {align*}a,b.2,\,c\end{align*} '
                  r'\balign a,b.2,\,c\ealigin \ensuremath{a,b.2,\,c}')
        self.assertEqual(spacing.rewrite(source), source)
        self.assertEqual(spacing.rewrite(source, insert=False, clean=True), source)

    def test_urls_labels_options_comments_and_diagrams_are_protected(self):
        source = (r'\url{https://example.com/a%20b.2} '
                  r'\href{https://example.com/a.2}{Text,$x$} '
                  r'\label{key.2}\BookImport{f-1.2} [x=0,y=2,3] '
                  r'\begin{tikzpicture}\draw (0,2)--(1,3);\end{tikzpicture}'
                  '\n% Comment,$x$\n' + r'\verb|Text,$x$| Text,\$2 Text,\reference{key}')
        self.assertEqual(spacing.rewrite(source), source.replace(r'{Text,$', r'{Text,\,$'))

    def test_layout_switch_gets_the_gap_in_each_edition_that_needs_it(self):
        cases = [
            # A4 is empty, so the following math decides; mobile breaks the line.
            ('Text,\\BookMathLayout{}{\\\\}%\n  $x$', 'Text,\\BookMathLayout{\\,}{\\\\}%\n  $x$'),
            # Each edition starts with its own target.
            ('Text,\\BookMathLayout{$a$}{\\\\$b$}', 'Text,\\BookMathLayout{\\,$a$}{\\\\$b$}'),
            ('Text.\\BookMathLayout{2つ}{$x$}', 'Text.\\BookMathLayout{\\,2つ}{\\,$x$}'),
            # Punctuation inside an argument still follows the normal rule.
            ('式\\BookMathLayout{a,$x$}{b}', '式\\BookMathLayout{a,\\,$x$}{b}'),
        ]
        for source, expected in cases:
            with self.subTest(source=source):
                self.assertEqual(spacing.rewrite(source), expected)
                self.assertEqual(spacing.rewrite(expected), expected)
                self.assertEqual(spacing.rewrite(expected, insert=False, clean=True), source)
        for unchanged in ('Text,\\BookMathLayout{}{\\\\}%\n\\[x\\]',
                          'Text,\\BookMathLayout{}{\\\\} $x$',
                          'Text,\\BookMathLayout{\\[x\\]}{\\[y\\]}',
                          'Text,\\BookMathLayoutX{}{}$x$'):
            with self.subTest(unchanged=unchanged):
                self.assertEqual(spacing.rewrite(unchanged), unchanged)
                self.assertEqual(spacing.rewrite(unchanged, insert=False, clean=True), unchanged)

    def test_display_math_does_not_get_inline_spacing(self):
        source = r'Text.$$x$$ Text.\[x\] Text.\,$$x$$'
        self.assertEqual(spacing.rewrite(source), source)
        self.assertEqual(spacing.rewrite(source, insert=False, clean=True), source)


class GeneratedTreeTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.repository = Path(self.temporary.name)
        self.book = self.repository / '日本語の原稿'
        self.book.mkdir()
        self.main = self.book / 'main.tex'
        self.main.write_text(
            r'\documentclass{article}\usepackage{import}\input{.book-import-map.tex}' '\n'
            r'\begin{document}\BookImport{body}\end{document}' '\n', encoding='utf-8')
        self.body = self.book / '章 本文/body.tex'
        self.body.parent.mkdir()
        self.body.write_text('% BOOK-FILE-ID: body\nText,$x$.2つ\n', encoding='utf-8')
        self.target = self.repository / 'gen'

    def generate(self, *, check=False):
        files = spacing.generated_files(self.repository, books=(self.book.name,))
        return spacing.sync(files, self.target, check=check)

    def generated(self, path):
        return self.target / path.relative_to(self.repository)

    def notice(self, path):
        return spacing.NOTICE.format(source=path.relative_to(self.repository).as_posix())

    def test_generated_tree_mirrors_sources_with_spacing_and_same_lines(self):
        original = self.body.read_bytes()
        self.generate()
        self.assertEqual(self.body.read_bytes(), original)
        text = self.generated(self.body).read_text()
        self.assertEqual(text, '% BOOK-FILE-ID: body\nText,\\,$x$.\\,2つ\n' + self.notice(self.body))
        self.assertEqual(text.splitlines()[:2], ['% BOOK-FILE-ID: body', 'Text,\\,$x$.\\,2つ'])
        # Relative paths: the map and the main file need no rewriting.
        mapping = self.generated(self.book / '.book-import-map.tex').read_text()
        self.assertIn(r'\import{章 本文/}{body.tex}', mapping)
        self.assertNotIn(self.repository.as_posix(), mapping)
        self.assertTrue(self.generated(self.main).read_text().startswith(self.main.read_text()))
        self.assertIn('uplatex', self.generated(self.book / '.latexmkrc').read_text())
        self.assertNotIn('python', self.generated(self.book / '.latexmkrc').read_text())
        # Read-only, so that editing gen/ by mistake fails in the editor.
        self.assertFalse(self.generated(self.body).stat().st_mode & 0o222)
        timestamp = self.generated(self.body).stat().st_mtime_ns
        self.assertEqual(self.generate(check=True), [])
        self.generate()
        self.assertEqual(timestamp, self.generated(self.body).stat().st_mtime_ns)

    def test_check_reports_outdated_missing_and_stale_files_without_writing(self):
        self.generate()
        self.body.write_text('% BOOK-FILE-ID: body\nChanged,$y$\n', encoding='utf-8')
        stale = self.target / 'old.tex'
        stale.write_text('stale')
        differences = self.generate(check=True)
        self.assertIn('outdated: gen/日本語の原稿/章 本文/body.tex', differences)
        self.assertIn('stale: gen/old.tex', differences)
        self.assertTrue(stale.exists())
        self.generate()
        self.assertFalse(stale.exists())
        self.assertEqual(self.generate(check=True), [])

    def test_build_outputs_left_in_gen_are_kept(self):
        self.generate()
        output = self.generated(self.main).with_suffix('.pdf')
        output.write_bytes(b'%PDF')
        self.generate()
        self.assertTrue(output.exists())

    def test_id_survives_rename_and_stale_generated_file_is_removed(self):
        self.generate()
        previous = self.generated(self.body)
        moved = self.book / '移動した章/改名.tex'
        moved.parent.mkdir()
        self.body.rename(moved)
        self.generate()
        self.assertFalse(previous.exists())
        self.assertFalse(previous.parent.exists())
        self.assertTrue(self.generated(moved).is_file())
        self.assertIn(r'\import{移動した章/}{改名.tex}',
                      self.generated(self.book / '.book-import-map.tex').read_text())

    def test_missing_and_duplicate_ids_stop_generation(self):
        self.main.write_text(self.main.read_text().replace('{body}', '{missing}'))
        with self.assertRaisesRegex(ValueError, 'inconsistent|unknown or ambiguous'):
            self.generate()
        self.main.write_text(self.main.read_text().replace('{missing}', '{body}'))
        (self.book / 'duplicate.tex').write_bytes(self.body.read_bytes())
        with self.assertRaisesRegex(ValueError, 'inconsistent|unknown or ambiguous'):
            self.generate()

    def test_legacy_inputs_and_preamble_entry_point_are_supported(self):
        self.main.write_text(r'\input{preamble.tex}\begin{document}\input{章 本文/body.tex}\end{document}')
        preamble = self.book / 'preamble.tex'
        preamble.write_text(r'\documentclass{article}\def\Example{Text,$x$}')
        self.generate()
        self.assertEqual(spacing.main_tex(self.book), self.main)
        self.assertEqual(self.generated(preamble).read_text(), preamble.read_text() + '\n' + self.notice(preamble))
        self.assertIn(r'\input{章 本文/body.tex}', self.generated(self.main).read_text())
        self.assertFalse(self.generated(self.book / '.book-import-map.tex').exists())

    def test_extra_entry_points_beside_the_main_file_are_copied(self):
        wrapper = self.book / 'mobile.tex'
        wrapper.write_text('\\def\\BookMobile{1}\n\\input{main.tex}\n')
        self.generate()
        self.assertEqual(self.generated(wrapper).read_text(), wrapper.read_text() + self.notice(wrapper))

    def test_cleanup_follows_current_imports_and_leaves_math_and_archives(self):
        self.body.write_text('% BOOK-FILE-ID: body\nText,\\,$x$ and $a,\\,b$\n')
        archive = self.book / 'unused.tex'
        archive.write_text(r'Text,\,$x$')
        self.assertTrue(spacing.clean_sources(self.book))
        self.assertEqual(self.body.read_text(), '% BOOK-FILE-ID: body\nText,$x$ and $a,\\,b$\n')
        self.assertEqual(archive.read_text(), r'Text,\,$x$')
        self.assertFalse(spacing.clean_sources(self.book, check=True))

    @unittest.skipUnless(ENGINE, 'A LaTeX engine is needed for the compilation check')
    def test_plain_engine_compiles_gen_and_reports_the_manuscript_line(self):
        self.body.write_text(
            '% BOOK-FILE-ID: body\n'
            r'\setbox0=\hbox{Text,\,$x$}\setbox1=\hbox{Text,$x$}' '\n'
            r'\ifdim\wd0=\wd1\typeout{SPACE-PASS}\else\errmessage{Spacing missing}\fi' '\n'
            r'\errmessage{INTENTIONAL TEST ERROR}' '\n', encoding='utf-8')
        self.generate()
        book = self.generated(self.book)
        run = subprocess.run([ENGINE, '-halt-on-error', '-interaction=batchmode', '-file-line-error',
                              'main.tex'], cwd=book, capture_output=True)
        log = (book / 'main.log').read_text(errors='replace')
        self.assertNotEqual(run.returncode, 0)
        self.assertIn('SPACE-PASS', log)
        # The same line number as the manuscript, under gen/.
        self.assertIn('章 本文/body.tex:4:', log)


if __name__ == '__main__':
    unittest.main()
