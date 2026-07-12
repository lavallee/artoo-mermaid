# Vision — artoo-mermaid

**North star:** Artoo artifacts can carry rich Mermaid diagrams offline for
years, with the exact upstream bytes and license provenance they were built
against.

**North-star metric:** verified offline diagram bundles — published artifacts
using this library that render without network access and whose vendored hash
matches the version recorded in their manifest.

## Strategy bets

- **One upstream version, one package version.** The package version tracks the
  bundled Mermaid release so upgrades are explicit and reviewable.
- **Vendoring is the product.** The value is reproducible bytes, notices, and
  hashes exposed through Artoo's library contract, not a new Mermaid wrapper.
- **Tiny reference implementations matter.** This repo proves an external site
  library can remain independently released while integrating cleanly with
  Artoo.

## Non-goals

- Forking Mermaid or changing its rendering semantics.
- Serving assets from a CDN or at runtime.
- Becoming a general JavaScript package manager.
- Adding diagram authoring or critique features that belong in generators.

## Engine map

- The pinned Mermaid distribution and `NOTICE.md` establish custody.
- The `artoo.libraries` entry point exposes the asset bundle.
- Artoo copies and records the bundle in each artifact manifest.
- Offline rendering and hash checks prove the contract from package to site.
