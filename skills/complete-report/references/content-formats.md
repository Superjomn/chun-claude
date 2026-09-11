# Report content formats

Match surrounding style; prose, lists, and tables are choices based on the content, not a
fixed output template. Use tables for comparisons and figures for relationships that benefit
from spatial layout. Define unfamiliar symbols near quantitative formulas.

## Org

Use Org headings (`*`, `**`), emphasis (`*bold*`, `/italic/`, `~code~`), links
(`[[url][label]]`), and source/example blocks (`#+begin_src` / `#+end_src`,
`#+begin_example` / `#+end_example`). Match the surrounding heading depth. Org table
separator rows use `|---+---|`. Use `\(...\)` for inline math and `\[...\]` for display math.
Do not insert Markdown fences or raw HTML into ordinary Org prose.

## Figures and excerpts

Choose a renderer the document supports. Use supported Mermaid/DOT fences or pre-rendered
images; plain text diagrams are a fallback. Give figures a meaningful caption and image
alternative where supported. Do not assume a GitHub URL expands into a snippet card.

For code explanations, show the lines implementing the mechanism, with enough surrounding
context to understand it. Verify excerpts against the cited revision and use commit-pinned
links when citing GitHub. Render excerpts as native code blocks unless the host actually
supports snippet expansion. Keep their number and length proportional to the question.
