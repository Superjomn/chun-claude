# Cross-field explainer examples

These complete teaching pages demonstrate the shared `explain-with-html` kit:

- `nccl-nvlink-for-llm.html` combines bespoke SVG diagrams, a seven-state ring stepper,
  and a payload latency/bandwidth calculator.
- `llm-quantization-on-l20.html` combines tabs, presets, steppers, scale visualizations,
  and page-local quantization calculations.

The tracked `_explainer/` directory is a synchronized copy of the canonical assets in
`../../assets/explainer-kit/`. Keep only page-specific figure styling and domain
calculations inline. Run `../../scripts/explainer.py check PAGE` after editing a page and
use `bundle` only when a portable single-file export is needed. Do not edit the synchronized
assets directly.
