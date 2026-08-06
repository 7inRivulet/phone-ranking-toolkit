#!/usr/bin/env python3
"""Validate the shared AnTuTu phone specification databases.

Without --models-file, validate global JSON integrity, model parity, official URL
parity or a fully documented not-found state, raw evidence presence, and obvious
value anomalies. With --models-file, also require every selected article model to
have the complete 5A research fields and print the mandatory draft-footer notice
when an official page is missing, incomplete, or unreadable.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path
from typing import Any
from urllib.parse import urlparse


DEFAULT_BASE = Path(os.environ.get("ANTUTU_RANKING_DIR", "/Volumes/MyD/Hermes/榜单")).expanduser()
REQUIRED_ARTICLE_FIELDS = (
    "processor",
    "screen_size",
    "screen_type",
    "resolution",
    "refresh_rate",
    "battery",
    "wired_charging",
    "rear_camera",
    "ram",
    "rom",
)
FIELD_ALIASES = {
    "wired_charging": ("wired_charging", "charging"),
    "rear_camera": ("rear_camera", "camera"),
}
NON_OFFICIAL_HOSTS = {
    "baike.baidu.com",
    "gsmarena.com",
    "www.gsmarena.com",
    "ithome.com",
    "www.ithome.com",
    "igao7.com",
    "www.igao7.com",
    "item.jd.com",
}
VALID_OFFICIAL_STATUSES = {"verified", "partial", "blocked", "not-found"}


def load_json(path: Path) -> dict[str, Any]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError(f"database must be a JSON object: {path}")
    return payload


def device_names(payload: dict[str, Any]) -> set[str]:
    return {key for key in payload if key != "_meta"}


def present(entry: dict[str, Any], field: str) -> bool:
    keys = FIELD_ALIASES.get(field, (field,))
    return any(str(entry.get(key, "")).strip() for key in keys)


def load_models_file(path: Path) -> list[str]:
    text = path.read_text(encoding="utf-8")
    if path.suffix.lower() == ".json":
        payload = json.loads(text)
        if isinstance(payload, list):
            values = payload
        elif isinstance(payload, dict):
            values = payload.get("models", list(payload))
        else:
            raise ValueError("models JSON must be an array or object")
        result = []
        for item in values:
            if isinstance(item, str):
                result.append(item.strip())
            elif isinstance(item, dict) and item.get("model"):
                result.append(str(item["model"]).strip())
        return [item for item in result if item]
    return [line.strip() for line in text.splitlines() if line.strip() and not line.lstrip().startswith("#")]


def valid_official_url(value: Any) -> tuple[bool, str]:
    url = str(value or "").strip()
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        return False, "missing or invalid URL"
    host = parsed.netloc.lower().split(":", 1)[0]
    if host in NON_OFFICIAL_HOSTS:
        return False, f"fallback host used as official URL: {host}"
    return True, ""


def valid_source_url(value: Any) -> bool:
    parsed = urlparse(str(value or "").strip())
    return parsed.scheme in {"http", "https"} and bool(parsed.netloc)


def disclosure_reason(structured_entry: dict[str, Any], raw_entry: dict[str, Any]) -> str:
    return str(
        raw_entry.get("official_search_notes")
        or raw_entry.get("official_error")
        or structured_entry.get("official_search_notes")
        or structured_entry.get("official_error")
        or ""
    ).strip()


def parameter_sources(structured_entry: dict[str, Any], raw_entry: dict[str, Any]) -> list[str]:
    candidates: list[str] = []
    for entry in (structured_entry, raw_entry):
        candidates.append(str(entry.get("source_url", "")))
        field_sources = entry.get("field_sources", {})
        if isinstance(field_sources, dict):
            candidates.extend(str(value) for value in field_sources.values())
    result: list[str] = []
    for candidate in candidates:
        for value in candidate.split(";"):
            url = value.strip()
            if valid_source_url(url) and url not in result:
                result.append(url)
    return result


def field_source_urls(
    structured_entry: dict[str, Any], raw_entry: dict[str, Any], field: str
) -> list[str]:
    """Return valid evidence URLs explicitly assigned to one article field."""

    result: list[str] = []
    for entry in (structured_entry, raw_entry):
        field_sources = entry.get("field_sources", {})
        if not isinstance(field_sources, dict):
            continue
        for key in FIELD_ALIASES.get(field, (field,)):
            value = field_sources.get(key, "")
            values = value if isinstance(value, list) else [value]
            for candidate in values:
                for item in re.split(r"[;；\n]", str(candidate)):
                    url = item.strip()
                    if valid_source_url(url) and url not in result:
                        result.append(url)
    return result


def value_anomalies(name: str, entry: dict[str, Any]) -> list[str]:
    issues: list[str] = []
    resolution = str(entry.get("resolution", "")).strip()
    if resolution:
        match = re.fullmatch(r"\s*(\d{3,5})\s*[×xX*]\s*(\d{3,5})\s*", resolution)
        if not match:
            issues.append(f"{name}: invalid resolution format {resolution!r}")
        else:
            dimensions = sorted(map(int, match.groups()))
            if dimensions[1] > 4000 or dimensions[0] > 2000:
                issues.append(f"{name}: implausible screen resolution {resolution}")
    refresh_rate = str(entry.get("refresh_rate", "")).strip()
    if refresh_rate:
        match = re.fullmatch(r"(\d{2,4})\s*Hz", refresh_rate, re.IGNORECASE)
        if not match:
            issues.append(f"{name}: invalid refresh rate {refresh_rate!r}")
        elif int(match.group(1)) > 200:
            issues.append(f"{name}: implausible refresh rate {refresh_rate}")
    screen_size = str(entry.get("screen_size", "")).strip()
    if screen_size and "英" not in screen_size:
        issues.append(f"{name}: screen_size lacks Chinese inch unit: {screen_size}")
    return issues


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-dir", type=Path, default=DEFAULT_BASE)
    parser.add_argument("--models-file", type=Path, help="Newline or JSON list of all models visible in one article")
    args = parser.parse_args()

    specs_path = args.base_dir / "specs" / "phone_specs.json"
    raw_path = args.base_dir / "specs" / "phone_raw.json"
    errors: list[str] = []
    warnings: list[str] = []
    disclosures: dict[str, dict[str, str]] = {}
    try:
        structured = load_json(specs_path)
        raw = load_json(raw_path)
    except (FileNotFoundError, json.JSONDecodeError, ValueError) as exc:
        print(f"ERROR: {exc}")
        return 1

    structured_names = device_names(structured)
    raw_names = device_names(raw)
    missing_in_raw = sorted(structured_names - raw_names)
    missing_in_structured = sorted(raw_names - structured_names)
    if missing_in_raw:
        errors.append(f"missing in raw database: {', '.join(missing_in_raw)}")
    if missing_in_structured:
        errors.append(f"missing in structured database: {', '.join(missing_in_structured)}")

    for name in sorted(structured_names | raw_names):
        structured_entry = structured.get(name, {})
        raw_entry = raw.get(name, {})
        if "official_url" not in structured_entry:
            errors.append(f"{name}: structured official_url field is missing")
        if "official_url" not in raw_entry:
            errors.append(f"{name}: raw official_url field is missing")
        structured_url = str(structured_entry.get("official_url", "")).strip()
        raw_url = str(raw_entry.get("official_url", "")).strip()
        structured_status = str(structured_entry.get("official_status", "")).strip()
        raw_status = str(raw_entry.get("official_status", "")).strip()
        if not structured_status or not raw_status:
            errors.append(f"{name}: official_status is required in both databases")
        elif structured_status != raw_status:
            errors.append(f"{name}: official_status mismatch")
        structured_checked_at = str(structured_entry.get("official_checked_at", "")).strip()
        raw_checked_at = str(raw_entry.get("official_checked_at") or raw_entry.get("fetched_at") or "").strip()
        if not structured_checked_at or not raw_checked_at:
            errors.append(f"{name}: official check dates are required in both databases")
        for label, entry in (("structured", structured_entry), ("raw", raw_entry)):
            if not valid_source_url(entry.get("source_url")):
                errors.append(f"{name}: {label} source_url is missing or invalid")
        if not structured_url and not raw_url:
            reason = disclosure_reason(structured_entry, raw_entry)
            sources = parameter_sources(structured_entry, raw_entry)
            if structured_status != "not-found" or raw_status != "not-found":
                errors.append(f"{name}: empty official_url requires not-found status in both databases")
            elif not reason:
                errors.append(f"{name}: empty official_url requires official_search_notes or official_error")
            elif not sources:
                errors.append(f"{name}: empty official_url requires a valid fallback source_url")
            else:
                disclosures[name] = {
                    "status": "not-found",
                    "official_url": "暂未找到",
                    "reason": reason,
                    "sources": "；".join(sources),
                }
        else:
            ok, reason = valid_official_url(structured_url)
            if not ok:
                errors.append(f"{name}: structured official_url {reason}")
            ok, reason = valid_official_url(raw_url)
            if not ok:
                errors.append(f"{name}: raw official_url {reason}")
            if structured_url != raw_url:
                errors.append(f"{name}: official_url mismatch")
            status = structured_status or raw_status
            if status in {"partial", "blocked"}:
                reason = disclosure_reason(structured_entry, raw_entry)
                sources = parameter_sources(structured_entry, raw_entry)
                if not reason:
                    errors.append(f"{name}: {status} official page requires official_search_notes or official_error")
                elif not sources:
                    errors.append(f"{name}: {status} official page requires current parameter sources")
                else:
                    disclosures[name] = {
                        "status": status,
                        "official_url": structured_url or raw_url,
                        "reason": reason,
                        "sources": "；".join(sources),
                    }
        raw_text = str(raw_entry.get("raw_text", "")).strip()
        if not raw_text:
            errors.append(f"{name}: raw_text is empty")
        for label, status in (("structured", structured_status), ("raw", raw_status)):
            if status and status not in VALID_OFFICIAL_STATUSES:
                errors.append(f"{name}: invalid {label} official_status {status!r}")
        errors.extend(value_anomalies(name, structured_entry))

    selected: list[str] = []
    if args.models_file:
        try:
            selected = load_models_file(args.models_file)
        except (FileNotFoundError, json.JSONDecodeError, ValueError) as exc:
            errors.append(f"invalid models file: {exc}")
        for name in selected:
            entry = structured.get(name)
            if not entry:
                errors.append(f"article model missing from structured database: {name}")
                continue
            if name not in raw:
                continue
            missing_fields = [field for field in REQUIRED_ARTICLE_FIELDS if not present(entry, field)]
            if missing_fields:
                errors.append(f"{name}: incomplete 5A fields: {', '.join(missing_fields)}")
            missing_evidence = [
                field for field in REQUIRED_ARTICLE_FIELDS if not field_source_urls(entry, raw[name], field)
            ]
            if missing_evidence:
                errors.append(f"{name}: missing per-field evidence URLs: {', '.join(missing_evidence)}")
            if str(entry.get("market", "CN")).upper() != "CN":
                errors.append(f"{name}: market is not CN")
            if not str(entry.get("source_url", "")).strip():
                errors.append(f"{name}: source_url is empty")
            if name in disclosures:
                status = disclosures[name]["status"]
                warnings.append(f"{name}: official page status is {status}; draft-footer disclosure required")

    all_entries = [structured[name] for name in structured_names]
    print("Database summary")
    print(f"  structured models: {len(structured_names)}")
    print(f"  raw models:        {len(raw_names)}")
    print(f"  selected models:   {len(selected)}")
    for field in REQUIRED_ARTICLE_FIELDS:
        filled = sum(1 for entry in all_entries if present(entry, field))
        print(f"  {field:<18} {filled:>3}/{len(all_entries)}")

    if errors:
        print(f"\nFAILED with {len(errors)} issue(s):")
        for issue in errors:
            print(f"  - {issue}")
    if warnings:
        print(f"\nWARNINGS with {len(warnings)} official page issue(s):")
        for issue in warnings:
            print(f"  - {issue}")

    selected_disclosures = [name for name in selected if name in disclosures]
    if selected_disclosures:
        print("\n官方页面待核查（必须附在稿件正文下方）")
        for name in selected_disclosures:
            detail = disclosures[name]
            print(
                f"- {name}：已查询的官方渠道：{detail['official_url']}；"
                f"核查情况：{detail['reason']}；当前参数来源：{detail['sources']}"
            )

    if errors:
        return 1
    if warnings:
        print("\nPASSED WITH WARNINGS: official page gaps are documented and require draft-footer disclosure")
    else:
        print("\nPASSED: JSON, model/status/URL parity, raw evidence, and selected-model field provenance")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
