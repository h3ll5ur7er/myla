// signature.mjs: default values in the reference's signatures (MYLA-799).
//
// tools/doc gives a function's signature from the parser's outline, which
// leaves out its parameters' default values (`fun spec(name: str, about:
// str)` for `about: str = ""`). Until it gives them, the build reads them
// from the declaration in the source and puts them back.

// Each character of `text` from `from` on with the bracket depth before it,
// strings, chars and line comments skipped whole. `<` and `>` count as
// brackets (type arguments), but not the `>` of `->`.
function* scan(text, from) {
  let depth = 0;
  for (let j = from; j < text.length; j++) {
    const c = text[j];
    if (c === '"' || c === "'") {
      const q = j;
      for (j++; j < text.length && text[j] !== c; j++) if (text[j] === "\\") j++;
      yield { j: q, c, depth };
      continue;
    }
    if (c === "/" && text[j + 1] === "/") {
      while (j < text.length && text[j] !== "\n") j++;
      continue;
    }
    if (c === ">" && text[j - 1] === "-") {
      yield { j, c, depth };
      continue;
    }
    if (")]}>".includes(c)) depth--;
    yield { j, c, depth };
    if ("([{<".includes(c)) depth++;
  }
}

// The parameters of the parameter list in `text` that starts at or after
// `from` (past a function's name and its type parameters), split at their
// top-level commas, comments dropped and whitespace collapsed, and the index
// of its `)`; null without one.
export function paramList(text, from) {
  let open = -1;
  let start = 0;
  const params = [];
  for (const { j, c, depth } of scan(text, from)) {
    if (open < 0) {
      if (c === "(" && depth === 0) {
        open = j;
        start = j + 1;
      }
      continue;
    }
    if (c === ")" && depth === 0) {
      const last = clean(text.slice(start, j));
      if (last) params.push(last);
      return { params, end: j, open };
    }
    if (c === "," && depth === 1) {
      params.push(clean(text.slice(start, j)));
      start = j + 1;
    }
  }
  return null;
}

function clean(s) {
  return s
    .split("\n")
    .map((l) => l.replace(/\/\/.*$/, ""))
    .join(" ")
    .replace(/\s+/g, " ")
    .trim();
}

// The text of a parameter's default (`about: str = ""` → `""`), or null.
function defaultOf(param) {
  for (const { j, c, depth } of scan(param, 0)) {
    if (c === "=" && depth === 0 && !"=!<>".includes(param[j - 1]) && param[j + 1] !== "=") return param.slice(j + 1).trim();
  }
  return null;
}

const nameOf = (param) => param.replace(/^var\s+/, "").split(/[\s:]/)[0];

// `signature` with the default values its declaration in `lines` (the
// source's lines; the declaration at line `line`, 1-based, or a little
// after it, past attributes) gives its parameters; as it was when the source
// doesn't declare the same function with the same parameters there.
export function withDefaults(signature, lines, line) {
  const m = /^(?:async\s+)?fun\s+([A-Za-z_][A-Za-z0-9_]*)/.exec(signature);
  if (!m) return signature;
  const sig = paramList(signature, m[0].length);
  if (!sig || !sig.params.length) return signature;
  const text = lines.slice(Math.max(0, line - 1), line + 40).join("\n");
  const at = new RegExp(`\\bfun\\s+${m[1]}\\b`).exec(text);
  if (!at) return signature;
  const src = paramList(text, at.index + at[0].length);
  if (!src || src.params.length !== sig.params.length) return signature;
  if (src.params.some((p, i) => nameOf(p) !== nameOf(sig.params[i]))) return signature;
  if (src.params.every((p) => defaultOf(p) === null)) return signature;
  const params = sig.params.map((p, i) => {
    const d = defaultOf(src.params[i]);
    return d !== null && defaultOf(p) === null ? `${p} = ${d}` : p;
  });
  return signature.slice(0, sig.open + 1) + params.join(", ") + signature.slice(sig.end);
}
