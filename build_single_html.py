#!/usr/bin/env python3
"""Bundle dist/ into one self-contained HTML that runs from file://.

Strategy (verified by probes on file:// in Edge/Chromium):
  - classic Blob Worker: OK
  - module Blob Worker: blocked by opaque origin
  - dynamic import(blob:): OK
  - fetch(data:application/wasm;base64,...) + instantiateStreaming: OK
  - classic Worker fetching main-thread blob URL: blocked (opaque origin)

So we convert every worker to a classic script (strip ESM syntax &
import.meta.url), inline the 23MB WASM as a data URI inside the geometry
worker, and rewrite all worker / chunk URL expressions to Blob/data URLs.
"""
import base64
import glob
import json
import os
import re

ROOT = os.path.dirname(os.path.abspath(__file__))
DIST = os.path.join(ROOT, "dist")
OUT = os.path.join(ROOT, "parametric-single.html")


def read(p):
    with open(p, encoding="utf-8") as f:
        return f.read()


def find(glob_pat):
    matches = glob.glob(os.path.join(DIST, glob_pat))
    assert len(matches) == 1, (glob_pat, matches)
    return matches[0]


main_js_path = find("assets/index-*.js")
css_path = find("assets/index-*.css")
geom_worker_path = find("assets/worker-BOUUXaIK.js")
ws_chunk_path = find("assets/workspace-*.js")
wasm_path = find("assets/*.wasm")

# all worker files (the 5 workers created at runtime)
worker_names = [
    "worker-BOUUXaIK.js",   # geometry (OpenCascade)
    "opfs-writer-DFAc0Zhp.js",
    "worker-BflMr0eA.js",   # cam
    "post-worker-D7t21RZn.js",
    "worker-63b5z-Io.js",   # fea analysis (created from workspace chunk)
]
ws_name = os.path.basename(ws_chunk_path)
wasm_name = os.path.basename(wasm_path)

# ---- WASM as data URI ----
with open(wasm_path, "rb") as f:
    wasm_b64 = base64.b64encode(f.read()).decode("ascii")
wasm_data_uri = "data:application/wasm;base64," + wasm_b64
print("WASM base64 chars:", len(wasm_b64))


def strip_esm(code):
    """Turn a bundled ESM chunk into a classic script string."""
    # remove trailing `export{...};`
    idx = code.rfind("export{")
    if idx != -1 and code[idx:].strip().endswith(";"):
        # make sure nothing but the export statement follows
        tail = code[idx:]
        assert tail.count("export{") == 1 and tail.count("}") >= 1
        code = code[:idx]
    return code


# ---- Prepare each worker as classic code ----
worker_code = {}
wasm_var = "__WASM_DATA_URI__"
for name in worker_names:
    p = os.path.join(DIST, "assets", name)
    c = read(p)
    c = strip_esm(c)
    # replace every `new URL(`replicad_single-...wasm`,import.meta.url).href`
    # with a single shared variable (keeps the 30MB base64 only once)
    wasm_expr = "new URL(`" + wasm_name + "`,import.meta.url).href"
    n_wasm = c.count(wasm_expr)
    if n_wasm:
        c = c.replace(wasm_expr, wasm_var)
        c = "var " + wasm_var + "=" + json.dumps(wasm_data_uri) + ";" + c
    # Node-only external shim dynamic import -> inert data module
    c = re.sub(
        r"import\(`\./__vite-browser-external-[^`]+\.js`\)",
        'import("data:text/javascript,export default function(){return function(){}}")',
        c,
    )
    # remaining import.meta.url (Node branch locateFile base) -> harmless string
    c = c.replace("import.meta.url", '""')
    assert "import.meta" not in c, name
    worker_code[name] = c
    print("worker", name, "len", len(c), "wasm refs", n_wasm)

# ---- Prepare workspace chunk (kept as ESM for dynamic import) ----
ws_code = read(ws_chunk_path)
main_name = os.path.basename(main_js_path)
ws_code = re.sub(
    r"new Worker\(new URL\(new URL\(`(worker-[^`]+\.js)`,import\.meta\.url\)\.href,``\+import\.meta\.url\),\{type:`module`,name:`([^`]+)`\}\)",
    lambda m: 'new Worker(makeWorkerBlob(' + json.dumps(m.group(1)) + '),{name:' + json.dumps(m.group(2)) + '})',
    ws_code,
)
# its static import of the main chunk is rewritten at runtime to the main blob URL
assert ('from"./' + main_name + '"') in ws_code
ws_code = ws_code.replace('from"./' + main_name + '"', 'from"__MAIN_CHUNK_URL__"')
ws_code = ws_code.replace("import.meta.url", "location.href")
assert "import.meta" not in ws_code
print("workspace chunk len", len(ws_code))

# ---- Prepare main JS (kept as ESM so workspace can import its exports) ----
main_js = read(main_js_path)
# rewrite worker creation: classic Blob worker (drop type:'module')
worker_pat = re.compile(
    r"new Worker\(new URL\(new URL\(`(worker-[^`]+\.js|opfs-writer-[^`]+\.js|post-worker-[^`]+\.js)`,import\.meta\.url\)\.href,``\+import\.meta\.url\),\{type:`module`,name:`([^`]+)`\}\)"
)
def repl_worker(m):
    return "new Worker(makeWorkerBlob(" + json.dumps(m.group(1)) + "),{name:" + json.dumps(m.group(2)) + "})"
main_js, n_worker = worker_pat.subn(repl_worker, main_js)
assert n_worker == 4, ("expected 4 workers in main", n_worker)
# rewrite dynamic import of workspace chunk
main_js, n_dyn = re.subn(
    r"import\(`\./" + re.escape(ws_name) + r"`\)",
    "import(makeEsmBlob(" + json.dumps(ws_name) + "))",
    main_js,
)
assert n_dyn == 1, ("expected 1 dynamic import", n_dyn)
# On the offline single-file build, saving cannot use OPFS. Its "Download a copy"
# fallback should export STEP (.step) by default so the file opens directly in
# SolidWorks / Fusion / CATIA, rather than the app's own .parametric JSON.
# (The separate "Download Part File" command still offers .parametric.)
copy_pat = "label:`Download a copy`,run:()=>void this.exportAs(`part`)"
assert main_js.count(copy_pat) == 3, main_js.count(copy_pat)
main_js = main_js.replace(copy_pat, "label:`Download a copy`,run:()=>void this.exportAs(`step`)")
# preload helper's import.meta -> safe fallbacks
main_js = main_js.replace("import.meta.resolve", "undefined")
main_js = main_js.replace("import.meta.url", "location.href")
assert "import.meta" not in main_js
print("main js len", len(main_js), "workers rewritten", n_worker)

# ---- Inline CSS & favicon ----
css = read(css_path)
favicon_path = os.path.join(DIST, "favicon-32.png")
with open(favicon_path, "rb") as f:
    favicon_uri = "data:image/png;base64," + base64.b64encode(f.read()).decode("ascii")

# escape `</script>` inside JS strings
def safe_script(s):
    return s.replace("</script>", "<\\/script>").replace("</SCRIPT>", "<\\/SCRIPT>")

# ---- Mobile / touch enhancements (scoped to narrow + coarse-pointer screens) ----
MOBILE_CSS = """
@media (max-width:760px){
  :root{--titlebar-h:48px;--status-h:34px}
  html,body{overscroll-behavior:none;-webkit-tap-highlight-color:transparent}
  .titlebar{padding-top:env(safe-area-inset-top);gap:1px;padding-left:max(4px,env(safe-area-inset-left));padding-right:max(4px,env(safe-area-inset-right))}
  .titlebar .tb-brand{display:none}
  .titlebar .tb-center{gap:2px;justify-content:flex-start}
  .doc-title{font-size:13px;padding:2px 4px;letter-spacing:-0.01em}
  .titlebar button,.titlebar .tb-btn{min-width:32px;min-height:34px;padding:0 4px}
  /* denser ribbon: fit more commands per screen, fewer horizontal swipes */
  .cm-tools{min-height:52px;padding:3px 3px 1px}
  .tool{min-width:44px;max-width:58px;padding:4px 2px 2px;gap:2px}
  .tool .lbl{font-size:9.5px;line-height:1.1}
  .tool svg,.tool img{width:22px;height:22px}
  .cm-tabs .cm-tab{font-size:12px;padding:0 11px}
  /* start screen: show examples higher up with less scrolling */
  .start{padding:12px}
  .start-card{padding:14px;gap:12px;border-radius:12px}
  .start-card h1{font-size:18px}
  .start-actions{grid-template-columns:1fr;gap:8px}
  .start-action{min-height:62px;padding:10px 12px;gap:4px}
  .start-section{margin-top:2px}
  /* bigger tap targets on bottom status bar */
  .statusbar .cell.mobile-only{min-width:52px;justify-content:center}
  .statusbar button.cell{min-height:32px}
  /* gesture hint pill */
  #gesture-hint{position:fixed;left:50%;bottom:calc(var(--status-h) + 18px + env(safe-area-inset-bottom));
    transform:translateX(-50%);z-index:60;background:var(--tooltip-bg);color:var(--tooltip-text);
    font-size:12px;line-height:1.4;padding:8px 14px;border-radius:999px;white-space:nowrap;
    box-shadow:0 4px 16px #0003;opacity:0;pointer-events:none;transition:opacity .4s;
    font-family:var(--font);max-width:calc(100% - 24px);overflow:hidden;text-overflow:ellipsis}
  #gesture-hint.show{opacity:.94}
  /* left drawer handle area easier to grab */
  .leftpane .lp-tabs{padding-top:16px}
  .leftpane .lp-tabs:before{width:44px;height:5px;top:5px}
  /* PropertyManager (command / feature edit panel): fit content instead of
     forcing 52dvh of mostly-empty space over the 3D model on phones */
  .leftpane.open:has(.pm){height:auto;max-height:min(42dvh,360px)}
  .leftpane.open:has(.pm) .lp-body{flex:0 1 auto}
  .leftpane.open:has(.pm) .pm{min-height:0}
  /* keep the built-in collapse (peek) toggle working under the :has rule */
  .leftpane.open.peek{height:152px;max-height:152px}
  .leftpane.open.peek .lp-body{flex:1 1 0%}
  /* make the built-in collapse / close buttons obvious and thumb-friendly */
  .leftpane .lp-tabs .icon-btn.mobile-only{width:38px;height:38px;min-width:38px}
  .leftpane .lp-tabs .lp-peek{background:var(--accent-weak);color:var(--accent);
    border:1px solid var(--accent-border);border-radius:9px}
}
@media (pointer:coarse){
  .cm-tabs,.cm-tools{-webkit-overflow-scrolling:touch}
}
"""

GESTURE_HINT_JS = """
(function(){
  if(!window.matchMedia('(max-width:760px)').matches) return;
  if(sessionStorage.getItem('parametric:hintShown')) return;
  try{sessionStorage.setItem('parametric:hintShown','1');}catch(e){}
  var el=document.createElement('div');
  el.id='gesture-hint';
  el.textContent='One finger rotate · Two fingers pan / pinch zoom';
  document.body.appendChild(el);
  setTimeout(function(){el.classList.add('show');},1400);
  setTimeout(function(){el.classList.remove('show');},7000);
})();
"""

# On file:// / content:// the browser has no persistent origin storage (OPFS),
# so the app's save button raises "Could not save" with a "Download a copy"
# action (rewritten above to export STEP). Automatically take that action and
# show a friendly success toast, so saving becomes a one-tap STEP download that
# SolidWorks and other CAD tools can open directly.
OFFLINE_SAVE_JS = """
(function(){
  var done = new WeakSet();
  function successToast(host, name){
    var ok = document.createElement('div');
    ok.className = 'toast success';
    ok.setAttribute('role','status');
    var body = document.createElement('div');
    body.className = 'body';
    var t = document.createElement('div'); t.className='t'; t.textContent='Saved as STEP (.step)';
    var m = document.createElement('div'); m.className='m';
    m.textContent = (name ? name + '.step ' : 'Your STEP file ') +
      'was downloaded. SolidWorks and other CAD apps can open it directly.';
    body.append(t, m);
    var icon = document.createElement('span');
    icon.style.color = 'var(--success)';
    icon.textContent = '✓';
    var close = document.createElement('button');
    close.className='icon-btn';
    close.setAttribute('aria-label','Dismiss notification');
    close.textContent='×';
    close.onclick = function(){ ok.remove(); };
    ok.append(icon, body, close);
    host.append(ok);
    setTimeout(function(){ ok.remove(); }, 6000);
  }
  function handle(){
    var host = document.querySelector('.toasts');
    if(!host) return;
    host.querySelectorAll('.toast.error').forEach(function(toast){
      if(done.has(toast)) return;
      var title = toast.querySelector('.t');
      if(!title || title.textContent.trim() !== 'Could not save') return;
      var btn = Array.prototype.find.call(toast.querySelectorAll('.actions button'),
        function(b){ return /Download a copy/i.test(b.textContent); });
      if(!btn) return;
      done.add(toast);
      var docTitle = document.querySelector('.doc-title');
      var name = docTitle ? docTitle.textContent.trim().replace(/\\.[^.]+$/, '') : '';
      // click triggers exportAs('part') -> .parametric download, and removes the error toast
      btn.click();
      successToast(host, name);
    });
  }
  var obs = new MutationObserver(handle);
  function attach(){
    if(document.body){ obs.observe(document.body,{childList:true,subtree:true}); handle(); }
    else setTimeout(attach, 50);
  }
  attach();
})();
"""

workers_json = json.dumps(worker_code, ensure_ascii=False)
chunk_json = json.dumps({main_name: main_js, ws_name: ws_code}, ensure_ascii=False)

html = """<!doctype html>
<html lang="en">
<head>
<!--
Parametric - Phone / Single-File Edition (unofficial modified build)
Copyright (c) 2026 Parametric contributors
Derived from "Parametric" in HeyPuter/everything (https://github.com/heyputer/everything),
subdirectory src/parametric. Licensed under the GNU Affero General Public License,
version 3.0 only (AGPL-3.0-only); full text in LICENSE, attribution and modification
notes in NOTICE of the accompanying source repository.
Modifications: single-file HTML bundling, mobile/touch UI enhancements, and an offline
save fallback that exports STEP (.step) on file://. No TypeScript sources were altered.
Includes third-party components under their own licenses (see licenses/), notably the
OpenCascade geometry kernel (replicad-opencascadejs 1.1.0, LGPL-2.1-only) provided as a
separate, replaceable WebAssembly module (kernel/*.wasm).
-->
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no, viewport-fit=cover">
<title>Parametric — Single File</title>
<meta name="theme-color" content="#f7f8fa" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#1f2226" media="(prefers-color-scheme: dark)">
<meta name="color-scheme" content="light dark">
<link rel="icon" href="__FAVICON__" type="image/png" sizes="32x32">
<style>__CSS__ __MOBILE_CSS__</style>
<script>
window.__WORKERS__ = __WORKERS_JSON__;
window.__CHUNKS__ = __CHUNKS_JSON__;
window.__blobCache = Object.create(null);
function makeWorkerBlob(name){
  if(!window.__blobCache[name]){
    window.__blobCache[name] = URL.createObjectURL(new Blob([window.__WORKERS__[name]],{type:'text/javascript'}));
  }
  return window.__blobCache[name];
}
function makeEsmBlob(name){
  var k = 'esm:'+name;
  if(!window.__blobCache[k]){
    var src = window.__CHUNKS__[name];
    if(name !== '__MAIN_NAME__'){
      src = src.replace('"__MAIN_CHUNK_URL__"', JSON.stringify(makeEsmBlob('__MAIN_NAME__')));
    }
    window.__blobCache[k] = URL.createObjectURL(new Blob([src],{type:'text/javascript'}));
  }
  return window.__blobCache[k];
}
(function(){
  var root=document.documentElement,t='system';
  try{t=localStorage.getItem('parametric:theme')||'system';}catch(e){}
  var dark=t==='dark'||(t==='system'&&window.matchMedia&&matchMedia('(prefers-color-scheme: dark)').matches);
  root.dataset.theme=t;
  root.dataset.themeResolved=dark?'dark':'light';
})();
</script>
</head>
<body>
<a class="skip-link" href="#main">Skip to the graphics area</a>
<div id="app" aria-busy="true"></div>
<div id="live-region" class="sr-only" aria-live="polite" aria-atomic="true"></div>
<noscript>Parametric needs JavaScript to run.</noscript>
<script>__GESTURE_HINT_JS__</script>
<script>__OFFLINE_SAVE_JS__</script>
<script type="module">import(makeEsmBlob('__MAIN_NAME__'));</script>
</body>
</html>
"""
html = (html
    .replace("__FAVICON__", favicon_uri)
    .replace("__CSS__", css)
    .replace("__MOBILE_CSS__", MOBILE_CSS)
    .replace("__GESTURE_HINT_JS__", GESTURE_HINT_JS)
    .replace("__OFFLINE_SAVE_JS__", OFFLINE_SAVE_JS)
    .replace("__WORKERS_JSON__", safe_script(workers_json))
    .replace("__CHUNKS_JSON__", safe_script(chunk_json))
    .replace("__MAIN_NAME__", main_name))

with open(OUT, "w", encoding="utf-8") as f:
    f.write(html)
print("WROTE", OUT, round(os.path.getsize(OUT) / 1048576, 2), "MB")
