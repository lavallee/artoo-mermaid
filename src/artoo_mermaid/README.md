# mermaid

Vendors a pinned upstream [Mermaid](https://mermaid.js.org) browser bundle into an artifact at `site/lib/mermaid/` so diagrams render offline without CDN fetches or version drift.

| file | role |
|------|------|
| `mermaid.min.js` | Upstream Mermaid browser bundle (MIT), pinned byte-for-byte |
| `NOTICE.md` | Upstream source URL, license attribution, and SHA-256 digest |

## Lifecycle

Vendor the library into an artifact, check its integrity against the manifest, and upgrade deliberately when a newer `artoo-mermaid` release is installed:

```bash
artoo lib add mermaid
artoo lib status
artoo lib update mermaid
```

- `artoo lib add mermaid` copies `mermaid.min.js` and `NOTICE.md` into `site/lib/mermaid/` and records the version and tree hash in `artifact.toml`.
- `artoo lib status` reports whether the vendored files are `intact`, `modified`, `missing`, or `outdated`.
- `artoo lib update mermaid` re-vendors from the currently installed `artoo-mermaid` package.

## Offline HTML usage

Load the vendored script locally and place diagram source inside a `.mermaid` element (typically `<pre class="mermaid">` so the source stays readable if JavaScript is disabled):

```html
<script src="lib/mermaid/mermaid.min.js"></script>
<script>mermaid.initialize({ startOnLoad: true });</script>
<pre class="mermaid">
flowchart LR
  A[Artifact] --> B[Offline Mermaid]
</pre>
```

## Provenance

`NOTICE.md` ships beside `mermaid.min.js` in every vendored copy and records the exact upstream URL, MIT license notice, and SHA-256 checksum of the bundled file. Artifacts stay pinned to those bytes until you run `artoo lib update mermaid`.
