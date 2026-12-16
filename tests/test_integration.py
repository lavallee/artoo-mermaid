"""Integration tests for the artoo-mermaid <-> artoo-artifacts lifecycle."""

from __future__ import annotations

import shutil
import tomllib
from pathlib import Path

import artoo.docs
import artoo.libraries
import artoo.manifest
import artoo.verify
from artoo.manifest import Manifest

import artoo_mermaid

SAMPLE_HTML = """\
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>Mermaid Integration Test</title>
</head>
<body>
  <main>
    <h1>Mermaid Diagram</h1>
    <pre class="mermaid">
      accTitle: Simple flow
      accDescr: Node A points to Node B
      graph LR
        A --> B
    </pre>
  </main>
  <script src="lib/mermaid/mermaid.min.js"></script>
</body>
</html>
"""


def _scaffold_artifact(root: Path) -> Manifest:
    """Create a minimal valid artifact.toml and site/index.html in root."""
    site_dir = root / "site"
    site_dir.mkdir(parents=True, exist_ok=True)
    (site_dir / "index.html").write_text(SAMPLE_HTML, encoding="utf-8")

    manifest = Manifest(
        slug="mermaid-integration-test",
        title="Mermaid Integration Test",
        kind="report",
        status="draft",
    )
    manifest.save(root / "artifact.toml")
    return artoo.manifest.load(root / "artifact.toml")


def _mermaid_status(manifest: Manifest) -> dict:
    rows = artoo.libraries.status(manifest)
    mermaid_rows = [row for row in rows if row["name"] == "mermaid"]
    assert len(mermaid_rows) == 1
    return mermaid_rows[0]


def test_add_status_drift_and_update_lifecycle(tmp_path: Path) -> None:
    manifest = _scaffold_artifact(tmp_path)

    # 1. Add mermaid library and verify vendored files + manifest provenance + intact status.
    record = artoo.libraries.add(manifest, "mermaid")
    vendored_dir = tmp_path / "site" / "lib" / "mermaid"
    vendored_js = vendored_dir / "mermaid.min.js"

    assert vendored_js.is_file()
    assert (vendored_dir / "NOTICE.md").is_file()
    assert record["name"] == "mermaid"
    assert record["version"] == artoo_mermaid.MERMAID_VERSION
    assert record["sha256"] == artoo.libraries.tree_hash(vendored_dir)

    raw_toml = tomllib.loads((tmp_path / "artifact.toml").read_text(encoding="utf-8"))
    recorded = [entry for entry in raw_toml["libraries"] if entry["name"] == "mermaid"]
    assert len(recorded) == 1
    assert recorded[0]["version"] == artoo_mermaid.MERMAID_VERSION
    assert recorded[0]["sha256"] == record["sha256"]

    reloaded = artoo.manifest.load(tmp_path / "artifact.toml")
    assert _mermaid_status(reloaded) == {
        "name": "mermaid",
        "version": artoo_mermaid.MERMAID_VERSION,
        "state": "intact",
    }

    # 2. Modify vendored mermaid.min.js -> status reports modified.
    vendored_js.write_text(vendored_js.read_text(encoding="utf-8") + "\n// drift\n", encoding="utf-8")
    assert _mermaid_status(reloaded)["state"] == "modified"

    # 3. Delete vendored mermaid.min.js -> drift detected (modified); remove vendored dir -> missing.
    vendored_js.unlink()
    assert _mermaid_status(reloaded)["state"] == "modified"

    shutil.rmtree(vendored_dir)
    assert _mermaid_status(reloaded)["state"] == "missing"

    # 4. Restore vendored files and rewrite artifact.toml with an older version -> outdated.
    artoo.libraries.add(reloaded, "mermaid")
    manifest_path = tmp_path / "artifact.toml"
    manifest_text = manifest_path.read_text(encoding="utf-8")
    manifest_path.write_text(
        manifest_text.replace(f'version = "{artoo_mermaid.MERMAID_VERSION}"', 'version = "11.0.0"', 1),
        encoding="utf-8",
    )

    outdated_manifest = artoo.manifest.load(manifest_path)
    outdated_row = _mermaid_status(outdated_manifest)
    assert outdated_row["version"] == "11.0.0"
    assert outdated_row["state"].startswith("outdated")
    assert artoo_mermaid.MERMAID_VERSION in outdated_row["state"]

    # 5. Update -> returns to intact at current MERMAID_VERSION.
    updated_record = artoo.libraries.update(outdated_manifest, "mermaid")
    assert updated_record["version"] == artoo_mermaid.MERMAID_VERSION
    assert updated_record["sha256"] == artoo.libraries.tree_hash(vendored_dir)

    final_manifest = artoo.manifest.load(manifest_path)
    assert _mermaid_status(final_manifest) == {
        "name": "mermaid",
        "version": artoo_mermaid.MERMAID_VERSION,
        "state": "intact",
    }


def test_docs_render_mermaid() -> None:
    rendered = artoo.docs.render("mermaid")
    assert rendered.strip()
    assert artoo_mermaid.MERMAID_VERSION in rendered
    assert "mermaid" in rendered.lower()
    assert artoo_mermaid.library.summary in rendered
    assert "artoo lib add mermaid" in rendered
    assert "NOTICE.md" in rendered
    assert "## Class vocabulary" in rendered
    assert "`mermaid`" in rendered


def test_verify_static_passes_with_vendored_mermaid(tmp_path: Path) -> None:
    manifest = _scaffold_artifact(tmp_path)
    artoo.libraries.add(manifest, "mermaid")

    result = artoo.verify.static(artoo.manifest.load(tmp_path / "artifact.toml"))
    assert result.ok, f"Expected static verification to pass, got problems: {result.problems}"
    assert result.problems == []
