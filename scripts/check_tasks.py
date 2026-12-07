#!/usr/bin/env python3
"""Validate the Genbeya task board (MYLA-194).

    python3 scripts/check_tasks.py [--root DIR] [--strict]

Reads `.genbeya.yml` (the statuses, the types, the task prefix, the task and
wiki folders) and every task file below the task folder, and reports:

errors (exit status 1):
  - a file without front matter, or without `id`, `title` or `status`
  - an `id` that isn't `<prefix>-<n>` or doesn't match the file's name, or
    that two files share
  - a `status`, `type` or `priority` that isn't one of the configured values
    (the types default to bug, feature, improvement and chore)
  - a `[[…]]` reference, outside code, that names no task or wiki page (by
    path or by title), and isn't a file name either

warnings (exit status 1 only with --strict):
  - a `done` task with unticked checklist items
  - a `review` or `done` task without an `## Evidence` heading
    ([[Development/Conventions]]: the one evidence heading)
  - a `[[…]]` reference to a file that isn't there (a task's history may
    name a file that has gone since)
  - a heading that holds evidence under another name (`## Outcome`,
    `## Results`)

and a summary: the tasks by state and the numbers below the highest that no
task uses. It only reads; it fixes nothing. Python's standard library only.
"""
import argparse
import os
import re
import sys

DEFAULT_TYPES = ["bug", "feature", "improvement", "chore"]
PRIORITIES = ["urgent", "high", "medium", "low"]
OTHER_EVIDENCE = re.compile(r"^##\s+(Outcome|Results)\s*$")
EVIDENCE = re.compile(r"^##\s+Evidence\b")
REFERENCE = re.compile(r"!?\[\[([^\]|]+)(?:\|[^\]]*)?\]\]")
FENCE = re.compile(r"^\s*(```|~~~)")
FILE_NAME = re.compile(r"\.[A-Za-z0-9]+$")
CODE_SPAN = re.compile(r"(`+)(?:(?!\1).)+?\1")


def unquote(value: str) -> str:
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
        inner = value[1:-1]
        return inner.replace('\\"', '"') if value[0] == '"' else inner.replace("''", "'")
    return value


def read_settings(path: str) -> dict:
    """The subset of YAML `.genbeya.yml` uses: `key: value`, and lists of
    scalars or of mappings (whose `name` is the entry)."""
    settings: dict = {}
    key = None
    with open(path, encoding="utf-8") as f:
        for raw in f:
            line = raw.split(" #")[0].rstrip() if not raw.lstrip().startswith("#") else ""
            if not line.strip():
                continue
            if not line[0].isspace():
                key, _, value = line.partition(":")
                key = key.strip()
                value = value.strip()
                if value.startswith("[") and value.endswith("]"):
                    settings[key] = [unquote(v) for v in value[1:-1].split(",") if v.strip()]
                elif value:
                    settings[key] = unquote(value)
                else:
                    settings[key] = []
                continue
            item = line.strip()
            if key is None or not isinstance(settings.get(key), list):
                continue
            if item.startswith("- "):
                entry = item[2:].strip()
                if entry.startswith("name:"):
                    settings[key].append(unquote(entry[5:]))
                elif ":" in entry:
                    settings[key].append(None)  # a mapping whose name comes later
                else:
                    settings[key].append(unquote(entry))
            elif item.startswith("name:") and settings[key] and settings[key][-1] is None:
                settings[key][-1] = unquote(item[5:])
    return settings


def front_matter(text: str) -> tuple[dict, int] | None:
    """The task's front matter as strings (lists stay as written), and the
    number of lines it takes, closing `---` included."""
    lines = text.split("\n")
    if not lines or lines[0].strip() != "---":
        return None
    fields = {}
    for i, line in enumerate(lines[1:], start=1):
        if line.strip() == "---":
            return fields, i + 1
        if ":" in line and not line[0].isspace():
            key, _, value = line.partition(":")
            fields[key.strip()] = unquote(value)
    return None


class Board:
    def __init__(self, root: str) -> None:
        self.root = root
        self.settings = read_settings(os.path.join(root, ".genbeya.yml"))
        self.task_root = self.settings.get("taskRoot", "tasks")
        self.wiki_root = self.settings.get("wikiRoot", "docs")
        self.prefix = self.settings.get("taskPrefix", "MYLA")
        self.statuses = [s for s in self.settings.get("statuses", []) if s]
        types = self.settings.get("types")
        self.types = DEFAULT_TYPES if types is None else [t for t in types if t]
        self.errors: list[str] = []
        self.warnings: list[str] = []
        self.tasks: dict[str, list[str]] = {}  # id -> files
        self.status_of: dict[str, str] = {}
        self.pages = self.wiki_pages()

    def wiki_pages(self) -> set[str]:
        """Every name a wiki page answers to, lower-cased: its path below the
        wiki folder without `.md`, and its title (the file name, dashes as
        spaces), each with dashes and with spaces."""
        names = set()
        base = os.path.join(self.root, self.wiki_root)
        for dirpath, _, files in os.walk(base):
            for f in files:
                if not f.endswith(".md"):
                    continue
                rel = os.path.relpath(os.path.join(dirpath, f), base)[:-3].replace(os.sep, "/")
                for name in (rel, rel.rsplit("/", 1)[-1]):
                    names.add(name.lower())
                    names.add(name.replace("-", " ").lower())
        return names

    def task_files(self) -> list[str]:
        out = []
        for dirpath, dirs, files in os.walk(os.path.join(self.root, self.task_root)):
            dirs[:] = sorted(d for d in dirs if not d.startswith("."))
            out += [os.path.join(dirpath, f) for f in sorted(files) if f.endswith(".md")]
        return out

    def rel(self, path: str) -> str:
        return os.path.relpath(path, self.root).replace(os.sep, "/")

    def check(self) -> None:
        files = self.task_files()
        bodies = []
        for path in files:
            with open(path, encoding="utf-8") as f:
                text = f.read()
            bodies.append((path, text, self.check_fields(path, text)))
        for id_, paths in sorted(self.tasks.items(), key=lambda kv: self.number(kv[0])):
            if len(paths) > 1:
                self.errors.append(f"error: {id_} is the id of more than one file: {', '.join(sorted(paths))}")
        for path, text, start in bodies:
            if start is not None:
                self.check_body(path, text, start)

    def number(self, id_: str) -> int:
        m = re.fullmatch(re.escape(self.prefix) + r"-(\d+)", id_)
        return int(m.group(1)) if m else -1

    def check_fields(self, path: str, text: str) -> int | None:
        rel = self.rel(path)
        parsed = front_matter(text)
        if parsed is None:
            self.errors.append(f"{rel}: error: no front matter")
            return None
        fields, start = parsed
        for key in ("id", "title", "status"):
            if not fields.get(key):
                self.errors.append(f"{rel}: error: no {key}")
        id_ = fields.get("id", "")
        if id_:
            if self.number(id_) < 0:
                self.errors.append(f"{rel}: error: id '{id_}' is not {self.prefix}-<number>")
            if id_ + ".md" != os.path.basename(path):
                self.errors.append(f"{rel}: error: id '{id_}' does not match the file name")
            self.tasks.setdefault(id_, []).append(rel)
        status = fields.get("status", "")
        if status and status not in self.statuses:
            self.errors.append(f"{rel}: error: status '{status}' is not one of {', '.join(self.statuses)}")
        if id_ and status:
            self.status_of[id_] = status
        for key, allowed in (("type", self.types), ("priority", PRIORITIES)):
            value = fields.get(key)
            if value and value not in allowed:
                self.errors.append(f"{rel}: error: {key} '{value}' is not one of {', '.join(allowed)}")
        return start

    def resolves(self, target: str) -> bool:
        target = target.strip()
        if re.fullmatch(re.escape(self.prefix) + r"-\d+", target):
            return target in self.tasks
        name = target.split("#", 1)[0].strip().rstrip("/")
        if not name:
            return True  # a heading of the same file
        if name.lower() in self.pages or name.replace("-", " ").lower() in self.pages:
            return True
        return os.path.exists(os.path.join(self.root, name))

    def check_body(self, path: str, text: str, start: int) -> None:
        rel = self.rel(path)
        lines = text.split("\n")
        status = front_matter(text)[0].get("status", "")
        in_code = False
        unticked = 0
        has_evidence = False
        for number, line in enumerate(lines[start:], start=start + 1):
            if FENCE.match(line):
                in_code = not in_code
                continue
            if in_code:
                continue
            if re.match(r"^\s*[-*] \[ \]", line):
                unticked += 1
            if EVIDENCE.match(line):
                has_evidence = True
            m = OTHER_EVIDENCE.match(line)
            if m and status in ("review", "done"):
                self.warnings.append(f"{rel}:{number}: warning: '## {m.group(1)}' holds evidence: the heading is '## Evidence'")
            for ref in REFERENCE.finditer(CODE_SPAN.sub("", line)):
                target = ref.group(1)
                if self.resolves(target):
                    continue
                if re.fullmatch(re.escape(self.prefix) + r"-\d+", target.strip()):
                    self.errors.append(f"{rel}:{number}: error: [[{target}]] names no task")
                elif FILE_NAME.search(target.split("#", 1)[0].strip()):
                    self.warnings.append(f"{rel}:{number}: warning: [[{target}]] names a file that doesn't exist (any more)")
                else:
                    self.errors.append(f"{rel}:{number}: error: [[{target}]] names no task, page or file")
        if status == "done" and unticked:
            self.warnings.append(f"{rel}: warning: done with {unticked} unticked item{'s' if unticked > 1 else ''}")
        if status in ("review", "done") and not has_evidence:
            self.warnings.append(f"{rel}: warning: {status} without an '## Evidence' heading")

    def summary(self) -> list[str]:
        counts = {s: 0 for s in self.statuses}
        for s in self.status_of.values():
            if s in counts:
                counts[s] += 1
        used = {self.number(i) for i in self.tasks}
        top = max(used, default=0)
        gaps = [n for n in range(1, top) if n not in used]
        shown = ", ".join(str(n) for n in gaps[:40]) + (", …" if len(gaps) > 40 else "")
        out = [", ".join(f"{s} {n}" for s, n in counts.items() if n)]
        if gaps:
            out.append(f"{len(gaps)} unused numbers below {self.prefix}-{top}: {shown}")
        out.append(f"{len(self.status_of)} tasks, {len(self.errors)} errors, {len(self.warnings)} warnings")
        return out


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--root", default=os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                        help="the repository (default: this script's)")
    parser.add_argument("--strict", action="store_true", help="fail on warnings too")
    parser.add_argument("--quiet", action="store_true", help="print the errors and the summary, not the warnings")
    args = parser.parse_args()
    board = Board(args.root)
    board.check()
    for line in board.errors:
        print(line)
    if not args.quiet:
        for line in board.warnings:
            print(line)
    for line in board.summary():
        print(line)
    return 1 if board.errors or (args.strict and board.warnings) else 0


if __name__ == "__main__":
    sys.exit(main())
