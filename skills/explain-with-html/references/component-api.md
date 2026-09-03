# Knowledge-first explainer component API

Use this reference when authoring against the shared explainer kit. The kit owns page chrome,
layout, recurring teaching structures, and generic interaction state. The page owns the
knowledge: prose, examples, formulas, data, diagrams, and domain calculations.

## Create, synchronize, check, and bundle

Run the utility from this skill's `scripts/` directory:

```bash
python3 scripts/explainer.py init /path/to/topic.html --title "Topic title"
python3 scripts/explainer.py sync /path/to/pages
python3 scripts/explainer.py check /path/to/topic.html
python3 scripts/explainer.py bundle /path/to/topic.html --output /path/to/topic.standalone.html
```

Canonical pages reference `./_explainer/explainer.css` and
`./_explainer/explainer.js`. `sync` updates only those managed filenames and refuses to
replace a same-named file without the managed marker. `bundle` requires a separate output
path and leaves the source unchanged. The built-in theme is light-only: warm-white surfaces,
dark text, and darker semantic hues designed to remain legible on pale backgrounds.

Do not read or reproduce the shared CSS/runtime while generating an ordinary page. Run
`sync`, read this API, and spend output on the explanation and its concept-specific visuals.

## Page shell and automatic chrome

Put `explain-page` on `<body>`. The runtime creates the progress indicator, topbar, and
chapter navigation from `.explain-section[id]` headings. It does not replace page content.

```html
<body class="explain-page"
      data-explain-brand="NCCL × NVLink"
      data-explain-meta="Hopper concrete · portable model">
  <main id="top">
    <header class="explain-hero explain-wide">
      <div>
        <p class="explain-eyebrow">From collective intent to moving bytes</p>
        <h1>NCCL + NVLink for LLMs</h1>
        <p class="explain-lead">NVLink is the road; NCCL is the traffic planner.</p>
        <blockquote class="explain-goal"><strong>Goal.</strong> Predict which layer to inspect.</blockquote>
      </div>
    </header>

    <section class="explain-section explain-wide" id="layers" data-nav="Four layers">
      <div class="explain-reading">
        <p class="explain-section-kicker">01 · Separate the layers</p>
        <h2>One operation, four layers</h2>
        <p class="explain-section-intro">Follow one call downward.</p>
      </div>
    </section>
  </main>
  <script src="./_explainer/explainer.js"></script>
</body>
```

Use `data-explain-nav="false"` on `<body>` to suppress generated chapter navigation. The
navigation label defaults to the section heading and can be shortened with `data-nav`.

## Structural primitives

These are ordinary semantic HTML with stable classes, so they remain useful without
JavaScript.

### Figure

```html
<figure class="explain-figure">
  <div class="explain-figure__bar">
    <span>Figure 2 · one request</span><span>read left → right</span>
  </div>
  <div class="explain-figure__scroll" tabindex="0" role="group"
       aria-label="Scrollable request diagram">
    <svg role="img" aria-labelledby="request-title request-desc">...</svg>
  </div>
  <figcaption><strong>Key idea:</strong> only a miss reaches storage.</figcaption>
</figure>
```

Keep SVG geometry and page-specific figure styling local. The shared kit provides the
frame, scrolling, caption, and responsive behavior.

### Semantic callout

```html
<aside class="explain-callout" data-kind="misconception">
  <strong>Common mistake.</strong> NVLink does not implement AllReduce.
</aside>
```

Supported kinds encode teaching intent rather than appearance:

- `mechanism` — how something operates;
- `boundary` — where an analogy, abstraction, or ownership scope ends;
- `warning` — a correctness or measurement hazard;
- `misconception` — a tempting but incorrect model;
- `invariant` — what stays true through a trace;
- `takeaway` — the compressed rule worth retaining.

### Tables, code, cards, and self-checks

```html
<div class="explain-table">
  <table><caption>Like-for-like comparison</caption>...</table>
</div>

<div class="explain-code">
  <div class="explain-code__title">Conceptual pseudocode</div>
  <pre><code>...</code></pre>
</div>

<div class="explain-grid">
  <article class="explain-card">...</article>
  <article class="explain-card">...</article>
</div>

<details class="explain-check">
  <summary>Predict: what changes if the payload doubles?</summary>
  <p>The byte-dependent term doubles; fixed launch cost does not.</p>
</details>
```

## Declarative stepper

For a static trace, place one semantic child with `data-step` per state. Without JavaScript,
all states remain visible in sequence. With JavaScript, the component shows one state at a
time and creates Back, Next, and Reset controls.

```html
<explain-stepper aria-label="Cache lookup trace">
  <div data-step-meta><strong data-step-title></strong><span data-step-count></span></div>
  <section data-step data-title="Request arrives">
    <p data-step-action><strong>Action:</strong> hash the key.</p>
    <p data-step-invariant><strong>Invariant:</strong> storage has not been queried.</p>
  </section>
  <section data-step data-title="Cache hit">
    <p data-step-action><strong>Action:</strong> return the cached value.</p>
    <p data-step-invariant><strong>Invariant:</strong> storage is still untouched.</p>
  </section>
</explain-stepper>
```

For a calculated or diagram-heavy trace, use a controller and let the runtime own index
bounds, buttons, reset, and focus:

```html
<explain-stepper id="ring" data-controller="ring-trace">
  <div data-step-meta><strong data-step-title></strong><span data-step-count></span></div>
  <div data-step-stage><!-- persistent diagram --></div>
  <p data-step-action></p>
  <p data-step-invariant></p>
  <div data-step-controls>
    <button class="secondary" type="button" data-step-back>← Back</button>
    <button type="button" data-step-next>Next →</button>
    <button class="secondary" type="button" data-step-reset>Reset</button>
  </div>
</explain-stepper>

<script>
Explainer.register("ring-trace", (root, { stepper }) => {
  const stages = makeStages(); // page-owned knowledge/model
  stepper(root, {
    stages,
    render(stage, api) {
      api.text("title", stage.title);
      api.text("action", `Action: ${stage.action}`);
      api.text("invariant", `Invariant: ${stage.invariant}`);
      renderRing(api.part("stage"), stage);
    }
  });
});
</script>
```

`Explainer.stepper()` returns `{ index, stage, go(index), reset() }`.

## Tabs

Each direct or nested child with `data-tab` becomes a tab panel. The runtime creates the
tablist and supports click, Left/Right, Home, and End. Without JavaScript, all panels remain
visible.

```html
<explain-tabs aria-label="Kernel views">
  <section data-tab data-label="Tiled GEMM">...</section>
  <section data-tab data-label="Online attention">...</section>
</explain-tabs>
```

## Parameter explorer

The page supplies native named controls and a pure `derive(state)` function. The runtime
owns input/change listeners, presets, reset, focus, and output binding. This keeps the
formula—the knowledge-bearing part—in the page while removing UI plumbing.

```html
<explain-explorer data-controller="payload-cost">
  <div class="explain-control">
    <label for="payload">Payload: <output data-bind="payloadLabel"></output></label>
    <input id="payload" name="payload" type="range" min="0" max="3" value="1">
  </div>
  <div data-explorer-presets>
    <button class="secondary" type="button" data-preset='{"payload":0}'>Small</button>
    <button class="secondary" type="button" data-preset='{"payload":3}'>Large</button>
  </div>
  <div data-bind-style="width:fixedWidth"></div>
  <p data-bind="conclusion" aria-live="polite"></p>
</explain-explorer>

<script>
Explainer.register("payload-cost", (root, { explorer }) => {
  const sizes = [4096, 32768, 1048576, 16777216];
  explorer(root, {
    derive({ payload }) {
      const bytes = sizes[payload];
      const transferUs = bytes / 450e9 * 1e6;
      const fixedShare = 5 / (5 + transferUs) * 100;
      return {
        payloadLabel: `${bytes} bytes`,
        fixedWidth: `${fixedShare}%`,
        conclusion: fixedShare > 70 ? "Fixed cost dominates." : "Moving bytes dominates."
      };
    }
  });
});
</script>
```

Binding forms:

- `data-bind="key"` sets text, or the value of `<output>`;
- `data-bind-style="width:key"` sets one inline style property;
- `data-bind-attr="aria-valuenow:key"` sets one attribute.

Every input must have a `name`; range and number inputs become numbers in `state`, and
checkboxes become booleans. A preset is a JSON object whose keys match input names.

## Page-local escape hatch

Put only concept-specific styles in `<style data-page>` and only concept-specific state or
math in the page script. It is appropriate to keep a bespoke topology SVG, bank-conflict
model, occupancy calculation, or ring algorithm local. It is not appropriate to recreate
topbar, progress, typography, buttons, cards, figure chrome, tabs, or range listeners.

The shared runtime is available as `window.Explainer`:

```text
version
register(name, setup)
stepper(target, options)
explorer(target, options)
setText(root, selector, value)
initialize()
```
