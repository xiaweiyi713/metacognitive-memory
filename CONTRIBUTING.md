# Contributing

Thanks for your interest in improving `Metacognitive Memory`.

This repository is a focused research prototype, not a general-purpose framework. The most helpful contributions are the ones that improve clarity, reproducibility, and the quality of reflective-memory experiments without stretching the project beyond its current scope.

## Good First Contributions

- fix bugs in the public release subset
- improve tests or reproducibility
- tighten documentation and examples
- improve packaging and developer ergonomics
- add evaluation cases that are clearly aligned with the current implementation

## Before You Start

- read [README.md](README.md) for scope and positioning
- read [docs/research_overview.md](docs/research_overview.md) for boundaries and limitations
- check whether your proposed change fits a research-prototype repository rather than a production roadmap

## Development Setup

```bash
pip install -e ".[dev]"
```

If you prefer a lighter setup:

```bash
pip install -r requirements.txt
```

## Run Local Checks

```bash
pytest -q
python examples/minimal_demo.py
python experiments/metacognitive_pilot_eval.py
```

## Contribution Guidelines

- Keep changes focused. Small, reviewable pull requests are much easier to merge.
- Preserve the repository's current positioning as a controlled research prototype.
- Avoid adding heavyweight dependencies unless they are clearly justified.
- Do not widen claims in docs or README beyond what the released code actually supports.
- If you change evaluation behavior, update the relevant docs so reported numbers and scripts stay aligned.
- Prefer clear and inspectable implementations over clever but opaque abstractions.

## Pull Request Checklist

- explain what changed and why
- mention any user-visible behavior change
- include or update tests when appropriate
- keep README, release notes, and evaluation-facing docs consistent with the code
- call out any limitations, tradeoffs, or remaining follow-up work

## Reporting Issues

When opening an issue, please include:

- what you expected to happen
- what actually happened
- your environment details
- minimal reproduction steps, if available

## Research-Scope Reminder

This repository currently focuses on:

- metacognitive memory tags
- reflection-triggered conflict detection
- controlled knowledge-gap surfacing
- pilot evaluation and reproducibility

If you want to propose a larger expansion, that is welcome, but it helps to frame it as a scoped design discussion first rather than a broad implementation request.
