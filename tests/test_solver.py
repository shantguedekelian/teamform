from datetime import datetime

import pytest

from teamform.errors import TeamformError
from teamform.loader import load_applicants
from teamform.models import Applicant, Project
from teamform.projects import load_projects
from teamform.resources import mock_applicants_path, mock_projects_path
from teamform.solver import assign


def make_applicants(n, interest=lambda i: ""):
    return [
        Applicant(
            email=f"s{i:02d}@x.edu", name=f"S{i}", year=["Freshman", "Sophomore", "Junior", "Senior"][i % 4],
            skills=("python",), interest_text=interest(i), ideal_text="",
            comfort={"python": 1 + i % 5, "scikit-learn": 3, "pytorch": 3, "tensorflow": 3},
            timestamp=datetime(2026, 1, 1),
        )
        for i in range(n)
    ]


def two_projects(lo=3, hi=5):
    return [
        Project("Health", lo, hi, ("health",), ("python",)),
        Project("Finance", lo, hi, ("finance",), ("python",)),
    ]


def test_size_limits_and_one_team_each():
    apps, projects = make_applicants(14), two_projects()
    result = assign(apps, projects)
    seen = [m.applicant.email for ms in result.teams.values() for m in ms]
    assert len(seen) == len(set(seen))  # at most one team each
    for p in projects:
        assert p.min_size <= len(result.teams[p.name]) <= p.max_size
    assert len(seen) + len(result.unassigned) == 14
    assert len(result.unassigned) == 4  # capacity is 10


def test_interest_drives_placement():
    apps = make_applicants(8, interest=lambda i: "health" if i < 4 else "finance")
    result = assign(apps, two_projects(lo=4, hi=4))
    assert {m.applicant.email for m in result.teams["Health"]} == {f"s{i:02d}@x.edu" for i in range(4)}


def test_deterministic():
    apps = load_applicants(mock_applicants_path())
    projects = load_projects(mock_projects_path())
    runs = [assign(apps, projects) for _ in range(3)]
    rosters = [{k: [m.applicant.email for m in v] for k, v in r.teams.items()} for r in runs]
    assert rosters[0] == rosters[1] == rosters[2]


def test_mock_data_is_valid():
    result = assign(load_applicants(mock_applicants_path()), load_projects(mock_projects_path()))
    for team, members in result.teams.items():
        assert 4 <= len(members) <= 6, team


def test_infeasible_explains_why():
    with pytest.raises(TeamformError, match="at least 10 applicants.*only 6"):
        assign(make_applicants(6), two_projects(lo=5, hi=6))


def test_no_applicants():
    with pytest.raises(TeamformError, match="No applicants"):
        assign([], two_projects())
