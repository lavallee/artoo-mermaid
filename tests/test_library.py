"""Contract and provenance checks for the artoo-mermaid site library."""

from __future__ import annotations

import hashlib
import importlib.metadata
import re
import tomllib
from pathlib import Path

import pytest

import artoo_mermaid

REPO_ROOT = Path(__file__).resolve().parent.parent


def _matches_mermaid_version(package_version: str, mermaid_version: str) -> bool:
    """Return True if package_version equals mermaid_version or a PEP 440 .postN release of it."""
    pattern = rf"{re.escape(mermaid_version)}(?:\.post[0-9]+)?"
    return re.fullmatch(pattern, package_version) is not None


def test_library_contract() -> None:
    lib = artoo_mermaid.library
    assert lib.name == "mermaid"
    assert lib.version == artoo_mermaid.MERMAID_VERSION
    assert lib.root.is_dir()
    assert (lib.root / "mermaid.min.js").is_file()
    assert (lib.root / "NOTICE.md").is_file()
    assert isinstance(lib.summary, str) and lib.summary.strip()
    assert "mermaid" in lib.classes and lib.classes["mermaid"].strip()
    assert lib.vendored == ("mermaid.min.js",)
    assert lib.reference == REPO_ROOT / "src" / "artoo_mermaid" / "README.md"
    assert lib.reference.is_file()


def test_package_version_matches_mermaid_version() -> None:
    pyproject = tomllib.loads((REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    package_version = pyproject["project"]["version"]
    assert _matches_mermaid_version(package_version, artoo_mermaid.MERMAID_VERSION), (
        f"pyproject.toml version {package_version!r} must match "
        f"{artoo_mermaid.MERMAID_VERSION!r} or {artoo_mermaid.MERMAID_VERSION + '.postN'!r}"
    )


@pytest.mark.parametrize(
    ("package_version", "mermaid_version", "expected"),
    [
        ("11.16.0", "11.16.0", True),
        ("11.16.0.post1", "11.16.0", True),
        ("11.16.0.post0", "11.16.0", True),
        ("11.16.0.post12", "11.16.0", True),
        ("11.15.0", "11.16.0", False),
        ("11.16.1", "11.16.0", False),
        ("11.16.0.post", "11.16.0", False),
        ("11.16.0post1", "11.16.0", False),
        ("11.16.0.dev1", "11.16.0", False),
        ("11.16.0.post1.dev0", "11.16.0", False),
    ],
)
def test_package_version_policy(package_version: str, mermaid_version: str, expected: bool) -> None:
    assert _matches_mermaid_version(package_version, mermaid_version) is expected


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
