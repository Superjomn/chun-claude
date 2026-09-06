# Source-linked excerpts and accessible sidenotes

Read when a document needs GitHub code snippets or secondary commentary near the relevant
passage. These recipes need no remote embed service and define no automatic link-expansion
syntax. Prefer the renderer's native code and aside components over a custom parser.

## GitHub code excerpts

Resolve the selected branch/tag/PR to a commit, fetch the file, and verify the relevant lines.
Store the small excerpt in the document or a local source asset. Include:

- repository, file path, symbol if useful, commit, and exact source line range;
- a permalink of the form `https://github.com/OWNER/REPO/blob/COMMIT/path#Lx-Ly`;
- the actual language and a nearby explanation of why this code matters.

Use a normal highlighted fence preceded by its source link. For an MDX component, use the
host's code component with the verified text as data. Do not imply that a bare GitHub URL
embeds code. Do not fetch on every page view or expose an authoring credential to the client.

Keep contiguous excerpts exact. For noncontiguous selections, give separate source ranges;
identify ellipses and label changed code as adapted or pseudocode. Respect source licensing
and attribution. If inaccessible, show the link and explain the evidence gap rather than
inventing the contents. A local excerpt makes the built lesson readable offline, although
following its upstream link still requires connectivity.

The useful explanation identifies the relevant inputs, decision/state change, and observable
result, then ties them to the surrounding example. Avoid reproducing whole files when a few
lines and a navigation link answer the learner's question. On refresh, update the revision,
line ranges, excerpt, and dependent claims together.

## Sidenotes

Use a sidenote for an optional caveat, derivation, terminology detail, or source context.
Keep a prerequisite or reasoning step in the main text. A margin note must retain its place
in the reading order when the viewport becomes narrow.

This native pattern works in HTML/MDX without a remark extension:

```html
<div class="annotated-passage">
  <div>
    <p>The cache key determines whether two requests reuse a result.
      <a href="#note-key-1" id="note-key-ref-1" aria-label="Read note 1">[1]</a>
    </p>
  </div>
  <aside id="note-key-1" aria-labelledby="note-key-title-1">
    <p id="note-key-title-1"><strong>Note 1: scope</strong></p>
    <p>This example assumes a single process.</p>
    <a href="#note-key-ref-1" aria-label="Return to note 1 reference">↩</a>
  </aside>
</div>
```

```css
.annotated-passage { display: grid; gap: 1rem; }
.annotated-passage > * { min-width: 0; }
.annotated-passage aside {
  border-inline-start: 2px solid currentColor;
  padding-inline-start: 1rem;
  overflow-wrap: anywhere;
}
@media (min-width: 70rem) {
  .annotated-passage { grid-template-columns: minmax(0, 3fr) minmax(10rem, 1fr); }
}
```

Place CSS in the host's shared stylesheet; adapt its breakpoint to the actual content width
and sidebar. Keep both columns within that width rather than absolutely positioning text
outside the document. Use unique IDs per note. In plain Markdown without HTML support, use
an adjacent labeled note or a footnote if the host supports footnotes. Do not rely on hover,
color alone, or JavaScript to reveal note content.

## Verify the rendered result

Check a real source excerpt against its pinned file/range. Confirm code is highlighted as
code, copied text has no accidental HTML interpretation, and the permalink reaches the
selected lines. Check note navigation by keyboard, unique anchors, reading order, narrow
layout, long identifiers, light/dark contrast, and operation without JavaScript. If adding a
custom remark transform, also follow the existing testing reference; syntax examples alone
do not establish renderer support.
