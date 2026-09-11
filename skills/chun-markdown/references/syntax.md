# Syntax and pipeline

Use these conventions only where the host implements them:

| Feature | Syntax |
| --- | --- |
| Diagram fence | `mermaid` for a host with Mermaid support; `dot {render}` for opt-in DOT |
| Figure metadata | `{figure, caption="Fig 1"}` or `{render, hide}` |
| Callout | `:::note[Title]` … `:::` / `:::warning` … `:::` |
| Heading badge | `## TODO Fix parser` / `## DONE Ship it` |
| Document properties | YAML frontmatter |

`hide` hides source only after a figure is successfully available; errors retain readable
source. Caption values can contain spaces or commas when quoted. Metadata flags do not
install renderers or authorize Python execution. See [remark patterns](remark-plugin-patterns.md)
for parsing. Preserve the host's native syntax when it differs.

The pipeline is Markdown → mdast → remark transforms → hast → rehype transforms → HTML.
Register `remark-directive` before transforms that consume directive nodes. Handle more
specific syntax before overlapping general syntax. Preserve concatenated heading text when
inserting TODO badges so later slug generation remains stable.

Fence metadata must be explicitly propagated: standard mdast-to-hast conversion does not
expose `node.meta` as component props. Stamp recognized attributes on `node.data.hProperties`
and read them from the host's block renderer. Keep renderer components out of an enclosing
`pre` intended for ordinary code; the rendering reference shows the block boundary.

Frontmatter is document-level metadata. If section properties are requested, implement and
verify a host-specific convention rather than claiming frontmatter represents Org drawers.
