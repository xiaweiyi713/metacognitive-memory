# Release Notes: v0.1.0

Release date: 2026-04-18

## Summary

`v0.1.0` is the first public release of `Metacognitive Memory` as a focused open-source research prototype. This version extracts the reflection-centered memory line from the larger `Mnemosyne` workspace and packages it as a compact repository that is easier to read, run, and evaluate.

The release is designed to support:

- public project sharing
- workshop or arXiv companion code release
- early collaborator onboarding
- future benchmark-scale follow-up work

## Highlights

- Clean standalone subset aligned with the `Metacognitive Memory` paper
- Explicit metamemory tags for confidence, validation history, source reliability, and retrieval success signals
- Reflection loop that surfaces factual conflicts, temporal conflicts, and likely knowledge gaps
- Minimal demo for quick inspection
- Controlled pilot evaluation script for reproducible local results
- Smoke tests for basic public-release validation

## What Is Included

- `mnemosyne/`
  Core implementation for the public subset
- `experiments/metacognitive_pilot_eval.py`
  Controlled pilot evaluation aligned with the released implementation
- `examples/minimal_demo.py`
  Small end-to-end example
- `tests/test_release_smoke.py`
  Smoke tests for installation and basic behavior
- `docs/research_overview.md`
  Scope, positioning, and release boundaries

## Validation Snapshot

The following checks were run for this release:

- `pytest -q`
  Result: `3 passed`
- `python examples/minimal_demo.py`
  Result: `1` factual conflict surfaced in the toy example
- `python experiments/metacognitive_pilot_eval.py`
  Result: perfect scores on the included controlled factual, temporal, and knowledge-gap cases

Latest pilot-evaluation snapshot:

| Metric | Value |
| --- | --- |
| Factual conflict detection | Precision 1.00 / Recall 1.00 / F1 1.00 / Accuracy 1.00 |
| Temporal conflict detection | Precision 1.00 / Recall 1.00 / F1 1.00 / Accuracy 1.00 |
| Knowledge-gap surfacing | Precision 1.00 / Recall 1.00 / F1 1.00 / Accuracy 1.00 |
| Reflection latency at 10 memories | 6.95 ms +- 2.14 |
| Reflection latency at 50 memories | 41.88 ms +- 0.27 |
| Reflection latency at 100 memories | 156.61 ms +- 7.87 |

These numbers come from controlled, implementation-aligned cases using the local mock embedding backend. They should be interpreted as proof-of-concept evidence rather than benchmark-level claims.

## Intended Audience

- researchers exploring long-term memory for agents
- workshop reviewers or readers looking for an executable companion artifact
- collaborators who want a compact entry point into the project
- developers who want a small baseline for reflective memory experiments

## Known Limitations

- The current evidence is controlled rather than benchmark-scale.
- Conflict detection is heuristic and not yet robust for open-domain contradiction handling.
- Knowledge-gap surfacing is based on metamemory signals, not autonomous external verification.
- Reflection cost grows with pairwise scans in the current implementation.

## Suggested Next Steps

- add citation metadata once the paper is public
- expand the evaluation to public tasks and stronger baselines
- optimize reflection for larger memory stores
- strengthen packaging for multi-contributor maintenance
