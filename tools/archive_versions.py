#!/usr/bin/env python3
"""把游戏入口的每个 Git 版本归档到 versions/vN/，并生成 versions.json。

- 同时支持迁移前的 space-fighter.html 和迁移后的 index.html。
- 已归档的 SHA 不会重复生成。
- versions.json 中的 latest 指向最后一个修改游戏入口的提交。
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path
from typing import Dict, List, Optional

ROOT = Path(__file__).resolve().parents[1]
MANIFEST_PATH = ROOT / "versions.json"
VERSIONS_DIR = ROOT / "versions"
ENTRY_PATHS = ("index.html", "space-fighter.html")
LOCAL_REF_RE = re.compile(r"""(?:src|href)\s*=\s*["']([^"']+)["']""", re.IGNORECASE)
SKIP_REF_RE = re.compile(r"^(?:https?:)?//|^data:|^mailto:|^#|^javascript:", re.IGNORECASE)


def git_bytes(*args: str) -> bytes:
    result = subprocess.run(
        ["git", *args],
        cwd=ROOT,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=True,
    )
    return result.stdout


def git_text(*args: str) -> str:
    return git_bytes(*args).decode("utf-8", errors="replace").strip()


def entry_path_for_commit(sha: str) -> Optional[str]:
    for path in ENTRY_PATHS:
        check = subprocess.run(
            ["git", "cat-file", "-e", f"{sha}:{path}"],
            cwd=ROOT,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        if check.returncode == 0:
            return path
    return None


def load_manifest() -> dict:
    if MANIFEST_PATH.exists():
        try:
            data = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
            if isinstance(data, dict) and isinstance(data.get("versions"), list):
                return data
        except (json.JSONDecodeError, OSError):
            pass
    return {"latest": None, "versions": []}


def next_version_number(versions: List[dict]) -> int:
    max_num = 0
    for item in versions:
        match = re.fullmatch(r"v?(\d+)", str(item.get("id", "")))
        if match:
            max_num = max(max_num, int(match.group(1)))
        try:
            max_num = max(max_num, int(item.get("version", 0)))
        except (TypeError, ValueError):
            pass
    return max_num + 1


def copy_local_assets(html_text: str, dest_dir: Path) -> None:
    for raw_ref in LOCAL_REF_RE.findall(html_text):
        ref = raw_ref.strip()
        if not ref or SKIP_REF_RE.search(ref):
            continue
        relative = ref.split("?", 1)[0].split("#", 1)[0]
        if not relative:
            continue
        source = ROOT / relative
        if source.is_file():
            target = dest_dir / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, target)


def main() -> int:
    separator = "\x1f"
    log_format = f"%H{separator}%cI{separator}%s"
    raw_commits = git_text(
        "log", "--reverse", f"--format={log_format}", "--", *ENTRY_PATHS
    )
    commits = []
    for line in raw_commits.splitlines():
        parts = line.split(separator, 2)
        if len(parts) == 3:
            commits.append({"sha": parts[0], "date": parts[1], "message": parts[2]})

    manifest = load_manifest()
    versions: List[dict] = manifest["versions"]
    by_sha: Dict[str, dict] = {
        str(item.get("sha")): item for item in versions if item.get("sha")
    }
    next_num = next_version_number(versions)

    VERSIONS_DIR.mkdir(exist_ok=True)
    (ROOT / ".nojekyll").write_text("", encoding="ascii")

    for commit in commits:
        sha = commit["sha"]
        entry_path = entry_path_for_commit(sha)
        if not entry_path:
            continue

        html_bytes = git_bytes("show", f"{sha}:{entry_path}")
        html_text = html_bytes.decode("utf-8", errors="replace")

        existing = by_sha.get(sha)
        if existing and re.fullmatch(r"v\d+", str(existing.get("id", ""))):
            version_id = existing["id"]
            version_num = int(existing.get("version") or version_id[1:])
        else:
            version_num = next_num
            version_id = f"v{version_num}"
            next_num += 1

        dest_dir = VERSIONS_DIR / version_id
        dest_dir.mkdir(parents=True, exist_ok=True)
        (dest_dir / "index.html").write_bytes(html_bytes)
        copy_local_assets(html_text, dest_dir)

        entry = {
            "id": version_id,
            "version": version_num,
            "sha": sha,
            "shortSha": sha[:7],
            "date": commit["date"],
            "message": commit["message"],
            "entryPath": entry_path,
            "url": f"versions/{version_id}/index.html",
        }

        if existing:
            existing.update(entry)
        else:
            versions.append(entry)
            by_sha[sha] = entry

    versions.sort(key=lambda item: int(item.get("version", 0)), reverse=True)

    latest_sha = git_text("log", "-1", "--format=%H", "--", *ENTRY_PATHS)
    latest_entry = by_sha.get(latest_sha)
    if latest_entry:
        manifest["latest"] = latest_entry["id"]
    elif versions:
        manifest["latest"] = versions[0]["id"]
    manifest["updatedAt"] = git_text("log", "-1", "--format=%cI")

    MANIFEST_PATH.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    print(f"archived_versions={len(versions)} latest={manifest['latest']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
