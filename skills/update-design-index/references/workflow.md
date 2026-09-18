# Design documentation and navigation

## Find the documentation and changes

Inspect project guidance (`AGENTS.md`, `CLAUDE.md`, or equivalent), then the README and
existing design index as needed. Respect documentation access restrictions in searches and
link traversal; a link does not grant access to an excluded tree. Reuse the existing index
and layout, including locations other than `design/`. Do not add a second documentation system.

Choose reading paths by task: architecture for orientation, a structure map for file
ownership, and the owning component page for focused work. Follow related pages when the
task crosses their boundaries rather than loading the entire documentation tree.

For an explicit navigation-only request, inspect ownership, reading routes, and linked
destinations without requiring a Git comparison base. Use source or evidence to verify any
changed factual descriptions. For code-driven synchronization, select changes as follows.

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

## Make context loading efficient

An index should identify each page's responsibility and when to read it. Make orientation,
file-ownership lookup, and focused-change routes clear where those distinctions are useful.
Start with an owning page and follow related pages as needed; do not impose a one-page limit.
Keep these routes in the existing index rather than duplicating them in agent guidance.

Keep stable contracts, representation boundaries, and essential limitations in design pages.
Link to authoritative toolchain and evidence documents for exact dependency versions,
measurements, and qualification status; retain details locally when they are needed to
understand a contract. Component pages should connect the relevant source, behavior, and
constraints without requiring a fixed template.

When relevant to the requested documentation work, make existing validation indexes route
to focused evidence with brief subject descriptions. Avoid copying results into routing
tables or implying new qualification. Do not reorganize unrelated documentation.

## Update or bootstrap

Read the affected docs and source, then update stale sections and index links or the
navigation explicitly requested. Reflect renames and removals, and add a new subsystem doc only when existing docs have no suitable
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

Check that changed links and section anchors resolve and changed descriptions match the
source or evidence. For navigation changes, walk through the applicable routes: project
orientation, locating a file's owner, a cross-component change, and qualification evidence.
Confirm each leads to relevant context without requiring a full-tree read. Report changed
docs, comparison scope (or navigation-only scope), and any unresolved facts. Leave edits
uncommitted unless the user has separately requested a commit; staging must exclude unrelated work. Do not automatically
amend, push, or write memory as part of this workflow.
