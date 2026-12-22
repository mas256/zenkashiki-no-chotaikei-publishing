"""The one way the Python tools read TeX manuscripts.

check-tex-inputs.py (imports), tex-spacing.py (punctuation spacing), and
verify-math-style.py (math rules) share these rules for comments, commands,
balanced groups, and literal or math regions, so a manuscript is read the same
way everywhere. Positions are always offsets into the original text.
"""
import re

COMMAND = re.compile(r'\\(?:[a-zA-Z@]+|.)', re.S)

# Environments whose body is not TeX prose: copied verbatim, never scanned.
LITERAL_ENVIRONMENTS = {
    'verbatim', 'verbatim*', 'Verbatim', 'lstlisting', 'minted', 'comment', 'tikzpicture',
}
# Commands whose argument is a URL or path; '%' inside it is not a comment.
URL_ARGUMENTS = {'url', 'nolinkurl', 'path', 'href'}
MATH_ENVIRONMENTS = {
    'math', 'displaymath', 'equation', 'equation*', 'align', 'align*',
    'alignat', 'alignat*', 'aligned', 'gather', 'gather*', 'multline', 'multline*',
    'array', 'cases', 'matrix', 'pmatrix', 'bmatrix', 'split', 'eqnarray', 'eqnarray*',
}
BRACES = {'{': '}'}
BRACKETS = {'[': ']'}
GROUPS = {'{': '}', '[': ']'}


def mask_comments(text):
    """Blank out comments, keeping every offset, newline, and escaped percent sign."""
    return re.sub(r'\\(?:[A-Za-z@]+|.)|%[^\n]*',
                  lambda m: ' ' * len(m[0]) if m[0].startswith('%') else m[0], text)


def comment_end(text, position):
    """Offset after the comment starting at POSITION, including its newline."""
    newline = text.find('\n', position)
    return len(text) if newline < 0 else newline + 1


def skip_space_and_comments(text, position):
    while position < len(text):
        if text[position].isspace():
            position += 1
        elif text[position] == '%':
            position = comment_end(text, position)
        else:
            break
    return position


def group_end(text, start, *, pairs=GROUPS, comments=True):
    """Offset after the balanced group opening at START.

    PAIRS chooses which delimiters nest; commands (\\{ included) never count,
    and comments are skipped unless COMMENTS is false (URLs and paths).
    An unterminated group ends at the end of the text.
    """
    return scan_group(text, start, pairs=pairs, comments=comments)[0]


def scan_group(text, start, *, pairs=GROUPS, comments=True):
    """(end, closed) for the group opening at START; see group_end."""
    stack = [pairs[text[start]]]
    i = start + 1
    while i < len(text) and stack:
        if text[i] == '\\':
            match = COMMAND.match(text, i)
            i = match.end() if match else i + 1
            continue
        if comments and text[i] == '%':
            i = comment_end(text, i)
            continue
        if text[i] in pairs:
            stack.append(pairs[text[i]])
        elif text[i] == stack[-1]:
            stack.pop()
        i += 1
    return i, not stack


def read_group(text, position):
    """Return (content, end) of the brace group after optional space, or None."""
    position = skip_space_and_comments(text, position)
    if position >= len(text) or text[position] != '{':
        return None
    end, closed = scan_group(text, position, pairs=BRACES)
    return (text[position + 1:end - 1], end) if closed else None


def skip_optional_groups(text, position):
    """Skip [..] arguments (and the space around them) starting at POSITION."""
    position = skip_space_and_comments(text, position)
    while position < len(text) and text[position] == '[':
        position = group_end(text, position, pairs=BRACKETS, comments=False)
        position = skip_space_and_comments(text, position)
    return position


def verb_end(text, after):
    """Offset after \\verb's argument, AFTER being the offset after '\\verb'."""
    if after < len(text) and text[after] == '*':
        after += 1
    delimiter = text[after:after + 1]
    end = text.find(delimiter, after + 1) if delimiter else -1
    return len(text) if end < 0 else end + 1


def environment_end(text, name, after):
    """Offset after \\end{NAME}, searching from AFTER; the end of text if missing."""
    closing = r'\end{' + name + '}'
    end = text.find(closing, after)
    return len(text) if end < 0 else end + len(closing)


def argument(text, position):
    """(start, end) of one macro argument: a brace group or a single token.

    Used on comment-masked text, so comments are not looked at.
    """
    while text[position].isspace():
        position += 1
    if text[position] != '{':
        token = COMMAND.match(text, position)
        return position, token.end() if token else position + 1
    return position, group_end(text, position, pairs=BRACES, comments=False)


def main_tex(book):
    """The book's top-level TeX file: the one *.tex in BOOK that begins the document."""
    masters = [path for path in sorted(book.glob('*.tex'))
               if re.search(r'\\begin\s*\{document\}', mask_comments(path.read_text(encoding='utf-8')))]
    if len(masters) != 1:
        raise ValueError(f'Expected one top-level TeX document in {book}, found {len(masters)}')
    return masters[0].resolve()
