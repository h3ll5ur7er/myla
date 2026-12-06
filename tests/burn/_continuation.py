"""Line continuation (D104 (3), MYLA-224; MYLA-589) for tests that replay the
retired Python lexer's and parser's recorded answers, which were made before
it.

Since D104 the lexer makes no NEWLINE token inside `( )` or `[ ]` (unless
within a `{ }` in them) nor after a binary operator that ends a line (not
`>`); since MYLA-589 (D315) none after `=`, `=>`, `->` or a `,`, nor before
a line that starts with `.` and a name or a tuple's index (not a match
arm's pattern, `.Red => 1`) or with a binary operator that can't begin an expression.
A line held open that then starts a statement or declaration (after a `,`
also `async` or an attribute) gets its NEWLINE back.
`without_continued_newlines` turns a recorded token dump into what the
lexer makes now; `continues_a_line` says whether a source has such a line
break, where a recorded parse no longer describes the token stream."""
from __future__ import annotations

import re
import subprocess

from tests.burn._tools import selfhost_tool

# the kinds after which a line goes on (selfhost/lexer.my: continues_line,
# ends_unfinished)
_CONTINUING = {"PLUS", "MINUS", "STAR", "SLASH", "PERCENT", "EQ", "NE", "LT", "LE", "GE", "AND", "OR",
               "AMP", "PIPE", "CARET", "PIPEGT", "ASSIGN", "FATARROW", "ARROW", "COMMA"}
# the kinds a continuing line may start with (lexer.my: next_line_continues)
_LEADING = {"PLUS", "STAR", "SLASH", "PERCENT", "CARET", "AMP", "AND", "PIPE", "OR", "PIPEGT", "EQ", "NE",
            "LT", "LE", "GT", "GE", "AS"}
# selfhost/lexer.my: starts_statement
_STARTS = {"LET", "RETURN", "BECOME", "FUN", "STRUCT", "ACTOR", "ENUM", "IMPL", "TRAIT", "CONST", "TYPEALIAS",
           "IMPORT", "FROM", "PUB", "WHILE", "FOR", "BREAK", "CONTINUE"}
_TOKEN = re.compile(r"^([A-Z_0-9]+) (\d+) (\d+) .* end=(\d+):(\d+)$")


def _leading_continues(toks: list[tuple[str, int, int, str]], j: int) -> bool:
    """Whether the token at `j` (the first of a line) continues the line
    before it: `toks` holds (kind, line, column, dump line)."""
    if j >= len(toks):
        return False
    kind, line, col, _ = toks[j]
    nxt = toks[j + 1] if j + 1 < len(toks) else ("EOF", 0, 0, "")
    adjacent = nxt[1] == line and nxt[2] == col + 1
    if kind == "DOT":
        if nxt[1] == line and nxt[0] == "INT":
            return True
        if not (nxt[1] == line and re.search(r'"[^\W\d]', nxt[3])):
            return False
        # a match arm's pattern: the name, a payload, then `=>`, or `|` or
        # `if` with a `=>` later on the line (lexer.my: pattern_at)
        k = j + 2
        if k < len(toks) and toks[k][0] == "LPAREN":
            depth = 0
            while k < len(toks):
                if toks[k][0] in ("LPAREN", "LBRACKET", "LBRACE"):
                    depth += 1
                elif toks[k][0] in ("RPAREN", "RBRACKET", "RBRACE"):
                    depth -= 1
                    if depth == 0:
                        break
                k += 1
            k += 1
        after = toks[k][0] if k < len(toks) else "EOF"
        if after == "FATARROW":
            return False
        if after not in ("PIPE", "IF"):
            return True
        depth = 0
        for k in range(k + 1, len(toks)):
            kk, kl = toks[k][0], toks[k][1]
            if kk in ("NEWLINE", "EOF") or (depth == 0 and kl > line):
                return True
            if kk in ("LPAREN", "LBRACKET", "LBRACE"):
                depth += 1
            elif kk in ("RPAREN", "RBRACKET", "RBRACE"):
                depth -= 1
                if depth < 0:
                    return True
            elif depth == 0 and kk in ("COMMA", "SEMI"):
                return True
            elif depth == 0 and kk == "FATARROW":
                return False
        return True
    if kind not in _LEADING:
        return False
    # a compound assignment (`+=`, `<<=`) is no binary operator
    if adjacent and nxt[0] == "ASSIGN":
        return False
    if kind in ("LT", "GT") and adjacent and nxt[0] in ("LE", "GE"):
        return False
    return True


def without_continued_newlines(dump: str) -> str:
    """A canonical token dump (`lex_main`'s) without the NEWLINE tokens that
    line continuation leaves out."""
    lines = dump.split("\n")
    toks: list[tuple[str, int, int, str]] = []
    index: dict[int, int] = {}
    for n, line in enumerate(lines):
        m = _TOKEN.match(line)
        if m:
            index[n] = len(toks)
            toks.append((m.group(1), int(m.group(2)), int(m.group(3)), line))
    out = []
    opens: list[bool] = []
    last = ""
    held = None
    for n, line in enumerate(lines):
        m = _TOKEN.match(line)
        kind = m.group(1) if m else ""
        if kind == "NEWLINE":
            j = index[n] + 1
            if ((opens and opens[-1]) or last in _CONTINUING
                    or (last not in ("LBRACE", "SEMI", "") and _leading_continues(toks, j))):
                if held is None:
                    held = line
                continue
        if kind and held is not None:
            if kind in _STARTS or (last == "COMMA" and kind in ("ASYNC", "HASH")):
                while opens and opens[-1]:
                    opens.pop()
                out.append(held)
            held = None
        if kind in ("LPAREN", "LBRACKET"):
            opens.append(True)
        elif kind == "LBRACE":
            opens.append(False)
        elif kind in ("RPAREN", "RBRACKET") and opens and opens[-1]:
            opens.pop()
        elif kind == "RBRACE":
            while opens and opens[-1]:
                opens.pop()
            if opens:
                opens.pop()
        if kind:
            last = kind
        out.append(line)
    return "\n".join(out)


def continues_a_line(path: str) -> bool:
    """Whether the lexer leaves out a line break of the file `path`: two
    tokens on different lines with no NEWLINE between them."""
    dump = subprocess.run([selfhost_tool("lex_main"), path], capture_output=True, text=True).stdout
    prev_end = None
    for line in dump.split("\n"):
        m = _TOKEN.match(line)
        if not m:
            continue
        kind, start_line = m.group(1), int(m.group(2))
        if kind == "NEWLINE":
            prev_end = None
            continue
        if prev_end is not None and start_line > prev_end and kind != "EOF":
            return True
        prev_end = int(m.group(4))
    return False
