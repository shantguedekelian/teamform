import io

import pytest

from teamform.errors import TeamformError
from teamform.projects import read_projects


def parse(text):
    return read_projects(io.StringIO(text))


def test_valid_project():
    (p,) = parse(
        "projects:\n  - name: A\n    min_size: 2\n    max_size: 3\n"
        "    keywords: [Health]\n    skills: [Python]\n"
    )
    assert (p.name, p.min_size, p.max_size) == ("A", 2, 3)
    assert p.keywords == ("health",) and p.skills == ("python",)


def test_min_greater_than_max():
    with pytest.raises(TeamformError, match="larger than max_size"):
        parse("projects:\n  - name: A\n    min_size: 5\n    max_size: 3\n")


def test_empty_and_malformed():
    with pytest.raises(TeamformError):
        parse("projects: []")
    with pytest.raises(TeamformError, match="name"):
        parse("projects:\n  - min_size: 1\n    max_size: 2\n")
    with pytest.raises(TeamformError, match="YAML"):
        parse("projects: [")


def test_duplicate_names():
    with pytest.raises(TeamformError, match="twice"):
        parse("projects:\n  - {name: A, min_size: 1, max_size: 2}\n  - {name: A, min_size: 1, max_size: 2}\n")
