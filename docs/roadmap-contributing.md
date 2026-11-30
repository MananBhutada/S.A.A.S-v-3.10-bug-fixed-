# Contributing to the S.A.A.S. roadmap

Roadmap items are exploratory until their data requirements, operating context, and validation approach are understood. Contributions should make that distinction clear.

## Proposing work

1. Open an issue using the **Roadmap proposal** template.
2. Link the relevant item in [Future Work & Product Roadmap](future-work.md), or explain why a new item is needed.
3. Describe the intended users, expected outcome, dependencies, and likely operational costs.
4. Identify what evidence would demonstrate success, including baseline and comparison period where appropriate.

## Implementing an approved proposal

- Use a focused branch and pull request.
- Keep changes scoped; avoid mixing UI, model, policy, and device changes without a clear reason.
- Add tests and update documentation for changed behavior.
- Document configuration, data provenance, failure modes, and rollback considerations.
- Do not add real credentials, private datasets, or personally identifying operational data to the repository.

## Review expectations

Reviewers should use the [roadmap review checklist](roadmap-review-checklist.md). Proposals involving policy interpretation, automated recommendations, or physical devices need particular attention to traceability and safety. A retrieved policy passage can inform an explanation, but it should not silently override deterministic policy logic. A device command should not be represented as completed until an acknowledgement or independent verification supports that status.

## Scope and status language

Use precise status labels in issues, pull requests, and demos:

- **Proposed:** described in the roadmap, not implemented.
- **In progress:** implementation is underway but not yet validated.
- **Prototype:** a limited implementation exists and needs further evaluation.
- **Validated:** tested against stated criteria and documented evidence.
- **Operational:** deployed with an identified owner, monitoring, and support process.

These labels help collaborators and prospective deployment partners understand what is available today versus what remains planned.
