/** Render the canonical study guide as an offline, searchable HTML document.
 *
 * The isolated build dependencies live in ignored artifacts, never in the app's
 * production dependency tree. Diagrams are rendered in a headless browser, saved
 * as SVG and embedded into the final document. The final reader loads no CDN or
 * Mermaid runtime. Its diagram manifest preserves chapter/source associations.
 *
 * Setup: npm install --prefix artifacts/system-guide-renderer --save-exact
 *   --ignore-scripts --no-audit --no-fund mermaid@12.4.0 marked@18.4.0
 * Run from repository root: node tools/render_system_guide.mjs
 * Requires the frontend's locked Playwright dev dependency and installed browser.
 */
import { createHash } from 'node:crypto';
import { createServer } from 'node:http';
import { createRequire } from 'node:module';
import { readFile, writeFile, mkdir } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const dependencies = path.join(root, 'artifacts/system-guide-renderer');
const output = path.join(root, 'artifacts/system-guide');
const sourcePath = path.join(root, 'docs/SYSTEM_GUIDE.md');
const source = await readFile(sourcePath, 'utf8');
const { marked } = await import(pathToFileURL(path.join(dependencies, 'node_modules/marked/lib/marked.esm.js')));
const require = createRequire(path.join(root, 'frontend/package.json'));
const { chromium } = require('@playwright/test');
await mkdir(path.join(output, 'diagrams'), { recursive: true });

function escape(value) {
  return value.replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;').replaceAll('"', '&quot;');
}

const chapters = [...source.matchAll(/<a id="([^"]+)"><\/a>\s*\n## ([^\n]+)/g)]
  .map(match => ({ id: match[1], title: match[2], offset: match.index }));
const diagrams = [...source.matchAll(/```mermaid\r?\n([\s\S]*?)```/g)].map((match, index) => ({
  id: `diagram-${String(index + 1).padStart(2, '0')}`,
  chapter: chapters.filter(chapter => chapter.offset < match.index).at(-1)?.title || 'Overview',
  source: match[1].trim(),
}));

// Wrap long rectangular flowchart labels without changing their wording. Each
// exported manifest retains the untouched canonical source for editable redraws.
function layoutSource(value) {
  if (!value.startsWith('flowchart')) return value;
  return value.replace(/\[([^\]\n]+)\]/g, (original, label) => {
    if (label.length <= 30 || /^[({"]/.test(label)) return original;
    const lines = [''];
    for (const word of label.split(' ')) {
      if (lines.at(-1).length && lines.at(-1).length + word.length + 1 > 30) lines.push('');
      lines[lines.length - 1] += (lines.at(-1).length ? ' ' : '') + word;
    }
    return `["${lines.join('<br/>').replaceAll('"', '&quot;')}"]`;
  });
}

const mime = { '.mjs': 'text/javascript', '.js': 'text/javascript', '.json': 'application/json' };
const server = createServer(async (request, response) => {
  try {
    const url = new URL(request.url, 'http://127.0.0.1');
    if (url.pathname === '/') {
      response.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8' });
      response.end('<!doctype html><html><head><meta charset="utf-8"></head><body><div id="render"></div></body></html>');
      return;
    }
    const dist = path.join(dependencies, 'node_modules/mermaid/dist');
    const requested = path.resolve(dist, '.' + decodeURIComponent(url.pathname));
    if (!requested.startsWith(dist + path.sep)) throw new Error('Invalid asset path');
    const bytes = await readFile(requested);
    response.writeHead(200, { 'Content-Type': mime[path.extname(requested)] || 'application/octet-stream' });
    response.end(bytes);
  } catch {
    response.writeHead(404);
    response.end('Not found');
  }
});
await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
let browser;
try {
  browser = await chromium.launch({ headless: true, ...(process.platform === 'win32' ? { channel: 'msedge' } : {}) });
  const page = await browser.newPage({ viewport: { width: 1440, height: 1000 } });
  await page.goto(`http://127.0.0.1:${server.address().port}/`);
  await page.evaluate(async () => {
    const { default: mermaid } = await import('/mermaid.esm.min.mjs');
    mermaid.initialize({
      startOnLoad: false, securityLevel: 'strict', theme: 'base', look: 'classic', htmlLabels: false,
      fontFamily: 'Segoe UI, Arial, sans-serif',
      themeVariables: {
        fontFamily: 'Segoe UI, Arial, sans-serif', fontSize: '18px',
        primaryColor: '#edf0eb', primaryTextColor: '#222624', primaryBorderColor: '#768077',
        lineColor: '#586762', secondaryColor: '#f7f7f4', tertiaryColor: '#e3e8e1',
        clusterBkg: '#f7f7f4', clusterBorder: '#9ca59b', edgeLabelBackground: '#ffffff',
        actorBkg: '#edf0eb', actorTextColor: '#222624', actorBorder: '#768077',
        signalColor: '#586762', signalTextColor: '#222624', noteBkgColor: '#f2f0e7',
      },
      flowchart: { curve: 'linear', nodeSpacing: 35, rankSpacing: 50, wrappingWidth: 240 },
      er: { minEntityWidth: 180, minEntityHeight: 70, entityPadding: 18 },
      sequence: { useMaxWidth: true, wrap: true, actorMargin: 40, messageMargin: 28 },
    });
    window.guideMermaid = mermaid;
  });
  for (const diagram of diagrams) {
    const svg = await page.evaluate(async ({ id, text }) => {
      const { svg } = await window.guideMermaid.render(id, text);
      const container = document.createElement('div');
      container.innerHTML = svg;
      const element = container.querySelector('svg');
      const { width, height } = element.viewBox.baseVal;
      element.setAttribute('width', String(width));
      element.setAttribute('height', String(height));
      element.setAttribute('style', `--native-min-width:${Math.round(width * 0.88)}px`);
      return new XMLSerializer().serializeToString(element);
    }, { id: diagram.id, text: layoutSource(diagram.source) });
    if (!svg.includes('<svg') || /Syntax error in text/.test(svg)) throw new Error(`Invalid ${diagram.id}`);
    diagram.svg = svg;
    await writeFile(path.join(output, 'diagrams', diagram.id + '.svg'), svg);
    console.log(`Rendered ${diagram.id}: ${diagram.chapter}`);
  }
} finally {
  await browser?.close();
  await new Promise(resolve => server.close(resolve));
}

let index = 0;
const prepared = source.replace(/```mermaid\r?\n[\s\S]*?```/g, () => {
  const diagram = diagrams[index++];
  return `\n<figure class="diagram" id="figure-${diagram.id}"><figcaption>${escape(diagram.chapter)} · Diagram ${index}</figcaption><div class="diagram-viewport">${diagram.svg}</div><button class="expand-diagram" type="button">Expand diagram</button></figure>\n`;
});
let content = marked.parse(prepared, { gfm: true });
// Preserve local references when the generated reader is opened in its actual
// output directory. The body and inline diagrams remain usable if copied alone.
content = content.replace(/href="([^"#][^"]*)"/g, (original, href) => {
  if (/^[a-z][a-z0-9+.-]*:/i.test(href)) return original;
  const [target, anchor] = href.split('#');
  const resolved = path.resolve(path.dirname(sourcePath), target);
  const relative = path.relative(output, resolved).replaceAll('\\', '/');
  return `href="${escape(relative)}${anchor ? '#' + escape(anchor) : ''}"`;
});
const navigation = chapters.map(chapter => `<a href="#${chapter.id}">${escape(chapter.title)}</a>`).join('\n');
const sourceHash = createHash('sha256').update(source).digest('hex');
const html = `<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Understanding Timesheet Lab</title>
<style>
:root{color-scheme:light;--ink:#222624;--muted:#626862;--paper:#f7f7f4;--line:#c4c8c2;--accent:#455d51}
*{box-sizing:border-box}html{scroll-behavior:smooth;scroll-padding-top:30px}body{margin:0;background:var(--paper);color:var(--ink);font:18px/1.75 'Segoe UI',Arial,sans-serif}
a{color:var(--accent);text-underline-offset:3px}a:hover{color:#111}nav{position:fixed;inset:0 auto 0 0;width:280px;padding:28px 22px;overflow:auto;background:#eaece6;border-right:1px solid var(--line);font-size:14px;line-height:1.45}
nav strong{display:block;font-size:19px;margin-bottom:8px}nav small{display:block;color:var(--muted);margin-bottom:18px}nav a{display:block;padding:8px 0;text-decoration:none;border-bottom:1px solid #d4d8cf}
main{margin-left:280px;padding:54px 5vw 90px}article{max-width:1100px;margin:auto}h1,h2,h3{line-height:1.25;letter-spacing:-.02em}h1{font-size:46px;max-width:22ch;margin:0 0 30px}h2{font-size:31px;margin:68px 0 22px;padding-top:18px;border-top:2px solid var(--line)}h3{font-size:24px;margin-top:36px}
p,li{max-width:85ch}p{margin:20px 0}li{margin:9px 0}table{display:block;overflow:auto;border-collapse:collapse;width:100%;font-size:16px;line-height:1.55;margin:28px 0}th,td{border:1px solid var(--line);padding:13px 15px;text-align:left;vertical-align:top}th{background:#e9ede5;font-weight:650}td{background:#fff;min-width:120px}td:last-child{min-width:280px}
code{font:0.86em Consolas,monospace;background:#e8ebe4;padding:2px 4px;overflow-wrap:anywhere}pre{background:#e8ebe4;border-left:3px solid #768077;padding:20px;overflow:auto;line-height:1.5;font-size:15px}pre code{padding:0;background:none;overflow-wrap:normal}
.diagram{margin:34px 0;padding:20px;background:#fff;border:1px solid var(--line)}figcaption{font-size:14px;color:var(--muted);margin-bottom:18px}.diagram-viewport{overflow:auto}.diagram svg{display:block;max-width:100%;height:auto;margin:auto}.diagram button{font:14px 'Segoe UI',Arial;padding:7px 12px;margin-top:12px;background:#f1f3ee;border:1px solid #9ca59b;color:var(--ink);cursor:pointer;border-radius:0}
blockquote{margin:25px 0;border-left:3px solid var(--accent);padding:2px 22px;background:#edf0e9}.edition{font-size:13px;color:var(--muted);overflow-wrap:anywhere;margin:60px 0 0}#progress{position:fixed;top:0;left:280px;height:4px;background:#768077;z-index:2;width:0}#diagram-dialog{border:1px solid #768077;width:96vw;max-width:none;height:94vh;padding:22px;background:#fff;color:var(--ink)}#diagram-dialog::backdrop{background:#222a}.dialog-toolbar{display:flex;justify-content:space-between;align-items:center;margin-bottom:15px}.dialog-toolbar button{padding:8px 20px;border:1px solid #768077;border-radius:0;background:#edf0eb;cursor:pointer}.dialog-content{overflow:auto;height:calc(100% - 65px)}.dialog-content svg{max-width:none;height:auto}
@media(max-width:1000px){nav{position:relative;width:auto;max-height:280px;border-right:0;border-bottom:1px solid var(--line)}main{margin-left:0;padding:30px 5vw}h1{font-size:36px}h2{font-size:27px}#progress{left:0}body{font-size:17px}.diagram{padding:12px}}
@media print{nav,#progress,.expand-diagram,#diagram-dialog{display:none}main{margin:0;padding:0}body{background:white;font-size:11pt;line-height:1.5}h1{font-size:26pt}h2{font-size:19pt}h3{font-size:15pt}.diagram,pre{break-inside:avoid}.diagram svg{min-width:0}a{color:inherit}table{display:table;font-size:9pt}td:last-child{min-width:0}p,li{max-width:none}}
</style></head><body><div id="progress"></div><nav aria-label="Chapters"><strong>Understanding Timesheet Lab</strong><small>Offline system study guide<br>Use Ctrl+F to search. Diagrams expand for closer reading.</small>${navigation}</nav><main><article>${content}<p class="edition">Canonical source: docs/SYSTEM_GUIDE.md · SHA-256 ${sourceHash}<br>Rendered diagrams: ${diagrams.length}. This offline document requires no CDN or diagram runtime.</p></article></main>
<dialog id="diagram-dialog"><div class="dialog-toolbar"><strong id="dialog-title">System diagram</strong><button id="close-diagram" type="button">Close</button></div><div class="dialog-content"></div></dialog>
<script>
const dialog=document.getElementById('diagram-dialog');
document.querySelectorAll('.expand-diagram').forEach(button=>button.addEventListener('click',()=>{const figure=button.closest('figure');document.getElementById('dialog-title').textContent=figure.querySelector('figcaption').textContent;dialog.querySelector('.dialog-content').innerHTML=figure.querySelector('svg').outerHTML;dialog.showModal()}));
document.getElementById('close-diagram').addEventListener('click',()=>dialog.close());
function progress(){const maximum=document.documentElement.scrollHeight-innerHeight;document.getElementById('progress').style.width=(Math.max(0,scrollY)/Math.max(1,maximum)*100)+'%'}
addEventListener('scroll',progress,{passive:true});addEventListener('resize',progress);progress();
</script></body></html>`;
await writeFile(path.join(output, 'index.html'), html);
await writeFile(path.join(output, 'diagram-manifest.json'), JSON.stringify({
  source: 'docs/SYSTEM_GUIDE.md', source_sha256: sourceHash,
  renderer: { mermaid: '12.4.0', marked: '18.4.0' },
  diagrams: diagrams.map(({ svg, ...diagram }) => ({ ...diagram, file: `diagrams/${diagram.id}.svg` })),
}, null, 2) + '\n');
console.log(`Saved standalone reader and ${diagrams.length} SVG diagrams: ${output}`);
