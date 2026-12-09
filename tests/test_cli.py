import csv
import shutil

from teamform.cli import main
from teamform.resources import mock_applicants_path, mock_projects_path


def test_demo_runs(capsys):
    assert main(["demo"]) == 0
    out = capsys.readouterr().out
    assert "Medical AI" in out and "Unassigned: none" in out


def test_assign_writes_csv(tmp_path, capsys):
    apps, projs = tmp_path / "a.csv", tmp_path / "p.yaml"  # inputs can live anywhere
    shutil.copy(mock_applicants_path(), apps)
    shutil.copy(mock_projects_path(), projs)
    out = tmp_path / "teams.csv"
    assert main(["assign", str(apps), str(projs), "--out", str(out)]) == 0
    with open(out, newline="") as f:
        rows = list(csv.DictReader(f))
    assert list(rows[0]) == ["team", "name", "email", "score", "reason"]
    assert len(rows) == 20


def test_output_is_identical_across_runs(tmp_path):
    outs = []
    for i in range(2):
        out = tmp_path / f"t{i}.csv"
        main(["demo", "--out", str(out)])
        outs.append(out.read_bytes())
    assert outs[0] == outs[1]


def test_infeasible_exits_with_message(tmp_path, capsys):
    projs = tmp_path / "p.yaml"
    projs.write_text("projects:\n  - {name: Big, min_size: 30, max_size: 40}\n")
    assert main(["assign", str(mock_applicants_path()), str(projs)]) == 1
    err = capsys.readouterr().err
    assert err.startswith("error:") and "at least 30" in err and "20 applicants" in err


def test_missing_file(capsys):
    assert main(["assign", "nope.csv", "nope.yaml"]) == 1
    assert "not found" in capsys.readouterr().err
