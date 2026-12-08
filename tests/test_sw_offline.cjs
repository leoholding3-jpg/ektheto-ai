const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");

const handlers = new Map();
const stores = new Map();
let online = true;
const origin = "https://ektheto.example";

function cacheKey(input) {
  const url = typeof input === "string" ? new URL(input, origin) : new URL(input.url);
  return `${url.origin}${url.pathname}${url.search}`;
}

const caches = {
  async open(name) {
    if (!stores.has(name)) stores.set(name, new Map());
    const store = stores.get(name);
    return {
      async add(request) {
        const response = await fetchImpl(request);
        if (!response.ok) throw new Error("precache failed");
        store.set(cacheKey(request), response.clone());
      },
      async put(request, response) { store.set(cacheKey(request), response.clone()); },
    };
  },
  async keys() { return [...stores.keys()]; },
  async delete(name) { return stores.delete(name); },
  async match(request) {
    for (const store of stores.values()) {
      const response = store.get(cacheKey(request));
      if (response) return response.clone();
    }
    return undefined;
  },
};

async function fetchImpl(input) {
  if (!online) throw new TypeError("network unavailable");
  return new Response(`online:${cacheKey(input)}`, { status: 200 });
}

function RequestMock(input, options = {}) {
  this.url = new URL(input, origin).href;
  this.mode = options.mode || "cors";
  this.method = options.method || "GET";
}

const self = {
  location: { origin },
  clients: { claim: async () => {} },
  skipWaiting: async () => {},
  addEventListener(type, callback) { handlers.set(type, callback); },
};
const workerSource = fs.readFileSync("frontend/sw.js", "utf8");
const appSource = fs.readFileSync("frontend/app.js", "utf8");
const entryHandler = appSource.match(/document\.querySelector\("\[data-onboarding='1'\]"\)\.addEventListener\("click", \(\) => \{([\s\S]*?)\n\}\);/);
assert.ok(entryHandler, "entry button should have an onboarding handler");
assert.match(entryHandler[1], /showSlide\(0\)/, "entry button should start the first tutorial slide");
assert.doesNotMatch(entryHandler[1], /showApp\(/, "entry button must not skip directly to the app");
assert.match(appSource, /ektheto-interactive-tutorial-deepfake-v8/,
  "the restored interactive tutorial should not inherit the old completed marker");
for (const [name, heading] of [["Audio", "Verificar áudio"], ["Video", "Verificar vídeo"]]) {
  const renderer = appSource.match(new RegExp(`function render${name}Analysis\\(\\) \\{([\\s\\S]*?)\\n\\}`));
  assert.ok(renderer, `${name.toLowerCase()} status card should be rendered`);
  assert.match(renderer[1], /Atualmente indisponível, abrirá brevemente\./);
  assert.doesNotMatch(renderer[1], /<form|type="file"|consent/,
    `${name.toLowerCase()} card must not offer uploads or consent to send unavailable media`);
  assert.ok(renderer[1].includes(heading), `${name.toLowerCase()} card should have a clear heading`);
}
assert.doesNotMatch(appSource, /bindAudioPreview\(\);\s*bindVideoAnalysis\(\);/,
  "unavailable audio/video analysis must not be bound in the UI");
const shellSource = workerSource.match(/const APP_SHELL = \[([\s\S]*?)\];/)[1];
for (const [, asset] of shellSource.matchAll(/"([^\"]+)"/g)) {
  const relative = asset === "/" ? "index.html" : asset.slice(1);
  assert.ok(fs.existsSync(`frontend/${relative}`), `app shell asset ${asset} must exist`);
}

vm.runInNewContext(workerSource, {
  self, caches, fetch: fetchImpl, URL, Request: RequestMock, Response, Promise,
});

async function dispatchFetch(request) {
  let responsePromise;
  handlers.get("fetch")({ request, respondWith(promise) { responsePromise = promise; } });
  return responsePromise;
}

(async () => {
  let installPromise;
  handlers.get("install")({ waitUntil(promise) { installPromise = promise; } });
  await installPromise;

  online = false;
  const page = await dispatchFetch({ method: "GET", url: `${origin}/`, mode: "navigate" });
  assert.equal(page.status, 200, "cached app navigation should work offline");
  assert.match(await page.text(), /online:/);

  const script = await dispatchFetch({ method: "GET", url: `${origin}/app.js`, mode: "same-origin" });
  assert.equal(script.status, 200, "cached application JS should work offline");
  assert.match(await script.text(), /online:/);

  const config = await dispatchFetch({ method: "GET", url: `${origin}/config.js`, mode: "same-origin" });
  assert.equal(config.status, 200, "cached API config or safe fallback should load offline");

  let apiHandled = false;
  handlers.get("fetch")({
    request: { method: "POST", url: `${origin}/api/analyze-audio`, mode: "cors" },
    respondWith() { apiHandled = true; },
  });
  assert.equal(apiHandled, false, "analysis API requests must not be cached or faked offline");
  process.stdout.write("service worker offline and media availability checks passed\n");
})().catch((error) => {
  process.stderr.write(`${error.stack || error}\n`);
  process.exitCode = 1;
});
