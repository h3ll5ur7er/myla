"""What more the x86-64 backend could give, without writing it: the hot
functions of an assembly file rewritten by rules made for today's text.

`rewrite(text, functions, unchecked, single)`:
- `unchecked` drops the bounds checks;
- `single` does the arithmetic of functions with 32 in their name in single
  precision. Constants are still converted at each use, so the gain is a floor.

(Its first rules, better instruction forms, are the backend's own since
MYLA-2033.) The rules hold for these functions, not in general: run the result
and compare its answers.
"""
import re

CHECK = (r"\tcmpq \(%r\w+\), %r\w+\n\tjae \S+\n", "")
SINGLE = [
    (r"\tcvtss2sd (%xmm\d+), \1\n", ""),
    (r"\tcvtsd2ss (%xmm\d+), \1\n", ""),
    (r"\tmulsd (\S+\(%rip\)), (%xmm\d+)\n", r"\tcvtsd2ss \1, %xmm0\n\tmulss %xmm0, \2\n"),
    (r"\tmovsd (\S+\(%rip\)), (%xmm\d+)\n", r"\tcvtsd2ss \1, \2\n"),
    (r"mulsd", "mulss"),
    (r"addsd", "addss"),
    # a result leaves as a double, as the calling convention has it
    (r"\tmovq (%xmm\d+), %rax\n", r"\tcvtss2sd \1, \1\n\tmovq \1, %rax\n"),
]


def rewrite(text, functions, unchecked=False, single=False):
    for name in functions:
        m = re.search(rf"^myla_{re.escape(name)}:\n[\s\S]*?\n\tret\n", text, re.M)
        if not m:
            raise SystemExit(f"no function {name} in the assembly")
        body = m[0]
        for rule, to in ([CHECK] if unchecked else []) + (SINGLE if single and "32" in name else []):
            body = re.sub(rule, to, body)
        text = text[:m.start()] + body + text[m.end():]
    return text
