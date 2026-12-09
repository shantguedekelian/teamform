"""Plain data objects shared across the package."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

COMFORT_TOOLS = ("python", "scikit-learn", "pytorch", "tensorflow")


@dataclass(frozen=True)
class Applicant:
    email: str  # UCSD Email, the unique key
    name: str
    year: str
    skills: tuple[str, ...]  # lowercased
    interest_text: str  # lowercased "interests" answer
    ideal_text: str  # lowercased "ideal project" answer
    comfort: dict[str, int]  # tool -> 1..5, keys from COMFORT_TOOLS
    timestamp: datetime

    @property
    def avg_comfort(self) -> float:
        return sum(self.comfort.values()) / len(self.comfort)


@dataclass(frozen=True)
class Project:
    name: str
    min_size: int
    max_size: int
    keywords: tuple[str, ...]  # lowercased
    skills: tuple[str, ...]  # lowercased
