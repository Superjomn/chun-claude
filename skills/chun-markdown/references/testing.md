# Testing the pure remark plugins

The remark plugins are pure AST transforms — no DOM, no renderer — so they're cheap to
unit-test with Vitest. Test renderable components separately with server rendering and a DOM/browser; typechecking
alone does not verify SVG sanitization, rendering failures, or valid element nesting.

## Config: scope the include glob to the plugin dir

Point Vitest at the directory holding the plugins (and any other pure modules), and run in
the `node` environment (no jsdom needed):

```ts
// vitest.config.ts
import { defineConfig } from 'vitest/config'

export default defineConfig({
  test: {
    include: ['src/**/markdown/**/*.test.ts'],  // co-locate tests next to plugins
    environment: 'node',
  },
})
```

Co-locating `*.test.ts` beside each plugin keeps the glob simple and the test next to the
code it exercises.

## The parse → assert pattern

Build a processor with `remark-parse` + your plugin, parse the markdown, `runSync` the
transforms, then assert on the resulting mdast:

```ts
import { describe, it, expect } from 'vitest'
import { unified } from 'unified'
import remarkParse from 'remark-parse'
import { remarkTodoKeywords } from './remarkTodoKeywords'

function parse(md: string) {
  const p = unified().use(remarkParse).use(remarkTodoKeywords)
  return p.runSync(p.parse(md)) as any
}

function firstHeadingChildren(md: string) {
  const heading = parse(md).children.find((n: any) => n.type === 'heading')
  return heading?.children ?? []
}

describe('remarkTodoKeywords', () => {
  it('converts a leading keyword to a badge + remaining text', () => {
    const c = firstHeadingChildren('## TODO Fix the parser')
    expect(c[0].type).toBe('todoKeyword')
    expect(c[0].data.hProperties['data-keyword']).toBe('TODO')
    expect(c[1].type).toBe('text')
    // Keep the trailing space so the concatenated heading text is byte-identical and
    // rehype-slug derives the same anchor id (dropping it → "todofix-parser").
    expect(c[0].children[0].value + c[1].value).toBe('TODO Fix the parser')
  })

  it('ignores an unknown uppercase token', () => {
    const c = firstHeadingChildren('## FOO Bar')
    expect(c[0].type).toBe('text')
  })

  it('does not badge a keyword mid-heading', () => {
    const c = firstHeadingChildren('## Fix TODO parser')
    expect(c[0].type).toBe('text')
  })

  it('does not badge a keyword in a paragraph', () => {
    const para = parse('TODO some work').children.find((n: any) => n.type === 'paragraph')
    expect(para.children[0].type).toBe('text')
  })
})
```

## What to assert

- **Node type** of the inserted/rewritten node (give custom nodes a distinct `type`).
- **`data.hName`** (the element it renders to) and **`data.hProperties`** (attributes,
  `data-*`, className arrays).
- **Negative cases** — the guard rails: mid-token matches, prose vs heading, code-block
  skips, unknown keywords. These catch the regressions that matter (false positives that
  rewrite content they shouldn't).
- For the **fence-attribute** plugin: assert `node.data.hProperties['data-render']` etc.
  are stamped from a `{render, caption="x"}` meta string, and that a fence with no meta is
  left untouched.

## Recipe regression checks

The repository's `tests/test_markdown_recipes.mjs` exercises quoted metadata and opt-in
dispatch from the shared helper. For renderer changes, also exercise server rendering without
`document`, malicious SVG attributes/URLs, error fallback, and unmount handling. Include a
heading with an inline element before a later text node starting with TODO: it must stay literal.
