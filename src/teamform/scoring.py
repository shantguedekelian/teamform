"""Score how well an applicant fits a project.

score = interest match + skill match
  interest: +KEYWORD_POINTS for each project keyword found in the "interests"
            answer, and again for each found in the "ideal project" answer
  skill:    for each project skill, +LISTED_POINTS if the applicant lists it,
            plus up to COMFORT_POINTS from the 1-5 comfort rating when the
            skill is one of the four rated tools
Resume links and the "anything else" answer are never read.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from .models import Applicant, Project

KEYWORD_POINTS = 2.0
LISTED_POINTS = 2.0
COMFORT_POINTS = 2.0  # rating 1 -> 0, rating 5 -> COMFORT_POINTS

_ALIASES = {"sklearn": "scikitlearn", "torch": "pytorch", "tf": "tensorflow"}


def canon_skill(text: str) -> str:
    """'Sci-Kit Learn', 'scikit-learn' and 'sklearn' all become 'scikitlearn'."""
    key = re.sub(r"[^a-z0-9+#]", "", text.casefold())
    return _ALIASES.get(key, key)


def _has_keyword(text: str, keyword: str) -> bool:
    # match at the start of a word so "health" also finds "healthcare"
    return re.search(r"(?<![a-z0-9])" + re.escape(keyword), text) is not None


@dataclass(frozen=True)
class Match:
    score: float
    keywords: tuple[str, ...]  # project keywords the applicant mentioned
    listed: tuple[str, ...]  # project skills the applicant lists
    comfort: tuple[tuple[str, int], ...]  # (rated project skill, rating)

    def reason(self) -> str:
        parts = []
        if self.keywords:
            parts.append("interest in " + ", ".join(self.keywords))
        if self.listed:
            parts.append("lists " + ", ".join(self.listed))
        rated = [f"{s} {r}/5" for s, r in self.comfort if r > 1]  # 1 adds no points
        if rated:
            parts.append("comfort " + ", ".join(rated))
        return "; ".join(parts) or "no direct match (placed to fill the team)"


def match(applicant: Applicant, project: Project) -> Match:
    score = 0.0
    keywords = []
    for kw in project.keywords:
        hit_interest = _has_keyword(applicant.interest_text, kw)
        hit_ideal = _has_keyword(applicant.ideal_text, kw)
        if hit_interest or hit_ideal:
            keywords.append(kw)
        score += KEYWORD_POINTS * (hit_interest + hit_ideal)

    have = {canon_skill(s) for s in applicant.skills}
    ratings = {canon_skill(t): r for t, r in applicant.comfort.items()}
    listed, comfort = [], []
    for skill in project.skills:
        key = canon_skill(skill)
        if key in have:
            listed.append(skill)
            score += LISTED_POINTS
        if key in ratings:
            comfort.append((skill, ratings[key]))
            score += COMFORT_POINTS * (ratings[key] - 1) / 4
    return Match(round(score, 4), tuple(keywords), tuple(listed), tuple(comfort))
