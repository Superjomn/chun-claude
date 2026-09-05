# Hands-on depth mode

Read this reference when the request asks for a hands-on explanation, deep dive, fine-grained
coverage, or equivalent depth. This mode increases explanatory resolution. It does not turn
every subject into a coding lab or broaden the page into an encyclopedia.

## Map the coverage before markup

Build an internal coverage map from the learner's starting point to the capability requested.
Include:

- the prerequisites actually used by the explanation;
- the core concepts and the dependency order in which they become understandable;
- the components, state, data, or control involved in each important mechanism;
- the transitions and causal links connecting those mechanisms;
- concrete cases that expose the normal path and important variations;
- boundaries, common failures, or misleading simplifications that change the learner's
  predictions.

Use the map to decide what deserves detail, not to maximize topic count. Exclude adjacent
material that does not help the requested capability. Show a compact version near the start
of the page so the reader knows where each detailed section fits.

## Explain at mechanism resolution

Expand every core concept until the reader can answer:

1. What role does it play in the whole?
2. What enters it or must already be true?
3. What changes, step by step?
4. What result or state becomes observable?
5. Why does the next mechanism follow?
6. Where does this model stop applying or commonly fail?

Do not leave a core term as a name in a survey, table, or architecture diagram. Define it
where it first becomes necessary, trace it with concrete values or states when possible,
and reconnect it to the coverage map. Prefer a continuous example whose state evolves across
sections over unrelated miniature examples. One trace may teach several concepts when every
transition remains explicit.

Finer-grained does not mean repetitive. Give the difficult transitions more space, compress
facts the target reader already knows, and distinguish the required path from optional theory
or specialized branches. Use progressive disclosure for the latter without hiding any link
needed to understand the core path.

## Preserve a coherent learning path

A useful hands-on progression usually:

1. previews the system or idea as a labeled map;
2. establishes only the prerequisites used later;
3. introduces each part at the moment it enters the mechanism;
4. traces one case through the complete chain;
5. changes one condition to reveal a boundary, tradeoff, or failure;
6. recomposes the details into a predictive final model.

Treat this as a reasoning pattern, not mandatory page headings. Maintain stable terminology,
visual encodings, and example state throughout. If the core path becomes too large for one
navigable standalone page, split it into linked chapters or pages rather than reducing later
parts to a summary. State what each page assumes and carries forward.

## Keep practice proportional to the request

The word “hands-on” alone asks for close engagement with the mechanism, not installation,
commands, code execution, or external mutations. Use predictions, worked traces, parameter
changes, and self-checks when they deepen understanding. Do not invent a runnable exercise
merely to satisfy the mode.

When the user explicitly requests a lab, implementation, or build-along, add:

- a stated starting environment and concrete outcome;
- actions small enough to connect with the mechanism being taught;
- expected intermediate observations and their interpretation;
- likely failure symptoms and focused recovery guidance;
- an observable completion criterion.

## Audit broad coverage without fragmenting authorship

When delegation is available and authorized, use one independent coverage auditor if the
topic spans multiple abstraction layers, combines several subsystems, has broad requested
scope, or depends on unfamiliar or niche factual material. Give the auditor the raw request,
target-reader assumptions, and delivery constraints. Ask only for a prerequisite chain,
mechanism map, likely omissions, and hidden learner leaps.

Do not delegate separate page sections or let the auditor edit the artifact. Compare its map
with the primary coverage map, resolve real gaps, and keep one primary author responsible for
the page's terminology, examples, and explanatory sequence. For a narrow topic, or when
delegation is unavailable, perform the same gap check directly.

## Verify the depth

Before delivery, check that:

- the opening roadmap matches the material actually taught;
- every prerequisite used later is introduced or explicitly assumed;
- every core term has a mechanism, trace, and connection rather than only a definition;
- the reader sees at least one consequence and one meaningful boundary or failure;
- no step in the continuous example depends on unexplained state;
- the final synthesis lets the reader predict a new case, not merely recall vocabulary;
- any explicitly requested lab works from its stated starting point and exposes the expected
  intermediate and final results.
