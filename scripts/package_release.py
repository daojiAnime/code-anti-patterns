#!/usr/bin/env python3
"""Build reproducible Agent Skills Discovery 0.2.0 release artifacts."""

from __future__ import annotations

import argparse
import gzip
import hashlib
import io
import json
import re
import shutil
import sys
import tarfile
import zipfile
from dataclasses import dataclass
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parent.parent
EXPECTED_NAME = "code-anti-patterns"
DISCOVERY_SCHEMA = "https://schemas.agentskills.io/discovery/0.2.0/schema.json"
ZIP_FIXED_TIME = (2026, 1, 1, 0, 0, 0)
NAME_PATTERN = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
REQUIRED_FILES = (
    "SKILL.md",
    "SOURCES.toml",
    "LICENSE",
    "README.md",
    "README.zh-CN.md",
    "agents/openai.yaml",
    "scripts/build_references.py",
    "scripts/scan_blindspots.py",
)

@dataclass(frozen=True)
class SkillMetadata:
    name: str
    description: str
    version: str

def _write_line(message: str, *, err: bool = False) -> None:
    stream = sys.stderr if err else sys.stdout
    stream.write(f"{message}\n")

def _unquote(raw: str) -> str:
    value = raw.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
        return value[1:-1]
    return value

def parse_skill_metadata(skill_md: Path) -> SkillMetadata:
    text = skill_md.read_text(encoding="utf-8").lstrip("\ufeff").replace("\r\n", "\n")
    match = re.match(r"^---\n([\s\S]*?)\n---\n", text)
    if match is None:
        raise ValueError(f"Missing YAML frontmatter in {skill_md}")
    frontmatter = match.group(1)
    name_m = re.search(r"^name:\s*(.+)$", frontmatter, flags=re.MULTILINE)
    desc_m = re.search(r"^description:\s*(.+)$", frontmatter, flags=re.MULTILINE)
    ver_m = re.search(r"^\s+version:\s*(.+)$", frontmatter, flags=re.MULTILINE)
    if name_m is None or desc_m is None or ver_m is None:
        raise ValueError("Frontmatter must declare name, description, and metadata.version")
    name = _unquote(name_m.group(1))
    description = _unquote(desc_m.group(1))
    version = _unquote(ver_m.group(1))
    if name != EXPECTED_NAME or len(name) > 64 or not NAME_PATTERN.match(name):
        raise ValueError(f"Invalid skill name: {name!r}")
    if not description or len(description) > 1024:
        raise ValueError(f"Skill description length must be 1..1024, got {len(description)}")
    return SkillMetadata(name=name, description=description, version=version)

def verify_package_version(skill_root: Path, expected_version: str) -> None:
    pkg_path = skill_root / "package.json"
    pkg_data = json.loads(pkg_path.read_text(encoding="utf-8"))
    pkg_version = str(pkg_data.get("version", ""))
    if pkg_version != expected_version:
        raise ValueError(f"Version mismatch: SKILL.md={expected_version} package.json={pkg_version}")

def collect_release_files(skill_root: Path) -> list[str]:
    rels: set[str] = set()
    for rel in REQUIRED_FILES:
        path = skill_root / rel
        if not path.is_file():
            raise FileNotFoundError(f"Required release file missing: {rel}")
        rels.add(rel)
    refs_dir = skill_root / "references"
    for ref_file in sorted(refs_dir.rglob("*.md")):
        if ref_file.is_file():
            rels.add(ref_file.relative_to(skill_root).as_posix())
    return sorted(rels)

def _build_tar_gz(skill_root: Path, files: list[str], out_path: Path) -> bytes:
    buf = io.BytesIO()
    with (
        gzip.GzipFile(filename="", mode="wb", fileobj=buf, compresslevel=9, mtime=0) as gz,
        tarfile.open(fileobj=gz, mode="w", format=tarfile.USTAR_FORMAT) as tf,
    ):
        for rel in files:
            data = (skill_root / rel).read_bytes()
            info = tarfile.TarInfo(name=rel)
            info.size = len(data)
            info.mtime = 0
            info.uid = 0
            info.gid = 0
            info.uname = ""
            info.gname = ""
            info.mode = 0o755 if rel.endswith(".py") else 0o644
            tf.addfile(info, io.BytesIO(data))
    archive = buf.getvalue()
    out_path.write_bytes(archive)
    return archive

def _build_zip(skill_root: Path, files: list[str], out_path: Path) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, mode="w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for rel in files:
            data = (skill_root / rel).read_bytes()
            info = zipfile.ZipInfo(filename=rel, date_time=ZIP_FIXED_TIME)
            info.external_attr = (0o755 if rel.endswith(".py") else 0o644) << 16
            zf.writestr(info, data)
    archive = buf.getvalue()
    out_path.write_bytes(archive)
    return archive

def _sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()

def build_release(skill_root: Path, out_dir: Path, base_url: str) -> None:
    meta = parse_skill_metadata(skill_root / "SKILL.md")
    verify_package_version(skill_root, meta.version)
    sys.path.insert(0, str(skill_root / "scripts"))
    import build_references

    if build_references.check() != 0:
        raise RuntimeError("Reference integrity check failed; aborting release build.")
    files = collect_release_files(skill_root)
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    tar_name = f"{meta.name}.tar.gz"
    zip_name = f"{meta.name}.zip"
    tar_bytes = _build_tar_gz(skill_root, files, out_dir / tar_name)
    zip_bytes = _build_zip(skill_root, files, out_dir / zip_name)
    tar_sha = _sha256_hex(tar_bytes)
    zip_sha = _sha256_hex(zip_bytes)

    clean_base = base_url.rstrip("/")
    index = {
        "$schema": DISCOVERY_SCHEMA,
        "skills": [
            {
                "name": meta.name,
                "description": meta.description,
                "type": "archive",
                "url": f"{clean_base}/{tar_name}",
                "digest": f"sha256:{tar_sha}",
            }
        ],
    }
    index_bytes = (json.dumps(index, indent=2) + "\n").encode("utf-8")
    (out_dir / "index.json").write_bytes(index_bytes)
    checksums = (
        f"{tar_sha}  {tar_name}\n"
        f"{zip_sha}  {zip_name}\n"
        f"{_sha256_hex(index_bytes)}  index.json\n"
    )
    (out_dir / "SHA256SUMS.txt").write_text(checksums, encoding="utf-8")
    _write_line(f"[PACKAGED] {meta.name} v{meta.version} ({len(files)} files) -> {out_dir}")

def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--print-version", action="store_true", help="Validate metadata and print version.")
    parser.add_argument("--out-dir", type=Path, default=SKILL_ROOT / "dist", help="Output directory for artifacts.")
    parser.add_argument(
        "--base-url",
        default="https://example.com/releases/download/v2.0.0",
        help="Base URL for discovery index artifact links.",
    )
    return parser.parse_args(argv)

def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    meta = parse_skill_metadata(SKILL_ROOT / "SKILL.md")
    verify_package_version(SKILL_ROOT, meta.version)
    if args.print_version:
        _write_line(meta.version)
        return 0
    build_release(SKILL_ROOT, Path(args.out_dir), str(args.base_url))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
