import test from 'node:test';
import assert from 'node:assert/strict';
import { parseFenceAttributes, shouldRenderFence } from '../skills/chun-markdown/assets/fence-attributes.mjs';

test('quoted captions preserve spaces, commas and escaped quotes', () => {
  assert.deepEqual(parseFenceAttributes('{render, hide, caption="Fig 1, a \\"quote\\""}'), {
    'data-render': 'true', 'data-hide': 'true', 'data-caption': 'Fig 1, a "quote"',
  });
  assert.equal(parseFenceAttributes("{figure caption='Fig 2'}")['data-caption'], 'Fig 2');
});
test('malformed and unrelated metadata never opts in', () => {
  for (const source of [undefined, '', 'render', '{render caption="unfinished}', '{render=maybe}', '{render !!!}']) {
    assert.deepEqual(parseFenceAttributes(source), {});
  }
  assert.deepEqual(parseFenceAttributes('{onclick=bad, unknown}'), {});
});
test('plain DOT and Python stay code; both supported flags opt in', () => {
  for (const language of ['dot', 'python', 'matplotlib']) {
    assert.equal(shouldRenderFence(language), false);
    for (const flag of ['render', 'figure']) {
      assert.equal(shouldRenderFence(language, parseFenceAttributes(`{${flag}}`)), true);
      assert.equal(shouldRenderFence(language, parseFenceAttributes(`{${flag}=false}`)), false);
    }
    assert.equal(shouldRenderFence(language, {'data-render': 'false'}), false);
  }
  assert.equal(shouldRenderFence('js', parseFenceAttributes('{render}')), false);
  assert.equal(shouldRenderFence('mermaid'), true);
});
