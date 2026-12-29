#!/usr/bin/env python3
"""Compile and verify multi-source community anti-pattern references from SOURCES.toml.

Pulls and converts authoritative rules from:
- Local compiler/linter introspection (`ruff rule --all --output-format json`, `cargo clippy --explain`)
- Official web HTML style guides (`google.github.io/styleguide/{pyguide,tsguide}.html`)
- Official plain-text LLM feeds (`microsoft.github.io/rust-guidelines/agents/all.txt`, `eslint-react.xyz/llms-full.txt`)
- Official MDX rule docs (`react.dev`, `typescript-eslint`)
- Commit-pinned high-signal engineering repositories

Strips CLI/install/config/MDX/Sandpack boilerplate so every generated Markdown file is pure review signal.
"""

from __future__ import annotations

import argparse
import hashlib
import html
import json
import re
import shutil
import subprocess
import sys
import tomllib
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

SKILL_ROOT = Path(__file__).resolve().parent.parent
SOURCES_PATH = SKILL_ROOT / "SOURCES.toml"
PROVENANCE_PREFIX = "<!-- COMPILED-REFERENCE:"

_HTTP_CACHE: dict[str, str] = {}

def _write_line(message: str, *, err: bool = False) -> None:
    stream = sys.stderr if err else sys.stdout
    stream.write(f"{message}\n")

def _fetch_url(url: str, timeout: int = 30) -> str:
    if url in _HTTP_CACHE:
        return _HTTP_CACHE[url]
    curl_bin = shutil.which("curl") or "/usr/bin/curl"
    proc = subprocess.run(
        [curl_bin, "-fsSL", "--max-time", str(timeout), url],
        check=True,
        capture_output=True,
        text=True,
    )
    text = proc.stdout.lstrip("\ufeff").replace("\r\n", "\n")
    _HTTP_CACHE[url] = text
    return text

def _strip_frontmatter(raw: str) -> str:
    normalized = raw.lstrip("\ufeff").replace("\r\n", "\n")
    if normalized.startswith("---\n"):
        end = normalized.find("\n---\n", 4)
        if end != -1:
            return normalized[end + 5 :].lstrip("\n")
    return normalized

def _collapse_blank_lines(text: str) -> str:
    cleaned = re.sub(r"[ \t]+\n", "\n", text)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
    return cleaned.strip() + "\n"

def _build_authored(entry: dict[str, Any]) -> str:
    """Read an authored local reference Markdown file and strip its provenance header."""
    target_path = SKILL_ROOT / str(entry["target"])
    raw = target_path.read_text(encoding="utf-8").lstrip("\ufeff").replace("\r\n", "\n")
    if raw.startswith(PROVENANCE_PREFIX):
        first_nl = raw.find("\n")
        raw = raw[first_nl + 1 :].lstrip("\n") if first_nl != -1 else ""
    return _collapse_blank_lines(_strip_frontmatter(raw))

# ---------------------------------------------------------------------------
# 1. Markdown slice / concat / anti-slop cleaner
# ---------------------------------------------------------------------------

def _build_markdown_slice(entry: dict[str, Any]) -> str:
    body = _strip_frontmatter(_fetch_url(str(entry["origin"])))
    start_heading = entry.get("start_heading")
    end_heading = entry.get("end_heading")
    if isinstance(start_heading, str) and start_heading in body:
        body = body[body.index(start_heading) :]
    if isinstance(end_heading, str) and end_heading in body:
        body = body[: body.index(end_heading)]
    return _collapse_blank_lines(f"# {entry['title']}\n\n{body}")

def _build_markdown_concat(entry: dict[str, Any]) -> str:
    parts = [f"# {entry['title']}"]
    for url in entry["urls"]:
        chunk = _strip_frontmatter(_fetch_url(str(url))).strip()
        parts.append(chunk)
    return _collapse_blank_lines("\n\n---\n\n".join(parts))

def _build_anti_slop_clean(entry: dict[str, Any]) -> str:
    """Extract only generic TypeScript rules + violation examples from dmmulroy/anti-slop."""
    raw = _strip_frontmatter(_fetch_url(str(entry["origin"])))
    if "### Generic rules" in raw:
        raw = raw[raw.index("### Generic rules") :]
    if "## Development" in raw:
        raw = raw[: raw.index("## Development")]
    # Drop Effect-TS framework-specific subsections and formatting-only spacing rule
    raw = re.sub(r"### Effect rules[\s\S]*?(?=### Analysis boundaries|## Violation examples)", "", raw)
    raw = re.sub(r"### Effect:[^\n]*\n[\s\S]*?(?=### `no-unknown-parameters`)", "", raw)
    raw = re.sub(r"### `require-readable-spacing`[\s\S]*?(?=### `require-safety-comment-for-type-assertion`)", "", raw)
    return _collapse_blank_lines(f"# {entry['title']}\n\n{raw}")

# ---------------------------------------------------------------------------
# 2. Local Ruff JSON rule compiler
# ---------------------------------------------------------------------------

def _build_ruff_json(entry: dict[str, Any]) -> str:
    ruff_bin = shutil.which("ruff")
    cmd = [ruff_bin, "rule", "--all", "--output-format", "json"] if ruff_bin else [
        shutil.which("uv") or "uv",
        "run",
        "ruff",
        "rule",
        "--all",
        "--output-format",
        "json",
    ]
    proc = subprocess.run(cmd, check=True, capture_output=True, text=True)
    by_code: dict[str, dict[str, Any]] = {
        item["code"]: item for item in json.loads(proc.stdout)
    }
    sections = [f"# {entry['title']}"]
    for code in entry["items"]:
        rule = by_code[code]
        explanation = str(rule.get("explanation") or rule.get("summary") or "").strip()
        # Drop trailing "## Options" / "## References" boilerplate to keep high signal density
        explanation = re.sub(r"\n## (?:Options|References)\b[\s\S]*$", "", explanation).strip()
        # Demote internal ## headings inside explanation to ###
        explanation = re.sub(r"^## ", "### ", explanation, flags=re.MULTILINE)
        sections.append(f"## `{code}` — `{rule['name']}` (upstream: `{rule['linter']}`)\n\n{explanation}")
    return _collapse_blank_lines("\n\n---\n\n".join(sections))

# ---------------------------------------------------------------------------
# 3. Local Cargo Clippy --explain compiler
# ---------------------------------------------------------------------------

def _build_clippy_explain(entry: dict[str, Any]) -> str:
    cargo_bin = shutil.which("cargo") or "cargo"
    sections = [f"# {entry['title']}"]
    for lint in entry["items"]:
        proc = subprocess.run(
            [cargo_bin, "clippy", "--explain", str(lint)],
            check=True,
            capture_output=True,
            text=True,
        )
        body = proc.stdout.strip()
        body = re.sub(r"\n### Configuration\b[\s\S]*$", "", body).strip()
        sections.append(f"## `clippy::{lint}`\n\n{body}")
    return _collapse_blank_lines("\n\n---\n\n".join(sections))

# ---------------------------------------------------------------------------
# 4. Microsoft Pragmatic Rust Guidelines text compiler
# ---------------------------------------------------------------------------

def _build_ms_rust_txt(entry: dict[str, Any]) -> str:
    raw = _fetch_url(str(entry["origin"]))
    wanted = set(entry["items"])
    # Split on level-2 guideline headings: `## Title (M-ID) { #M-ID }`
    pattern = re.compile(r"^## ([^\n]+?\((M-[A-Z0-9-]+)\)[^\n]*)\n", flags=re.MULTILINE)
    matches = list(pattern.finditer(raw))
    sections = [f"# {entry['title']}"]
    for idx, match in enumerate(matches):
        rule_id = match.group(2)
        if rule_id not in wanted:
            continue
        start = match.end()
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(raw)
        chunk = raw[start:end].strip()
        # Strip trailing next-chapter `# Heading` lines if present at boundary
        chunk = re.sub(r"\n---\s*\n+# [^\n]+\s*$", "", chunk).strip()
        chunk = re.sub(r"<why>(.*?)</why>", r"**Why:** \1", chunk, flags=re.DOTALL)
        title_clean = re.sub(r"\s*\{[^}]*\}\s*$", "", match.group(1)).strip()
        sections.append(f"## {title_clean}\n\n{chunk}")
    return _collapse_blank_lines("\n\n---\n\n".join(sections))

# ---------------------------------------------------------------------------
# 5. Google Style Guide HTML section -> clean Markdown converter
# ---------------------------------------------------------------------------

class _StyleGuideHTMLConverter(HTMLParser):
    """Lightweight DOM-stream converter for Google Style Guide HTML sections."""

    def __init__(self, code_lang: str) -> None:
        super().__init__(convert_charrefs=False)
        self._code_lang = code_lang
        self.sections: list[tuple[int, str, str]] = []
        self._skip_depth = 0
        self._in_heading = 0
        self._heading_buf: list[str] = []
        self._cur_level = 0
        self._cur_title = ""
        self._buf: list[str] = []
        self._in_pre = False
        self._in_code = False
        self._just_opened_li = False

    def _flush_section(self) -> None:
        if self._cur_title:
            text = "".join(self._buf).strip()
            self.sections.append((self._cur_level, self._cur_title, text))
        self._buf = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in ("script", "style", "nav", "head"):
            self._skip_depth += 1
            return
        if self._skip_depth:
            return
        if tag in ("h2", "h3", "h4", "h5"):
            self._flush_section()
            self._in_heading = int(tag[1])
            self._heading_buf = []
            self._just_opened_li = False
        elif tag == "pre":
            self._in_pre = True
            self._just_opened_li = False
            self._buf.append(f"\n\n```{self._code_lang}\n")
        elif tag == "code":
            self._in_code = True
            if not self._in_pre:
                self._buf.append("`")
        elif tag in ("p", "div", "section", "blockquote"):
            if not self._in_pre and not self._just_opened_li:
                self._buf.append("\n\n")
            self._just_opened_li = False
        elif tag == "li":
            if not self._in_pre:
                self._buf.append("\n- ")
                self._just_opened_li = True
        elif tag == "br":
            self._buf.append("\n")
            self._just_opened_li = False
        elif tag in ("dt", "th"):
            if not self._in_pre:
                self._buf.append("\n\n**")
            self._just_opened_li = False
        elif tag == "dd":
            if not self._in_pre:
                self._buf.append(": ")
            self._just_opened_li = False

    def handle_endtag(self, tag: str) -> None:
        if tag in ("script", "style", "nav", "head") and self._skip_depth:
            self._skip_depth -= 1
            return
        if self._skip_depth:
            return
        if tag in ("h2", "h3", "h4", "h5") and self._in_heading:
            raw_title = html.unescape("".join(self._heading_buf)).strip()
            clean_title = re.sub(r"\s+", " ", raw_title)
            self._cur_level = self._in_heading
            self._cur_title = clean_title
            self._in_heading = 0
        elif tag == "pre":
            self._in_pre = False
            if self._buf and not self._buf[-1].endswith("\n"):
                self._buf.append("\n")
            self._buf.append("```\n\n")
        elif tag == "code":
            if not self._in_pre:
                self._buf.append("`")
            self._in_code = False
        elif tag in ("dt", "th") and not self._in_pre:
            self._buf.append("**")

    def handle_data(self, data: str) -> None:
        if self._skip_depth:
            return
        if self._in_heading:
            self._heading_buf.append(data)
        elif self._in_pre:
            self._buf.append(data)
        else:
            collapsed = re.sub(r"[ \t\n]+", " ", data)
            if collapsed.strip():
                self._just_opened_li = False
            self._buf.append(collapsed)

    def handle_entityref(self, name: str) -> None:
        self.handle_data(html.unescape(f"&{name};"))

    def handle_charref(self, name: str) -> None:
        self.handle_data(html.unescape(f"&#{name};"))

    def close(self) -> None:
        super().close()
        self._flush_section()

def _build_html_sections(entry: dict[str, Any]) -> str:
    raw_html = _fetch_url(str(entry["origin"]))
    converter = _StyleGuideHTMLConverter(code_lang=str(entry.get("code_lang", "")))
    converter.feed(raw_html)
    converter.close()

    sections_out = [f"# {entry['title']}"]
    all_secs = converter.sections
    for target_name in entry["items"]:
        needle = str(target_name).lower()
        for idx, (lvl, title, body) in enumerate(all_secs):
            if title.lower() == needle or title.lower().startswith(needle):
                chunk_parts = [f"{'#' * min(lvl, 4)} {title}\n\n{body}"]
                # Include child subsections (deeper heading level)
                j = idx + 1
                while j < len(all_secs) and all_secs[j][0] > lvl:
                    sub_lvl, sub_title, sub_body = all_secs[j]
                    chunk_parts.append(f"{'#' * min(sub_lvl, 4)} {sub_title}\n\n{sub_body}")
                    j += 1
                sections_out.append("\n\n".join(chunk_parts))
                break
    return _collapse_blank_lines("\n\n---\n\n".join(sections_out))

# ---------------------------------------------------------------------------
# 6. typescript-eslint .mdx rule converter
# ---------------------------------------------------------------------------

def _clean_ts_eslint_mdx(rule_name: str, raw_mdx: str) -> str:
    desc_match = re.search(r"^description:\s*['\"]?(.*?)['\"]?\s*$", raw_mdx, flags=re.MULTILINE)
    summary = desc_match.group(1) if desc_match else ""
    body = _strip_frontmatter(raw_mdx)
    # Remove ESM imports and source-code warning blockquote
    body = re.sub(r"^import\s+[^\n]+\n", "", body, flags=re.MULTILINE)
    body = re.sub(r"^>\s*🛑[\s\S]*?(?=\n\n)", "", body, flags=re.MULTILINE)
    # Convert TabItem labels to clean Markdown subheadings and strip Tabs tags
    body = re.sub(r'<TabItem\s+value="([^"]+)"[^>]*>', r"\n#### \1\n", body)
    body = re.sub(r"</?(?:Tabs|TabItem)[^>]*>", "", body)
    body = re.sub(r"^:::(?:info|note|tip|warning|caution)[^\n]*\n", "> ", body, flags=re.MULTILINE)
    body = re.sub(r"^:::\s*$", "", body, flags=re.MULTILINE)
    # Cut verbose Options / When Not To Use It / Related To tails to preserve pure anti-pattern signal
    body = re.sub(r"\n## (?:Options|When Not To Use It|Related To|Further Reading|Resources)\b[\s\S]*$", "", body)
    body = re.sub(r"^## ", "### ", body, flags=re.MULTILINE)
    header = f"## `@typescript-eslint/{rule_name}`"
    if summary:
        header += f"\n\n**Summary:** {summary}"
    return f"{header}\n\n{body.strip()}"

def _build_ts_eslint_mdx(entry: dict[str, Any]) -> str:
    base_url = str(entry["origin"]).rstrip("/")
    sections = [f"# {entry['title']}"]
    for rule_name in entry["items"]:
        raw_mdx = _fetch_url(f"{base_url}/{rule_name}.mdx")
        sections.append(_clean_ts_eslint_mdx(str(rule_name), raw_mdx))
    return _collapse_blank_lines("\n\n---\n\n".join(sections))

# ---------------------------------------------------------------------------
# 7. react.dev MDX -> pure Markdown converter
# ---------------------------------------------------------------------------

def _clean_react_dev_mdx(raw_mdx: str) -> str:
    title_match = re.search(r"^title:\s*['\"]?(.*?)['\"]?\s*$", raw_mdx, flags=re.MULTILINE)
    title = title_match.group(1) if title_match else "React Rule"
    body = _strip_frontmatter(raw_mdx)
    # Cut trailing interactive student homework challenges
    if "<Challenges>" in body:
        body = body[: body.index("<Challenges>")]
    # Remove embedded multi-file Sandpack interactive playgrounds & optional DeepDive tutorial tangents
    body = re.sub(r"<Sandpack[\s\S]*?</Sandpack>", "", body)
    body = re.sub(r"<DeepDive[\s\S]*?</DeepDive>", "", body)
    # Convert semantic callouts into clean Markdown blockquotes
    for tag, label in (("Pitfall", "Pitfall"), ("Note", "Note"), ("DeepDive", "Deep Dive"), ("Recap", "Recap")):
        body = re.sub(rf"<{tag}[^>]*>", f"\n### {label}\n", body)
        body = re.sub(rf"</{tag}>", "\n", body)
    body = re.sub(r"</?(?:Intro|YouWillLearn|Illustration|Diagram|DiagramGroup|CodeStep)[^>]*>", "", body)
    # Clean `{/* ... */}` or `{expected}` header anchors like `## Title {/*slug*/}`
    body = re.sub(r"\s*\{/\*.*?\*/\}", "", body)
    return f"## {title}\n\n{body.strip()}"

def _build_react_mdx(entry: dict[str, Any]) -> str:
    sections = [f"# {entry['title']}"]
    for url in entry["urls"]:
        sections.append(_clean_react_dev_mdx(_fetch_url(str(url))))
    return _collapse_blank_lines("\n\n---\n\n".join(sections))

# ---------------------------------------------------------------------------
# 8. eslint-react.xyz llms-full.txt rule extractor
# ---------------------------------------------------------------------------

def _build_llms_txt_rules(entry: dict[str, Any]) -> str:
    raw = _fetch_url(str(entry["origin"]))
    wanted = set(entry["items"])
    pattern = re.compile(r"^# ([a-z0-9-]+) \(/docs/rules/[^\n]+\)\n", flags=re.MULTILINE)
    matches = list(pattern.finditer(raw))
    by_name: dict[str, str] = {}
    for idx, match in enumerate(matches):
        rname = match.group(1)
        if rname not in wanted or rname in by_name:
            continue
        start = match.end()
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(raw)
        chunk = raw[start:end].strip()
        # Strip package-name / preset badge preamble before `## Rule Details`
        if "## Rule Details" in chunk:
            chunk = chunk[chunk.index("## Rule Details") :]
        # Cut Options / Implementation / Further Reading / Resources / When Not To Use tails
        chunk = re.sub(
            r"\n## (?:When Not To Use(?: It)?|Rule Options|Options|Implementation|Further Reading|Resources|See Also)\b[\s\S]*$",
            "",
            chunk,
        ).strip()
        chunk = re.sub(r"\s*\[#[a-z0-9_-]+\]", "", chunk)
        chunk = re.sub(r"^## ", "### ", chunk, flags=re.MULTILINE)
        chunk = re.sub(r"```tsx[^\n]*", "```tsx", chunk)
        by_name[rname] = f"## `@eslint-react/{rname}`\n\n{chunk}"

    sections = [f"# {entry['title']}"]
    for rname in entry["items"]:
        if rname in by_name:
            sections.append(by_name[rname])
    return _collapse_blank_lines("\n\n---\n\n".join(sections))

# ---------------------------------------------------------------------------
# Dispatch, Provenance Header & Integrity Verification
# ---------------------------------------------------------------------------

BUILDERS = {
    "authored": _build_authored,
    "markdown_slice": _build_markdown_slice,
    "markdown_concat": _build_markdown_concat,
    "anti_slop_clean": _build_anti_slop_clean,
    "ruff_json": _build_ruff_json,
    "clippy_explain": _build_clippy_explain,
    "ms_rust_txt": _build_ms_rust_txt,
    "html_sections": _build_html_sections,
    "ts_eslint_mdx": _build_ts_eslint_mdx,
    "react_mdx": _build_react_mdx,
    "llms_txt_rules": _build_llms_txt_rules,
}

def _render_compiled(entry: dict[str, Any], body: str, digest: str) -> str:
    header = (
        f"{PROVENANCE_PREFIX} id={entry['id']} | kind={entry['kind']} "
        f"| origin={entry['origin']} | license={entry['license']} | sha256={digest} -->\n\n"
    )
    return header + body.rstrip("\n") + "\n"

def _extract_body_digest(file_path: Path) -> tuple[str | None, str]:
    content = file_path.read_text(encoding="utf-8")
    first_nl = content.find("\n")
    if first_nl == -1 or not content.startswith(PROVENANCE_PREFIX):
        return None, hashlib.sha256(content.encode("utf-8")).hexdigest()
    header_line = content[:first_nl]
    match = re.search(r"sha256=([0-9a-f]{64})", header_line)
    recorded = match.group(1) if match else None
    body = content[first_nl + 1 :].lstrip("\n")
    computed = hashlib.sha256(body.encode("utf-8")).hexdigest()
    return recorded, computed

def _update_toml_digests(toml_text: str, digests: dict[str, str]) -> str:
    blocks = toml_text.split("[[targets]]")
    out = [blocks[0]]
    for block in blocks[1:]:
        id_match = re.search(r'^id\s*=\s*"([^"]+)"', block, flags=re.MULTILINE)
        if id_match and id_match.group(1) in digests:
            sha = digests[id_match.group(1)]
            block = re.sub(
                r'^sha256\s*=\s*"[^"]*"',
                f'sha256 = "{sha}"',
                block,
                count=1,
                flags=re.MULTILINE,
            )
        out.append(block)
    return "[[targets]]".join(out)

def build(*, only_ids: set[str] | None = None) -> int:
    raw_toml = SOURCES_PATH.read_text(encoding="utf-8")
    manifest = tomllib.loads(raw_toml)
    targets: list[dict[str, Any]] = manifest.get("targets", [])
    expected_rel_paths = {str(t["target"]) for t in targets}
    updated_digests: dict[str, str] = {}
    failures = 0

    for entry in targets:
        tid = str(entry["id"])
        if only_ids and tid not in only_ids:
            continue
        rel_target = str(entry["target"])
        target_path = SKILL_ROOT / rel_target
        if target_path.name == "SKILL.md":
            _write_line(f"[ERR] {tid}: target cannot be named SKILL.md", err=True)
            failures += 1
            continue
        kind = str(entry["kind"])
        builder = BUILDERS.get(kind)
        if builder is None:
            _write_line(f"[ERR] {tid}: unknown builder kind '{kind}'", err=True)
            failures += 1
            continue
        try:
            compiled_body = builder(entry).rstrip("\n") + "\n"
            digest = hashlib.sha256(compiled_body.encode("utf-8")).hexdigest()
            target_path.parent.mkdir(parents=True, exist_ok=True)
            target_path.write_text(_render_compiled(entry, compiled_body, digest), encoding="utf-8")
            updated_digests[tid] = digest
            line_count = len(compiled_body.splitlines())
            _write_line(
                f"[BUILT] {tid:36s} -> {rel_target} ({line_count:3d}L, {len(compiled_body):5d} chars, sha={digest[:10]})"
            )
        except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as exc:
            _write_line(f"[ERR] {tid}: build failed: {exc}", err=True)
            failures += 1

    # Prune stale reference files when running a full build
    if only_ids is None and not failures:
        refs_dir = SKILL_ROOT / "references"
        if refs_dir.exists():
            for existing in sorted(refs_dir.rglob("*.md")):
                rel = existing.relative_to(SKILL_ROOT).as_posix()
                if rel not in expected_rel_paths:
                    existing.unlink()
                    _write_line(f"[PRUNED] removed obsolete reference {rel}")

    if updated_digests:
        SOURCES_PATH.write_text(_update_toml_digests(raw_toml, updated_digests), encoding="utf-8")
    return 1 if failures else 0

def check() -> int:
    manifest = tomllib.loads(SOURCES_PATH.read_text(encoding="utf-8"))
    targets: list[dict[str, Any]] = manifest.get("targets", [])
    errors = 0
    for entry in targets:
        tid = str(entry["id"])
        rel_target = str(entry["target"])
        target_path = SKILL_ROOT / rel_target
        expected_sha = str(entry.get("sha256", ""))
        if not target_path.exists():
            _write_line(f"[MISSING] {tid}: {rel_target} does not exist", err=True)
            errors += 1
            continue
        header_sha, actual_sha = _extract_body_digest(target_path)
        if not expected_sha:
            _write_line(f"[UNPINNED] {tid}: sha256 is empty in SOURCES.toml", err=True)
            errors += 1
            continue
        if actual_sha != expected_sha or header_sha != expected_sha:
            _write_line(
                f"[MISMATCH] {tid}: expected={expected_sha[:12]} "
                f"header={str(header_sha)[:12]} actual={actual_sha[:12]}",
                err=True,
            )
            errors += 1
        else:
            _write_line(f"[VERIFIED] {tid:36s} ({rel_target}) sha256={actual_sha[:12]}")
    return 1 if errors else 0

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Verify local compiled references match SOURCES.toml.")
    parser.add_argument("--id", action="append", dest="ids", help="Rebuild only specific target ID(s).")
    args = parser.parse_args()
    if args.check:
        return check()
    return build(only_ids=set(args.ids) if args.ids else None)

if __name__ == "__main__":
    raise SystemExit(main())
