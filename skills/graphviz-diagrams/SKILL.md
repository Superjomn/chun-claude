---
name: graphviz-diagrams
description: Create readable Graphviz DOT diagrams with pastel semantic colors and document-width layouts. Use for DOT figures, architecture diagrams, pipelines, or branching flows; supports native DOT rendering or pre-rendered SVG.
---

# Graphviz Diagrams

Create portable DOT that makes the requested relationship clear. Prefer narrow, vertical
layouts for documents; choose direction and spacing to fit the actual reading order.

- Read [style and rendering](references/style.md) for palette, preamble, and host constraints.
- Read [layout patterns](references/patterns.md) for clusters, bypass edges, and wide graphs.
- Consult [examples](references/examples.md) when an existing figure matches the topology.

Use `dot {render}` fences only when the host supports them. Otherwise render DOT to SVG at
author/build time and retain the DOT source. Verify the actual embedding in both themes;
dark-mode inversion and inline SVG sanitization are host features, not properties of DOT.
If Graphviz is unavailable, use a supported Mermaid diagram, simple SVG, or table and disclose
the fallback. For Starlight integration, see the optional
[companion recipe](../explain-with-html/references/skill-integrations.md).
