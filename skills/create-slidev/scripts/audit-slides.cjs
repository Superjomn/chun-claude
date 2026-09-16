#!/usr/bin/env node
'use strict';

const fs = require('node:fs');
const path = require('node:path');
const { createRequire } = require('node:module');

function options(args) {
  const out = { width: 1440, height: 810, clicks: 0, mode: 'presentation' };
  for (let i = 0; i < args.length; i++) {
    const key = args[i].replace(/^--/, '');
    if (key === 'offline') { out.offline = true; continue; }
    if (!['url', 'out', 'playwright', 'browser', 'width', 'height', 'slides', 'clicks', 'mode'].includes(key) || !args[i + 1]) throw new Error(`Invalid argument: ${args[i]}`);
    out[key] = args[++i];
  }
  if (!out.url || !out.out) throw new Error('Usage: audit-slides.cjs --url URL --out DIRECTORY [--playwright PACKAGE] [--browser EXECUTABLE] [--slides 2,5] [--mode reading] [--offline]');
  const url = new URL(out.url);
  if (!['http:', 'https:'].includes(url.protocol)) throw new Error('URL must be HTTP(S)');
  if (!['reading', 'presentation'].includes(out.mode)) throw new Error('Mode must be reading or presentation');
  for (const key of ['width', 'height', 'clicks']) {
    out[key] = Number(out[key]);
    if (!Number.isInteger(out[key]) || out[key] < (key === 'clicks' ? 0 : 1)) throw new Error(`Invalid ${key}`);
  }
  return out;
}

async function main() {
  const opt = options(process.argv.slice(2));
  const localRequire = createRequire(path.join(process.cwd(), 'package.json'));
  let pw;
  if (opt.playwright) pw = require(path.resolve(opt.playwright));
  else {
    try { pw = localRequire('playwright'); }
    catch { pw = localRequire('playwright-core'); }
  }
  fs.mkdirSync(opt.out, { recursive: true });
  const browser = await pw.chromium.launch({ headless: true, ...(opt.browser ? { executablePath: opt.browser } : {}) });
  const report = { url: opt.url, viewport: { width: opt.width, height: opt.height }, mode: opt.mode, offline: !!opt.offline, slides: [] };
  try {
    const page = await browser.newPage({ viewport: report.viewport });
    // A headless audit does not need Slidev to keep a display awake.
    await page.addInitScript(() => localStorage.setItem('slidev-wake-lock', 'false'));
    let pageErrors = [];
    page.on('pageerror', error => pageErrors.push(error.message));
    if (opt.offline) {
      await page.route('**/*', route => new URL(route.request().url()).origin === new URL(opt.url).origin ? route.continue() : route.abort());
    }
    const base = opt.url.replace(/\/$/, '');
    // Presentation routes mount only nearby slides. The overview exposes the total,
    // even when its thumbnail grid is virtualized.
    await page.goto(`${base}/overview`, { waitUntil: 'domcontentloaded' });
    await page.waitForFunction(() => /\b\d+ slides\s*·\s*\d+ clicks\b/.test(document.body.innerText));
    const total = await page.evaluate(() => Number(document.body.innerText.match(/\b(\d+) slides\s*·\s*\d+ clicks\b/)[1]));
    if (!Number.isInteger(total) || total < 1) throw new Error('Could not discover a nonempty slide inventory');
    const numbers = Array.from({ length: total }, (_, i) => i + 1);
    report.totalSlides = numbers.length;
    const selected = opt.slides ? [...new Set(opt.slides.split(',').map(Number))] : numbers;
    if (selected.some(n => !numbers.includes(n))) throw new Error('Requested slide is outside the discovered deck');
    for (const n of selected) {
      pageErrors = [];
      await page.goto(`${base}/${n}?clicks=${opt.clicks}`, { waitUntil: 'domcontentloaded' });
      const selector = `[data-slidev-no="${n}"] .slidev-layout`;
      await page.waitForSelector(`${selector}:visible`);
      await page.evaluate(() => document.fonts.ready);
      await page.waitForFunction(sel => {
        const root = [...document.querySelectorAll(sel)].find(el => el.getBoundingClientRect().width > 0);
        if (!root) return false;
        const all = [];
        function walk(el) { all.push(el); for (const child of el.children) walk(child); if (el.shadowRoot) for (const child of el.shadowRoot.children) walk(child); }
        walk(root);
        return all.filter(el => el.tagName === 'IMG').every(el => el.complete)
          && all.filter(el => el.classList?.contains('mermaid')).every(el => el.querySelector('svg') || all.some(child => child.tagName.toLowerCase() === 'svg' && el.contains(child.getRootNode().host || child)));
      }, selector, { timeout: 15000 });
      await page.waitForTimeout(350);
      const result = await page.evaluate(({ selector, mode }) => {
        const root = [...document.querySelectorAll(selector)].find(el => el.getBoundingClientRect().width > 0);
        const bounds = root.getBoundingClientRect();
        const all = [];
        function walk(el) { all.push(el); for (const child of el.children) walk(child); if (el.shadowRoot) for (const child of el.shadowRoot.children) walk(child); }
        walk(root);
        const parent = el => el.parentElement || el.getRootNode().host;
        const visible = el => {
          for (let p = el; p; p = parent(p)) {
            const style = getComputedStyle(p);
            if (style.display === 'none' || style.visibility === 'hidden' || Number(style.opacity) === 0) return false;
          }
          const r = el.getBoundingClientRect();
          return r.width > 0 && r.height > 0;
        };
        const label = el => `${el.tagName.toLowerCase()}.${el.getAttribute('class') || ''}`.slice(0, 150);
        const issues = [];
        if (root.scrollHeight > root.clientHeight + 1 || root.scrollWidth > root.clientWidth + 1) issues.push({ type: 'slide-scroll' });
        const svg = all.filter(el => el.tagName.toLowerCase() === 'svg');
        const images = all.filter(el => el.tagName === 'IMG').map(el => ({ src: el.getAttribute('src'), width: el.naturalWidth, height: el.naturalHeight }));
        for (const image of images) if (!image.width || !image.height) issues.push({ type: 'broken-image', ...image });
        for (const el of all.filter(visible)) {
          const r = el.getBoundingClientRect();
          if (r.left < bounds.left - 1 || r.right > bounds.right + 1 || r.top < bounds.top - 1 || r.bottom > bounds.bottom + 1) issues.push({ type: 'outside-slide', element: label(el) });
          // SVG internals use local coordinate systems; inspect outer SVG bounds instead.
          if (el instanceof HTMLElement && /hidden|clip|auto|scroll/.test(`${getComputedStyle(el).overflowX} ${getComputedStyle(el).overflowY}`) && (el.scrollWidth > el.clientWidth + 1 || el.scrollHeight > el.clientHeight + 1)) issues.push({ type: 'clipped-or-scrollable', element: label(el) });
        }
        const footer = root.querySelector('.source');
        let footerGap = null;
        if (footer) {
          const content = all.filter(el => el !== root && !el.contains(footer) && !footer.contains(el) && visible(el));
          footerGap = footer.getBoundingClientRect().top - Math.max(bounds.top, ...content.map(el => el.getBoundingClientRect().bottom));
          if (footerGap < 10) issues.push({ type: 'footer-clearance', pixels: footerGap });
        }
        const hiddenReveals = all.filter(el => el.classList?.contains('slidev-vclick-hidden')).length;
        if (mode === 'reading' && hiddenReveals) issues.push({ type: 'hidden-reading-content', count: hiddenReveals });
        if (/Syntax error in text|mermaid.*parse error/i.test(root.textContent)) issues.push({ type: 'mermaid-error' });
        return { title: root.querySelector('h1')?.textContent, issues, footerGap, hiddenReveals, svgCount: svg.length, images };
      }, { selector, mode: opt.mode });
      for (const error of pageErrors) result.issues.push({ type: 'page-error', message: error });
      await page.screenshot({ path: path.join(opt.out, `slide-${n}.png`) });
      report.slides.push({ number: n, ...result });
    }
    report.failures = report.slides.filter(slide => slide.issues.length).length;
    fs.writeFileSync(path.join(opt.out, 'audit.json'), JSON.stringify(report, null, 2) + '\n');
    console.log(JSON.stringify({ totalSlides: report.totalSlides, audited: report.slides.length, failures: report.failures, report: path.resolve(opt.out, 'audit.json') }));
    process.exitCode = report.failures ? 1 : 0;
  } finally { await browser.close(); }
}

main().catch(error => { console.error(error.stack || error.message); process.exitCode = 2; });
