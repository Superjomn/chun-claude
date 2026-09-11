# remark plugin patterns (mdast visitors)

Every enrichment plugin in this flavor is the same shape: a factory returning a
`(tree) => void` transform that walks the mdast with `unist-util-visit` and either sets
`node.data.hName` / `node.data.hProperties` (to control the rendered element) or splices
children. These templates are distilled from real, shipped plugins.

## The core template

```ts
import { visit, SKIP } from 'unist-util-visit'

export function myPlugin() {
  return (tree: unknown) => {
    visit(tree as never, 'text', (node: any, index: number | undefined, parent: any) => {
      // 1. Position/context guards — bail fast on the common case.
      if (index !== 0 || !parent || parent.type !== 'heading') return

      // 2. Match.
      const m = /^(TODO|DONE)\s+/.exec(node.value)
      if (!m) return

      // 3. Build replacement node(s). Use node.data.hName / hProperties to pick
      //    the output element and its attributes.
      const badge = {
        type: 'todoKeyword',
        data: { hName: 'span', hProperties: { className: ['todo-keyword'], 'data-keyword': m[1] } },
        children: [{ type: 'text', value: m[1] }],
      }
      const rest = node.value.slice(m[1].length) // keep trailing space
      const replacement = rest ? [badge, { type: 'text', value: rest }] : [badge]

      // 4. Splice + SKIP past the inserted nodes so the visitor doesn't re-enter them.
      parent.children.splice(index, 1, ...replacement)
      return [SKIP, index + replacement.length]
    })
  }
}
```

### The two output mechanisms

- **`node.data.hName` + `node.data.hProperties`** — the "no custom node type needed" path.
  `remark-rehype` reads these when converting mdast → hast: `hName` becomes the tag,
  `hProperties` become its attributes. Ideal for directives and simple wrappers.
- **A custom node `type` with its own `data.hName`** — for inserted nodes (badges,
  embeds). Give the node a distinct `type` so it's easy to assert on in tests, and set
  `data.hName`/`hProperties` so it still renders.

## Pattern A — directive → element (no component needed)

For `remark-directive` container/leaf directives (`:::note[Title]`), just stamp
hName/hProperties. Read the optional label off the first child's `data.directiveLabel`:

```ts
visit(tree as never, (node: any) => {
  if (node.type !== 'containerDirective') return
  if (node.name !== 'note' && node.name !== 'warning') return
  const data = node.data || (node.data = {})
  data.hName = 'aside'
  data.hProperties = { className: ['callout', `callout-${node.name}`] }
  const first = node.children?.[0]
  if (first?.data?.directiveLabel) {
    first.data.hName = 'span'
    first.data.hProperties = { className: ['callout-title'] }
  }
})
```

## Pattern B — whole-paragraph replacement

When the *entire* paragraph is one token (e.g. a standalone embed), match on `paragraph`,
verify a single text child, then repurpose the node:

```ts
visit(tree as never, 'paragraph', (node: any) => {
  if (node.children.length !== 1 || node.children[0].type !== 'text') return
  const m = /^@figure\((.+)\)$/.exec(node.children[0].value.trim())
  if (!m) return
  node.data = { hName: 'div', hProperties: { className: ['figure'], 'data-src': m[1] } }
  node.children = [{ type: 'text', value: '' }]
})
```

## Pattern C — stamp fence `meta` onto `code` nodes (babel attributes)

This is the enabler for babel-style fence parameters, since the renderer drops the
info-string. Parse `node.meta` once and stamp `hProperties`:

Copy [fence-attributes.mjs](../assets/fence-attributes.mjs) into the host project and import
its parser. It handles quoted spaces, commas, escaped quotes, and explicit boolean values.
Only supported keys become DOM attributes; malformed input enables no rendering. The
`render`, `figure`, and `hide` flags accept bare flags or unquoted `true`/`false`.

```ts
import { parseFenceAttributes } from './fence-attributes.mjs'

visit(tree as never, 'code', (node: any) => {
  const attributes = parseFenceAttributes(node.meta)
  node.data = node.data || {}
  node.data.hProperties = { ...(node.data.hProperties || {}), ...attributes }
})
```

## Context-skip rules (avoid false matches)

- Skip `code` and `inlineCode` when matching *prose* syntax — you don't want to rewrite
  literal ` `[[x]]` ` inside code. (The `meta`-stamp plugin above is the exception: it
  *targets* `code`.)
- Skip inside `link` nodes if your token could collide with link text.
- Guard on `index` / `parent.type` to constrain a match to a position (heading start,
  sole paragraph child) rather than anywhere in the tree.

## Ordering (register in this relative order)

1. `remark-gfm`, `remark-math` (base grammar) first.
2. `remark-directive` before any directive-consuming plugin (callouts).
3. Consumers of a superset syntax before consumers of its subset.
4. Heading-text plugins (TODO badges) before slug/anchor generation, and keep the
   concatenated heading text byte-identical (retain the whitespace after a stripped
   keyword) so `rehype-slug` anchor ids don't desync.
5. rehype side: `rehype-raw` → `rehype-slug` → structural rehype plugins → `rehype-katex`.
