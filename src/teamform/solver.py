"""Assign applicants to teams with an integer program (PuLP + bundled CBC).

Hard rules
  * every applicant is on at most one team
  * every team has between min_size and max_size members
Objective (maximize)
  total match score
  + ASSIGN_BONUS per placed applicant (so zero-score people still fill teams)
  - BALANCE_WEIGHT * sum over teams |team comfort - global mean comfort * size|
    (keeps every team's average comfort near the overall average, which
    limits the gap between teams)
  - YEAR_WEIGHT * sum over teams of the biggest same-year group in the team
    (spreads class years out)
Deterministic: applicants arrive sorted by UCSD Email, projects keep file
order, and CBC runs on one thread.
"""

from __future__ import annotations

import warnings
from dataclasses import dataclass

import pulp

from .errors import TeamformError
from .models import Applicant, Project
from .scoring import Match, match

# PuLP 3.x warns about APIs removed in 4.0; we pin pulp<4, so hide the noise.
warnings.filterwarnings("ignore", category=DeprecationWarning, message=r".*(PuLP 4|PULP_CBC_CMD).*")

ASSIGN_BONUS = 1.0
BALANCE_WEIGHT = 0.5
YEAR_WEIGHT = 1.0


@dataclass
class Member:
    applicant: Applicant
    match: Match


@dataclass
class Assignment:
    teams: dict[str, list[Member]]  # project name -> members, in email order
    unassigned: list[Applicant]


def _check_basic(applicants: list[Applicant], projects: list[Project]) -> None:
    if not projects:
        raise TeamformError("No projects were given, so there is nothing to assign to.")
    if not applicants:
        raise TeamformError("No applicants were found in the CSV.")
    needed = sum(p.min_size for p in projects)
    if needed > len(applicants):
        detail = ", ".join(f"{p.name} {p.min_size}" for p in projects)
        raise TeamformError(
            f"Cannot fill every team: the projects need at least {needed} applicants "
            f"in total ({detail}) but only {len(applicants)} applicants were found. "
            f"Lower some min_size values or add {needed - len(applicants)} more applicant(s)."
        )


def assign(applicants: list[Applicant], projects: list[Project]) -> Assignment:
    _check_basic(applicants, projects)
    n = len(applicants)
    matches = {
        (i, j): match(a, p)
        for i, a in enumerate(applicants)
        for j, p in enumerate(projects)
    }
    mean_comfort = sum(a.avg_comfort for a in applicants) / n
    years = sorted({a.year for a in applicants})

    model = pulp.LpProblem("teamform", pulp.LpMaximize)
    x = {
        (i, j): pulp.LpVariable(f"x_{i}_{j}", cat="Binary")
        for i in range(n)
        for j in range(len(projects))
    }
    dev = [pulp.LpVariable(f"dev_{j}", lowBound=0) for j in range(len(projects))]
    biggest = [pulp.LpVariable(f"year_{j}", lowBound=0) for j in range(len(projects))]

    objective = pulp.lpSum(
        (matches[i, j].score + ASSIGN_BONUS) * x[i, j] for (i, j) in x
    )
    objective -= BALANCE_WEIGHT * pulp.lpSum(dev)
    objective -= YEAR_WEIGHT * pulp.lpSum(biggest)
    model += objective

    for i in range(n):
        model += pulp.lpSum(x[i, j] for j in range(len(projects))) <= 1, f"once_{i}"
    for j, p in enumerate(projects):
        size = pulp.lpSum(x[i, j] for i in range(n))
        model += size >= p.min_size, f"min_{j}"
        model += size <= p.max_size, f"max_{j}"
        surplus = pulp.lpSum(
            (applicants[i].avg_comfort - mean_comfort) * x[i, j] for i in range(n)
        )
        model += dev[j] >= surplus, f"dev_up_{j}"
        model += dev[j] >= -surplus, f"dev_dn_{j}"
        for year in years:
            in_year = pulp.lpSum(x[i, j] for i in range(n) if applicants[i].year == year)
            model += biggest[j] >= in_year, f"year_{j}_{year}"

    model.solve(pulp.PULP_CBC_CMD(msg=False, threads=1))
    status = pulp.LpStatus[model.status]
    if status != "Optimal":
        raise TeamformError(
            f"No valid assignment exists ({status.lower()}): the team size limits "
            f"cannot be met with {n} applicants."
        )

    teams: dict[str, list[Member]] = {p.name: [] for p in projects}
    placed = set()
    for (i, j), var in x.items():
        if var.value() is not None and var.value() > 0.5:
            teams[projects[j].name].append(Member(applicants[i], matches[i, j]))
            placed.add(i)
    for members in teams.values():
        members.sort(key=lambda m: m.applicant.email)
    unassigned = [a for i, a in enumerate(applicants) if i not in placed]
    return Assignment(teams, unassigned)
