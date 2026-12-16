# artoo-mermaid

**Pinned Mermaid diagrams as an offline [artoo](https://github.com/lavallee/artoo) site library.**

`artoo-mermaid` packages an exact upstream [Mermaid](https://mermaid.js.org) build (`mermaid.min.js`) and its license/hash provenance (`NOTICE.md`) behind the `artoo.libraries` Python entry point. Installing it alongside `artoo-artifacts` lets any artoo artifact vendor Mermaid into its own static files so diagrams render offline without CDN drift.

The package version tracks the bundled Mermaid release (currently **11.16.0**). This repository also serves as the minimal reference example of an **external artoo site library**—a separately versioned Python package discovered automatically via `artoo.libraries`.

## Quickstart

Install `artoo-artifacts` with `artoo-mermaid` from PyPI:

```bash
uv tool install artoo-artifacts --with artoo-mermaid
```

Verify that `artoo` discovers the library, then vendor it into an artifact:

```bash
artoo lib list
# ...
# mermaid              11.16.0        .../artoo_mermaid/assets

artoo docs mermaid
# prints library usage and vendoring notes

artoo lib add mermaid
# vendors mermaid.min.js and NOTICE.md into <artifact>/site/lib/mermaid/
```

Once vendored, reference it locally from your artifact HTML:

```html
<script src="lib/mermaid/mermaid.min.js"></script>
<script>mermaid.initialize({ startOnLoad: true });</script>
<pre class="mermaid">
flowchart LR
  A[Artifact] --> B[Offline Mermaid]
</pre>
```

Artoo defaults to its built-in `artoo-diagrams` renderer offline, and uses `artoo-mermaid` when an artifact opts in via `artoo lib add mermaid`. Artifacts stay pinned to the vendored bytes until you deliberately upgrade with:

```bash
artoo lib update mermaid
```

## Non-goals

- **Not a Mermaid fork or wrapper:** Upstream rendering behavior is untouched.
- **Not a CDN proxy or runtime fetcher:** Assets are vendored at build/add time for offline permanence.
- **Not a JavaScript package manager:** Carries one pinned release per package version.
- **Not a diagram authoring or critique tool:** Generation and layout policy belong in artoo generators, not the asset bundle.

## Provenance and verification

Every release records the upstream URL, license, and SHA-256 digest in [`src/artoo_mermaid/assets/NOTICE.md`](src/artoo_mermaid/assets/NOTICE.md) and copies it into each artifact's manifest when vendored. You can verify the bundled asset, notice, and version metadata offline at any time:

```bash
python3 scripts/refresh_mermaid.py --verify
```

## Reference pattern for external site libraries

To expose your own static asset bundle to `artoo`, declare an `artoo.libraries` entry point in `pyproject.toml`:

```toml
[project.entry-points."artoo.libraries"]
my-lib = "my_package:library"
```

And export an `artoo.libraries.Library` instance pointing at your package's `assets/` directory (see [`src/artoo_mermaid/__init__.py`](src/artoo_mermaid/__init__.py)).

## Development

Requires Python 3.12+ and [`uv`](https://docs.astral.sh/uv/):

```bash
uv sync --dev
python3 scripts/refresh_mermaid.py --verify
uv run pytest
uv build
```

See [VISION.md](VISION.md), [ROADMAP.md](ROADMAP.md), and [RELEASING.md](RELEASING.md) for scope, release goals, and the refresh/release runbook.

## License

[MIT](LICENSE) (same as Mermaid).
