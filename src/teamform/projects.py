"""Read projects.yaml."""

from __future__ import annotations

from pathlib import Path
from typing import IO

import yaml

from .errors import TeamformError
from .models import Project


def _words(value, where: str) -> tuple[str, ...]:
    if value is None:
        return ()
    if not isinstance(value, list):
        raise TeamformError(f"{where} must be a list")
    return tuple(str(v).strip().casefold() for v in value if str(v).strip())


def _size(entry: dict, key: str, where: str) -> int:
    value = entry.get(key)
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise TeamformError(f"{where}: {key} must be a positive integer")
    return value


def read_projects(handle: IO[str]) -> list[Project]:
    try:
        data = yaml.safe_load(handle)
    except yaml.YAMLError as exc:
        raise TeamformError(f"Projects file is not valid YAML: {exc}") from None
    entries = data.get("projects") if isinstance(data, dict) else None
    if not entries or not isinstance(entries, list):
        raise TeamformError("Projects file needs a non-empty 'projects:' list")
    projects, seen = [], set()
    for i, entry in enumerate(entries, start=1):
        if not isinstance(entry, dict) or not str(entry.get("name") or "").strip():
            raise TeamformError(f"Project #{i} needs a name")
        name = str(entry["name"]).strip()
        where = f"Project {name!r}"
        if name in seen:
            raise TeamformError(f"{where} is listed twice")
        seen.add(name)
        lo, hi = _size(entry, "min_size", where), _size(entry, "max_size", where)
        if lo > hi:
            raise TeamformError(f"{where}: min_size {lo} is larger than max_size {hi}")
        projects.append(
            Project(
                name=name,
                min_size=lo,
                max_size=hi,
                keywords=_words(entry.get("keywords"), f"{where}: keywords"),
                skills=_words(entry.get("skills"), f"{where}: skills"),
            )
        )
    return projects


def load_projects(path: str | Path) -> list[Project]:
    try:
        with open(path, encoding="utf-8") as handle:
            return read_projects(handle)
    except FileNotFoundError:
        raise TeamformError(f"Projects file not found: {path}") from None
