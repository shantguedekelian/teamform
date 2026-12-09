import io

import pytest

from teamform.errors import TeamformError
from teamform.loader import HEADERS, load_applicants, normalize_header, read_applicants
from teamform.projects import read_projects
from teamform.resources import mock_applicants_path, mock_projects_path

FIELDS = list(HEADERS.values())


def make_csv(rows, headers=FIELDS):
    lines = [",".join(f'"{h}"' for h in headers)]
    for r in rows:
        lines.append(",".join(f'"{v}"' for v in r))
    return io.StringIO("\n".join(lines) + "\n")


def row(email="a@example.edu", ts="2026-09-28 09:00:00", python=3):
    # order matches HEADERS: timestamp, name, email, year, skills, interest, ideal, 4 comfort
    return [ts, "Test", email, "Junior", "Python, SQL", "Health", "MRI", python, 2, 1, 1]


def test_normalize_header_collapses_whitespace():
    assert normalize_header("  What kind   of\tskills  ") == "what kind of skills"


def test_messy_headers_still_match():
    messy = ["  " + h.replace(" ", "   ") + " " for h in FIELDS]
    apps = read_applicants(make_csv([row()], headers=messy))
    assert apps[0].email == "a@example.edu"
    assert apps[0].skills == ("python", "sql")
    assert apps[0].comfort["python"] == 3


def test_missing_column_names_it():
    headers = [h for h in FIELDS if h != "Year"]
    with pytest.raises(TeamformError, match="Year"):
        read_applicants(make_csv([], headers=headers))


@pytest.mark.parametrize("bad", ["0", "6", "x", ""])
def test_comfort_must_be_1_to_5(bad):
    with pytest.raises(TeamformError, match="1-5"):
        read_applicants(make_csv([row(python=bad)]))


def test_duplicate_email_keeps_latest_timestamp():
    rows = [
        row("a@example.edu", "2026-09-28 09:00:00", python=1),
        row("a@example.edu", "2026-09-29 09:00:00", python=5),
        row("a@example.edu", "2026-09-27 09:00:00", python=2),
    ]
    apps = read_applicants(make_csv(rows))
    assert len(apps) == 1 and apps[0].comfort["python"] == 5


def test_sorted_by_email():
    apps = read_applicants(make_csv([row("c@x.edu"), row("a@x.edu"), row("b@x.edu")]))
    assert [a.email for a in apps] == ["a@x.edu", "b@x.edu", "c@x.edu"]


def test_mock_data_loads():
    assert len(load_applicants(mock_applicants_path())) == 20
    with open(mock_projects_path()) as f:
        assert len(read_projects(f)) == 4


def test_missing_file_message():
    with pytest.raises(TeamformError, match="not found"):
        load_applicants("nope.csv")
