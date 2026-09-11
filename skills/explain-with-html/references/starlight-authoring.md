# Starlight authoring contract

Read this reference when creating or editing an explainer site from the bundled starter.
The site owns navigation and recurring presentation; each route owns knowledge, examples,
figures, and domain calculations.

## Scaffold and validate

Resolve the utility relative to the installed skill directory, independently of the site cwd:

```bash
python3 /absolute/path/to/explain-with-html/scripts/explainer.py init /path/to/site --title "Site title"
python3 /absolute/path/to/explain-with-html/scripts/explainer.py check /path/to/site
```

`init` accepts a missing or empty directory and refuses a non-empty target. It copies an
exact-version npm package with Astro, Starlight, TypeScript, Astro Check, and Playwright.
Install dependencies with `npm ci`, then install Playwright's managed browser with
`npm run test:install` before the first browser-test run.

`check` is a strict structural check of the bundled starter contract, including its pinned
versions. Use it for a fresh scaffold, not to force an existing project to adopt these
versions or file names. Existing sites use their own validation commands. It verifies the package contract, Starlight config,
content collection, at least one content route, unresolved scaffold markers, and accidental
references to the removed `_explainer` kit. It does not replace `npm run check`, browser
tests, or the production build. For a new site, run `npm run check`, `npm test`, and
`npm run build` from the site root. Replace starter-specific smoke-test selectors and
content expectations with checks of the authored routes as the placeholder lesson is replaced.

## Route design

Use one route when a continuous example remains scannable in one table of contents. Split
into chapters when later mechanisms are reduced to summaries, prerequisite jumps become
large, or the route needs several unrelated interactions. A multi-route lesson should have:

- a landing route that establishes the goal, prerequisite model, and chapter sequence;
- one responsibility per chapter;
- a short carry-forward statement at each boundary;
- Starlight sidebar and previous/next navigation in the same learning order;
- no duplicated explanatory sections between the landing route and chapters.

Use Markdown for prose, headings, lists, links, tables, code, and Starlight asides. Use MDX
only on routes that import a component.

For Graphviz, source-linked GitHub excerpts, or sidenotes, read
[skill-integrations.md](skill-integrations.md). The starter has no chun-markdown fence
renderer installed: use the documented static/native mappings or implement and verify the
specific extension needed. Companion skills supply authoring guidance, not automatic plugins.

## Starter components

### `WideFigure`

Use for a diagram or plot that needs more width than prose.

```mdx
<WideFigure title="One request" hint="read left to right" maxWidth="34rem"
  caption="Only a miss reaches storage.">
  <svg role="img" aria-labelledby="request-title request-desc"
    style="display:block;width:100%;min-width:28rem;height:auto">...</svg>
</WideFigure>
```

The slotted visual must provide its own text alternative. Keep concept-specific SVG
geometry and selectors next to the owning component. Set `maxWidth` on the card so a simple
figure does not fill a wide content column. Set a separate minimum width on the visual when
shrinking would make labels unreadable; `WideFigure` contains that overflow in its labeled,
keyboard-focusable scroll region. See the visual-pattern guide for density-based width bands.

### `Stepper`

Use declarative `data-stage` children so the complete trace remains visible before the
client script enhances it.

```mdx
<Stepper label="Cache lookup trace">
  <section data-stage data-title="Request arrives">
    <p><strong>Action:</strong> hash the key.</p>
    <p><strong>Invariant:</strong> storage has not been queried.</p>
  </section>
  <section data-stage data-title="Cache hit">...</section>
</Stepper>
```

The component owns index bounds, buttons, reset, arrow keys, focus, and the live step label.
The route owns the states and explanations.

### `ExplorerFrame`

Use its named slots to keep a domain explorer's layout consistent:

```mdx
<ExplorerFrame label="Payload cost explorer">
  <form slot="controls">...</form>
  <div slot="results">...</div>
  <p slot="formula">...</p>
  <p slot="diagnosis" aria-live="polite">...</p>
</ExplorerFrame>
```

Build the calculation as a page-specific Astro component with explicit input and result
types. Parse DOM values at the boundary, validate them, derive one result object, and render
every changing label from that object.

### `SourceMap`

Pass typed entries with `title`, `path`, `href`, and `description`. Use commit-pinned links
when the claim depends on a particular source revision.

## Styling boundary

The shared stylesheet sets the content width, semantic colors, focus treatment, figure
chrome, controls, tables, and responsive rules. Prefer Starlight CSS variables and built-in
components. Local styles are appropriate for diagram geometry, state encodings, or a
domain-specific quantitative visual; they are not appropriate for recreating the sidebar,
page title, generic cards, asides, buttons, or code blocks.

Use color with labels, shape, pattern, or position. Verify both Starlight color themes. Use
`not-content` on complex components that must opt out of normal Markdown spacing.

## Browser acceptance

Use Playwright or the available browser tool to test the actual routes. At minimum exercise
chapter navigation, every interactive control, reset and keyboard behavior, direct route
loads, console errors, and document overflow. Capture representative screenshots at phone,
laptop, and wide-desktop widths when visual layout is part of the request. On wide desktop,
also verify that compact figures remain centered and do not grow beyond their declared cap.
