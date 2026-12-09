"""Locate the mock data bundled inside the package."""

from importlib.resources import as_file, files
from pathlib import Path


def mock_applicants_path() -> Path:
    with as_file(files("teamform") / "data" / "mock_applicants.csv") as p:
        return Path(p)


def mock_projects_path() -> Path:
    with as_file(files("teamform") / "data" / "mock_projects.yaml") as p:
        return Path(p)
