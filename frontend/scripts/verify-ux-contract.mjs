import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";

const app = await readFile(new URL("../src/App.tsx", import.meta.url), "utf8");
const api = await readFile(new URL("../src/api.ts", import.meta.url), "utf8");
const css = await readFile(new URL("../src/styles.css", import.meta.url), "utf8");

assert.match(app, /sectionFromLocation/);
assert.match(app, /history\.pushState/);
assert.match(app, /addEventListener\("popstate"/);
assert.match(app, /aria-current=\{section===n\.name\?"page":undefined\}/);
assert.match(app, /href="#main-content"/);
assert.match(app, /id="main-content"/);
assert.match(app, /role="alert"/);
assert.match(app, /role="status"/);
assert.match(api, /AbortController/);
assert.match(api, /externalSignal/);
assert.match(api, /REQUEST_TIMEOUT_MS/);
assert.match(api, /FormData/);
assert.match(api, /X-Request-ID/);
assert.match(api, /ApiError/);
assert.match(api, /VITE_API_BASE_URL/);
assert.match(css, /\.skip-link:focus/);
assert.match(css, /:focus-visible/);
assert.match(css, /prefers-reduced-motion/);

const navItems = [...app.matchAll(/\{name:"([^"]+)",icon:/g)].map((m) => m[1]);
assert.ok(navItems.length >= 15, "Expected the complete primary navigation set");
assert.equal(new Set(navItems).size, navItems.length, "Navigation labels must be unique");
console.log(`UX contract smoke checks passed (${navItems.length} navigation destinations).`);
