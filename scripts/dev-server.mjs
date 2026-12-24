#!/usr/bin/env node
// Local server that behaves like the Cloudflare Pages deployment:
// clean URLs (/work → work.html), _redirects, 404.html for missing pages, and
// the Medici helper at /__medici__ running the same function that's deployed.
// It also has two tools for the library that only exist here: /pick to say
// which books I've read and like best, and /__covers__ to pick their covers.
//
//   node scripts/dev-server.mjs            # http://localhost:4173
//   PORT=5000 node scripts/dev-server.mjs

import http from "node:http";
import fs from "node:fs";
import path from "node:path";
import { execFile } from "node:child_process";
import { fileURLToPath, pathToFileURL } from "node:url";

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const PORT = Number(process.env.PORT) || 4173;

const { onRequest: medici } = await import(pathToFileURL(path.join(ROOT, "functions/__medici__/[path].js")).href);

const REDIRECTS = fs.readFileSync(path.join(ROOT, "_redirects"), "utf8").trim().split("\n").map((line) => line.split(/\s+/));

const TYPES = {
  ".html": "text/html; charset=utf-8",
  ".css": "text/css; charset=utf-8",
  ".js": "text/javascript; charset=utf-8",
  ".mjs": "text/javascript; charset=utf-8",
  ".json": "application/json; charset=utf-8",
  ".svg": "image/svg+xml",
  ".png": "image/png",
  ".jpg": "image/jpeg",
  ".ico": "image/x-icon",
};

function sendFile(res, status, file) {
  fs.readFile(file, (error, data) => {
    if (error) {
      res.writeHead(404, { "content-type": "text/plain" });
      res.end("Not found");
      return;
    }
    res.writeHead(status, { "content-type": TYPES[path.extname(file)] || "application/octet-stream", "cache-control": "no-store" });
    res.end(data);
  });
}

async function serveMedici(req, res) {
  const url = new URL(req.url, `http://${req.headers.host}`);
  const headers = new Headers();
  for (const [key, value] of Object.entries(req.headers)) {
    if (typeof value === "string") headers.set(key, value);
  }
  try {
    const response = await medici({ request: new Request(url, { method: req.method, headers }) });
    const body = Buffer.from(await response.arrayBuffer());
    const out = Object.fromEntries(response.headers);
    // Node's fetch has already decompressed the body.
    delete out["content-encoding"];
    out["content-length"] = String(body.length);
    res.writeHead(response.status, out);
    res.end(body);
  } catch (error) {
    res.writeHead(502, { "content-type": "text/plain" });
    res.end(String(error && error.message || error));
  }
}

// Only a page from this server may save.
const fromHere = (req) => /^(localhost|127\.0\.0\.1|\[::1\])(:\d+)?$/.test(req.headers.host || "") &&
  req.method === "POST" && req.headers.origin === `http://${req.headers.host}`;

// The books I've read and my favourites, by slug. /library is then built again.
async function saveBooks(req, res) {
  const answer = (status) => { res.writeHead(status, { "content-type": "application/json; charset=utf-8" }); res.end("{}"); };
  if (!fromHere(req)) return answer(403);
  try {
    let raw = "";
    for await (const chunk of req) if ((raw += chunk).length > 1000000) return answer(413);
    const { read, favourites } = JSON.parse(raw);
    const slugs = (list) => Array.isArray(list) && list.every((s) => /^[\w-]+$/.test(s));
    if (!slugs(read) || !slugs(favourites)) return answer(400);
    fs.writeFileSync(path.join(ROOT, "data/library.json"), JSON.stringify({ read, favourites }, null, 1) + "\n");
    execFile("python3", [path.join(ROOT, "scripts/build_site.py")], (error, _out, says) => {
      if (error) console.error(says);
      answer(error ? 500 : 200);
    });
  } catch {
    answer(400);
  }
}

// The picker sends an engraved cover in three sizes; they're saved for /library,
// which shows them once build_site.py has run.
// Your own images are kept in downloads/covers, which git ignores, so they can
// be engraved again.
async function saveCover(req, res) {
  const answer = (status, body) => {
    res.writeHead(status, { "content-type": "application/json; charset=utf-8" });
    res.end(JSON.stringify(body));
  };
  if (!fromHere(req)) return answer(403, {});
  try {
    let raw = "";
    for await (const chunk of req) if ((raw += chunk).length > 20000000) return answer(413, {});
    const { slug, id, big, medium, small, original } = JSON.parse(raw);
    const books = JSON.parse(fs.readFileSync(path.join(ROOT, "data/cover-options.json"), "utf8"));
    if (!Object.hasOwn(books, slug) || !/^[\w-]+$/.test(String(id))) return answer(400, {});
    const png = (url) => Buffer.from(/^data:image\/png;base64,([\w+/=]+)$/.exec(url)[1], "base64");
    const art = [png(big), png(medium), png(small)];
    const folder = path.join(ROOT, "public/covers"), list = path.join(ROOT, "data/covers.json");
    fs.mkdirSync(folder, { recursive: true });
    fs.writeFileSync(path.join(folder, `${slug}.png`), art[0]);
    fs.writeFileSync(path.join(folder, `${slug}-medium.png`), art[1]);
    fs.writeFileSync(path.join(folder, `${slug}-small.png`), art[2]);
    if (original) {
      const kept = path.join(ROOT, "downloads/covers");
      fs.mkdirSync(kept, { recursive: true });
      fs.writeFileSync(path.join(kept, `${slug}.png`), png(original));
    }
    const picks = fs.existsSync(list) ? JSON.parse(fs.readFileSync(list, "utf8")) : {};
    picks[slug] = id;
    fs.writeFileSync(list, JSON.stringify(picks, null, 1) + "\n");
    answer(200, picks);
  } catch {
    answer(400, {});
  }
}

http.createServer((req, res) => {
  let pathname = decodeURIComponent(new URL(req.url, "http://localhost").pathname);

  if (pathname === "/__medici__" || pathname.startsWith("/__medici__/")) {
    serveMedici(req, res);
    return;
  }

  if (pathname === "/pick") return sendFile(res, 200, path.join(ROOT, "scripts/book-picker.html"));
  if (pathname === "/pick/save") return void saveBooks(req, res);
  if (pathname === "/__covers__") return sendFile(res, 200, path.join(ROOT, "scripts/cover-picker.html"));
  if (pathname === "/__covers__/save") return void saveCover(req, res);

  const moved = REDIRECTS.find(([from]) => from === pathname);
  if (moved) {
    res.writeHead(Number(moved[2]) || 302, { location: moved[1] });
    res.end();
    return;
  }

  if (pathname.endsWith("/")) pathname += "index.html";
  const file = path.join(ROOT, path.normalize(pathname));
  if (!file.startsWith(ROOT)) {
    res.writeHead(403);
    res.end();
    return;
  }

  const candidates = path.extname(file) ? [file] : [file, file + ".html"];
  const hit = candidates.find((f) => fs.existsSync(f) && fs.statSync(f).isFile());
  if (hit) sendFile(res, 200, hit);
  else sendFile(res, 404, path.join(ROOT, "404.html"));
}).listen(PORT, () => {
  console.log(`http://localhost:${PORT}`);
});
