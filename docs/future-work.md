# S.A.A.S. — Future Work & Product Roadmap

This roadmap captures potential next steps for evolving S.A.A.S. from a research prototype into a dependable environmental-intelligence platform. These items are proposals, not claims that the capabilities are already implemented or funded. Prioritization should follow data availability, field validation, operational safety, and feedback from prospective deployment partners.

## A. Technological advancements

### 1. Retrieval-Augmented Generation (RAG) for policy implementation

Introduce a policy-grounded retrieval layer that can retrieve relevant clauses, circulars, amendments, and operating procedures from an approved, versioned policy corpus. The Governance workflow could use retrieved passages as contextual evidence when explaining why a rule applies, while deterministic P-GRAP logic remains responsible for threshold evaluation and stage selection. Responses should retain document references, effective dates, and source excerpts; ambiguous or conflicting policy material should be flagged for review rather than silently treated as authoritative.

### 2. Forecast calibration and uncertainty monitoring

Build a repeatable evaluation pipeline for P10/P50/P90 forecasts using time-based holdouts and ward-level error analysis. Track calibration, interval coverage, drift, missing inputs, and fallback usage so that forecast confidence can be interpreted alongside predicted values. Compare model versions before promoting them to operational use.

### 3. Spatial interaction and pollution-spread modelling

Develop a ward adjacency and atmospheric transport layer that combines geographic relationships with wind conditions. Evaluate whether graph-based or other spatial-temporal methods improve downstream ward-risk estimates, and validate spillover assumptions against available observations before using them in governance decisions.

### 4. Edge inference and resilient field operation

Explore compact inference and local decision-support components for constrained edge hardware. Define safe degraded modes for intermittent connectivity, stale observations, and service outages; synchronize queued telemetry when connectivity returns. Keep policy limits and device safety constraints explicit, testable, and independently enforceable.

### 5. Device telemetry and intervention verification

Extend the device interface with authenticated status reporting, command identifiers, timestamps, health signals, and acknowledgement handling. Distinguish requested, accepted, executed, failed, and verified states. Where suitable sensors and field trials exist, evaluate post-intervention changes against baseline conditions rather than treating a command or dashboard flag as proof of impact.

### 6. Cross-city benchmarking and privacy-aware learning

Create evaluation tools that compare model and governance performance across participating locations without assuming that their sensors, pollutant profiles, or operating conditions are interchangeable. Where data-sharing agreements permit, investigate privacy-aware collaborative training or federated evaluation so institutions can benefit from broader evidence while retaining control over sensitive local datasets.

## B. Deployment and adoption pathways

### 7. Role-based workspaces for operational teams

Provide configurable views for ward operators, analysts, and administrators, with permissions and information tailored to each role. Support multi-ward oversight while preserving a clear record of who viewed, acknowledged, or changed an operational item.

### 8. Repeatable city and institution deployments

Package deployment profiles that allow a municipal body, campus, industrial estate, or research institution to configure its own geography, data providers, thresholds, and notification channels. Add onboarding checks, configuration validation, health monitoring, and documented support boundaries to reduce the effort required for each new deployment.

### 9. Interoperable data and service integrations

Offer documented, permissioned APIs and integration adapters for approved environmental data providers, institutional systems, and existing operations platforms. Define usage limits, data provenance, retention, and service-level expectations so integrations can be adopted sustainably without weakening data governance.

### 10. Decision-support reports and longitudinal insights

Add scheduled, exportable reports for ward trends, forecast performance, policy-stage history, data completeness, and verified intervention outcomes. Make it easier for institutions to use consistent evidence in internal reviews, planning cycles, research collaborations, and environmental programme assessments.

## C. Delivery principles

- Treat the items above as a candidate roadmap; validate demand and feasibility before committing delivery dates.
- Preserve the separation between observations, forecasts, deterministic policy evaluation, agent recommendations, and confirmed device outcomes.
- Do not describe a prototype integration or simulated workflow as a production capability.
- Prefer measurable field outcomes, transparent operating costs, and maintainable deployments over feature count.
