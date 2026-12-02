// links.mjs: the site's dead links, found at build time (MYLA-799).
//
// Every link in the generated HTML (the docs, the reference, the course) to
// one of the site's routes must name a page the site has, and an anchor on
// it that the page has; a link to a file of the repository on GitHub must
// name a file or directory that exists. Links to other sites aren't checked
// (the build runs without the network).

import fs from "node:fs";
import path from "node:path";
import { BLOB, REPO } from "./markdown.mjs";

const TREE = `${REPO}/tree/master`;

// The href of every <a> in `html`, in order.
export function hrefsOf(html) {
  return [...html.matchAll(/<a\s[^>]*?href="([^"]*)"/g)].map((m) => decodeEntities(m[1]));
}

// The ids in `html`.
export function idsOf(html) {
  return new Set([...html.matchAll(/\sid="([^"]*)"/g)].map((m) => decodeEntities(m[1])));
}

function decodeEntities(s) {
  return s.replace(/&quot;/g, '"').replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&#39;/g, "'").replace(/&amp;/g, "&");
}

// The dead links of `pages` (a route to the ids its page has, an empty set
// when they aren't known, and its HTML), as {from, href}. `routes` are the
// app's other routes (the course's, the playground), which have no ids
// here; `root` is the repository's checkout.
export function deadLinks(pages, { root, routes = [] }) {
  const known = new Set([...pages.keys(), ...routes]);
  const exists = new Map();
  const fileExists = (rel) => {
    if (!exists.has(rel)) exists.set(rel, fs.existsSync(path.join(root, rel)));
    return exists.get(rel);
  };
  const dead = [];
  for (const [from, page] of pages) {
    for (const html of page.html) {
      for (const href of hrefsOf(html)) {
        if (!alive(href, from)) dead.push({ from, href });
      }
    }
  }
  return dead;

  function alive(href, from) {
    if (href.startsWith("#")) return anchored(from, href.slice(1));
    if (href.startsWith("/")) {
      const [route, hash] = split(href);
      if (!known.has(route)) return false;
      return hash === null || anchored(route, hash);
    }
    for (const prefix of [`${BLOB}/`, `${TREE}/`]) {
      if (href.startsWith(prefix)) {
        const [rel] = split(href.slice(prefix.length));
        return fileExists(decodeURIComponent(rel));
      }
    }
    return true;
  }

  function anchored(route, id) {
    const ids = pages.get(route)?.ids;
    return !ids || ids.size === 0 || ids.has(decodeURIComponent(id));
  }
}

function split(href) {
  const i = href.indexOf("#");
  return i < 0 ? [href, null] : [href.slice(0, i), href.slice(i + 1)];
}
