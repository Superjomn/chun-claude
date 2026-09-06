# Learn a repository through one real use case

Read for GitHub projects, local repositories, and tools whose implementation matters to the
lesson. Combine with hands-on mode when the learner wants to run or change something.

## Establish the source and the goal

Resolve the requested branch, tag, or PR to a commit and record it in the guide. For a PR,
distinguish the proposed behavior from the base branch. Use available GitHub tools or a local
checkout; do not infer implementation from a README or directory names alone. If source
access fails, state the gap and limit the guide to verified material.

Start with what the learner wants to accomplish, then inspect only the relevant evidence:
repository instructions, README/quickstart, manifests, one shipped example or test, and the
implementation it reaches. Follow imports/calls outward as needed instead of ingesting the
entire repository. Record verified setup requirements, versions, and hardware constraints.

## Build a map the learner can use

Explain the problem solved, one user-facing input/output example, and a small map of the
subsystems needed for that example. Separate runtime flow from folder organization and from
build/deployment flow. Do not present a directory listing as an architecture explanation.

Trace the same input from its entry point through the important calls/state changes to the
observable result. A useful source map has:

| Learning question | File and symbol | Role in this example | Evidence |
| --- | --- | --- | --- |
| Where does input enter? | Verified entry symbol | Parse or receive the example | Commit-pinned source link |
| Where is the key decision made? | Verified implementation symbol | Branch or transform | Focused excerpt and explanation |
| How is the result checked? | Shipped test/example | Observable contract | Test and expected behavior |

Replace these generic rows with actual inspected symbols. Use `SourceMap` for navigation;
use short source excerpts when exact code matters. Link to
`https://github.com/OWNER/REPO/blob/COMMIT/path#Lx-Ly` with real ranges. Identify omissions and
label rewritten pseudocode; never pass a simplified example off as repository source.

Use `graphviz-diagrams` for complex subsystem boundaries, shared dependencies, or branch and
rejoin flows. Keep the overview small, then expand only the part used by the trace. Label
inferred relationships and distinguish control flow, data flow, and ownership.

## Reach a first success, then make one change

Prefer the smallest documented example or focused test over full production setup. Show
where to run it, what to observe, and which part of the trace explains that observation.
Inspect scripts before running them. If the environment cannot support execution, offer a
source-reading path with explicitly illustrative output rather than claiming a successful run.

After the baseline, change one input, option, or local behavior. Ask the learner to predict
the effect, show the evidence that confirms it, and explain one likely failure. For requested
implementation practice, choose a small extension at a verified extension point and use an
existing test or observable contract to judge it. Do not modify the studied project merely
to write the lesson.

Finish with where to read next for the learner's goal, what the simplified walkthrough left
out, and one independent task. Keep optional internals off the first-success path.
