# Roadmap review checklist

Use this checklist when selecting or reviewing an item from [Future Work & Product Roadmap](future-work.md).

## Before implementation

- [ ] Identify the user or operational problem being addressed.
- [ ] Confirm that the proposal is not already available in the current codebase.
- [ ] Identify required datasets, policy documents, devices, external services, and owners.
- [ ] Separate research validation from production-readiness requirements.
- [ ] Estimate hosting, data-provider, hardware, support, and maintenance costs.

## During implementation

- [ ] Preserve provenance for observations, forecasts, retrieved policy material, and device events.
- [ ] Keep deterministic governance rules testable and distinguish them from LLM-generated explanations.
- [ ] Add failure handling for unavailable providers, stale data, and partial connectivity.
- [ ] Add access controls and audit events for sensitive operational actions.
- [ ] Document configuration and deployment steps without committing secrets.

## Before calling a capability ready

- [ ] Add automated tests for expected behavior and relevant failure cases.
- [ ] Evaluate against representative ward-level or field data where available.
- [ ] Record measurable results, limitations, and known gaps.
- [ ] Verify that the dashboard labels observed, predicted, recommended, and confirmed outcomes distinctly.
- [ ] Confirm that operating and support requirements are understood by the intended deployment partner.

A roadmap item should move forward based on evidence and operational value, not simply because a demo can be produced.
