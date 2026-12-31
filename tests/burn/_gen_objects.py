"""Generated programs with trait objects, and what they print (MYLA-2441 to
MYLA-2445): `tests/burn/test_generated_objects.py`.

A case has a few traits of its own, each with a method that shows the whole
value and a `var self` method that changes it, and types that implement some
of them: structs, enums, a generic struct and built-in types, whose fields
are numbers, strings, lists and objects again. Its statements make objects of
one or several traits, copy them, change them through `var self` methods,
narrow them to fewer traits, keep them in lists, maps, options, structs and
closures, and pass them to functions and to generic functions with bounds.
Each trait has one more method, `turn`, which goes on by `become` (D945): on
the object it is given or one made there, one that it holds, the type's own
method, or through a function or a bound, a `var` copy changed or itself
handed on as an object, sometimes with a deferred block. In
two cases of three the prelude's `Format` is one more trait (MYLA-2447): an
object with it is shown through a hole with a spec, a number's and a string's
too, and is printed and put in lists of `any Format`. With
`tasks` they also go to child tasks and actors, which get copies of their own
while the case changes the variable they came from (D92).

With `tasks` or `awaits` some traits have async methods (MYLA-2490): `look`,
which takes `self`, and `move`, which changes the value, by itself or by the
`move` of an object it holds; between the changes they let the others run.
They are awaited on every place an object has, with the object itself or
another as an argument, in functions, through a bound, and with `tasks` in
children, groups, time limits and in an actor's state. These statements are
drawn by a generator of their own, between the others. A type may meet either
with a plain method (MYLA-2491), a built-in type `move` only so.

Most of these cases have services too (`Service`): objects of a trait whose
methods are all async, with an actor inside, a struct, an enum or a built-in
value, or one that calls the service it holds. They are copied, kept in lists
and structs, passed on and handed to children as the others are; what is
an actor is one for all of them.

The model is Python's: every value is a tree (`Val`, a list, a string, a
number), copied whole (`deepcopy`) wherever the program copies one. So the
expected output knows nothing of cells, counts or when a copy is made (D900):
that is what the runners are held to.
"""
from __future__ import annotations

import random
from copy import deepcopy


class Val:
    """A struct's or an enum's value: its type and its fields' values; an
    enum's `variant` holds one payload value, or None."""

    def __init__(self, ty: "Ty", fields: dict, variant: str = ""):
        self.ty, self.fields, self.variant = ty, fields, variant


class Ty:
    """A type of a case. `fields`: (name, field type) pairs, an enum's
    variants with their payload (None for none). `changes`: for each trait
    it implements, what its `var self` method does, (field, how) pairs.
    `turns`: for each, how its `turn` goes on (`Case.turn_of`). `moves`: how
    its async methods work (`Case.move_of`)."""

    def __init__(self, name: str, kind: str, fields: list, traits: set[int]):
        self.name, self.kind, self.fields = name, kind, fields
        self.traits = frozenset(traits)
        self.changes: dict[int, list] = {}
        self.turns: dict[int, tuple] = {}
        self.moves: dict[int, tuple] = {}

    def __deepcopy__(self, memo: dict) -> "Ty":
        return self          # a copied value is of the same type


class ServiceTy:
    """A type of services. `kind`: an "actor" or a "struct" with a number, a
    text, a list and an object; an "enum" with two of these; "int" or "str";
    "over", a struct that holds a service, "wrap", a generic one, and "cache",
    an actor that does. `how`: for each method, None for a plain one, or whether
    it lets the others run before and after its work."""

    def __init__(self, name: str, kind: str, how: dict):
        self.name, self.kind, self.how = name, kind, how
        self.shared = kind in ("actor", "cache")
        self.holds = kind in ("over", "wrap", "cache")


class Service:
    """A service's value: copied as a value is, but an actor is one."""

    def __init__(self, ty: ServiceTy, fields: dict):
        self.ty, self.fields = ty, fields

    def __deepcopy__(self, memo: dict) -> "Service":
        return self if self.ty.shared else Service(self.ty, deepcopy(self.fields, memo))

    def commutes(self) -> bool:
        """Whether two steps at once leave what two in turn do: an actor's
        copy of what its state holds isn't written back over another's."""
        f = self.fields
        if self.ty.kind == "cache":
            return f["inner"].ty.shared and f["inner"].commutes()
        return not self.ty.holds or f["inner"].commutes()


# A field's type: "int", "str", "ints", or one that holds objects of a set
# of traits: ("obj", S), ("objs", S), ("opt", S).
HOLDS = {"obj": "{}", "objs": "[{}]", "opt": "Option<{}>"}


class Case:
    def __init__(self, index: int, seed: str, tasks: bool = False, awaits: bool = False):
        self.k, self.tasks = index, tasks
        self.rng = random.Random(f"{seed}:{index}")
        self.out: list[str] = []         # the program's lines
        self.want: list[str] = []        # what it prints
        self.vars: list[tuple] = []      # (name, type, value): a type is a field's, or ("map", S), ("held", S)
        self.count = 0
        rng = self.rng
        self.n_traits = rng.randint(1, 3)
        # `Format`'s number, no trait's in a case without it; always beside
        # another trait of the set, but in a list made for printing
        self.fmt = self.n_traits if rng.random() < 0.67 else -1
        every = self.every = set(range(self.n_traits)) | ({self.fmt} if self.fmt >= 0 else set())
        # the first implements every trait and holds no object, so that each
        # set of traits has a type and each value an end
        self.types = [Ty(f"S{index}_0", "struct", self.plain_fields(), every)]
        for i in range(1, rng.randint(3, 6)):
            kind = rng.choice(["struct", "struct", "struct", "enum", "box"])
            traits = self.sampled(every)
            fields = self.plain_fields()
            if kind == "struct" or kind == "enum":
                for j in range(rng.randint(0, 2)):
                    fields.append((f"o{j}", (rng.choice(["obj", "obj", "objs", "opt"]), self.some_traits())))
            if kind == "enum":
                fields = [(f.upper(), t) for f, t in fields] + [("None0", None)]
            if kind == "box":
                fields = [("n", "int"), ("inner", ("obj", frozenset(traits)))]
            self.types.append(Ty(f"S{index}_{i}", kind, fields, traits))
        for name in rng.sample(["int", "str", "[int]"], rng.randint(0, 2)):
            traits = self.sampled(every)
            # (a list is no `Format`, the others always are)
            self.types.append(Ty(name, name, [], set(self.real(traits)) | (every - set(self.real(every)) if name != "[int]" else set())))
        for t in self.types:
            for tr in self.real(t.traits):
                t.changes[tr] = self.changes_of(t)
        # whether each trait's `turn` returns an object too, not a text alone
        self.pairs = [rng.random() < 0.5 for _ in range(self.n_traits)]
        for t in self.types:
            for tr in self.real(t.traits):
                t.turns[tr] = self.turn_of(t, tr)
        self.draw_async(random.Random(f"{seed}:{index}:async"), tasks or awaits)

    def real(self, s) -> list[int]:
        """The traits of `s` that the case declares: all but `Format`."""
        return sorted(set(s) - {self.fmt})

    def sampled(self, some) -> set[int]:
        """One or more of the traits `some`, not `Format` alone."""
        real = self.real(some)
        out = set(self.rng.sample(real, self.rng.randint(1, len(real))))
        return out | {self.fmt} if self.fmt in some and self.rng.random() < 0.5 else out

    def plain_fields(self) -> list:
        n = self.rng.randint(1, 3)
        return [(f"f{i}", self.rng.choice(["int", "str", "ints"])) for i in range(n)]

    def some_traits(self) -> frozenset:
        return frozenset(self.sampled(self.every))

    def fresh(self, stem: str) -> str:
        self.count += 1
        return f"{stem}{self.count}"

    # --- the types' text ---------------------------------------------------

    def trait(self, i: int) -> str:
        return "Format" if i == self.fmt else f"T{self.k}_{i}"

    def any_of(self, s: frozenset) -> str:
        names = [self.trait(i) for i in s]
        self.rng.shuffle(names)              # the order is no matter (D906)
        return "any " + " + ".join(names)

    def ty(self, t) -> str:
        if isinstance(t, str):
            return {"int": "int", "str": "str", "ints": "[int]"}[t]
        if t[0] == "map":
            return f"[str: {self.any_of(t[1])}]"
        return HOLDS[t[0]].format(self.any_of(t[1]))

    def show(self, place: str, t) -> str:
        """An expression that gives the text of the value at `place`."""
        if t == "int":
            return f'f"{{{place}}}"'
        if t == "str":
            return place
        if t == "ints":
            return f'{place}.map((x) => f"{{x}}").join(".")'
        def one(x: str) -> str:
            if self.fmt in t[1]:
                return f'f"{{{x}{self.spec(t[1])}}}"'
            return f"{x}.show{self.k}_{min(t[1])}()"
        if t[0] == "obj":
            return one(place)
        if t[0] == "objs":
            return f'{place}.map((x) => {one("x")}).join(";")'
        if t[0] == "map":
            return f'{place}.keys().map((k) => k + "=" + {one(place + "[k]")}).join(";")'
        return f'match {place} {{ Some(x) => "+" + {one("x")}, None => "-" }}'

    def spec(self, s: frozenset) -> str:
        """The spec of the hole that shows an object of the traits `s`."""
        return ["", ":>6", ":^5"][min(s) % 3]

    def format_value(self, v, spec: str) -> str:
        """What a hole gives for the value, `spec` with its `:`: the padding
        for a type that nobody wrote a `format` for."""
        if isinstance(v, Val):
            return self.show_value(v, self.real(v.ty.traits)[0]) + spec[1:]
        return f"{v:{spec[1:]}}"

    def shown(self, v, t) -> str:
        """The text `show` gives in the model."""
        if t == "int":
            return str(v)
        if t == "str":
            return v
        if t == "ints":
            return ".".join(map(str, v))
        def one(x) -> str:
            return self.format_value(x, self.spec(t[1])) if self.fmt in t[1] else self.show_value(x, min(t[1]))
        if t[0] == "obj":
            return one(v)
        if t[0] == "objs":
            return ";".join(map(one, v))
        if t[0] == "map":
            return ";".join(f"{k}={one(x)}" for k, x in v.items())
        return "-" if v is None else "+" + one(v)

    def show_value(self, v, tr: int) -> str:
        """What the method `show` of the trait `tr` gives for the value
        inside an object."""
        if isinstance(v, int):
            return f"{tr}i{v}"
        if isinstance(v, str):
            return f"{tr}s{v}"
        if isinstance(v, list):
            return f"{tr}l" + ".".join(map(str, v))
        parts = v.ty.fields if v.ty.kind != "enum" else [(f, t) for f, t in v.ty.fields if f == v.variant and t]
        inner = "|".join(self.shown(v.fields[f], t) for f, t in parts)
        return f"{tr}{v.ty.name}{v.variant}({inner})"

    # --- values ---------------------------------------------------------------

    def make(self, s: frozenset, depth: int = 2) -> tuple[str, object]:
        """An expression of a type with the traits `s`, and its value."""
        fit = [t for t in self.types if s <= t.traits]
        if depth == 0:
            fit = [t for t in fit if t.kind in ("int", "str", "[int]") or not any(isinstance(f, tuple) for _, f in t.fields)]
        return self.make_of(self.rng.choice(fit), depth)

    def make_of(self, t: Ty, depth: int) -> tuple[str, object]:
        rng = self.rng
        if t.kind == "int":
            n = rng.randint(0, 9)
            return str(n), n
        if t.kind == "str":
            return self.field("str", depth)
        if t.kind == "[int]":
            n = rng.randint(1, 3)
            xs = [rng.randint(0, 9) for _ in range(n)]
            return str(xs), xs
        if t.kind == "enum":
            name, ft = rng.choice(t.fields)
            if ft is None:
                return f"{t.name}.{name}", Val(t, {}, name)
            text, v = self.field(ft, depth - 1)
            return f"{t.name}.{name}({text})", Val(t, {name: v}, name)
        texts, vals = [], {}
        for name, ft in t.fields:
            text, vals[name] = self.field(ft, depth - 1)
            texts.append(f"{name}: {text}")
        return f"{t.name} {{ {', '.join(texts)} }}", Val(t, vals)

    def field(self, t, depth: int) -> tuple[str, object]:
        rng = self.rng
        if t == "int":
            n = rng.randint(0, 9)
            return str(n), n
        if t == "str":
            s = "".join(rng.choice("abc") for _ in range(rng.randint(0, 3)))
            return f'"{s}"', s
        if t == "ints":
            xs = [rng.randint(0, 9) for _ in range(rng.randint(0, 3))]
            return str(xs), xs
        depth = max(depth, 0)
        if t[0] == "obj":
            return self.make(t[1], depth)
        if t[0] == "opt":
            if rng.random() < 0.25:
                return "None", None
            text, v = self.make(t[1], depth)
            return f"Some({text})", v
        some = [self.make(t[1], depth) for _ in range(rng.randint(0, 2))]
        if t[0] == "map":
            if not some:
                return "[:]", {}
            return "[" + ", ".join(f'"{"xy"[i]}": {x[0]}' for i, x in enumerate(some)) + "]", {"xy"[i]: x[1] for i, x in enumerate(some)}
        return "[" + ", ".join(x[0] for x in some) + "]", [x[1] for x in some]

    # --- what a `var self` method does -------------------------------------------

    def changes_of(self, t: Ty) -> list:
        rng = self.rng
        out = []
        fields = [f for f in t.fields if f[1] is not None]
        for name, ft in (fields if t.kind == "enum" else rng.sample(fields, rng.randint(1, len(fields))) if fields else []):
            how = "add"
            if isinstance(ft, tuple):
                hows = {"obj": ["bump", "bump", "new"], "objs": ["bump", "push"], "opt": ["bump", "clear"]}[ft[0]]
                how = "bump" if t.kind == "box" else rng.choice(hows)
            new = self.make(ft[1], 0) if how in ("new", "push") else None
            out.append((name, ft, how, new))
        return out

    def change_text(self, place: str, ft, how: str, new) -> list[str]:
        """The statements that change the value at `place`."""
        if how in ("new", "push"):
            return [f"{place} = {new[0]}" if how == "new" else f"{place}.push({new[0]})"]
        if ft == "int":
            return [f"{place} += n"]
        if ft == "str":
            return [f'{place} = {place} + f"{{n}}"']
        if ft == "ints":
            return [f"if {place}.len() > 2 {{ {place}[0] += n }} else {{ {place}.push(n) }}"]
        if how == "clear":
            return [f"{place} = None"]
        call = f"bump{self.k}_{max(self.real(ft[1]))}(n + 1)"
        if ft[0] == "obj":
            return [f"{place}.{call}"]
        if ft[0] == "objs":
            return [f"for i in 0..{place}.len() {{ {place}[i].{call} }}"]
        return [f"if let Some(x) = {place} {{", "    var y = x", f"    y.{call}", f"    {place} = Some(y)", "}"]

    def changed(self, v, ft, how: str, new, n: int):
        """The value `v` of a field after `change_text`'s statements."""
        if how == "new":
            return deepcopy(new[1])
        if how == "push":
            return v + [deepcopy(new[1])]
        if ft == "int":
            return v + n
        if ft == "str":
            return v + str(n)
        if ft == "ints":
            return [v[0] + n] + v[1:] if len(v) > 2 else v + [n]
        if how == "clear" or v is None:
            return None
        tr = max(self.real(ft[1]))
        return [self.bump(x, tr, n + 1) for x in v] if ft[0] == "objs" else self.bump(v, tr, n + 1)

    def bump(self, v, tr: int, n: int):
        """The value after its `var self` method of the trait `tr`."""
        if isinstance(v, int):
            return v + n
        if isinstance(v, str):
            return v + "z"
        if isinstance(v, list):
            return v + [n]
        for name, ft, how, new in v.ty.changes[tr]:
            if name in v.fields:
                v.fields[name] = self.changed(v.fields[name], ft, how, new, n)
        return v

    # --- what `turn` does: `become`, until its count is 0 -------------------------

    def words(self, t: Ty) -> int:
        """The argument words of a value of the type by value (D88)."""
        def of(ft) -> int:
            return 2 if isinstance(ft, tuple) and ft[0] == "opt" else 1
        if t.kind == "box":
            return 99            # (as many as the type inside has)
        if t.kind == "enum":
            return 1 + max(of(ft) for _, ft in t.fields if ft is not None)
        return sum(of(ft) for _, ft in t.fields) or 1

    def turn_result(self, tr: int) -> str:
        return f"(any {self.trait(tr)}, str)" if self.pairs[tr] else "str"

    def turn_of(self, t: Ty, tr: int) -> tuple:
        """How `t`'s `turn` goes on: (on what, what it hands on as the other
        object, a text it adds, whether it has a deferred block, whether its
        end is a function's, called with itself in a `return`)."""
        rng = self.rng
        # (six words go in registers: itself by value, the count, the pair's
        # two, the object and a pair's result)
        small = self.words(t) + 4 + self.pairs[tr] <= 6
        on = ["given", "given", "made", "made", "function", "bound", "lambda", "partial"] + ["own"] * small
        held = [name for name, ft in t.fields if t.kind == "struct" and isinstance(ft, tuple) and ft[0] == "obj" and tr in ft[1]]
        how = rng.choice(on + ["held"] * 3 * bool(held))
        made = self.make(frozenset([tr]), 1) if how == "made" else None
        other = rng.choice(["self", "self", "changed", "given", "made"])
        new = self.make(frozenset([tr]), 1) if other == "made" else None
        return how, rng.choice(held) if held else "", made, other, new, rng.choice(["", "", "+", "-"]), rng.random() < 0.2, not self.pairs[tr] and rng.random() < 0.6

    def turn_body(self, t: Ty, tr: int) -> list[str]:
        how, held, made, other, new, text, defers, lends = t.turns[tr]
        name, any_t = f"turn{self.k}_{tr}", f"any {self.trait(tr)}"
        out = ['defer { print(f"~{n}{p.0}") }'] if defers else []
        end = f'self.show{self.k}_{tr}() + p.0 + {self.show("p.1", "ints")}'
        if lends:
            f = self.fresh(f"end{self.k}_")
            of = {"[int]": "[int]", "box": t.name + "<X>"}.get(t.kind, t.name)
            takes = f"<X: {' + '.join(self.trait(i) for i in sorted(t.traits))}>" if t.kind == "box" else ""
            self.helpers.append(f'fun {f}{takes}(x: {of}) -> str {{ return x.show{self.k}_{tr}() + "." }}')
            # (of the object alone: what `p` holds would keep the call from
            # being made in the method's place)
            end = f"{f}(self)"
        out.append(f'if n == 0 {{ return {"(self, " + end + ")" if self.pairs[tr] else end} }}')
        if other == "changed":
            out += ["var c = self", f"c.bump{self.k}_{tr}(n)"]
        q = {"self": "self", "changed": "c", "given": "o", "made": new and new[0]}[other]
        args = f'(n - 1, (p.0 + "{text}", {"p.1" if text else "[n]"}), {q})'
        on = {"given": "o." + name, "own": "self." + name, "held": f"self.{held}.{name}", "made": "", "function": f"on{self.k}_{tr}", "bound": f"by{self.k}_{tr}", "lambda": "g", "partial": "g"}[how]
        if how == "made":
            out += [f"let m: {any_t} = {made[0]}"]
            on = "m." + name
        if how == "lambda":
            # a function value made here, which holds the object (MYLA-2495)
            out += [f"let g: (int, (str, [int]), {any_t}) -> {self.turn_result(tr)} = (m, q, r) => {{ become o.{name}(m, q, r) }}"]
        if how == "partial":
            out += [f"let g = on{self.k}_{tr}(o, _, _, _)"]
        if how in ("function", "bound"):
            args = "(o, " + args[1:]
        return out + [f"become {on}{args}"]

    def turned(self, v, tr: int, n: int, p: tuple, o) -> tuple:
        """What `turn` gives: (the object it ends on, its text); what the
        deferred blocks print goes to `want`."""
        while True:
            t = v.ty if isinstance(v, Val) else next(t for t in self.types if t.kind == {int: "int", str: "str", list: "[int]"}[type(v)])
            how, held, made, other, new, text, defers, lends = t.turns[tr]
            if defers:
                self.want.append(f"~{n}{p[0]}")
            if n == 0:
                return v, self.show_value(v, tr) + ("." if lends else p[0] + self.shown(p[1], "ints"))
            q = {"self": v, "changed": v, "given": o, "made": new and new[1]}[other]
            if other == "changed":
                q = self.bump(deepcopy(v), tr, n)
            on = {"given": o, "function": o, "bound": o, "lambda": o, "partial": o, "own": v, "made": made and made[1], "held": held and v.fields.get(held)}[how]
            v, n, p, o = on, n - 1, (p[0] + text, p[1] if text else [n]), q

    def turn(self, i: int) -> None:
        """A chain of `become`s begun on the variable `i`, by a call or by a
        `become` of a function's own."""
        rng = self.rng
        name, t, v = self.vars[i]
        tr, n = rng.choice(self.real(t[1])), rng.randint(0, 7)
        (text, xs), (other, w) = self.field("str", 0), self.make(frozenset([tr]), 1)
        pt, ps = self.field("ints", 0)
        method, result = f"turn{self.k}_{tr}", self.turn_result(tr)
        call = f"{name}.{method}({n}, ({text}, {pt}), {other})"
        how = rng.choice(["call", "lent", "changed", "bound"])
        if how != "call":
            f, call = self.fresh(f"go{self.k}_"), f"({name}, {n}, {pt}, {other})"
            takes, x = ("", self.ty(t)) if how != "bound" else (f"<X: {self.trait(tr)}>", "X")
            body = [f"become x.{method}(n, ({text}, xs), o)"]
            if how == "changed":
                body = ["var y = x", f"y.bump{self.k}_{tr}(n)", f"become y.{method}(n, ({text}, xs), o)"]
                v = self.bump(deepcopy(v), tr, n)
            self.helpers += [f"fun {f}{takes}(x: {x}, n: int, xs: [int], o: any {self.trait(tr)}) -> {result} {{", *("    " + b for b in body), "}"]
            call = f + call
        end, said = self.turned(deepcopy(v), tr, n, (xs, ps), deepcopy(w))
        if not self.pairs[tr]:
            self.out.append(f"print({call})")
            self.want.append(said)
            return
        a, b = self.fresh("v"), self.fresh("t")
        self.out += [f"let ({a}_, {b}) = {call}", f"print({b})", f"var {a} = {a}_"]
        self.want.append(said)
        self.vars.append((a, ("obj", frozenset([tr])), deepcopy(end)))

    def declarations(self) -> str:
        out = []
        for i in range(self.n_traits):
            out += [f"trait {self.trait(i)} {{", f"    fun show{self.k}_{i}(self) -> str", f"    fun bump{self.k}_{i}(var self, n: int)",
                    f"    fun turn{self.k}_{i}(self, n: int, p: (str, [int]), o: any {self.trait(i)}) -> {self.turn_result(i)}", *self.async_signatures(i), "}"]
            sig = f"(x: X, n: int, p: (str, [int]), o: any {self.trait(i)}) -> {self.turn_result(i)} {{ become x.turn{self.k}_{i}(n, p, o) }}"
            out += [f"fun on{self.k}_{i}" + sig.replace("X", f"any {self.trait(i)}", 1), f"fun by{self.k}_{i}<X: {self.trait(i)}>" + sig]
        for t in self.types:
            if t.kind == "struct":
                out.append(f"struct {t.name} {{ " + ", ".join(f"{f}: {self.ty(ft)}" for f, ft in t.fields) + " }")
            elif t.kind == "box":
                out.append(f"struct {t.name}<X> {{ n: int, inner: X }}")
            elif t.kind == "enum":
                out.append(f"enum {t.name} {{ " + ", ".join(f if ft is None else f"{f}({self.ty(ft)})" for f, ft in t.fields) + " }")
            for tr in self.real(t.traits):
                head = f"impl {self.trait(tr)} for {t.name}"
                if t.kind == "box":
                    bounds = " + ".join(self.trait(i) for i in sorted(t.traits))
                    head = f"impl<X: {bounds}> {self.trait(tr)} for {t.name}<X>"
                out += [head + " {", f"    fun show{self.k}_{tr}(self) -> str {{", *("        " + x for x in self.show_body(t, tr)), "    }",
                        f"    fun bump{self.k}_{tr}(var self, n: int) {{", *("        " + x for x in self.bump_body(t, tr)), "    }",
                        f"    fun turn{self.k}_{tr}(self, n: int, p: (str, [int]), o: any {self.trait(tr)}) -> {self.turn_result(tr)} {{",
                        *("        " + x for x in self.turn_body(t, tr)), "    }", *self.async_methods(t, tr), "}"]
            if self.fmt in t.traits and t.kind not in ("int", "str"):
                bounds = " + ".join(self.trait(i) for i in sorted(t.traits))
                out += [f"impl<X: {bounds}> Format for {t.name}<X> {{" if t.kind == "box" else f"impl Format for {t.name} {{",
                        f"    fun format(self, spec: str) -> str {{ return self.show{self.k}_{self.real(t.traits)[0]}() + spec }}", "}"]
        return "\n".join(out + self.service_declarations() + self.helpers)

    def show_body(self, t: Ty, tr: int) -> list[str]:
        if t.kind in ("int", "str"):
            return [f'return f"{tr}{t.kind[0]}{{self}}"']
        if t.kind == "[int]":
            return [f'return "{tr}l" + ' + self.show("self", "ints")]
        if t.kind == "enum":
            arms = [f'    {f}(p) => "{tr}{t.name}{f}(" + ({self.show("p", ft)}) + ")"' if ft is not None else f'    {f} => "{tr}{t.name}{f}()"'
                    for f, ft in t.fields]
            return ["return match self {", *arms, "}"]
        return [f'var out = "{tr}{t.name}("', *(f'out = out + {"" if i == 0 else chr(34) + "|" + chr(34) + " + "}({self.show("self." + f, ft)})' for i, (f, ft) in enumerate(t.fields)),
                'return out + ")"']

    def bump_body(self, t: Ty, tr: int) -> list[str]:
        if t.kind == "int":
            return ["self = self + n"]
        if t.kind == "str":
            return ['self = self + "z"']
        if t.kind == "[int]":
            return ["self.push(n)"]
        out = []
        if t.kind == "enum":
            out.append("match self {")
            for name, ft, how, new in t.changes[tr]:
                out += [f"    {name}(p0) => {{", "        var p = p0", *("        " + x for x in self.change_text("p", ft, how, new)),
                        f"        self = {t.name}.{name}(p)", "    },"]
            return out + ["    _ => {},", "}"]
        for name, ft, how, new in t.changes[tr]:
            out += self.change_text("self." + name, ft, how, new)
        return out

    # --- the statements --------------------------------------------------------------

    def var(self, t, text: str, v, written: bool = True) -> None:
        name = self.fresh("v")
        self.out.append(f"var {name}" + (f": {self.ty(t)}" if written else "") + f" = {text}")
        self.vars.append((name, t, v))

    def pick(self, *kinds: str):
        some = [i for i, (_, t, _) in enumerate(self.vars) if t[0] in kinds]
        return self.rng.choice(some) if some else None

    def say(self, name: str, t, v) -> None:
        self.out.append(f"print({self.show(name, t)})")
        self.want.append(self.shown(v, t))

    def step(self) -> None:
        rng = self.rng
        what = rng.choice(["new", "copy", "copy", "bump", "bump", "bump", "narrow", "into", "out", "set", "pass", "bound", "erase", "closure", "say", "turn", "turn", "turn"]
                          + (["print", "print"] if self.fmt >= 0 else [])
                          + (["child", "child", "actor"] if self.tasks else []))
        if what == "new" or not self.vars:
            t = (rng.choice(["obj", "obj", "objs", "opt", "map"]), self.some_traits())
            text, v = self.field(t, 2)
            return self.var(t, text, v)
        i = rng.randrange(len(self.vars))
        name, t, v = self.vars[i]
        if what == "copy":
            return self.var(t, name, deepcopy(v), rng.random() < 0.5)
        if what == "say":
            return self.say(name, t, v)
        if what == "bump":
            return self.bump_var(i)
        if what == "narrow" and t[0] == "obj" and len(t[1]) > 1:
            t2 = ("obj", frozenset(self.sampled(t[1])))
            if rng.random() < 0.5:
                return self.var(t2, name, deepcopy(v))
            return self.var(t2, f"{name} as {self.any_of(t2[1])}", deepcopy(v), False)
        if what in ("child", "actor"):
            return self.hand_over(i, what == "actor")
        o = self.pick("obj")
        if o is None:
            return None
        oname, ot, ov = self.vars[o]
        if what == "into" and t[0] in ("objs", "opt", "map") and t[1] <= ot[1]:
            if t[0] == "objs":
                self.out.append(f"{name}.push({oname})")
                v.append(deepcopy(ov))
            elif t[0] == "map":
                self.out.append(f'{name}["y"] = {oname}')
                v["y"] = deepcopy(ov)
            else:
                self.out.append(f"{name} = Some({oname})")
                self.vars[i] = (name, t, deepcopy(ov))
        elif what == "out" and t[0] in ("objs", "opt", "map") and v:
            part = ("obj", t[1])
            if t[0] == "opt":
                other, w = self.make(t[1], 1)
                return self.var(part, f"match {name} {{ Some(x) => x, None => {other} }}", deepcopy(v))
            key = rng.randrange(len(v)) if t[0] == "objs" else rng.choice(sorted(v))
            self.var(part, f"{name}[{key}]" if t[0] == "objs" else f'{name}["{key}"]', deepcopy(v[key]))
        elif what == "set" and t[0] in ("obj", "objs"):
            text, w = self.make(t[1], 2)
            if t[0] == "obj":
                self.out.append(f"{name} = {text}")
                self.vars[i] = (name, t, w)
            elif v:
                key = rng.randrange(len(v))
                self.out.append(f"{name}[{key}] = {text}")
                v[key] = w
        elif what == "pass":
            # a parameter's copy changed, the argument what it was
            f, n, tr = self.fresh(f"pass{self.k}_"), rng.randint(1, 5), rng.choice(self.real(ot[1]))
            s = frozenset(rng.sample(sorted(ot[1]), rng.randint(1, len(ot[1]))) + [tr])
            self.helpers += [f"fun {f}(x: {self.any_of(s)}) -> {self.any_of(s)} {{", "    var y = x", f"    y.bump{self.k}_{tr}({n})", "    return y", "}"]
            self.var(("obj", s), f"{f}({oname})", self.bump(deepcopy(ov), tr, n), rng.random() < 0.5)
        elif what == "bound":
            # a generic function, for the object or for a value of a type (D902)
            f, n, tr = self.fresh(f"bound{self.k}_"), rng.randint(1, 5), rng.choice(self.real(ot[1]))
            bounds = " + ".join(self.trait(j) for j in sorted(ot[1]))
            self.helpers += [f"fun {f}<X: {bounds}>(x: X) -> X {{", "    var y = [x]", f"    y[0].bump{self.k}_{tr}({n})", "    return y[0]", "}"]
            if rng.random() < 0.5:
                return self.var(ot, f"{f}({oname})", self.bump(deepcopy(ov), tr, n), rng.random() < 0.5)
            text, w = self.make(ot[1], 1)
            self.var(ot, f"{f}({text})", self.bump(w, tr, n))
        elif what == "erase":
            # `x as any A` in a generic function: an object stays the one it is
            f, s = self.fresh(f"erase{self.k}_"), frozenset(self.sampled(ot[1]))
            bounds = " + ".join(self.trait(j) for j in sorted(ot[1]))
            self.helpers += [f"fun {f}<X: {bounds}>(x: X) -> {self.any_of(s)} {{ return x as {self.any_of(s)} }}"]
            self.var(("obj", s), f"{f}({oname})", deepcopy(ov), False)
        elif what == "turn":
            self.turn(o)
        elif what == "print" and self.fmt in ot[1]:
            # printed as it is, by a spec of its own, and in a list with the
            # built-in types, which has a copy
            f = self.fresh(f"text{self.k}_")
            self.helpers += [f"fun {f}(x: {self.ty(ot)}, s: str) -> str {{", "    let y = [x]", '    become y[0].format(">" + s)', "}"]
            self.out += [f"print({oname})", f'print({oname}.format(">4"))', f'print({f}({oname}, "6"))']
            self.want += [self.format_value(ov, ":"), self.format_value(ov, ":>4"), self.format_value(ov, ":>6")]
            xs, n, before = self.fresh("fs"), rng.randint(0, 99), self.format_value(ov, ":^7")
            self.out.append(f'let {xs}: [any Format] = [{oname}, {n}, {n}u8, {n}.5, {n}.25f32, "s{n}", \'c\', {str(n > 50).lower()}]')
            self.bump_var(o)
            self.out.append(f'print({xs}.map((x) => f"{{x:^7}}").join("|"))')
            self.want.append("|".join([before] + [f"{x:^7}" for x in (str(n), str(n), f"{n}.5", f"{n}.25", f"s{n}", "c", str(n > 50).lower())]))
        elif what == "closure":
            # what a closure captured doesn't change with the variable
            f, before = self.fresh("f"), self.shown(v, t)
            self.out.append(f"let {f} = () => {self.show(name, t)}")
            self.bump_var(i)
            self.out.append(f"print({f}())")
            self.want.append(before)

    def hand_over(self, i: int, actor: bool) -> None:
        """The variable `i` given to a child task, which changes its copy, or
        to an actor, and changed here before either is waited for."""
        rng = self.rng
        name, t, v = self.vars[i]
        ty, was = self.ty(t), deepcopy(v)
        if actor:
            a, made, second = self.fresh("Held") + f"_{self.k}", self.fresh("a"), self.fresh("v")
            self.helpers += [f"actor {a} {{ held: {ty} }}", f"impl {a} {{", f"    fun swapped(var self, x: {ty}) -> {ty} {{",
                             "        let old = self.held", "        self.held = x", "        return old", "    }", "}"]
            self.out.append(f"let {made} = {a} {{ held: {name} }}")
            self.bump_var(i)
            self.out.append(f"var {second} = await {made}.swapped({name})")
            self.vars.append((second, t, was))
            now = deepcopy(self.vars[i][2])
            self.bump_var(i)
            return self.var(t, f"await {made}.swapped({second})", now)
        # (a change to what an option, a list or a map holds is `bump_var`'s)
        tr, n = rng.choice(self.real(t[1])), rng.randint(1, 5)
        f, child = self.fresh(f"child{self.k}_"), self.fresh("c")
        change = [f"y.bump{self.k}_{tr}({n})"] if t[0] == "obj" else []
        self.helpers += [f"async fun {f}(x: {ty}) -> {ty} {{", "    var y = x", *("    " + c for c in change), "    await task.yield()", "    return y", "}"]
        self.out.append(f"async let {child} = {f}({name})")
        self.bump_var(i)
        self.var(t, f"await {child}", self.bump(was, tr, n) if t[0] == "obj" else was)

    def bump_var(self, i: int) -> None:
        rng = self.rng
        name, t, v = self.vars[i]
        tr, n = rng.choice(self.real(t[1])), rng.randint(1, 5)
        call = f"bump{self.k}_{tr}({n})"
        if t[0] == "obj":
            self.out.append(f"{name}.{call}")
            self.vars[i] = (name, t, self.bump(v, tr, n))
        elif t[0] == "opt":
            self.out += [f"if let Some(x) = {name} {{", "    var y = x", f"    y.{call}", f"    {name} = Some(y)", "}"]
            self.vars[i] = (name, t, None if v is None else self.bump(v, tr, n))
        elif v:
            key = rng.randrange(len(v)) if t[0] == "objs" else rng.choice(sorted(v))
            self.out.append(f"{name}[{key}].{call}" if t[0] == "objs" else f'{name}["{key}"].{call}')
            v[key] = self.bump(v[key], tr, n)

    # --- async methods (MYLA-2490) -------------------------------------------------

    def draw_async(self, rng: random.Random, on: bool) -> None:
        """Which traits have async methods, 1 for `look` alone, 2 for `move`
        too; how each type's work, and which are plain ones, `move` a built-in
        type's always; and the types of services."""
        self.waiting, self.waits = rng, {}
        for tr in range(self.n_traits) if on else ():
            self.waits[tr] = rng.choice([0, 1, 2, 2, 2, 2])
        self.waits = {tr: n for tr, n in self.waits.items() if n}
        self.plain: dict[tuple, tuple] = {}
        for t in self.types:
            for tr in self.real(t.traits):
                moves = t.moves[tr] = self.move_of(t, tr)
                look, move = rng.random() < 0.4, rng.random() < 0.4 or t.kind in ("int", "str", "[int]")
                self.plain[t, tr] = look, move
                if move:
                    t.moves[tr] = (*moves[:2], "", *moves[3:])
        self.services: list[tuple] = []          # (place's text, its value), the place a variable's or a part of one
        self.service_types: list[ServiceTy] = []
        if on and rng.random() < 0.8:
            kinds = ["actor"] + [rng.choice(["actor", "struct", "enum", "int", "str", "over", "wrap", "cache", "cache"]) for _ in range(rng.randint(1, 4))]
            for i, kind in enumerate(kinds):
                if kind in ("int", "str") and kind in kinds[:i]:
                    continue
                how = {m: None if rng.random() < 0.6 else (rng.random() < 0.5, rng.random() < 0.5) for m in ("put", "get", "step", "text")}
                if kind in ("over", "wrap", "cache"):
                    how = {m: h or (rng.random() < 0.3, rng.random() < 0.3) for m, h in how.items()}
                if kind in ("int", "str", "enum"):
                    how["step"] = None
                self.service_types.append(ServiceTy(kind if kind in ("int", "str") else f"Svc{self.k}_{i}", kind, how))
            self.of = rng.randrange(self.n_traits)   # the trait of the objects they hold
            self.given = self.make_with(rng, frozenset([self.of]), 0)

    def move_of(self, t: Ty, tr: int) -> tuple:
        """How `t`'s `move` goes on: (turns for the others before and after
        its change, an object it holds whose `move` it awaits, whether that
        gets itself as the other object); and whether `look` changes a copy
        of itself or of the other object."""
        rng = self.waiting
        held = [name for name, ft in t.fields if t.kind == "struct" and isinstance(ft, tuple) and ft[0] == "obj" and tr in ft[1]]
        return rng.random() < 0.5, rng.random() < 0.5, rng.choice(held) if held and rng.random() < 0.8 else "", rng.random() < 0.5, rng.random() < 0.5

    def async_signatures(self, i: int) -> list[str]:
        out = [f"    async fun look{self.k}_{i}(self, n: int, o: any {self.trait(i)}, p: (str, [int])) -> (str, any {self.trait(i)})",
               f"    async fun move{self.k}_{i}(var self, n: int, o: any {self.trait(i)}) -> str"]
        return out[:self.waits.get(i, 0)]

    def async_methods(self, t: Ty, tr: int) -> list[str]:
        """The type's async methods of the trait."""
        first, last, held, itself, copy = t.moves[tr]
        # (importing std.task is enough for a program to have tasks)
        plain = self.plain[t, tr]
        turn = ["await task.yield()" if self.tasks else "await no_wait()"]
        show, bump, move = f"show{self.k}_{tr}()", f"bump{self.k}_{tr}(n)", f"move{self.k}_{tr}"
        def turns(on: bool, method: int) -> list[str]:
            return turn * (on and not plain[method])
        look = [*turns(first, 0), f"var c: any {self.trait(tr)} = {'self' if copy else 'o'}", f"c.{bump}", *turns(last, 0), f"return (p.0 + o.{show} + {self.show('p.1', 'ints')}, c)"]
        moved = [f"let was = self.{show}", *turns(first, 1), f"self.{bump}", *turns(last, 1), 'var inner = ""']
        if held:
            moved += [f"if n > 0 {{ inner = await self.{held}.{move}(n - 1, {'self.' + held if itself else 'o'}) }}"]
        moved += [f"return was + inner + o.{show}"]
        bodies = [look, moved][:self.waits.get(tr, 0)]
        heads = [s.replace("async fun", "fun") if p else s for s, p in zip(self.async_signatures(tr), plain)]
        return [line for s, body in zip(heads, bodies) for line in (s + " {", *("        " + x for x in body), "    }")]

    def looked(self, v, tr: int, n: int, o, p: tuple) -> tuple[str, object]:
        """What `look` gives: a text and an object."""
        t = self.type_of(v)
        return p[0] + self.show_value(o, tr) + self.shown(p[1], "ints"), self.bump(deepcopy(v if t.moves[tr][4] else o), tr, n)

    def moved(self, v, tr: int, n: int, o) -> tuple[str, object]:
        """What `move` gives, and the value after it."""
        first, last, held, itself, copy = self.type_of(v).moves[tr]
        was, inner = self.show_value(v, tr), ""
        v = self.bump(deepcopy(v), tr, n)
        if held and n > 0:
            inner, v.fields[held] = self.moved(v.fields[held], tr, n - 1, v.fields[held] if itself else o)
        return was + inner + self.show_value(o, tr), v

    def type_of(self, v) -> Ty:
        return v.ty if isinstance(v, Val) else next(t for t in self.types if t.kind == {int: "int", str: "str", list: "[int]"}[type(v)])

    def make_with(self, rng: random.Random, s: frozenset, depth: int) -> tuple[str, object]:
        """`make`, drawn by `rng`."""
        self.rng, saved = rng, self.rng
        made = self.make(s, depth)
        self.rng = saved
        return made

    # --- services (MYLA-2491) ------------------------------------------------------

    def service_methods(self) -> dict[str, str]:
        o = f"any {self.trait(self.of)}"
        return {"put": f"put{self.k}(self, n: int, o: {o}, p: (str, [int])) -> str", "get": f"get{self.k}(self, n: int, q: any Svc{self.k}) -> (str, {o})",
                "step": f"step{self.k}(var self, n: int) -> str", "text": f"text{self.k}(self) -> str"}

    def service_declarations(self) -> list[str]:
        if not self.service_types:
            return []
        k, methods = self.k, self.service_methods()
        show, bump, any_t, svc = f"show{k}_{self.of}()", f"bump{k}_{self.of}(n)", f"any {self.trait(self.of)}", f"any Svc{k}"
        out = [f"trait Svc{k} {{", *(f"    async fun {m}" for m in methods.values()), "}", f"struct Dep{k} {{ x: {svc}, n: int }}",
               f"fun ints{k}(xs: [int]) -> str {{ return {self.show('xs', 'ints')} }}"]
        turn = "await task.yield()" if self.tasks else "await no_wait()"
        for t in self.service_types:
            held = "X" if t.kind == "wrap" else svc
            fields = f"s: str, n: int, inner: {held}" if t.holds else f"n: int, s: str, xs: [int], o: {any_t}"
            if t.kind == "enum":
                out.append(f"enum {t.name} {{ Full(int, {any_t}), Bare }}")
            elif t.kind not in ("int", "str"):
                out.append(f"{'actor' if t.shared else 'struct'} {t.name}{'<X>' * (t.kind == 'wrap')} {{ {fields} }}")
            out.append(f"impl<X: Svc{k}> Svc{k} for {t.name}<X> {{" if t.kind == "wrap" else f"impl Svc{k} for {t.name} {{")
            for m, sig in methods.items():
                how = t.how[m]
                # an actor may write its state where the trait has `self`
                if t.shared and (m == "put" or t.name[-1] in "024"):
                    sig = sig.replace("(self", "(var self")
                body, gives = self.service_body(t, m, show, bump)
                if how:
                    body = [turn] * how[0] + body + [turn] * how[1]
                    if m == "get" and not t.holds:
                        gives = gives.replace("(", f"(await q.text{k}() + ", 1)
                out += [f"    {'async ' if how else ''}fun {sig} {{", *("        " + b for b in body), f"        return {gives}", "    }"]
            out.append("}")
        return out

    def service_body(self, t: ServiceTy, m: str, show: str, bump: str) -> tuple[list[str], str]:
        """The statements of the method `m` and what it returns."""
        k, given = self.k, self.given[0]
        if t.holds:
            return {"put": ([f"let r = await self.inner.put{k}(n, o, (p.0 + self.s, p.1))"], 'r + "^"'),
                    "get": ([f"let (a, b) = await self.inner.get{k}(n, q)"], "(self.s + a, b)"),
                    "step": (["self.n += n", f"let r = await self.inner.step{k}(n + 1)"], 'r + f"/{self.n}"' if not t.shared else "r"),
                    "text": ([f"let r = await self.inner.text{k}()"], 'f"{self.s}{self.n}<" + r + ">"')}[m]
        if t.kind == "enum":
            full = lambda some, bare: ([f"let r = match self {{ Full(a, b) => {some}, Bare => {bare} }}"], "r")
            return {"put": full(f'f"{{a + n}}" + p.0 + b.{show} + o.{show} + ints{k}(p.1)', f"o.{show}"),
                    "get": ([f"var c: any {self.trait(self.of)} = {given}", "if let Full(a, b) = self { c = b }", f"c.{bump}"], '(f"e{n}", c)'),
                    "step": ([f"match self {{", "    Full(a, b) => {", "        var c = b", f"        c.{bump}", f"        self = {t.name}.Full(a + n, c)", "    }", f"    Bare => {{ self = {t.name}.Full(n, {given}) }}", "}"], 'f"e{n}"'),
                    "text": full(f'f"E{{a}}" + b.{show}', '"bare"')}[m]
        if t.kind in ("int", "str"):
            return {"put": ([], f'f"{{self}}{{n}}" + p.0 + o.{show} + ints{k}(p.1)'),
                    "get": ([f"var c: any {self.trait(self.of)} = {given}", f"c.{bump}"], '(f"{self}{n}", c)'),
                    "step": (["self = self + n" if t.kind == "int" else 'self = self + f"{n}"'], 'f"{self}"'),
                    "text": ([], 'f"<{self}>"')}[m]
        return {"put": ([f"let was = self.o.{show} + self.s + ints{k}(self.xs)", "self.n += n", "self.s = p.0", "self.xs = p.1", "self.o = o"], 'was + f"{n}"')
                if t.shared else ([], f'f"{{self.n + n}}" + self.s + p.0 + self.o.{show} + o.{show} + ints{k}(p.1)'),
                "get": (["var c = self.o", f"c.{bump}"], '(self.s + f"{n}", c)'),
                "step": (["self.n += n", "if self.xs.len() < 4 { self.xs.push(n) }", f"self.o.{bump}"], f'f"{{n}}"' if t.shared else f'f"{{self.n}}" + self.o.{show}'),
                "text": ([], f'f"{{self.n}}" + self.s + ":" + ints{k}(self.xs) + self.o.{show}')}[m]

    def serve(self, v: Service, m: str, n: int, *args):
        """What the method `m` of the service gives; it changes `v`."""
        t, f, of = v.ty, v.fields, self.of
        ints, show = lambda xs: ".".join(map(str, xs)), lambda x: self.show_value(x, of)
        if m == "get":
            said = "" if t.holds or t.how[m] is None else self.serve(args[0], "text", 0)
        if t.holds:
            inner = f["inner"]
            if m == "put":
                return self.serve(inner, m, n, args[0], (args[1][0] + f["s"], args[1][1])) + "^"
            if m == "get":
                a, b = self.serve(inner, m, n, args[0])
                return f["s"] + a, b
            if m == "step":
                f["n"] += n
                return self.serve(inner, m, n + 1) + (f"/{f['n']}" if not t.shared else "")
            return f"{f['s']}{f['n']}<" + self.serve(inner, m, 0) + ">"
        if t.kind == "enum":
            full = f["o"] is not None
            if m == "put":
                return f"{f['n'] + n}{args[1][0]}{show(f['o'])}{show(args[0])}{ints(args[1][1])}" if full else show(args[0])
            if m == "get":
                return said + f"e{n}", self.bump(deepcopy(f["o"] if full else self.given[1]), of, n)
            if m == "step":
                f["n"], f["o"] = (f["n"] + n, self.bump(f["o"], of, n)) if full else (n, deepcopy(self.given[1]))
                return f"e{n}"
            return f"E{f['n']}{show(f['o'])}" if full else "bare"
        if t.kind in ("int", "str"):
            if m == "put":
                return f"{f['v']}{n}{args[1][0]}{show(args[0])}{ints(args[1][1])}"
            if m == "get":
                return said + f"{f['v']}{n}", self.bump(deepcopy(self.given[1]), of, n)
            if m == "step":
                f["v"] += n if t.kind == "int" else str(n)
                return str(f["v"])
            return f"<{f['v']}>"
        if m == "put":
            if not t.shared:
                return f"{f['n'] + n}{f['s']}{args[1][0]}{show(f['o'])}{show(args[0])}{ints(args[1][1])}"
            was = show(f["o"]) + f["s"] + ints(f["xs"])
            f["n"], f["s"], f["xs"], f["o"] = f["n"] + n, args[1][0], list(args[1][1]), deepcopy(args[0])
            return was + str(n)
        if m == "get":
            return said + f"{f['s']}{n}", self.bump(deepcopy(f["o"]), of, n)
        if m == "step":
            f["n"] += n
            if len(f["xs"]) < 4:
                f["xs"].append(n)
            f["o"] = self.bump(f["o"], of, n)
            return str(n) if t.shared else f"{f['n']}{show(f['o'])}"
        return f"{f['n']}{f['s']}:{ints(f['xs'])}{show(f['o'])}"

    def new_service(self, depth: int = 2) -> tuple[str, Service]:
        rng = self.rng
        t = rng.choice([t for t in self.service_types if depth or not t.holds])
        n, (st, s), (xt, xs), (ot, o) = rng.randint(0, 9), self.field("str", 0), self.field("ints", 0), self.make(frozenset([self.of]), 1)
        if t.holds:
            text, inner = self.new_service(depth - 1)
            if self.services and rng.random() < 0.6:
                text, v = rng.choice(self.services)
                inner = deepcopy(v)
            return f"{t.name} {{ s: {st}, n: {n}, inner: {text} }}", Service(t, {"s": s, "n": n, "inner": inner})
        if t.kind == "enum":
            if rng.random() < 0.3:
                return f"{t.name}.Bare", Service(t, {"n": 0, "o": None})
            return f"{t.name}.Full({n}, {ot})", Service(t, {"n": n, "o": o})
        if t.kind in ("int", "str"):
            return (str(n), Service(t, {"v": n})) if t.kind == "int" else (st, Service(t, {"v": s}))
        return f"{t.name} {{ n: {n}, s: {st}, xs: {xt}, o: {ot} }}", Service(t, {"n": n, "s": s, "xs": xs, "o": o})

    def service_step(self) -> None:
        """A service made, copied or replaced, or a method of one awaited."""
        rng, k = self.rng, self.k
        if not self.services or rng.random() < 0.3:
            text, v = self.new_service()
            if self.services and rng.random() < 0.5:
                text, v = rng.choice(self.services)
                v = deepcopy(v)
            name, how = self.fresh("s"), rng.choice(["one", "list", "field"])
            if how == "one":
                self.out.append(f"var {name}: any Svc{k} = {text}")
                self.services.append((name, v))
            elif how == "list":
                other, w = self.new_service()
                self.out.append(f"var {name}: [any Svc{k}] = [{text}, {other}]")
                self.services += [(name + "[0]", v), (name + "[1]", w)]
            else:
                self.out.append(f"var {name} = [Dep{k} {{ x: {text}, n: 1 }}]")
                self.services.append((name + "[0].x", v))
            return
        i = rng.randrange(len(self.services))
        place, v = self.services[i]
        n, m = rng.randint(0, 5), rng.choice(["put", "get", "step", "step", "text"])
        args, given, gives = [], (), "str"
        if m == "put":
            (ot, o), (st, s), (xt, xs) = self.make(frozenset([self.of]), 1), self.field("str", 0), self.field("ints", 0)
            args, given = [str(n), ot, f"({st}, {xt})"], (o, (s, xs))
        elif m == "get":
            other, w = rng.choice(self.services)
            args, given, gives = [str(n), other], (deepcopy(w),), f"(str, any {self.trait(self.of)})"
        elif m == "step":
            args = [str(n)]
        call = f"{m}{k}({', '.join(args)})"
        how = rng.choice(["here", "here", "function", "bound", "lambda"] + (["child", "limit", "actor", "both"] if self.tasks else ["actor"]))
        if how == "both" and not (m == "step" and v.commutes()):
            how = "here"
        said, f = self.fresh("w"), self.fresh(f"serves{k}_")
        if how == "both":
            # two at once, on the actors the copies reach
            self.out += [f"async let {said} = {place}.{call}", f"async let {f} = {place}.{call}", f"if (await {said}).len() + (await {f}).len() == 0 {{ print(\"none\") }}"]
            for _ in range(2):
                self.serve(deepcopy(v), m, n)
            return
        if how == "here":
            self.out.append(f"let {said} = await {place}.{call}")
        elif how == "actor":
            a = f"Holds_{f}"
            self.helpers += [f"actor {a} {{ held: any Svc{k} }}", "#allow(reentrancy)", f"impl {a} {{", f"    async fun go({'var ' * (m == 'step')}self{''.join(f', a{j}: {t}' for j, t in enumerate(self.service_params(m)))}) -> {gives} {{",
                             f"        return await self.held.{m}{k}({', '.join(f'a{j}' for j in range(len(args)))})", "    }", f"    fun now(self) -> any Svc{k} {{ return self.held }}", "}"]
            self.out += [f"let {f} = {a} {{ held: {place} }}", f"let {said} = await {f}.go({', '.join(args)})", f"{place} = await {f}.now()"]
        else:
            # on a copy, which goes: an actor's change stays
            v = deepcopy(v)
            if how in ("function", "bound"):
                takes, x = (f"<X: Svc{k}>", "X") if how == "bound" else ("", f"any Svc{k}")
                self.helpers += [f"async fun {f}{takes}(x: {x}{''.join(f', a{j}: {t}' for j, t in enumerate(self.service_params(m)))}) -> {gives} {{", "    var y = [x]",
                                 f"    return await y[0].{m}{k}({', '.join(f'a{j}' for j in range(len(args)))})", "}"]
                self.out.append(f"let {said} = await {f}({', '.join([place, *args])})")
            elif how == "child":
                self.out += [f"async let {f} = {place}.{call}", f"let {said} = await {f}"]
            else:
                body = ["    var y = " + place, f"    return await y.{call}"]
                self.out += [f"let {f} = async () => {{", *body, "}", f"let {said} = await {f}()"] if how == "lambda" else [f"let Some({said}) = await task.timeout(60000, async () => {{", *body, "}) else { return }"]
        got = self.serve(v, m, n, *given)
        if m != "get":
            self.out.append(f"print({said})")
            self.want.append(got)
            return
        name = self.fresh("v")
        self.out += [f"print({said}.0)", f"var {name} = {said}.1"]
        self.want.append(got[0])
        self.vars.append((name, ("obj", frozenset([self.of])), got[1]))

    def service_params(self, m: str) -> list[str]:
        o = f"any {self.trait(self.of)}"
        return {"put": ["int", o, "(str, [int])"], "get": ["int", f"any Svc{self.k}"], "step": ["int"], "text": []}[m]

    def async_step(self) -> None:
        """An async method awaited on an object of some variable, drawn by
        the generator of these statements."""
        self.rng, saved = self.waiting, self.rng
        some = [i for i, (_, t, v) in enumerate(self.vars) if not isinstance(t, str) and v is not None and (t[0] in ("obj", "opt") or v) and set(t[1]) & set(self.waits)]
        # (more often one that a method can change)
        most = [i for i in some if any(self.waits.get(tr) == 2 for tr in self.vars[i][1][1])]
        if some:
            self.awaited(self.rng.choice(most if most and self.rng.random() < 0.8 else some))
        self.rng = saved

    def awaited(self, i: int) -> None:
        rng = self.rng
        name, t, v = self.vars[i]
        tr = max(rng.sample(sorted(set(t[1]) & set(self.waits)), 1) + [tr for tr in t[1] if self.waits.get(tr) == 2 and rng.random() < 0.7], key=self.waits.get)
        key = None if t[0] in ("obj", "opt") else rng.randrange(len(v)) if t[0] == "objs" else rng.choice(sorted(v))
        inside = v if key is None else v[key]
        place = name if key is None else f"{name}[{key}]" if t[0] == "objs" else f'{name}["{key}"]'
        n = rng.randint(0, 3)
        # the other object: a new one, or the receiver itself
        text, o = (place, deepcopy(inside)) if t[0] != "opt" and rng.random() < 0.5 else self.make(frozenset([tr]), 1)
        said = self.fresh("w")
        how = rng.choice(["here", "here", "here", "through", "bound", "lambda"] + (["child", "group", "limit", "actor"] if self.tasks else []))
        if self.waits[tr] == 1 or rng.random() < 0.25:
            (s, st), (xs, ps) = self.field("str", 0), self.field("ints", 0)
            call = f"look{self.k}_{tr}({n}, {text}, ({s}, {xs}))"
            self.look(how, place, t, tr, call, self.looked(inside, tr, n, o, (st, ps)), said)
            return
        call = f"move{self.k}_{tr}({n}, {text})"
        out, now = self.moved(inside, tr, n, o)
        any_t = self.any_of(t[1])
        if t[0] == "opt":
            self.out += [f"if let Some(x) = {name} {{", "    var y = x", f"    print(await y.{call})", f"    {name} = Some(y)", "}"]
        elif how in ("here", "actor") or key is not None and t[0] == "map":
            if how == "actor":
                self.in_actor(place, any_t, tr, n, text)
            else:
                self.out.append(f"print(await {place}.{call})")
        else:
            # in a function, a lambda or a child: on a copy, which it gives back
            f, x, y = self.fresh(f"moves{self.k}_"), "X" if how == "bound" else any_t, self.fresh("y")
            takes = f"<X: {' + '.join(self.trait(j) for j in sorted(t[1]))}>" if how == "bound" else ""
            self.helpers += [f"async fun {f}{takes}(x: {x}, n: int, o: any {self.trait(tr)}) -> ({x}, str) {{", "    var y = [x]",
                             f"    let was = await y[0].move{self.k}_{tr}(n, o)", "    return (y[0], was)", "}"]
            self.out += self.ran(how, f"await {f}({place}, {n}, {text})", (y, said), f"({any_t}, str)")
            self.out += [f"print({said})", f"{place} = {y}"]
        self.want.append(out)
        if key is None:
            self.vars[i] = (name, t, now)
        else:
            v[key] = now

    def look(self, how: str, place: str, t, tr: int, call: str, got: tuple, said: str) -> None:
        """`look` awaited on the object at `place`."""
        if t[0] == "opt":
            self.out += [f"if let Some(x) = {place} {{", f"    print((await x.{call}).0)", "}"]
            self.want.append(got[0])
            return
        name = self.fresh("v")
        self.out += self.ran(how, f"await {place}.{call}", (said, name + "_"), f"(str, any {self.trait(tr)})")
        self.out += [f"print({said})", f"var {name} = {name}_"]
        self.want.append(got[0])
        self.vars.append((name, ("obj", frozenset([tr])), got[1]))

    def ran(self, how: str, call: str, names: tuple[str, str], gives: str) -> list[str]:
        """The statements that bind the pair of the async call `call`."""
        a, b = names
        f = self.fresh("f")
        if how == "lambda":
            return [f"let {f} = async () => {call}", f"let ({a}, {b}) = await {f}()"]
        if how == "child":
            return [f"async let {f} = {call[6:]}", "await task.yield()", f"let ({a}, {b}) = await {f}"]
        if how == "group":
            return [f"let {f}: [{gives}] = await task.group(async (g: task.Group<{gives}>) => {{", f"    for i in 0..2 {{ let id = await g.spawn(async () => {call}) }}",
                    f"    var all: [{gives}] = []", "    while let Some((_, x)) = await g.next() { all.push(x) }", "    return all", "})", f"let ({a}, {b}) = {f}[1]"]
        if how == "limit":
            return [f"let Some(({a}, {b})) = await task.timeout(60000, async () => {call}) else {{ return }}"]
        return [f"let ({a}, {b}) = {call}"]

    def in_actor(self, place: str, any_t: str, tr: int, n: int, text: str) -> None:
        """`move` awaited on the object of `place` in an actor's state; the
        object there then goes back to `place`."""
        a, made = self.fresh("Moves") + f"_{self.k}", self.fresh("a")
        held, value, at = self.rng.choice([(any_t, "{}", ""), (f"[{a}Slot]", f"[{a}Slot {{{{ x: {{}} }}}}]", "[0].x"), (f"[str: {any_t}]", '["k": {}]', '["k"]'),
                                           (f"[[int: {any_t}]]", "[[7: {}]]", "[^1][n - n + 7]"), (f"[str: {a}Slot]", f'["k": {a}Slot {{{{ x: {{}} }}}}]', '["k"].x')])
        now = "self.held" + at.replace("n - n + 7", "7")
        self.helpers += [f"struct {a}Slot {{ x: {any_t} }}", f"actor {a} {{ held: {held} }}", f"impl {a} {{", f"    async fun go(var self, n: int, o: any {self.trait(tr)}) -> str {{",
                         f"        return await self.held{at}.move{self.k}_{tr}(n, o)", "    }", f"    fun now(self) -> {any_t} {{ return {now} }}", "}"]
        self.out += [f"let {made} = {a} {{ held: {value.format(place)} }}", f"print(await {made}.go({n}, {text}))", f"{place} = await {made}.now()"]

    def build(self, steps: int) -> tuple[str, str, str]:
        """Its declarations, its statements and what they print."""
        self.helpers: list[str] = []
        for _ in range(steps):
            self.step()
            if self.waits and self.waiting.random() < 0.7:
                self.async_step()
            if self.service_types and self.waiting.random() < 0.6:
                self.rng, saved = self.waiting, self.rng
                self.service_step()
                self.rng = saved
        for name, t, v in self.vars:
            self.say(name, t, v)
        for place, v in self.services:
            self.out.append(f"print(await {place}.text{self.k}())")
            self.want.append(self.serve(v, "text", 0))
        return self.declarations(), "\n".join(self.out), "\n".join(self.want) + "\n"


def case(index: int, seed: str, tasks: bool = False, awaits: bool = False, steps: int = 24) -> tuple[str, str, str]:
    """The case `index` of `seed`: (declarations, statements, output); with
    `tasks` or `awaits`, statements of an async function, which find std.task
    as `task`, or else a function `no_wait`."""
    return Case(index, seed, tasks, awaits).build(steps)
