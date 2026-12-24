"""What a better instruction selection would give, without writing it: the
hot functions of an assembly file rewritten by rules made for today's text.

`rewrite(text, functions, unchecked, single)`:
- an element's address without the detour over %rax, %rcx and %rdx, the trap
  moved out of the way (the bounds check stays: a compare with memory and a
  branch); a float loaded straight into its %xmm register; `x = x + y` in place;
- `unchecked` drops the check as well;
- `single` does the arithmetic of functions with 32 in their name in single
  precision. Constants are still converted at each use, so the gain is a floor.

The rules hold for these functions, not in general (they take %rax to %rdx for
dead afterwards): run the result and compare its answers.
"""
import re

REG = r"%r[a-z0-9]+"
ELEMENT = re.compile(
    rf"\tmovq ({REG}), %rax\n\tmovq ({REG}), %rcx\n\tmovq \(%rax\), %rdx\n\tcmpq %rdx, %rcx\n\tjb (\S+)\n"
    r"(\tmovslq %ecx, %rsi\n\tleaq \S+, %rdi\n\tcall __trap_lindex\n)\3:\n(\t\w+ )16\(%rax,%rcx,(\d)\), (\S+)\n")
UNCHECKED_ELEMENT = re.compile(
    rf"\tmovq ({REG}), %rax\n\tmovq ({REG}), %rcx\n(\t\w+ )16\(%rax,%rcx,(\d)\), (\S+)\n")
IN_PLACE = [
    (r"\tmovq (\d+\(\S+\)), %r[ac]x\n\tmovq %r[ac]x, (%xmm\d+)\n", r"\tmovsd \1, \2\n"),
    (r"\tmovss (\S+), %xmm0\n\tcvtss2sd %xmm0, %xmm0\n\tmovq %xmm0, %r[ac]x\n\tmovq %r[ac]x, (%xmm\d+)\n",
     r"\tmovss \1, \2\n\tcvtss2sd \2, \2\n"),
    (r"\tmovss (\S+), %xmm0\n\tcvtss2sd %xmm0, %xmm0\n\tmovq %xmm0, (%xmm\d+)\n", r"\tmovss \1, \2\n\tcvtss2sd \2, \2\n"),
    (r"\tleaq (\S+), %rax\n\tmovq %rax, (%r\w+)\n", r"\tleaq \1, \2\n"),
    (r"\tmovsd (\S+), %xmm0\n\tmulsd (%xmm\d+), %xmm0\n\tmovapd %xmm0, \2\n", r"\tmulsd \1, \2\n"),
]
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
ADD_IN_PLACE = (r"\tmovapd (%xmm\d+), %xmm0\n\t(add\w+) (%xmm\d+), %xmm0\n\tmovapd %xmm0, \3\n\tmovapd \3, \1\n",
                r"\t\2 \3, \1\n")


def rewrite_function(name, body, unchecked, single):
    traps = []

    def element(m):
        cell, index, label, trap, op, size, to = m.groups()
        use = f"{op}16({cell},{index},{size}), {to}\n"
        if unchecked:
            return use
        traps.append(f"{label}_t:\n\tmovq {index}, %rcx\n{trap}")
        return f"\tcmpq ({cell}), {index}\n\tjae {label}_t\n{use}"

    body = ELEMENT.sub(element, body)
    body = UNCHECKED_ELEMENT.sub(r"\g<3>16(\1,\2,\4), \5\n", body)
    for rule, to in IN_PLACE + (SINGLE if single and "32" in name else []) + [ADD_IN_PLACE]:
        body = re.sub(rule, to, body)
    return body + "".join(traps)


def rewrite(text, functions, unchecked=False, single=False):
    for name in functions:
        m = re.search(rf"^myla_{re.escape(name)}:\n[\s\S]*?\n\tret\n", text, re.M)
        if not m:
            raise SystemExit(f"no function {name} in the assembly")
        text = text[:m.start()] + rewrite_function(name, m[0], unchecked, single) + text[m.end():]
    return text
