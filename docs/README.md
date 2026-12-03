# Product documentation

- [Workspace setup and usage](ms4/README.md): local startup, model configuration, primary flow and service lifecycle.
- [Application design](ms4/design.md): wireframes, architecture, data flow, request sequence and API contracts.
- [Reserved-data validation](holdout.md): frozen claims, statistical policy, shared closure, persistence and recovery.
- [Testing](ms4/testing.md): unit, integration, browser and fault checks; coverage and CI.
- [Evaluation](ms4/evaluation.md): planted truth, false claims, detection, comparability and limits.
- [Frontend](frontend/README.md): workspace behavior and API integration.
- [Data versions](data-versions.md): DVC identities and service mounts.
- [Generator specification](suite-generation-spec.md) and [evaluation datasheet](eval-datasheet.md): suite construction and interpretation.
- [Statistical interface](test-interface-proposal.md) and [scorer](scorer-proposal.md): domain contracts and accounting decisions.
- [Retrieval over the run log](retrieval-flow.md): search, source events and retrieval limits.
- [Deployment configuration](deployment.md): supported service deployment commands.

Schemas under `schemas/` define cases, uploads, test specifications/results, claims, outcomes and comparability keys. Service-specific README files under `src/` document their configuration and tests. PostgreSQL migrations and grants live under `db/`.
