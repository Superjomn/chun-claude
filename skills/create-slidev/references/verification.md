# Build and browser verification

For a new starter, install compatible current versions with `npm install -D @slidev/cli
@slidev/theme-default`; retain the resulting package manifest and lockfile. Respect the
installed packages' Node engine constraints. For an existing deck use its package manager
and lockfile (`npm ci` for npm). Run `npm run build` and resolve Slidev/Mermaid failures.

Serve the built site with SPA fallback, for example `npx --no-install vite preview --host
127.0.0.1 --port 4173`. Confirm HTTP 200. Use an available port and stop servers you started
when no longer needed. A basic file server without SPA fallback may return 404 for `/2`.

## Audit helper

Use Playwright from the validation environment. The helper first uses a local `playwright`
or `playwright-core` package; `--playwright /absolute/path/to/package` selects an external
installation. `--browser /absolute/path/to/chrome` optionally selects an existing browser.

```bash
node /path/to/create-slidev/scripts/audit-slides.cjs \
  --url http://127.0.0.1:4173 --out /tmp/deck-audit \
  --playwright /path/to/node_modules/playwright
```

Default viewport: 1440×810. It discovers slide count from the overview and visits numbered slide containers, waits for
fonts/images/diagrams, traverses open shadow roots, and writes `audit.json` and one screenshot
per slide. It checks slide scrolling, content/SVG bounds, clipping containers, source-footer
clearance, loaded images, and hidden reveal counts. Exit 1 means layout/content failure;
exit 2 means setup/discovery failed. `--mode reading` also rejects hidden reveal content;
omit it for presentations or manually reviewed optional walkthroughs. `--slides 2,5` limits
rechecks and `--clicks 99` checks a presentation's final reveal state. Essential visibility
still needs semantic review. `--offline` blocks external requests explicitly for offline
testing; do not silently substitute this for an online-font render.

If the helper cannot identify slide containers in a different Slidev release, inspect the
actual DOM and adapt its selectors; never report an empty run as passing. If browser tooling
is unavailable, report the missing visual check and its limitation rather than claiming success.

Inspect screenshots of every distinct layout, complex figure, evidence slide, and changed
slide. Automated bounds do not prove diagram labels are readable, text is understandable,
or the narrative is correct. In reading mode check the initial state; in presentation mode
check important reveal states. Fix density by simplifying or splitting before reducing font size.

After edits, rebuild and audit the changed slides; audit all slides after global styling or
structural changes. Verify counts and source paths/links, then `git diff --check`. Keep audit
artifacts outside the deck source. Report failures accurately, including unavailable sources.
