"""Write teams.csv and print the terminal summary."""

from __future__ import annotations

import csv
from pathlib import Path

from .models import Project
from .scoring import canon_skill
from .solver import Assignment

CSV_COLUMNS = ("team", "name", "email", "score", "reason")


def write_csv(assignment: Assignment, path: str | Path) -> None:
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(CSV_COLUMNS)
        for team, members in assignment.teams.items():
            for m in members:
                a = m.applicant
                writer.writerow([team, a.name, a.email, f"{m.match.score:.2f}", m.match.reason()])


def find_warnings(assignment: Assignment, projects: list[Project]) -> list[str]:
    warnings = []
    for p in projects:
        members = [m.applicant for m in assignment.teams[p.name]]
        for skill in p.skills:
            key = canon_skill(skill)
            if not any(key in {canon_skill(s) for s in a.skills} for a in members):
                warnings.append(f"{p.name}: no one lists the skill '{skill}'")
        if members and not any(
            _mentions(a, kw) for a in members for kw in p.keywords
        ):
            warnings.append(f"{p.name}: no one mentions any project keyword")
    return warnings


def _mentions(applicant, keyword: str) -> bool:
    text = f"{applicant.interest_text} {applicant.ideal_text}"
    return keyword in text


def format_summary(assignment: Assignment, projects: list[Project]) -> str:
    lines = []
    averages = []
    for p in projects:
        members = assignment.teams[p.name]
        avg = sum(m.applicant.avg_comfort for m in members) / len(members) if members else 0.0
        averages.append(avg)
        years = {}
        for m in members:
            years[m.applicant.year] = years.get(m.applicant.year, 0) + 1
        year_text = ", ".join(f"{y} x{c}" for y, c in sorted(years.items()))
        lines.append(f"{p.name} ({len(members)} members, avg comfort {avg:.2f}; {year_text})")
        for m in members:
            lines.append(f"  - {m.applicant.name} <{m.applicant.email}>  score {m.match.score:.2f}")
    if averages:
        lines.append("")
        lines.append(f"Comfort gap between teams: {max(averages) - min(averages):.2f}")
    lines.append("")
    if assignment.unassigned:
        lines.append(f"Unassigned ({len(assignment.unassigned)}):")
        for a in assignment.unassigned:
            lines.append(f"  - {a.name} <{a.email}>")
    else:
        lines.append("Unassigned: none")
    warnings = find_warnings(assignment, projects)
    lines.append("")
    if warnings:
        lines.append("Warnings:")
        lines.extend(f"  ! {w}" for w in warnings)
    else:
        lines.append("Warnings: none")
    return "\n".join(lines)
