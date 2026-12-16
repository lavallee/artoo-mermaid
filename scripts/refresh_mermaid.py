#!/usr/bin/env python3
"""Verify or refresh the vendored Mermaid asset and its provenance metadata.

Uses only the Python standard library so ``--verify`` works offline in any
Python 3.12+ environment without extra dependencies.
"""

from __future__ import annotations

import argparse
import hashlib
import os
import re
import stat
import sys
import tempfile
import tomllib
import urllib.error
import urllib.request
from pathlib import Path

USER_AGENT = "artoo-mermaid-refresh"

SOURCE_URLS: dict[str, str] = {
    "jsdelivr": "https://cdn.jsdelivr.net/npm/mermaid@{version}/dist/mermaid.min.js",
    "unpkg": "https://unpkg.com/mermaid@{version}/dist/mermaid.min.js",
}

MERMAID_VERSION_RE = re.compile(
    r'^(MERMAID_VERSION\s*=\s*["\'])([^"\']+)(["\'])',
    re.MULTILINE,
)
SHA256_RE = re.compile(r"sha256:\s*([0-9a-f]{64})")
VERSION_ARG_RE = re.compile(r"\A[0-9]+\.[0-9]+\.[0-9]+(?:[-+][0-9A-Za-z.-]+)?\Z")


def _repo_paths(repo_root: Path) -> dict[str, Path]:
    assets_dir = repo_root / "src" / "artoo_mermaid" / "assets"
    return {
        "init_py": repo_root / "src" / "artoo_mermaid" / "__init__.py",
        "pyproject": repo_root / "pyproject.toml",
        "asset": assets_dir / "mermaid.min.js",
        "notice": assets_dir / "NOTICE.md",
    }


def _read_mermaid_version(init_py: Path) -> str:
    text = init_py.read_text(encoding="utf-8")
    match = MERMAID_VERSION_RE.search(text)
    if match is None:
        raise ValueError(f"Could not find MERMAID_VERSION assignment in {init_py}")
    return match.group(2)


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _version_matches_pep440(project_version: str, mermaid_version: str) -> bool:
    pattern = re.compile(rf"\A{re.escape(mermaid_version)}(?:\.post[0-9]+)?\Z")
    return pattern.fullmatch(project_version) is not None


def verify(repo_root: Path) -> int:
    """Verify vendored asset, NOTICE.md, MERMAID_VERSION, and pyproject.toml offline."""
    paths = _repo_paths(repo_root)
    errors: list[str] = []

    mermaid_version: str | None = None
    if not paths["init_py"].is_file():
        errors.append(f"Missing module file: {paths['init_py']}")
    else:
        try:
            mermaid_version = _read_mermaid_version(paths["init_py"])
        except ValueError as exc:
            errors.append(str(exc))

    digest: str | None = None
    asset_size = 0
    if not paths["asset"].is_file():
        errors.append(f"Missing vendored asset: {paths['asset']}")
    else:
        asset_bytes = paths["asset"].read_bytes()
        asset_size = len(asset_bytes)
        if asset_size == 0:
            errors.append(f"Vendored asset is empty: {paths['asset']}")
        else:
            digest = _sha256_bytes(asset_bytes)

    if not paths["notice"].is_file():
        errors.append(f"Missing provenance notice: {paths['notice']}")
    else:
        notice_text = paths["notice"].read_text(encoding="utf-8")
        if mermaid_version is not None and mermaid_version not in notice_text:
            errors.append(
                f"NOTICE.md does not mention MERMAID_VERSION ({mermaid_version})"
            )
        sha_match = SHA256_RE.search(notice_text)
        if sha_match is None:
            errors.append("NOTICE.md does not record a 64-character sha256 digest")
        elif digest is not None and sha_match.group(1) != digest:
            errors.append(
                "SHA-256 mismatch between mermaid.min.js and NOTICE.md: "
                f"actual={digest}, notice={sha_match.group(1)}"
            )

    project_version: str | None = None
    if not paths["pyproject"].is_file():
        errors.append(f"Missing pyproject.toml: {paths['pyproject']}")
    else:
        pyproject = tomllib.loads(paths["pyproject"].read_text(encoding="utf-8"))
        project_version = pyproject.get("project", {}).get("version")
        if not isinstance(project_version, str):
            errors.append("pyproject.toml is missing [project].version")
        elif mermaid_version is not None and not _version_matches_pep440(
            project_version, mermaid_version
        ):
            errors.append(
                f"pyproject.toml [project].version ({project_version!r}) does not match "
                f"MERMAID_VERSION ({mermaid_version!r}) or '{mermaid_version}.postN'"
            )

    if digest is not None:
        print(f"sha256: {digest}")
    if mermaid_version is not None:
        print(f"mermaid_version: {mermaid_version}")
    if project_version is not None:
        print(f"project_version: {project_version}")
    if asset_size > 0:
        print(f"asset_bytes: {asset_size}")

    if errors:
        print("Verification FAILED:", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    print("Verification OK.")
    return 0


def _render_notice(version: str, source_url: str, digest: str) -> str:
    return (
        "# Vendored asset provenance\n"
        "\n"
        f"- `mermaid.min.js` — Mermaid {version}, MIT licensed\n"
        "  (© Knut Sveidqvist and Mermaid contributors, https://mermaid.js.org)\n"
        f"- Source: {source_url}\n"
        f"- sha256: {digest}\n"
    )


def _update_init_py(text: str, version: str) -> str:
    updated, count = MERMAID_VERSION_RE.subn(rf"\g<1>{version}\g<3>", text, count=1)
    if count != 1:
        raise ValueError("Could not update MERMAID_VERSION in __init__.py")
    return updated


def _update_pyproject_version(text: str, version: str) -> str:
    lines = text.splitlines(keepends=True)
    in_project = False
    replaced = False
    version_line_re = re.compile(r'^(version\s*=\s*["\'])([^"\']+)(["\'].*)$')

    for idx, line in enumerate(lines):
        stripped = line.strip()
        if stripped.startswith("[") and stripped.endswith("]"):
            in_project = stripped == "[project]"
            continue
        if in_project:
            match = version_line_re.match(line.rstrip("\r\n"))
            if match is not None:
                ending = line[len(line.rstrip("\r\n")) :]
                lines[idx] = f"{match.group(1)}{version}{match.group(3)}{ending}"
                replaced = True
                break

    if not replaced:
        raise ValueError("Could not update [project].version in pyproject.toml")
    return "".join(lines)


def _fetch_mermaid(version: str, source: str) -> tuple[str, bytes]:
    url = SOURCE_URLS[source].format(version=version)
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            data = response.read()
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Failed to fetch {url}: {exc}") from exc

    if not data:
        raise RuntimeError(f"Downloaded empty response from {url}")
    return url, data


def _atomic_write_bytes(path: Path, data: bytes) -> None:
    tmp_path: Path | None = None
    existing_mode: int | None = None
    if path.exists():
        existing_mode = stat.S_IMODE(path.stat().st_mode)
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
            tmp_path = Path(tmp.name)
            tmp.write(data)
            tmp.flush()
            os.fsync(tmp.fileno())
        if existing_mode is not None:
            os.chmod(tmp_path, existing_mode)
        os.replace(tmp_path, path)
        tmp_path = None
    finally:
        if tmp_path is not None:
            try:
                tmp_path.unlink()
            except OSError:
                pass


def _atomic_write_text(path: Path, text: str) -> None:
    _atomic_write_bytes(path, text.encode("utf-8"))


def refresh(repo_root: Path, version: str, source: str, dry_run: bool) -> int:
    """Download a Mermaid release and update asset, NOTICE.md, __init__.py, and pyproject.toml."""
    if not VERSION_ARG_RE.fullmatch(version):
        print(f"Invalid Mermaid version string: {version!r}", file=sys.stderr)
        return 1

    paths = _repo_paths(repo_root)
    try:
        source_url, data = _fetch_mermaid(version, source)
    except RuntimeError as exc:
        print(str(exc), file=sys.stderr)
        return 1

    digest = _sha256_bytes(data)
    notice_content = _render_notice(version, source_url, digest)
    init_content = _update_init_py(
        paths["init_py"].read_text(encoding="utf-8"), version
    )
    pyproject_content = _update_pyproject_version(
        paths["pyproject"].read_text(encoding="utf-8"), version
    )

    print(f"source: {source_url}")
    print(f"mermaid_version: {version}")
    print(f"asset_bytes: {len(data)}")
    print(f"sha256: {digest}")

    if dry_run:
        print("Dry run: no files written.")
        print("Would update:")
        for key in ("asset", "notice", "init_py", "pyproject"):
            print(f"  - {paths[key].relative_to(repo_root)}")
        return 0

    _atomic_write_bytes(paths["asset"], data)
    _atomic_write_text(paths["notice"], notice_content)
    _atomic_write_text(paths["init_py"], init_content)
    _atomic_write_text(paths["pyproject"], pyproject_content)
    print("Updated vendored asset and metadata.")
    return verify(repo_root)


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Verify or refresh the vendored Mermaid asset and provenance metadata."
    )
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument(
        "--verify",
        action="store_true",
        help="Offline check of mermaid.min.js, NOTICE.md, MERMAID_VERSION, and pyproject.toml.",
    )
    mode.add_argument(
        "--version",
        metavar="VER",
        help="Fetch upstream Mermaid version VER and update asset and metadata files.",
    )
    parser.add_argument(
        "--source",
        choices=sorted(SOURCE_URLS),
        default="jsdelivr",
        help="Upstream CDN source for --version refresh (default: jsdelivr).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="With --version, fetch and compute SHA-256 without modifying files.",
    )
    parser.add_argument(
        "--repo-root",
        type=Path,
        default=Path(__file__).resolve().parent.parent,
        help="Repository root directory (defaults to parent of scripts/).",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)

    if args.verify:
        if args.dry_run:
            parser.error("--dry-run can only be used with --version")
        return verify(args.repo_root.resolve())

    return refresh(
        repo_root=args.repo_root.resolve(),
        version=args.version,
        source=args.source,
        dry_run=args.dry_run,
    )


if __name__ == "__main__":
    raise SystemExit(main())
