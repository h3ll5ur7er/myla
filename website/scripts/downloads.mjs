// downloads.mjs: the tools of a master build in the deployed site
// (MYLA-635): the CI's tarballs, the Windows tools as a zip (MYLA-739) and
// the VS Code extension, under stable names in <site>/downloads, with
// manifest.json for the download page.
//
//   node scripts/downloads.mjs <artifacts dir> <site>/downloads <commit>
//
// <artifacts dir> is what actions/download-artifact unpacks: a directory per
// artifact. The Linux ones hold a tarball each; the windows job's
// (`myla-x86_64-windows-<sha>`) holds myla.exe and myla-lsp.exe, as an
// artifact can't hold a zip without zipping it again; they are zipped here.

import fs from "node:fs";
import path from "node:path";
import crypto from "node:crypto";
import zlib from "node:zlib";
import { fileURLToPath } from "node:url";

function walk(dir) {
  return fs.readdirSync(dir, { withFileTypes: true }).flatMap((e) => (e.isDirectory() ? walk(path.join(dir, e.name)) : [path.join(dir, e.name)]));
}

// A file's platform, by its name or its artifact's (its directory's).
function platformOf(file) {
  const name = path.basename(file);
  const dir = path.basename(path.dirname(file));
  if (name.includes("x86_64-linux")) return "x86_64-linux";
  if (name.includes("aarch64-linux")) return "aarch64-linux";
  if (name.endsWith(".vsix")) return "vscode";
  if (name.endsWith(".exe") && (dir.includes("x86_64-windows") || name.includes("x86_64-windows"))) return "x86_64-windows";
  return null;
}

// A zip of `files` ({name, bytes}), deflated, without directories.
export function zip(files) {
  const parts = [];
  const central = [];
  let offset = 0;
  const date = dosTime(new Date());
  for (const { name, bytes } of files) {
    const n = Buffer.from(name, "utf8");
    const data = zlib.deflateRawSync(bytes, { level: 9 });
    const crc = zlib.crc32(bytes);
    const local = Buffer.alloc(30);
    local.writeUInt32LE(0x04034b50, 0);
    local.writeUInt16LE(20, 4); // version needed: 2.0
    local.writeUInt16LE(0x0800, 6); // the name is UTF-8
    local.writeUInt16LE(8, 8); // deflate
    local.writeUInt16LE(date.time, 10);
    local.writeUInt16LE(date.date, 12);
    local.writeUInt32LE(crc, 14);
    local.writeUInt32LE(data.length, 18);
    local.writeUInt32LE(bytes.length, 22);
    local.writeUInt16LE(n.length, 26);
    const entry = Buffer.alloc(46);
    entry.writeUInt32LE(0x02014b50, 0);
    entry.writeUInt16LE(20, 4); // made by: 2.0
    entry.writeUInt16LE(20, 6);
    entry.writeUInt16LE(0x0800, 8);
    entry.writeUInt16LE(8, 10);
    entry.writeUInt16LE(date.time, 12);
    entry.writeUInt16LE(date.date, 14);
    entry.writeUInt32LE(crc, 16);
    entry.writeUInt32LE(data.length, 20);
    entry.writeUInt32LE(bytes.length, 24);
    entry.writeUInt16LE(n.length, 28);
    entry.writeUInt32LE(offset, 42);
    parts.push(local, n, data);
    central.push(entry, n);
    offset += local.length + n.length + data.length;
  }
  const dir = Buffer.concat(central);
  const end = Buffer.alloc(22);
  end.writeUInt32LE(0x06054b50, 0);
  end.writeUInt16LE(files.length, 8);
  end.writeUInt16LE(files.length, 10);
  end.writeUInt32LE(dir.length, 12);
  end.writeUInt32LE(offset, 16);
  return Buffer.concat([...parts, dir, end]);
}

function dosTime(d) {
  return {
    time: (d.getUTCHours() << 11) | (d.getUTCMinutes() << 5) | (d.getUTCSeconds() >> 1),
    date: ((d.getUTCFullYear() - 1980) << 9) | ((d.getUTCMonth() + 1) << 5) | d.getUTCDate(),
  };
}

// The downloads of the artifacts in `from`, written to `to` with their
// manifest, which it returns.
export function publish(from, to, commit) {
  fs.mkdirSync(to, { recursive: true });
  const files = [];
  const add = (name, platform, bytes) => {
    fs.writeFileSync(path.join(to, name), bytes);
    files.push({ name, platform, size: bytes.length, sha256: crypto.createHash("sha256").update(bytes).digest("hex") });
  };
  const windows = [];
  for (const f of fs.existsSync(from) ? walk(from).sort() : []) {
    const platform = platformOf(f);
    if (platform === "x86_64-windows") windows.push({ name: path.basename(f), bytes: fs.readFileSync(f) });
    else if (platform === "vscode") add("myla-vscode.vsix", platform, fs.readFileSync(f));
    else if (platform) add(`myla-${platform}.tar.gz`, platform, fs.readFileSync(f));
  }
  if (windows.length) add("myla-x86_64-windows.zip", "x86_64-windows", zip(windows));
  const manifest = { commit, date: new Date().toISOString().slice(0, 10), files };
  fs.writeFileSync(path.join(to, "manifest.json"), JSON.stringify(manifest, null, 2));
  return manifest;
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const [from, to, commit] = process.argv.slice(2);
  if (!from || !to || !commit) {
    console.error("usage: node scripts/downloads.mjs <artifacts dir> <downloads dir> <commit>");
    process.exit(2);
  }
  const manifest = publish(from, to, commit);
  console.log(`downloads: ${manifest.files.map((f) => f.name).join(", ") || "none"}`);
}
