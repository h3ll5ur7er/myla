// content.mjs: the website's content from the wiki, the API reference and
// the exercises (MYLA-631, MYLA-632, MYLA-634, D208).
//
//   node scripts/content.mjs <api.json> <out dir>
//
// writes, below <out dir>:
//   site.json            the navigation: docs pages, reference modules, chapters
//   search.json          the search index
//   docs/<slug>.json     a language page: title, HTML, examples, contents
//   tutorial/<slug>.json a lesson of the tutorial, in the order of docs/Tutorial.md
//   reference/<m>.json   a module: its wiki page (if any) and its API
//   learn.json           the course (scripts/lib/learn.mjs)
//   pictures/<path>      the pictures of the docs' and the tutorial's pages

import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { convertPage, inlineDoc, plainText, slugify } from "./lib/markdown.mjs";
import { buildCourse } from "./lib/learn.mjs";
import { deadLinks, idsOf } from "./lib/links.mjs";
import { withDefaults } from "./lib/signature.mjs";

const HERE = path.dirname(fileURLToPath(import.meta.url));
export const REPO_ROOT = path.resolve(HERE, "../..");
const DOCS = path.join(REPO_ROOT, "docs");

// The modules whose methods every program has: the built-in types' methods.
export const IMPLICIT = ["str", "char", "int", "float", "list", "map", "option", "hash"];

// The reference's groups of modules, in their order; a module in none is
// in "More".
export const GROUPS = [
  ["Built-in types", IMPLICIT],
  ["Input, output and the system", ["io", "ioerror", "fs", "path", "glob", "process", "args", "signal", "term", "log", "time", "platform"]],
  ["Text and data formats", ["text", "fmt", "regex", "bytes", "encoding", "json", "toml", "yaml", "xml", "ini", "csv", "url", "uuid"]],
  ["Collections", ["iter", "set", "deque", "heap", "btree", "bitset", "graph", "grid", "unionfind", "cache"]],
  ["Numbers and maths", ["num", "math", "bigint", "random", "algebra", "vector", "matrix", "quaternion", "vector32", "matrix32", "quaternion32"]],
  ["Networking and concurrency", ["task", "net", "http"]],
  ["Compression, archives and digests", ["compress", "archive", "checksum", "digest"]],
  ["Testing and measuring", ["test", "bench"]],
];

// A module's name on the site, in its route (`/reference/json`) and in
// GROUPS: the last part of its path (`std.data.json`), which its wiki page
// has too and a program imports it as.
export function slugOf(name) {
  return name.slice(name.lastIndexOf(".") + 1);
}

// The modules of tools/doc's list by their names on the site; two of one
// name would share a page.
export function bySlug(modules) {
  const out = new Map();
  for (const m of modules) {
    const slug = slugOf(m.name);
    if (out.has(slug)) throw new Error(`${m.name} and ${out.get(slug).name} would both be /reference/${slug}`);
    out.set(slug, m);
  }
  return out;
}

function walk(dir) {
  const out = [];
  for (const e of fs.readdirSync(dir, { withFileTypes: true })) {
    const p = path.join(dir, e.name);
    if (e.isDirectory()) out.push(...walk(p));
    else if (e.name.endsWith(".md")) out.push(p);
  }
  return out;
}

// Every wiki page by path and title, and every task's file, for links.
function pageIndex() {
  const byPath = new Set();
  const byTitle = new Map();
  for (const f of walk(DOCS)) {
    const rel = path.relative(DOCS, f).replace(/\\/g, "/").replace(/\.md$/, "");
    byPath.add(rel);
    const title = rel.split("/").pop().replace(/-/g, " ").toLowerCase();
    if (!byTitle.has(title)) byTitle.set(title, rel);
    if (!byTitle.has(rel.split("/").pop().toLowerCase())) byTitle.set(rel.split("/").pop().toLowerCase(), rel);
  }
  const tasks = new Map();
  for (const f of walkAll(path.join(REPO_ROOT, "tasks"))) {
    const m = /(MYLA-\d+)\.md$/.exec(f);
    if (m) tasks.set(m[1], path.relative(REPO_ROOT, f).replace(/\\/g, "/"));
  }
  return { byPath, byTitle, tasks };
}

function walkAll(dir) {
  if (!fs.existsSync(dir)) return [];
  const out = [];
  for (const e of fs.readdirSync(dir, { withFileTypes: true })) {
    const p = path.join(dir, e.name);
    if (e.isDirectory()) out.push(...walkAll(p));
    else out.push(p);
  }
  return out;
}

function read(rel) {
  return fs.readFileSync(path.join(DOCS, rel), "utf8");
}

function writeJson(file, value) {
  fs.mkdirSync(path.dirname(file), { recursive: true });
  fs.writeFileSync(file, JSON.stringify(value));
}

// The language pages in the order Language.md's table of pages lists them.
function languageOrder() {
  const md = read("Language.md");
  const order = [];
  for (const m of md.matchAll(/\[\[Language\/([A-Za-z-]+)\]\]/g)) {
    if (m[1] !== "Standard-library" && !order.includes(m[1])) order.push(m[1]);
  }
  for (const f of fs.readdirSync(path.join(DOCS, "Language"))) {
    const name = f.replace(/\.md$/, "");
    if (f.endsWith(".md") && name !== "Standard-library" && !order.includes(name)) order.push(name);
  }
  return order;
}

// The tutorial's lessons in the order Tutorial.md lists them.
function lessonOrder() {
  return [...new Set([...read("Tutorial.md").matchAll(/\[\[Tutorial\/([A-Za-z-]+)\]\]/g)].map((m) => m[1]))];
}

// The one-line summaries of the modules by their names on the site, from the
// table of Standard-library.md (`md`).
export function moduleSummaries(md) {
  const out = new Map();
  for (const line of md.split("\n")) {
    const m = /^\| `(std\.[a-z0-9_.]+)` \| [^|]*\| (.*) \|\s*$/.exec(line);
    if (m) out.set(slugOf(m[1]), m[2]);
  }
  return out;
}

// A path tools/doc gives, from the repository's root: `lib/std/…`.
const inLibrary = (p) => p.replace(/^.*?(lib\/std\/)/, "$1");

// An API item for the page: its doc as HTML, its examples, an anchor.
// `source` is the module's file, which an item it passes on isn't in.
function apiItem(item, pages, ids, source, linesOf) {
  let id = slugify(item.kind === "impl" ? `impl ${item.trait_name || ""} ${item.target}` : `${item.kind} ${item.name}`);
  const n = ids.get(id) ?? 0;
  ids.set(id, n + 1);
  if (n) id = `${id}-${n}`;
  const file = item.path ? inLibrary(item.path) : source;
  const lines = linesOf(file);
  return {
    id,
    name: item.name,
    kind: item.kind,
    signature: withDefaults(item.signature, lines, item.line),
    doc: item.doc ? inlineDoc(item.doc, pages) : "",
    tests: item.tests,
    line: item.line,
    source: file,
    target: item.target,
    trait: item.trait_name,
    members: item.members.map((m) => ({
      name: m.name,
      kind: m.kind,
      signature: withDefaults(m.signature, lines, m.line),
      doc: m.doc ? inlineDoc(m.doc, pages) : "",
      tests: m.tests,
      line: m.line,
    })),
  };
}

// Where the site has a picture named in the page `file` (relative to it):
// copied from the wiki to <outDir>/pictures/. The address is relative to the
// site's base, which GitHub Pages' is not `/`.
export function picturesOf(file, outDir) {
  return (href) => {
    const rel = path.posix.join(path.posix.dirname(file), href);
    const to = path.join(outDir, "pictures", rel);
    fs.mkdirSync(path.dirname(to), { recursive: true });
    fs.copyFileSync(path.join(DOCS, rel), to);
    return `content/pictures/${rel}`;
  };
}

export function buildContent(apiPath, outDir) {
  const api = bySlug(JSON.parse(fs.readFileSync(apiPath, "utf8")));
  // the modules with a page: a link to another module's wiki page goes to GitHub
  const pages = { ...pageIndex(), modules: new Set(api.keys()) };
  const search = [];
  const site = { docs: [], tutorial: [], reference: [], groups: [], chapters: [] };
  // every route's ids and HTML, for the dead links
  const linked = new Map();
  const link = (route, html, ids = []) => {
    const page = linked.get(route) ?? { ids: new Set(), html: [] };
    for (const h of html) {
      page.html.push(h);
      for (const id of idsOf(h)) page.ids.add(id);
    }
    for (const id of ids) page.ids.add(id);
    linked.set(route, page);
  };

  // --- the language docs and the tutorial -------------------------------------------
  // a wiki page and the pages it lists, each linked to the one before and after it
  const series = (section, kind, index, names) => {
    const docPages = [{ file: `${index}.md`, slug: "" }, ...names.map((n) => ({ file: `${index}/${n}.md`, slug: n.toLowerCase() }))];
    const converted = docPages.map((p) => ({ ...p, page: convertPage(read(p.file), { ...pages, subpages: "", picture: picturesOf(p.file, outDir) }) }));
    converted.forEach((p, i) => {
      const prev = converted[i - 1];
      const next = converted[i + 1];
      const route = p.slug ? `/${section}/${p.slug}` : `/${section}`;
      writeJson(path.join(outDir, section, `${p.slug || "index"}.json`), {
        slug: p.slug,
        title: p.page.title,
        html: p.page.html,
        examples: p.page.examples,
        toc: p.page.toc,
        source: `docs/${p.file}`,
        prev: prev ? { title: prev.page.title, route: prev.slug ? `/${section}/${prev.slug}` : `/${section}` } : null,
        next: next ? { title: next.page.title, route: `/${section}/${next.slug}` } : null,
      });
      link(route, [p.page.html], p.page.toc.map((t) => t.id));
      site[section].push({ slug: p.slug, title: p.page.title, route, sections: p.page.toc.filter((t) => t.level === 2).length });
      search.push({ t: p.page.title, u: route, k: kind, d: plainText(p.page.html, 110) });
      for (const t of p.page.toc) search.push({ t: t.text, u: `${route}#${t.id}`, k: kind, d: p.page.title });
    });
  };
  series("docs", "Docs", "Language", languageOrder());
  series("tutorial", "Tutorial", "Tutorial", lessonOrder());

  // the quickstart's second half: the wiki's Getting-started page
  const gs = convertPage(read("Getting-started.md"), { ...pages, subpages: "" });
  writeJson(path.join(outDir, "quickstart.json"), { slug: "quickstart", title: gs.title, html: gs.html, examples: gs.examples, toc: gs.toc, source: "docs/Getting-started.md", prev: null, next: null });
  link("/quickstart", [gs.html], gs.toc.map((t) => t.id));
  search.push({ t: "Quickstart", u: "/quickstart", k: "Docs", d: plainText(gs.html, 110) });
  for (const t of gs.toc) search.push({ t: t.text, u: `/quickstart#${t.id}`, k: "Docs", d: "Quickstart" });

  // --- the reference -----------------------------------------------------------------
  const summaries = moduleSummaries(read("Language/Standard-library.md"));
  const wikiModules = new Map();
  for (const f of fs.readdirSync(path.join(DOCS, "Language/Standard-library"))) {
    if (f.endsWith(".md")) wikiModules.set(f.replace(/\.md$/, "").toLowerCase(), `Language/Standard-library/${f}`);
  }
  const texts = new Map();
  const linesOf = (file) => {
    if (!texts.has(file)) texts.set(file, fs.readFileSync(path.join(REPO_ROOT, file), "utf8").split("\n"));
    return texts.get(file);
  };
  const names = [...new Set([...api.keys()])].sort();
  for (const name of names) {
    const m = api.get(name);
    const wikiFile = wikiModules.get(name);
    const wiki = wikiFile ? convertPage(read(wikiFile), { ...pages, subpages: "" }) : null;
    const ids = new Map();
    const source = inLibrary(m.path);
    const items = m.items.map((it) => apiItem(it, pages, ids, source, linesOf));
    const route = `/reference/${name}`;
    writeJson(path.join(outDir, "reference", `${name}.json`), {
      name: m.name,
      slug: name,
      implicit: IMPLICIT.includes(name),
      summary: summaries.get(name) ? inlineDoc(summaries.get(name), pages) : "",
      moduleDoc: m.doc,
      wiki: wiki ? { title: wiki.title, html: wiki.html, examples: wiki.examples, toc: wiki.toc, source: `docs/${wikiFile}` } : null,
      items,
      source,
    });
    link(
      route,
      [summaries.get(name) ? inlineDoc(summaries.get(name), pages) : "", wiki?.html ?? "", ...items.flatMap((it) => [it.doc, ...it.members.map((mem) => mem.doc)])],
      ["api", "api-types", "api-functions", "api-constants", "api-impls", ...(wiki?.toc ?? []).map((t) => t.id), ...items.map((it) => it.id)],
    );
    const summary = summaries.get(name) ?? m.doc.split("\n")[0].replace(/^std\.[a-z0-9_.]+:\s*/, "");
    // what the module offers: its declarations and their members, an impl counting its methods only
    const count = items.reduce((n, it) => n + (it.kind === "impl" ? 0 : 1) + it.members.length, 0);
    site.reference.push({ name: m.name, slug: name, route, summary: plainText(inlineDoc(summary, pages), 140), items: count, implicit: IMPLICIT.includes(name) });
    search.push({ t: m.name, u: route, k: "Module", d: plainText(inlineDoc(summary, pages), 110) });
    for (const it of items) {
      if (it.kind === "impl") {
        for (const mem of it.members) search.push({ t: `${it.target}.${mem.name}`, u: `${route}#${it.id}`, k: "Method", d: `${m.name} · ${mem.signature}` });
      } else {
        search.push({ t: it.name, u: `${route}#${it.id}`, k: kindLabel(it.kind), d: `${m.name} · ${it.signature}` });
        for (const mem of it.members) {
          if (mem.kind === "method") search.push({ t: `${it.name}.${mem.name}`, u: `${route}#${it.id}`, k: "Method", d: `${m.name} · ${mem.signature}` });
        }
      }
    }
  }
  const placed = new Set();
  for (const [title, mods] of GROUPS) {
    const present = mods.filter((n) => api.has(n));
    present.forEach((n) => placed.add(n));
    site.groups.push({ title, modules: present });
  }
  const more = names.filter((n) => !placed.has(n));
  if (more.length) site.groups.push({ title: "More", modules: more });

  // the reference's front page and the builtins: Standard-library.md
  const lib = convertPage(read("Language/Standard-library.md"), { ...pages, subpages: "" });
  writeJson(path.join(outDir, "reference", "index.json"), { title: lib.title, html: lib.html, examples: lib.examples, toc: lib.toc, source: "docs/Language/Standard-library.md" });
  link("/reference", [lib.html], lib.toc.map((t) => t.id));
  link("/reference/builtins", [], [...idsOf(lib.html)]);
  search.push({ t: "Built-in functions", u: "/reference/builtins", k: "Reference", d: "print, format, assert, panic, the methods of the built-in types" });

  // --- the course --------------------------------------------------------------------
  const course = buildCourse(path.join(REPO_ROOT, "learn"), pages);
  writeJson(path.join(outDir, "learn.json"), course);
  for (const ch of course.chapters) {
    site.chapters.push({ id: ch.id, title: ch.title, emoji: ch.emoji, exercises: ch.exercises.length });
    search.push({ t: ch.title, u: `/learn/${ch.id}`, k: "Learn", d: ch.tagline });
    link(`/learn/${ch.id}`, [ch.intro]);
    for (const ex of ch.exercises) link(`/learn/${ch.id}/${ex.id}`, [ex.instructions, ...ex.hints]);
    for (const ex of ch.exercises) search.push({ t: ex.title, u: `/learn/${ch.id}/${ex.id}`, k: "Exercise", d: ch.title });
  }

  // --- the playground's examples: the repository's single-file examples --------------
  const exDir = path.join(REPO_ROOT, "examples");
  const examples = fs
    .readdirSync(exDir)
    .filter((f) => f.endsWith(".my"))
    .sort()
    .map((f) => {
      const source = fs.readFileSync(path.join(exDir, f), "utf8");
      const first = source.split("\n").find((l) => l.startsWith("//"));
      return { file: f, title: f.replace(/\.my$/, "").replace(/[_-]/g, " "), about: first ? first.replace(/^\/\/\s?/, "") : "", source };
    });
  writeJson(path.join(outDir, "playground.json"), examples);

  writeJson(path.join(outDir, "site.json"), site);
  writeJson(path.join(outDir, "search.json"), search);

  // --- no dead links (MYLA-799) -----------------------------------------------------------
  const dead = deadLinks(linked, { root: REPO_ROOT, routes: APP_ROUTES });
  if (dead.length) {
    throw new Error(`${dead.length} dead link${dead.length === 1 ? "" : "s"}:\n` + dead.map((d) => `  ${d.from}: ${d.href}`).join("\n"));
  }
  return { docs: site.docs.length, lessons: site.tutorial.length, modules: site.reference.length, chapters: course.chapters.length, exercises: course.chapters.reduce((s, c) => s + c.exercises.length, 0), search: search.length };
}

// The app's routes that no generated page stands for (src/app/app.routes.ts).
const APP_ROUTES = ["/", "/download", "/learn", "/learn/profile", "/playground"];

function kindLabel(k) {
  return { function: "Function", struct: "Struct", enum: "Enum", trait: "Trait", constant: "Constant", type: "Type" }[k] ?? "Item";
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const [apiPath, outDir] = process.argv.slice(2);
  if (!apiPath || !outDir) {
    console.error("usage: node scripts/content.mjs <api.json> <out dir>");
    process.exit(2);
  }
  const stats = buildContent(apiPath, outDir);
  console.log(`content: ${stats.docs} docs pages, ${stats.lessons} tutorial pages, ${stats.modules} modules, ${stats.chapters} chapters (${stats.exercises} exercises), ${stats.search} search entries`);
}

