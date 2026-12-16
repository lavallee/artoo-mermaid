# Releasing `artoo-mermaid`

Concise runbook for upstream Mermaid refreshes and PyPI releases.

## Versioning policy

`artoo-mermaid` mirrors the bundled upstream Mermaid version:

- **Upstream Mermaid bump (`X.Y.Z`)**: When upgrading `mermaid.min.js`, update `MERMAID_VERSION` in `src/artoo_mermaid/__init__.py`, `[project].version` in `pyproject.toml`, `src/artoo_mermaid/assets/mermaid.min.js`, and `src/artoo_mermaid/assets/NOTICE.md` together.
- **Packaging-only release (`X.Y.Z.postN`)**: When changing packaging, metadata, docs, or tooling without changing the bundled Mermaid bytes, keep `MERMAID_VERSION` at `X.Y.Z` and set `[project].version` in `pyproject.toml` to a PEP 440 post-release (for example `11.16.0.post1`). `scripts/refresh_mermaid.py --verify` accepts both `X.Y.Z` and `X.Y.Z.postN`.

## Refreshing upstream Mermaid

1. Preview the upstream download and SHA-256 without modifying files:

   ```bash
   python3 scripts/refresh_mermaid.py --version <X.Y.Z> --dry-run
   ```

2. Apply the refresh (updates `mermaid.min.js`, `NOTICE.md`, `MERMAID_VERSION`, and `pyproject.toml`, then runs `--verify`):

   ```bash
   python3 scripts/refresh_mermaid.py --version <X.Y.Z>
   ```

3. Review the diff: confirm the upstream license is still MIT, `NOTICE.md` records the exact source URL and SHA-256, and `pyproject.toml` matches `MERMAID_VERSION`.

## Local CI checklist

Run these checks from a clean checkout of the exact commit you plan to tag:

```bash
gitleaks git --no-banner
ruff check scripts/refresh_mermaid.py
uv sync --dev
uv run python scripts/refresh_mermaid.py --verify
uv run pytest -v
uv build
python3 -m zipfile -l dist/artoo_mermaid-*.whl
```

Confirm the wheel contains `artoo_mermaid/assets/mermaid.min.js`, `artoo_mermaid/assets/NOTICE.md`, and `artoo_mermaid/README.md`.

## Tagging and publishing

1. Tag the verified commit (matching `[project].version`, including `.postN` when applicable):

   ```bash
   git tag -a vX.Y.Z -m "artoo-mermaid vX.Y.Z"
   git push origin main --tags
   ```

2. Create a GitHub Release for `vX.Y.Z` (or `vX.Y.Z.postN`).
3. Publishing the GitHub Release triggers `.github/workflows/publish.yml`, which runs the test and provenance verification gate (`uv sync --dev`, `scripts/refresh_mermaid.py --verify`, `pytest -v`) before running `uv build` and publishing to PyPI via OIDC trusted publishing (`pypi-artoo-mermaid` environment).
