"""Scorer: compares a run's claim with the sealed answer key (docs/scorer-proposal.md). The only
container that mounts answer_keys/. Runs after the agent has finished."""

SCORER_VERSION = "0.2.0"   # 0.2: claims replayed on the holdout too
