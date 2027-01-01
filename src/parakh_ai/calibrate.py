"""Compare the judge with a person's ratings of the same answers."""

from enum import StrEnum

from pydantic import Field

from parakh_ai.models import RunRecord, Strict

MIN_AGREEMENT = 0.85
MIN_KAPPA = 0.6


class Rating(StrEnum):
    RIGHT = "right"
    PARTLY = "partly"  # true as far as it goes, but leaves out something that matters
    WRONG = "wrong"


class Ratings(Strict):
    """Ratings of one run, made before seeing the judge's verdicts."""

    rated_by: str = Field(min_length=1)
    # False if an AI made or helped with the ratings. Two AIs agreeing proves little, so
    # such ratings can show disagreements but never make the judge trusted.
    independent: bool = True
    run_started_at: str  # ties the ratings to the exact answers that were read
    ratings: dict[str, Rating]


class Calibration(Strict):
    compared: int
    agreement: float
    kappa: float | None  # None when it can't be calculated
    independent: bool
    disagreements: list[str]

    @property
    def trusted(self) -> bool:
        good = self.agreement >= MIN_AGREEMENT and (self.kappa or 0) >= MIN_KAPPA
        return good and self.independent


def cohens_kappa(pairs: list[tuple[bool, bool]]) -> float | None:
    """Agreement beyond chance. None if both raters gave everything the same single verdict."""
    n = len(pairs)
    observed = sum(a == b for a, b in pairs) / n
    first, second = sum(a for a, _ in pairs) / n, sum(b for _, b in pairs) / n
    by_chance = first * second + (1 - first) * (1 - second)
    return None if by_chance == 1 else (observed - by_chance) / (1 - by_chance)


def calibrate(record: RunRecord, ratings: Ratings, judge: str = "key_facts") -> Calibration:
    """Compare on pass or fail: only a "right" answer should pass the judge."""
    if ratings.run_started_at != record.started_at:
        raise ValueError(
            f"the ratings are for the run of {ratings.run_started_at}, not {record.started_at}"
        )
    judged = {r.case_id: r.scores[judge] for r in record.results if judge in r.scores}
    unrated = sorted(set(judged) - set(ratings.ratings))
    if unrated or not judged:
        raise ValueError(f"no rating for: {', '.join(unrated) or 'any judged case'}")
    pairs, disagreements = [], []
    for case_id, score in judged.items():
        human = ratings.ratings[case_id]
        pairs.append((human is Rating.RIGHT, score.passed))
        if (human is Rating.RIGHT) != score.passed:
            verdict = "pass" if score.passed else "fail"
            disagreements.append(f"{case_id}: rated {human}, judge {verdict} ({score.reason})")
    return Calibration(
        compared=len(pairs),
        agreement=sum(a == b for a, b in pairs) / len(pairs),
        kappa=cohens_kappa(pairs),
        independent=ratings.independent,
        disagreements=disagreements,
    )
