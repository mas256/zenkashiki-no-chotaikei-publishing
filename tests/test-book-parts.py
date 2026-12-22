#!/usr/bin/env python3
"""TeX-side checks of example and exercise links (tex/book-links.tex).

Links are derived from each group's parts and a route; the document stops
with an error when item numbers or references are inconsistent.
"""
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = (ROOT / 'tests/tex/book-parts.tex').read_text(encoding='utf-8')
ENGINE = shutil.which('uplatex')
BASIC_ROUTE = r'\bookpartroute{problem = answer, hint = problem, answer = problem, solution = problem}'


def typeset(route='', mutation='', replace=None):
    """Compile twice (the second run reads the parts from aux). Return (status, log)."""
    source = FIXTURE.replace('%ROUTE%', route).replace('%MUTATION%', mutation)
    for old, new in (replace or {}).items():
        assert old in source, old
        source = source.replace(old, new)
    with tempfile.TemporaryDirectory(prefix='book-parts-') as directory:
        document = Path(directory) / 'book-parts.tex'
        document.write_text(source, encoding='utf-8')
        for _ in range(2):
            run = subprocess.run([ENGINE, '-halt-on-error', '-interaction=nonstopmode',
                                  '-output-directory=' + directory, str(document)],
                                 cwd=ROOT, capture_output=True)
            log = (Path(directory) / 'book-parts.log').read_text(encoding='utf-8', errors='replace')
            if run.returncode:
                return run.returncode, log
        return 0, log


def links(log):
    return dict(re.findall(r'^BOOK-TARGET:(\S+) BOOK-LINK:(\S+)$', log, re.M))


@unittest.skipUnless(ENGINE, 'upLaTeX is needed to typeset the fixture')
class BookPartTests(unittest.TestCase):
    def test_default_route_skips_missing_parts(self):
        status, log = typeset()
        self.assertEqual(status, 0, log[-2000:])
        found = links(log)
        expected = {
            'book:full:problem': 'book:full:hint', 'book:full:hint': 'book:full:answer',
            'book:full:answer': 'book:full:solution', 'book:full:solution': 'book:full:problem',
            'book:full:problem:2': 'book:full:hint:2', 'book:full:solution:1': 'book:full:problem:1',
            'book:short:problem': 'book:short:answer', 'book:short:answer': 'book:short:problem',
            'book:split:problem:2': 'book:split:answer:2', 'book:split:answer:1': 'book:split:problem:1',
        }
        for target, link in expected.items():
            self.assertEqual(found.get(target), link, target)
        self.assertEqual(len(found), 4 + 8 + 2 + 4)

    def test_a_book_can_declare_its_own_route(self):
        status, log = typeset(route=BASIC_ROUTE)
        self.assertEqual(status, 0, log[-2000:])
        found = links(log)
        self.assertEqual(found['book:full:problem'], 'book:full:answer')
        self.assertEqual(found['book:full:hint'], 'book:full:problem')
        self.assertEqual(found['book:full:solution:2'], 'book:full:problem:2')

    def test_inconsistent_structure_stops_the_build(self):
        cases = {
            'appears twice': {'replace': {'start=2,format': 'start=1,format'}},
            'no problem 2': {'replace': {'start=2,format': 'start=3,format'}},
            'numbers items 1, but the problems are 1,2': {
                'replace': {r'{split}{answer}]\item 一 \item 二': r'{split}{answer}]\item 一'}},
            'which does not exist': {'mutation': r'\bookproblemref{full}{9}{問9}'},
            'has nothing to link to': {'mutation': r'\bookpart{alone}{problem}'},
            "Unknown part 'hints'": {'mutation': r'\bookpart{full}{hints}'},
            'has no numbered problems': {
                'mutation': r'\begin{enumerate}[format=\bookitems{orphan}{answer}]\item 一\end{enumerate}'
                            r'\bookpart{orphan}{problem}'},
        }
        for message, change in cases.items():
            with self.subTest(message=message):
                status, log = typeset(mutation=change.get('mutation', ''), replace=change.get('replace'))
                self.assertNotEqual(status, 0)
                # TeX wraps long messages and prefixes continuation lines with (book-parts).
                self.assertIn(message, ' '.join(log.replace('(book-parts)', '').split()))


if __name__ == '__main__':
    unittest.main()
