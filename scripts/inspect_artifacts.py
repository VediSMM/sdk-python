from __future__ import annotations

import re
import tarfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
REQUIRED_PACKAGE_FILES = {
    "vedismm/__init__.py",
    "vedismm/client.py",
    "vedismm/errors.py",
    "vedismm/helpers.py",
    "vedismm/operations.py",
    "vedismm/py.typed",
    "vedismm/services.py",
    "vedismm/services.pyi",
    "vedismm/types.py",
    "vedismm/webhooks.py",
}
FORBIDDEN_NAMES = ("/.env", "/__pycache__/", ".pyc", ".DS_Store")
FORBIDDEN_CONTENT = (
    re.compile(rb"/(?:Users|home)/[^/\s]+/"),
    re.compile(rb"(?:ghp_|github_pat_)[A-Za-z0-9_]{20,}"),
    re.compile(rb"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
)


def _check_content(name: str, content: bytes) -> None:
    if any(pattern.search(content) for pattern in FORBIDDEN_CONTENT):
        raise SystemExit(f"sensitive content found in artifact member: {name}")


def _check_wheel(path: Path) -> None:
    with zipfile.ZipFile(path) as archive:
        names = set(archive.namelist())
        package_names = {name for name in names if name.startswith("vedismm/")}
        missing = REQUIRED_PACKAGE_FILES - package_names
        if missing:
            raise SystemExit(f"wheel is missing package files: {sorted(missing)}")
        if any(any(marker in name for marker in FORBIDDEN_NAMES) for name in names):
            raise SystemExit("wheel contains a forbidden file")
        for name in names:
            _check_content(name, archive.read(name))


def _check_sdist(path: Path) -> None:
    with tarfile.open(path, "r:gz") as archive:
        members = [member for member in archive.getmembers() if member.isfile()]
        names = {member.name for member in members}
        suffixes = {name.split("/", 1)[-1] for name in names}
        required = {"pyproject.toml", "README.md", "LICENSE", "src/vedismm/services.pyi"}
        missing = required - suffixes
        if missing:
            raise SystemExit(f"sdist is missing files: {sorted(missing)}")
        if any(any(marker in name for marker in FORBIDDEN_NAMES) for name in names):
            raise SystemExit("sdist contains a forbidden file")
        for member in members:
            extracted = archive.extractfile(member)
            if extracted is not None:
                _check_content(member.name, extracted.read())


def main() -> None:
    wheels = sorted(DIST.glob("*.whl"))
    sdists = sorted(DIST.glob("*.tar.gz"))
    if len(wheels) != 1 or len(sdists) != 1:
        raise SystemExit("dist must contain exactly one wheel and one sdist")
    _check_wheel(wheels[0])
    _check_sdist(sdists[0])


if __name__ == "__main__":
    main()
