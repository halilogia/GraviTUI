# Contributing to GraviTUI

Thanks for considering a contribution. GraviTUI is a zero-dependency Python 3 TUI framework, so changes should stay within the standard library.

## Development Setup

```bash
git clone https://github.com/halilogia/GraviTUI.git
cd GraviTUI
python -m unittest discover -s tests -t .
```

No package installation is required. Optional editable install:

```bash
python -m pip install -e .
```

## Rules

- **No new runtime dependencies.** Use Python stdlib only.
- **Keep layers one-way:** `extensions -> widgets -> core/layout`. `core` and `layout` never import widgets.
- **Widgets draw only into `Buffer`.** No direct stdout/terminal access in widget `render()` methods.
- **Respect the render contract:** never write outside `area`, return quietly on `area.is_empty()`, and use `clip=`.
- **Add a headless test for every behavior change** under `tests/`.
- **Update `CHANGELOG.md`** under `[Unreleased]` for user-visible changes.
- **Public API:** export new public classes through `gravitui/__init__.py`.
- **Docs language:** code identifiers are English; internal docs are Turkish, public README/community docs are English.
- **Keep files focused:** prefer one responsibility per file; see `AGENTS.md` and `KNOWLEDGE.md`.

## Verification

```bash
python -m compileall -q gravitui apps examples tests run_hub.py
python -m unittest discover -s tests -t .
```

CI runs the same compile and test steps plus a secret scan.

## Pull Requests

1. Fork the repository and create a focused branch.
2. Make the smallest change that solves the issue; avoid unrelated refactors.
3. Add or update tests and documentation.
4. Confirm the verification commands pass locally.
5. Open a pull request describing the problem, the fix, and the test result.

By contributing, you agree that your contributions are licensed under GPL-3.0.
