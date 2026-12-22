#!/usr/bin/env python3
"""The shared TeX reading rules used by the import, spacing, and math-style tools."""
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import texlex  # noqa: E402


class TexLexTests(unittest.TestCase):
    def test_comments_are_masked_in_place(self):
        source = 'a % note\n50\\% b%x'
        masked = texlex.mask_comments(source)
        self.assertEqual(len(masked), len(source))
        self.assertEqual(masked, 'a       \n50\\% b  ')

    def test_groups_skip_commands_and_comments(self):
        text = r'{a\}{b}%}' + '\n}' + ' rest'
        self.assertEqual(text[:texlex.group_end(text, 0)], r'{a\}{b}%}' + '\n}')
        # A URL argument keeps '%' as text.
        url = '{http://x/a%20}b'
        self.assertEqual(texlex.group_end(url, 0, comments=False), url.index('b'))

    def test_brackets_and_braces_nest_only_when_asked(self):
        text = '{a[b}]'
        self.assertEqual(texlex.group_end(text, 0, pairs=texlex.BRACES), 5)
        self.assertEqual(texlex.group_end(text, 0), len(text))

    def test_read_group_returns_none_when_unterminated(self):
        self.assertEqual(texlex.read_group('  % c\n{x}y', 0), ('x', 9))
        self.assertIsNone(texlex.read_group('{x{y}', 0))
        self.assertIsNone(texlex.read_group('x', 0))

    def test_literal_regions(self):
        text = r'\verb|a{b|c'
        self.assertEqual(texlex.verb_end(text, len(r'\verb')), len(text) - 1)
        body = r'\begin{verbatim}{\end{verbatim}x'
        self.assertEqual(texlex.environment_end(body, 'verbatim', len(r'\begin{verbatim}')), len(body) - 1)
        self.assertEqual(texlex.skip_optional_groups('[a[b]] [c]{', 0), len('[a[b]] [c]'))

    def test_argument_is_a_group_or_one_token(self):
        self.assertEqual(texlex.argument(r'  \alpha x', 0), (2, 8))
        self.assertEqual(texlex.argument('{a{b}c}d', 0), (0, 7))

    def test_main_tex_is_the_file_that_begins_the_document(self):
        with tempfile.TemporaryDirectory() as directory:
            book = Path(directory)
            (book / 'preamble.tex').write_text(r'\documentclass{article} % \begin{document}')
            (book / 'main.tex').write_text(r'\input{preamble.tex}\begin{document}\end{document}')
            self.assertEqual(texlex.main_tex(book), (book / 'main.tex').resolve())
            (book / 'other.tex').write_text(r'\begin {document}')
            with self.assertRaisesRegex(ValueError, 'found 2'):
                texlex.main_tex(book)


if __name__ == '__main__':
    unittest.main()
