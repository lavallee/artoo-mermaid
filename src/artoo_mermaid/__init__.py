"""artoo-mermaid: Mermaid diagrams as an artoo site library.

Vendors a pinned ``mermaid.min.js`` into artifacts (``artoo lib add
mermaid``) so diagram rendering works offline and stays stable — no CDN
fetch at generate time, upgrades only when you re-vendor deliberately.

The package version tracks the bundled Mermaid version.
"""

from pathlib import Path

from artoo.libraries import Library

MERMAID_VERSION = "11.16.0"

library = Library(
    name="mermaid",
    version=MERMAID_VERSION,
    root=Path(__file__).parent / "assets",
    summary="Offline Mermaid.js diagrams rendered from a pinned, vendored mermaid.min.js bundle with hash provenance.",
    classes={
        "mermaid": "Diagram source container (typically `<pre class=\"mermaid\">`) rendered into an inline SVG by `mermaid.min.js`.",
    },
    vendored=("mermaid.min.js",),
)
