"""Contract and provenance checks for the artoo-mermaid site library."""

from __future__ import annotations

import hashlib
import importlib.metadata
import re
import tomllib
from pathlib import Path

import artoo_mermaid

REPO_ROOT = Path(__file__).resolve().parent.parent


def test_library_contract() -> None:
    lib = artoo_mermaid.library
    assert lib.name == "mermaid"
    assert lib.version == artoo_mermaid.MERMAID_VERSION
    assert lib.root.is_dir()
    assert (lib.root / "mermaid.min.js").is_file()
    assert (lib.root / "NOTICE.md").is_file()


def test_package_version_matches_mermaid_version() -> None:
    pyproject = tomllib.loads((REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert pyproject["project"]["version"] == artoo_mermaid.MERMAID_VERSION


def test_asset_sha256_matches_notice() -> None:
    root = artoo_mermaid.library.root
    notice = (root / "NOTICE.md").read_text(encoding="utf-8")
    match = re.search(r"sha256:\s*([0-9a-f]{64})", notice)
    assert match is not None, "NOTICE.md must record a 64-character sha256 digest"

    digest = hashlib.sha256((root / "mermaid.min.js").read_bytes()).hexdigest()
    assert digest == match.group(1)
    assert artoo_mermaid.MERMAID_VERSION in notice


def test_artoo_libraries_entry_point() -> None:
    eps = importlib.metadata.entry_points(group="artoo.libraries")
    mermaid_eps = [ep for ep in eps if ep.name == "mermaid"]
    assert len(mermaid_eps) == 1
    loaded = mermaid_eps[0].load()
    assert loaded == artoo_mermaid.library
