// Optional integration checks: point SKILL_RECIPE_NODE_MODULES at an installed dependency set.
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { pathToFileURL } from 'node:url';
import vm from 'node:vm';

const dependencyRoot = process.env.SKILL_RECIPE_NODE_MODULES;
const skip = dependencyRoot ? false : 'Set SKILL_RECIPE_NODE_MODULES (see README validation)';
const load = dependencyRoot ? createRequire(`${dependencyRoot}/package.json`) : undefined;
const reference = name => readFileSync(new URL(`../skills/chun-markdown/references/${name}.md`, import.meta.url), 'utf8');
const blocks = text => [...text.matchAll(/```tsx?\n([\s\S]*?)\n```/g)].map(match => match[1]);
function evaluate(source, modules) {
  const { transformSync } = load('esbuild');
  const code = transformSync(source, { loader: 'tsx', format: 'cjs', target: 'es2015', supported: { 'dynamic-import': false }, jsx: 'automatic' }).code;
  const module = { exports: {} };
  vm.runInNewContext(code, { module, exports: module.exports, require: name => modules[name] ?? load(name) });
  return module.exports;
}

test('heading recipe transforms only the first child and retains slug text', { skip }, async () => {
  const { unified } = await import(pathToFileURL(load.resolve('unified')));
  const { default: remarkParse } = await import(pathToFileURL(load.resolve('remark-parse')));
  const visitModule = await import(pathToFileURL(load.resolve('unist-util-visit')));
  const { myPlugin } = evaluate(blocks(reference('remark-plugin-patterns'))[0], { 'unist-util-visit': visitModule });
  const processor = unified().use(remarkParse).use(myPlugin);
  const transform = text => processor.runSync(processor.parse(text));
  const heading = transform('## TODO Fix parser').children[0];
  assert.equal(heading.children[0].type, 'todoKeyword');
  assert.equal(heading.children[0].children[0].value + heading.children[1].value, 'TODO Fix parser');
  const later = transform('## *Context*TODO next').children[0];
  assert.equal(later.children[1].type, 'text');
  assert.equal(later.children[1].value, 'TODO next');
  assert.equal(transform('TODO paragraph').children[0].children[0].type, 'text');
});

test('Graphviz recipe server-renders without document and sanitizes SVG on mount', { skip }, async () => {
  const React = load('react');
  const { renderToString } = load('react-dom/server');
  const { JSDOM } = load('jsdom');
  const window = new JSDOM('<!doctype html><div id="root"></div>').window;
  const purifier = load('dompurify')(window);
  let fail = false;
  const { GraphvizBlock } = evaluate(blocks(reference('renderable-code-fences'))[1], {
    dompurify: purifier,
    '@hpcc-js/wasm/graphviz': { Graphviz: { load: async () => ({ layout: () => {
      if (fail) throw new Error('invalid DOT');
      return '<svg xmlns="http://www.w3.org/2000/svg" onload="evil()"><script>evil()</script><a href="javascript:evil()"><text>safe label</text></a></svg>';
    } }) } },
  });
  assert.equal(typeof globalThis.document, 'undefined');
  assert.match(renderToString(React.createElement(GraphvizBlock, { code: 'digraph {}' })), /Rendering/);
  const previous = new Map(['window', 'document', 'IS_REACT_ACT_ENVIRONMENT'].map(key => [key, Object.getOwnPropertyDescriptor(globalThis, key)]));
  Object.assign(globalThis, { window, document: window.document, IS_REACT_ACT_ENVIRONMENT: true });
  const { createRoot } = load('react-dom/client');
  const container = window.document.getElementById('root');
  const root = createRoot(container);
  try {
    await React.act(async () => { root.render(React.createElement(GraphvizBlock, { code: 'digraph {}' })); });
    assert.ok(container.querySelector('svg text'), container.innerHTML);
    assert.equal(container.querySelector('svg text').textContent, 'safe label');
    assert.equal(container.querySelector('script, [onload], [href^="javascript:"]'), null);
    fail = true;
    await React.act(async () => { root.render(React.createElement(GraphvizBlock, { code: '<invalid>' })); });
    assert.equal(container.querySelector('pre').textContent, '<invalid>');
    assert.match(container.textContent, /invalid DOT/);
    assert.equal(container.querySelector('invalid'), null);
  } finally {
    await React.act(async () => root.unmount());
    window.close();
    for (const [key, descriptor] of previous) {
      if (descriptor) Object.defineProperty(globalThis, key, descriptor);
      else delete globalThis[key];
    }
  }
});

test('block dispatcher preserves literal code and avoids pre/figure nesting', { skip }, async () => {
  const React = load('react');
  const { renderToString } = load('react-dom/server');
  const helpers = await import('../skills/chun-markdown/assets/fence-attributes.mjs');
  const source = blocks(reference('renderable-code-fences'))[0] + `
    function GraphvizBlock({code}) { return <svg><text>{code}</text></svg> }
    function MermaidBlock({code}) { return <div>{code}</div> }
  `;
  const { FenceBlock } = evaluate(source, {'./fence-attributes.mjs': helpers});
  const render = (language, attributes = {}) => renderToString(React.createElement(FenceBlock, {},
    React.createElement('code', {className: `language-${language}`, ...attributes}, 'source\n')));
  assert.match(render('dot'), /^<pre><code/);
  assert.match(render('python'), /^<pre><code/);
  assert.match(render('python', {'data-figure': 'true'}), /^<pre><code/);
  const figure = render('dot', {'data-render': 'true', 'data-caption': '<caption>'});
  assert.match(figure, /^<figure><svg>/);
  assert.ok(!figure.includes('<pre>'));
  assert.match(figure, /<figcaption>&lt;caption&gt;<\/figcaption>/);
});
