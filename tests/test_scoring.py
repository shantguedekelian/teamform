from datetime import datetime

from teamform.models import Applicant, Project
from teamform.scoring import canon_skill, match


def applicant(**kw):
    base = dict(
        email="a@x.edu", name="A", year="Junior", skills=("python",),
        interest_text="", ideal_text="",
        comfort={"python": 5, "scikit-learn": 1, "pytorch": 1, "tensorflow": 1},
        timestamp=datetime(2026, 1, 1),
    )
    base.update(kw)
    return Applicant(**base)


PROJECT = Project("P", 2, 4, keywords=("health", "mri"), skills=("python", "pytorch"))


def test_canon_skill_aliases():
    assert canon_skill("Sci-Kit Learn") == canon_skill("sklearn") == "scikitlearn"


def test_interest_counts_both_answers_and_prefix():
    m = match(applicant(interest_text="healthcare", ideal_text="mri and health"), PROJECT)
    assert m.keywords == ("health", "mri")
    assert m.score > match(applicant(interest_text="healthcare"), PROJECT).score


def test_skill_listed_and_comfort():
    low = match(applicant(), PROJECT)
    high = match(applicant(skills=("python", "PyTorch"), comfort={"python": 5, "scikit-learn": 1, "pytorch": 5, "tensorflow": 1}), PROJECT)
    assert high.score > low.score
    assert "pytorch" in high.listed and ("pytorch", 5) in high.comfort


def test_no_match_reason():
    m = match(applicant(skills=(), comfort={"python": 1, "scikit-learn": 1, "pytorch": 1, "tensorflow": 1}), PROJECT)
    assert m.score == 0 and "no direct match" in m.reason()


def test_word_start_only():
    assert match(applicant(interest_text="unhealthy"), PROJECT).keywords == ()
