"""Command-line entry point: `teamform assign ...` and `teamform demo`."""

from __future__ import annotations

import argparse
import sys

from .errors import TeamformError
from .loader import load_applicants
from .projects import load_projects
from .report import format_summary, write_csv
from .resources import mock_applicants_path, mock_projects_path
from .solver import assign


def _run(applicants_path, projects_path, out) -> None:
    applicants = load_applicants(applicants_path)
    projects = load_projects(projects_path)
    result = assign(applicants, projects)
    print(format_summary(result, projects))
    if out:
        write_csv(result, out)
        print(f"\nWrote {out}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="teamform", description="Assign club applicants to project teams."
    )
    sub = parser.add_subparsers(dest="command", required=True)
    a = sub.add_parser("assign", help="assign applicants from a Google Form CSV export")
    a.add_argument("applicants", help="applicants CSV")
    a.add_argument("projects", help="projects YAML")
    a.add_argument("--out", default="teams.csv", help="output CSV (default: teams.csv)")
    d = sub.add_parser("demo", help="run on the bundled mock data")
    d.add_argument("--out", help="also write the result to this CSV")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.command == "assign":
            _run(args.applicants, args.projects, args.out)
        else:
            _run(mock_applicants_path(), mock_projects_path(), args.out)
    except TeamformError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
