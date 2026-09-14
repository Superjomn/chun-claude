# Cortex lesson authoring

Cortex uses native React/MDX. Astro components are not supported.

Existing collections have `cortex-lessons.json` with `id`, `title`, `contentDir`, and an
ordered `chapters` list of route strings. New collections can use the installed
`cortex-lessons init DIRECTORY`. Collections need no local `package.json`, `node_modules`,
or TypeScript config. Run commands through the Cortex-owned CLI; when it is not on PATH,
use `node /path/to/mdblog/packages/lessons/cli.mjs COMMAND DIRECTORY`.

Frontmatter: `title`, `description` or `summary`, `tags`, optional `date`, and `source`
(local reference paths or URLs). A route is the source path relative to the content root
without `.md`/`.mdx` or the final `index`. Preserve routes when revising lessons.

```mdx
import {Card, CardGrid, Aside, Steps, Tabs, TabItem, Stepper,
  ExplorerFrame, WideFigure, SourceMap, SourceExcerpt, GraphvizFigure}
  from '@cortex/lessons/components';
import Calculator from '../../../components/Calculator.tsx';
```

Use Cortex's installed component definitions for props and examples. `ExplorerFrame`
accepts children with `slot="controls"`, `slot="results"`, `slot="formula"`, and
`slot="diagnosis"`. `Stepper` uses children carrying `data-stage`. `SourceMap` accepts
source entries. Keep domain calculations in typed React components; scope effects to
component refs and clean up listeners/timers. Use React state for new controls.

`cortex-lessons check DIRECTORY` compiles all routes and typechecks local components using
Cortex's dependencies. An existing optional TypeScript config is still validated.
`cortex-lessons build DIRECTORY [OUTPUT] [BASE]` exports the same runtime. Default output
lives under `~/.cortex/lessons/exports/`, outside the content repository; explicit output
paths remain supported. `CORTEX_LESSON_OUTPUT_HOME` overrides the managed output root.
`cortex-lessons figures DIRECTORY` renders DOT sources into the managed figure cache.
Graphviz must be installed to regenerate diagrams. Shipped SVG assets remain readable when
Graphviz is unavailable; do not claim a changed DOT source was rendered without checking it.

Keep MDX, custom React/components and their CSS, snippets, captured compiler evidence,
DOT sources, required assets, and collection/migration metadata in the content repository.
Compiler captures used by exercises are evidence, not disposable website build output.
Cortex owns shared styles/extensions, test harnesses, dependencies, caches, and exports.
Complete Report may edit local components; never copy or modify Cortex runtime code in a candidate.

Use `GraphvizFigure` with `src`, `title`, `caption`, and `alt`. Leave sizing automatic unless
inspection demonstrates a need for `maxWidth` or a bounded `minWidth` override. The reading
view caps image height at 70% of the viewport and never enlarges small figures by default;
Expand opens a keyboard-accessible zoom view. Keep complex diagram text readable there.
Fences use a declared language; `Code` takes `lang`, and `SourceExcerpt` takes `language`.
Python, C/C++/CUDA, JS/TS, shell, JSON/YAML, HTML/XML, CSS, diff, and LLVM are supported.
Unsupported languages remain safely escaped plain text; do not label schematic IR as a
real language merely to obtain color.
Prefer one page per post with hash links between its sections. Use root-relative post links and `@cortex/lessons/assets`'s `asset(path)` for local figures.

## Math

Cortex lessons use `remark-math` and KaTeX. Write inline expressions with `$…$`. Put display
delimiters on their own lines so the expression is unambiguously parsed as display math:

```mdx
The task-level mean is $\widehat\Delta$.

$$
z=\frac{\widehat\Delta}{\widehat\sigma_\delta/\sqrt{|\mathcal D_{sub}|}}. \tag{13}
$$
```

Keep TeX in Markdown text, outside backticks and code fences. Preserve the source notation;
do not convert fractions, cases, sums, subscripts, or tags into Unicode lookalikes or custom
HTML merely to make MDX compile. A parse failure around `{` inside TeX indicates that the
lesson compiler is missing its math plugin or the expression is outside math delimiters.

`check` and `build` prove compilation and export, not visual math. In hidden Cortex or the
exported site, verify `.katex` and `.katex-display` exist, `.katex-error` does not, tags remain
beside rather than over equations, and wide display math scrolls inside the lesson column at
the narrow viewport. Standalone exports carry their own KaTeX stylesheet and fonts.

Collection registration in Cortex is explicit because custom native components run as
trusted application code. The skill should not silently register unrelated collections.

## Link to source notes

When citing Markdown used as source material, check Cortex's configured post sources and
index to identify the exact indexed file and its canonical slug. Being under a configured
root does not guarantee a file is indexed; include-directory rules and slug collisions apply.
Do not guess identity from the basename or register new roots merely to make a link work.

For an indexed note, use `[[slug]]`, `[[slug|label]]`, or
`[[slug#heading|label]]` in prose. Verify the heading when linking to a section. For example,
`[[ir-fx-mlir-introduction|FX/MLIR introduction]]` opens the indexed note in Cortex.
Apply this to the notes used to construct an explanation as well as further-reading links.
Retain `source` metadata and evidence details so Complete Report can revisit the grounding.
Keep external citations for unindexed documents and revision-specific code evidence.

Check the actual renderer contract before authoring this syntax: the Cortex lesson runtime
supports wiki links in prose, not in code or executable expressions. Components that require
an `href` can use `cortex://post/slug#heading`. Test the rendered link and backlink.

For standalone export, add verified public URLs for referenced notes outside the exported
collection to `wikiLinkFallbacks` in `cortex-lessons.json`, keyed by canonical note slug.
Do not invent a public fallback for a private source. Without a fallback the export labels
the reference unavailable. Desktop reading continues to use the local indexed document.
