# Documentation sync

## Find the documentation and changes

Inspect project guidance (`AGENTS.md`, `CLAUDE.md`, or equivalent), README, and existing
architecture documentation. Reuse the existing index and layout, including locations other
than `design/`. Do not add a second documentation system.

Use an explicit user comparison base or range when provided. Otherwise inspect branch
tracking configuration and the locally recorded remote default branch; an upstream mirror
of the feature branch is not an integration base. Use the merge base with a supported
integration branch for committed changes. Do not assume `origin/main`, fetch automatically,
or invent a base when metadata is missing. State the limitation and inspect available local
changes instead.

For an ordinary current-state sync, include `git diff --cached`, `git diff`, and relevant
files from `git ls-files --others --exclude-standard` in addition to branch changes. If the
user selected a particular commit or range, preserve that scope. Focus on changes to layout,
components, APIs, schemas, dependencies, or configuration that affect documentation.

## Update or bootstrap

Read the affected docs and source, then update only stale sections and index links. Reflect
renames and removals, and add a new subsystem doc only when existing docs have no suitable
home. Keep README and existing project-guidance pointers accurate. Match surrounding style;
headings may change when needed to represent the actual structure.

If no design documentation exists, bootstrap when the user requests initialization or when
it is needed to document the requested structural changes. A routine non-structural sync
with no documentation gap requires no scaffolding. When bootstrapping, use the project's
conventions; absent those, create `design/README.md` with links to short
`project-structure.md` and `architecture.md` docs populated from actual source and manifests.
Create only useful documents, not empty templates. Add a pointer to the existing root agent
guidance or README; do not create `CLAUDE.md` just to hold a pointer.

## Verify and hand off

Check that index links resolve and changed descriptions match the source. Report changed
docs, comparison scope, and any unresolved facts. Leave edits uncommitted unless the user
has separately requested a commit; staging must exclude unrelated work. Do not automatically
amend, push, or write memory as part of this workflow.
