"""What more the x86-64 backend could give, without writing it: the hot
functions of an assembly file rewritten by a rule made for today's text.

`rewrite(text, functions)` drops the bounds checks. (Its first rules, better
instruction forms and float32 in single precision, are the backend's own since
MYLA-2033 and MYLA-1020.) The rule holds for these functions, not in general:
run the result and compare its answers.
"""
import re

CHECK = (r"\tcmpq \(%r\w+\), %r\w+\n\tjae \S+\n", "")


def rewrite(text, functions):
    for name in functions:
        m = re.search(rf"^myla_{re.escape(name)}:\n[\s\S]*?\n\tret\n", text, re.M)
        if not m:
            raise SystemExit(f"no function {name} in the assembly")
        text = text[:m.start()] + re.sub(*CHECK, m[0]) + text[m.end():]
    return text
