// Print a Paged.js HTML file to PDF with headless Chrome, waiting until Paged.js has finished.
// node course/tools/print_pdf.mjs <chrome.exe> <in.html> <out.pdf>
// Uses the Chrome DevTools Protocol directly (Node 22+ has a global WebSocket); no npm packages.
import { spawn } from "node:child_process";
import { mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";
import { pathToFileURL } from "node:url";

const [chrome, input, output] = process.argv.slice(2);
if (!output) { console.error("usage: print_pdf.mjs <chrome> <in.html> <out.pdf>"); process.exit(2); }

const port = 9300 + Math.floor(Math.random() * 600);
const profile = mkdtempSync(join(tmpdir(), "book-chrome-"));
const proc = spawn(chrome, ["--headless=new", "--disable-gpu", `--remote-debugging-port=${port}`,
  `--user-data-dir=${profile}`, "--no-first-run", "about:blank"], { stdio: "ignore" });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function json(path, method = "GET") {
  for (let i = 0; i < 100; i++) {
    try { return await (await fetch(`http://127.0.0.1:${port}${path}`, { method })).json(); }
    catch { await sleep(100); }
  }
  throw new Error("Chrome did not start");
}

try {
  const target = await json("/json/new?about:blank", "PUT");
  const ws = new WebSocket(target.webSocketDebuggerUrl);
  await new Promise((r, j) => { ws.onopen = r; ws.onerror = j; });
  let id = 0;
  const waiting = new Map();
  const pageErrors = [];
  ws.onmessage = (m) => {
    const msg = JSON.parse(m.data);
    if (msg.method === "Runtime.exceptionThrown") {
      const d = msg.params.exceptionDetails;
      pageErrors.push(`${d.exception?.description || d.text} (line ${d.lineNumber})`);
    }
    if (msg.id && waiting.has(msg.id)) { waiting.get(msg.id)(msg); waiting.delete(msg.id); }
  };
  const send = (method, params = {}) => new Promise((r) => {
    const n = ++id; waiting.set(n, r); ws.send(JSON.stringify({ id: n, method, params }));
  });

  await send("Page.enable");
  await send("Runtime.enable");
  await send("Page.navigate", { url: pathToFileURL(resolve(input)).href });
  const started = Date.now();
  for (;;) {
    const res = await send("Runtime.evaluate", { expression: "window.__pagedDone === true", returnByValue: true });
    if (res.result?.result?.value) break;
    if (pageErrors.length && Date.now() - started > 5000) throw new Error(["page errors:", ...pageErrors].join(" | "));
    if (Date.now() - started > 120000) throw new Error("Paged.js did not finish within 120 s");
    await sleep(250);
  }
  const pdf = await send("Page.printToPDF", { preferCSSPageSize: true, printBackground: true });
  if (!pdf.result) throw new Error(JSON.stringify(pdf.error));
  writeFileSync(output, Buffer.from(pdf.result.data, "base64"));
  const pages = await send("Runtime.evaluate", { expression: "document.querySelectorAll('.pagedjs_page').length", returnByValue: true });
  console.log(`${pages.result.result.value} pages -> ${output}`);
  ws.close();
} finally {
  proc.kill();
  await sleep(300);
  try { rmSync(profile, { recursive: true, force: true }); } catch {}
}
