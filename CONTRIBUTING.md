# Contributing to POForge

Thanks for your interest in improving POForge! This project is fully
zero-dependency and offline-first, so contributions should keep that principle.

## Ground rules

- **No runtime dependencies.** POForge must run on a stock Python >= 3.8.
- **Deterministic output.** The same input must always produce byte-identical output.
- **Tests first.** Every bug fix or feature must come with unit tests.

## Development setup

```bash
git clone https://github.com/gitstq/POForge.git
cd POForge
python3.11 -m unittest discover -s tests -v
```

No `pip install` is required for development.

## Commit convention

We follow the Angular commit convention:

- `feat: ...` — new feature
- `fix: ...` — bug fix
- `docs: ...` — documentation only
- `refactor: ...` — code change that neither fixes a bug nor adds a feature
- `test: ...` — adding or fixing tests
- `chore: ...` — maintenance

## Pull request checklist

- [ ] `python3.11 -m unittest discover -s tests` passes
- [ ] New behavior is covered by tests
- [ ] Docs (all three READMEs) updated if behavior changed
- [ ] Commit message follows the convention above

## Reporting issues

Please include a minimal `.po` snippet that reproduces the problem, the
POForge version (`pforge version`), and your Python version.
