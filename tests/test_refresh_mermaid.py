"""Offline tests for scripts/refresh_mermaid.py."""

from __future__ import annotations

import hashlib
import importlib.util
from pathlib import Path
from types import ModuleType

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT_PATH = REPO_ROOT / "scripts" / "refresh_mermaid.py"


def _load_refresh_module() -> ModuleType:
    spec = importlib.util.spec_from_file_location("refresh_mermaid", SCRIPT_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


refresh_mermaid = _load_refresh_module()


def _make_temp_repo(
    tmp_path: Path,
    *,
    mermaid_version: str = "11.16.0",
    project_version: str = "11.16.0",
    asset_bytes: bytes = b"console.log('mermaid');\n",
    notice_text: str | None = None,
) -> Path:
    assets_dir = tmp_path / "src" / "artoo_mermaid" / "assets"
    assets_dir.mkdir(parents=True, exist_ok=True)
    digest = hashlib.sha256(asset_bytes).hexdigest()

    (assets_dir / "mermaid.min.js").write_bytes(asset_bytes)
    if notice_text is None:
        notice_text = refresh_mermaid._render_notice(
            mermaid_version,
            f"https://cdn.jsdelivr.net/npm/mermaid@{mermaid_version}/dist/mermaid.min.js",
            digest,
        )
    (assets_dir / "NOTICE.md").write_text(notice_text, encoding="utf-8")
    (tmp_path / "src" / "artoo_mermaid" / "__init__.py").write_text(
        f'MERMAID_VERSION = "{mermaid_version}"\n',
        encoding="utf-8",
    )
    (tmp_path / "pyproject.toml").write_text(
        f'[project]\nname = "artoo-mermaid"\nversion = "{project_version}"\n',
        encoding="utf-8",
    )
    return tmp_path


def test_verify_passes_on_real_repo() -> None:
    assert refresh_mermaid.main(["--verify", "--repo-root", str(REPO_ROOT)]) == 0


def test_verify_catches_sha256_drift(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = _make_temp_repo(tmp_path)
    asset = repo / "src" / "artoo_mermaid" / "assets" / "mermaid.min.js"
    asset.write_bytes(asset.read_bytes() + b"// tampered\n")

    rc = refresh_mermaid.verify(repo)
    assert rc == 1
    assert "SHA-256 mismatch" in capsys.readouterr().err


def test_verify_catches_notice_drift(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = _make_temp_repo(tmp_path)
    notice = repo / "src" / "artoo_mermaid" / "assets" / "NOTICE.md"
    notice.write_text("# Vendored asset provenance\n- Mermaid 10.0.0\n", encoding="utf-8")

    rc = refresh_mermaid.verify(repo)
    assert rc == 1
    err = capsys.readouterr().err
    assert "does not mention MERMAID_VERSION" in err
    assert "does not record a 64-character sha256 digest" in err


@pytest.mark.parametrize(
    ("project_version", "mermaid_version", "expected"),
    [
        ("11.16.0", "11.16.0", True),
        ("11.16.0.post1", "11.16.0", True),
        ("11.16.0.post42", "11.16.0", True),
        ("11.15.0", "11.16.0", False),
        ("11.16.1", "11.16.0", False),
        ("11.16.0.post1\n", "11.16.0", False),
        ("11.16.0.post١", "11.16.0", False),
        ("11.16.0.dev1", "11.16.0", False),
    ],
)
def test_version_matches_pep440(
    project_version: str, mermaid_version: str, expected: bool
) -> None:
    assert refresh_mermaid._version_matches_pep440(project_version, mermaid_version) is expected


def test_verify_accepts_post1_and_rejects_mismatched_version(tmp_path: Path) -> None:
    ok_repo = _make_temp_repo(tmp_path / "ok", mermaid_version="11.16.0", project_version="11.16.0.post1")
    assert refresh_mermaid.verify(ok_repo) == 0

    bad_repo = _make_temp_repo(tmp_path / "bad", mermaid_version="11.16.0", project_version="11.15.0")
    assert refresh_mermaid.verify(bad_repo) == 1


@pytest.mark.parametrize(
    "bad_version",
    [
        "11.16.0\n",
        "11.16.0\r\n",
        "١١.16.0",
        "11.١٦.0",
        "11.16.٠",
        "11.16",
        "v11.16.0",
        "",
    ],
)
def test_refresh_rejects_invalid_versions_without_fetching(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    bad_version: str,
) -> None:
    repo = _make_temp_repo(tmp_path)

    def _fail_fetch(version: str, source: str) -> tuple[str, bytes]:
        raise AssertionError("network fetch must not be called for invalid version")

    monkeypatch.setattr(refresh_mermaid, "_fetch_mermaid", _fail_fetch)

    rc = refresh_mermaid.refresh(repo, version=bad_version, source="jsdelivr", dry_run=True)
    assert rc == 1
    assert "Invalid Mermaid version string" in capsys.readouterr().err


def test_dry_run_mutates_zero_files(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    repo = _make_temp_repo(tmp_path)
    tracked = refresh_mermaid._repo_paths(repo)
    before = {key: path.read_bytes() for key, path in tracked.items()}

    def _fake_fetch(version: str, source: str) -> tuple[str, bytes]:
        return (
            f"https://cdn.jsdelivr.net/npm/mermaid@{version}/dist/mermaid.min.js",
            b"console.log('new mermaid');\n",
        )

    monkeypatch.setattr(refresh_mermaid, "_fetch_mermaid", _fake_fetch)

    rc = refresh_mermaid.main(
        ["--version", "12.0.0", "--dry-run", "--repo-root", str(repo)]
    )
    assert rc == 0
    after = {key: path.read_bytes() for key, path in tracked.items()}
    assert after == before


def test_refresh_updates_files_atomically_and_verifies(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    repo = _make_temp_repo(tmp_path)
    new_bytes = b"console.log('mermaid 12.0.0');\n"

    def _fake_fetch(version: str, source: str) -> tuple[str, bytes]:
        return (
            f"https://cdn.jsdelivr.net/npm/mermaid@{version}/dist/mermaid.min.js",
            new_bytes,
        )

    monkeypatch.setattr(refresh_mermaid, "_fetch_mermaid", _fake_fetch)

    rc = refresh_mermaid.main(["--version", "12.0.0", "--repo-root", str(repo)])
    assert rc == 0
    tracked = refresh_mermaid._repo_paths(repo)
    assert tracked["asset"].read_bytes() == new_bytes
    assert 'MERMAID_VERSION = "12.0.0"' in tracked["init_py"].read_text(encoding="utf-8")
    assert 'version = "12.0.0"' in tracked["pyproject"].read_text(encoding="utf-8")
    assert hashlib.sha256(new_bytes).hexdigest() in tracked["notice"].read_text(encoding="utf-8")
