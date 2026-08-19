# Change Review Rubric

Apply this rubric to the actual change and repository context. A finding must identify a
concrete impact, not merely a possible alternative implementation.

## Severity

- **HIGH:** A likely correctness, security, data-loss, crash/outage, or incompatible-contract
  defect that should block merge.
- **MEDIUM:** A meaningful behavioral, resilience, maintainability, performance,
  accessibility, or test-coverage problem worth fixing before merge, but not normally
  catastrophic.
- **LOW:** A limited-scope issue with concrete impact. Exclude subjective style preferences
  and optional refactors with no demonstrated benefit.

## Review categories

Apply a category only when the change makes it relevant:

- **Requirements and functional correctness:** The behavior implements authoritative
  requirements, uses valid assumptions, and produces correct results.
- **Regressions and robustness:** Existing behavior, edge cases, error paths, cleanup, and
  lifecycle transitions remain correct.
- **Security and privacy:** Trust boundaries, authentication, authorization, input
  validation, secret handling, unsafe execution, and sensitive data exposure are sound.
- **Data and concurrency:** Data integrity, schema and migration compatibility,
  transactions, retries, idempotency, ordering, races, and concurrent updates are safe.
- **Compatibility:** Public APIs, command-line interfaces, protocols, configuration,
  serialization, persisted formats, and supported consumers remain compatible or are
  intentionally migrated.
- **Performance and resources:** Time, memory, I/O, network, process, and connection usage
  have appropriate bounds and release behavior.
- **UI and accessibility:** User-visible behavior, keyboard and assistive access,
  loading/empty/error states, focus, and responsive interaction work as required.
- **Tests and verification:** Tests exercise changed behavior and meaningful edge cases;
  verification matches the risks rather than an arbitrary coverage quota.
- **Architecture and maintainability:** Report only repository-rule violations or design
  choices that create a concrete defect, compatibility problem, or material future risk.

## False-positive controls

- Report issues introduced or exposed by the reviewed change. Do not report unrelated
  pre-existing defects unless they materially block or invalidate the change.
- State whether a claim is proven by code, a test, or a reproducible path. Label genuine
  uncertainty explicitly instead of presenting it as a defect.
- Do not flag formatting, naming, missing comments, personal style preferences, or optional
  refactors without demonstrated impact.
- Do not infer requirements that are absent from authoritative context or established
  repository behavior.
- Do not inflate severity to make a report appear useful, and do not invent findings when
  the change is sound.
