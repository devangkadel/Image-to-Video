# Contributing

1. Read [docs/REQUIREMENTS.md](docs/REQUIREMENTS.md) and [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).
2. Keep changes inside the spec; note ambiguous choices in [docs/DECISIONS.md](docs/DECISIONS.md).
3. Respect layering: `api -> services -> pipeline / storage / db`.
4. Add/adjust tests. Run `make test` and `make lint` — both must pass.
5. Update docs (`docs/API.md` for endpoint changes) and add a line to [CHANGELOG.md](CHANGELOG.md).

Style: ruff (format + lint), mypy, ESLint. No system-installed media tools; pip/npm only.
