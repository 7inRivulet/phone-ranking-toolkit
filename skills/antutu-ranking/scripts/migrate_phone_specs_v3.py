#!/usr/bin/env python3
"""Migrate the AnTuTu phone spec databases to shared official_url semantics.

The migration preserves existing fields, normalizes legacy charging/camera aliases,
requires one official URL per model unless the map explicitly documents a
``not-found`` state, and writes both JSON files through validated temporary files
with recoverable backups.
"""

from __future__ import annotations

import argparse
import html
import json
import os
import re
import shutil
import tempfile
from datetime import datetime
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.parse import urlparse


DEFAULT_BASE = Path(os.environ.get("ANTUTU_RANKING_DIR", "/Volumes/MyD/Hermes/榜单")).expanduser()
FALLBACK_HOSTS = {
    "baike.baidu.com",
    "gsmarena.com",
    "www.gsmarena.com",
    "ithome.com",
    "www.ithome.com",
    "igao7.com",
    "www.igao7.com",
    "item.jd.com",
}


class TextExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.parts: list[str] = []
        self.hidden_depth = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in {"script", "style", "noscript", "svg"}:
            self.hidden_depth += 1
        elif tag in {"p", "div", "li", "br", "h1", "h2", "h3", "h4", "td", "th"}:
            self.parts.append("\n")

    def handle_endtag(self, tag: str) -> None:
        if tag in {"script", "style", "noscript", "svg"} and self.hidden_depth:
            self.hidden_depth -= 1
        elif tag in {"p", "div", "li", "h1", "h2", "h3", "h4", "tr"}:
            self.parts.append("\n")

    def handle_data(self, data: str) -> None:
        if not self.hidden_depth:
            self.parts.append(data)

    def text(self) -> str:
        joined = html.unescape("".join(self.parts))
        lines = [re.sub(r"\s+", " ", line).strip() for line in joined.splitlines()]
        return "\n".join(line for line in lines if line)


def load_object(path: Path) -> dict[str, Any]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError(f"expected JSON object: {path}")
    return payload


def is_official_candidate(value: Any) -> bool:
    url = str(value or "").strip()
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        return False
    return parsed.netloc.lower().split(":", 1)[0] not in FALLBACK_HOSTS


def is_web_url(value: Any) -> bool:
    parsed = urlparse(str(value or "").strip())
    return parsed.scheme in {"http", "https"} and bool(parsed.netloc)


def read_page_text(path: Path) -> str:
    content = path.read_text(encoding="utf-8", errors="replace")
    if "<html" not in content[:1000].lower() and "<!doctype" not in content[:1000].lower():
        return content.strip()
    parser = TextExtractor()
    parser.feed(content)
    return parser.text()


def atomic_write_pair(specs_path: Path, raw_path: Path, structured: dict[str, Any], raw: dict[str, Any]) -> Path:
    stamp = datetime.now().astimezone().strftime("%Y%m%d-%H%M%S-%f")
    backup_dir = specs_path.parent / "backups" / stamp
    backup_dir.mkdir(parents=True, exist_ok=False)
    shutil.copy2(specs_path, backup_dir / specs_path.name)
    shutil.copy2(raw_path, backup_dir / raw_path.name)

    temp_paths: list[Path] = []
    try:
        for target, payload in ((specs_path, structured), (raw_path, raw)):
            fd, temp_name = tempfile.mkstemp(prefix=f".{target.name}.", dir=target.parent)
            temp_path = Path(temp_name)
            temp_paths.append(temp_path)
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                json.dump(payload, handle, ensure_ascii=False, indent=2)
                handle.write("\n")
                handle.flush()
                os.fsync(handle.fileno())
            load_object(temp_path)
        os.replace(temp_paths[0], specs_path)
        try:
            os.replace(temp_paths[1], raw_path)
        except Exception:
            shutil.copy2(backup_dir / specs_path.name, specs_path)
            raise
    finally:
        for path in temp_paths:
            path.unlink(missing_ok=True)
    return backup_dir


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-dir", type=Path, default=DEFAULT_BASE)
    parser.add_argument("--official-map", type=Path, required=True)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    specs_path = args.base_dir / "specs" / "phone_specs.json"
    raw_path = args.base_dir / "specs" / "phone_raw.json"
    structured = load_object(specs_path)
    raw = load_object(raw_path)
    official_map = load_object(args.official_map)
    today = datetime.now().astimezone().strftime("%Y-%m-%d")

    names = ({key for key in structured if key != "_meta"} | {key for key in raw if key != "_meta"})
    unresolved: list[str] = []
    created_raw: list[str] = []

    for name in sorted(names):
        spec = dict(structured.get(name, {}))
        raw_entry = dict(raw.get(name, {}))
        mapped = official_map.get(name, {})
        if mapped and not isinstance(mapped, dict):
            raise ValueError(f"official map entry must be an object: {name}")

        mapped_status = str(mapped.get("official_status") or "").strip()
        explicit_not_found = (
            mapped_status == "not-found"
            and "official_url" in mapped
            and not str(mapped.get("official_url") or "").strip()
        )

        candidates = (
            mapped.get("official_url"),
            spec.get("official_url"),
            raw_entry.get("official_url"),
            spec.get("source_url"),
            raw_entry.get("url"),
            raw_entry.get("source_url"),
        )
        official_url = next((str(item).strip() for item in candidates if is_official_candidate(item)), "")
        if explicit_not_found:
            official_url = ""
        if not official_url and not explicit_not_found:
            unresolved.append(name)
            continue

        if not raw_entry:
            raw_entry = {}
            created_raw.append(name)

        raw_text_path = mapped.get("raw_text_path")
        if raw_text_path:
            fetched_text = read_page_text(Path(raw_text_path).expanduser())
            legacy_text = str(raw_entry.get("raw_text", "")).strip()
            if legacy_text and legacy_text != fetched_text:
                raw_entry["legacy_raw_text"] = legacy_text
            raw_entry["raw_text"] = fetched_text
        if not str(raw_entry.get("raw_text", "")).strip():
            raise ValueError(f"raw text is required for {name}; provide raw_text_path")

        if spec.get("charging") and not spec.get("wired_charging"):
            charging = str(spec["charging"])
            wired, separator, wireless = charging.partition("+")
            spec["wired_charging"] = wired.strip()
            if separator and "无线" in wireless:
                spec["wireless_charging"] = wireless.replace("无线", "").strip()
        if spec.get("camera") and not spec.get("rear_camera"):
            spec["rear_camera"] = spec["camera"]

        spec_fields = mapped.get("spec_fields", {})
        if not isinstance(spec_fields, dict):
            raise ValueError(f"spec_fields must be an object: {name}")
        spec.update(spec_fields)
        field_sources = mapped.get("field_sources")
        if field_sources is not None:
            if not isinstance(field_sources, dict):
                raise ValueError(f"field_sources must be an object: {name}")
            spec["field_sources"] = field_sources
            raw_entry["field_sources"] = field_sources

        status = str(mapped.get("official_status") or spec.get("official_status") or raw_entry.get("official_status") or "").strip()
        if not status:
            source_candidate = str(mapped.get("source_url") or spec.get("source_url") or official_url).strip()
            status = "verified" if source_candidate == official_url and len(str(raw_entry.get("raw_text", ""))) > 500 else "partial"
        checked_at = str(mapped.get("official_checked_at") or spec.get("official_checked_at") or raw_entry.get("fetched_at") or spec.get("updated") or today)
        source_url = str(mapped.get("source_url") or spec.get("source_url") or raw_entry.get("source_url") or official_url).strip()
        if not is_web_url(source_url):
            raise ValueError(f"valid source_url is required for {name}")
        disclosure_note = str(mapped.get("official_search_notes") or mapped.get("official_error") or "").strip()
        if explicit_not_found and not disclosure_note:
            raise ValueError(
                f"not-found mapping requires official_search_notes or official_error: {name}"
            )

        spec.update(
            {
                "model": spec.get("model") or name,
                "market": spec.get("market") or "CN",
                "official_url": official_url,
                "source_url": source_url,
                "official_status": status,
                "official_checked_at": checked_at,
                "updated": mapped.get("updated") or spec.get("updated") or today,
            }
        )
        raw_entry.update(
            {
                "official_url": official_url,
                "url": official_url,
                "source_url": source_url,
                "official_status": status,
                "fetched_at": mapped.get("fetched_at") or raw_entry.get("fetched_at") or today,
            }
        )
        if mapped.get("official_error"):
            spec["official_error"] = mapped["official_error"]
            raw_entry["official_error"] = mapped["official_error"]
        if mapped.get("official_search_notes"):
            spec["official_search_notes"] = mapped["official_search_notes"]
            raw_entry["official_search_notes"] = mapped["official_search_notes"]
        structured[name] = spec
        raw[name] = raw_entry

    if unresolved:
        raise ValueError("missing official URL mappings: " + ", ".join(unresolved))

    structured["_meta"] = {
        **dict(structured.get("_meta", {})),
        "description": "安兔兔手机榜单共用核心参数",
        "version": 3,
        "updated": today,
    }
    raw["_meta"] = {
        **dict(raw.get("_meta", {})),
        "description": "官网页面原始文本与访问状态",
        "version": 2,
        "updated": today,
    }

    if {key for key in structured if key != "_meta"} != {key for key in raw if key != "_meta"}:
        raise ValueError("migration did not produce identical model sets")
    for name in names:
        if structured[name]["official_url"] != raw[name]["official_url"]:
            raise ValueError(f"official URL mismatch after migration: {name}")

    print(f"models: {len(names)}")
    print(f"raw entries created: {len(created_raw)}")
    print(f"dry run: {args.dry_run}")
    if args.dry_run:
        return 0
    backup_dir = atomic_write_pair(specs_path, raw_path, structured, raw)
    print(f"backup: {backup_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
