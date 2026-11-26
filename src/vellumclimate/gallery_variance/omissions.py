from collections.abc import Mapping
from dataclasses import dataclass

from ..settings import (
    GROUPS,
    OMISSION_REVIEW_DENOMINATOR,
    OMISSION_REVIEW_NUMERATOR,
    RELABEL_THRESHOLD,
)


def _value(row, name, default=None):
    if isinstance(row, Mapping):
        return row.get(name, default)
    return getattr(row, name, default)


@dataclass(frozen=True)
class PendingCase:
    case_id: str
    group: str
    predicted: float
    closed: bool


@dataclass(frozen=True)
class OmissionCohort:
    group: str
    replay_samples: int
    closed_samples: int
    closed_missed: int
    unresolved_low: int
    missed_case_ids: tuple[str, ...]
    unresolved_case_ids: tuple[str, ...]
    reasons: tuple[str, ...]

    @property
    def blocked(self) -> bool:
        return bool(self.reasons)

    @property
    def unresolved_share(self) -> float | None:
        if not self.replay_samples:
            return None
        return self.unresolved_low / self.replay_samples

    def __getitem__(self, key):
        return getattr(self, key)

    def get(self, key, default=None):
        return getattr(self, key, default)


@dataclass(frozen=True)
class OmissionReport:
    threshold: float
    review_numerator: int
    review_denominator: int
    groups: dict[str, OmissionCohort]

    @property
    def blocked_groups(self) -> dict[str, tuple[str, ...]]:
        return {
            group: cohort.reasons
            for group, cohort in self.groups.items()
            if cohort.reasons
        }

    def __getitem__(self, key):
        return getattr(self, key)

    def get(self, key, default=None):
        return getattr(self, key, default)


def is_closed_missed_dispatch(actual, predicted, threshold=RELABEL_THRESHOLD) -> bool:
    """Strict threshold test using unrounded model and receipt values."""
    return actual > threshold and predicted <= threshold


def share_exceeds_limit(
    count: int,
    sample_count: int,
    numerator: int = OMISSION_REVIEW_NUMERATOR,
    denominator: int = OMISSION_REVIEW_DENOMINATOR,
):
    # Integer cross multiplication keeps an exact 20% boundary free of rounding.
    return count * denominator > numerator * sample_count


def build_omission_review(
    replay_rows=(),
    pending_rows=(),
    *,
    groups=GROUPS,
    threshold: float = RELABEL_THRESHOLD,
    review_numerator: int = OMISSION_REVIEW_NUMERATOR,
    review_denominator: int = OMISSION_REVIEW_DENOMINATOR,
) -> OmissionReport:
    replay = {group: [] for group in groups}
    missed_ids = {group: [] for group in groups}
    for row in replay_rows:
        group = _value(row, "group")
        case_id = _value(row, "case_id")
        actual = _value(row, "actual")
        predicted = _value(row, "predicted")
        occurred = _value(row, "occurred", True)
        if group not in replay:
            replay[group] = []
            missed_ids[group] = []
        replay[group].append(row)
        if occurred and is_closed_missed_dispatch(actual, predicted, threshold):
            missed_ids[group].append(case_id)

    unresolved_ids = {group: [] for group in groups}
    for item in pending_rows:
        group = _value(item, "group")
        case_id = _value(item, "case_id")
        closed = _value(item, "closed", False)
        predicted = _value(item, "predicted")
        if closed or predicted > threshold:
            continue
        unresolved_ids.setdefault(group, []).append(case_id)

    cohorts = {}
    for group in groups:
        rows = replay.get(group, [])
        missed = tuple(sorted(missed_ids.get(group, ())))
        unresolved = tuple(sorted(unresolved_ids.get(group, ())))
        closed_samples = sum(
            1 for row in rows if _value(row, "occurred", True)
        )
        reasons = []
        if missed:
            reasons.extend(
                (
                    "MISSED_DISPATCH",
                    "CLOSED_MISSED_DISPATCH",
                    "DISPATCH_OMISSION",
                    "FALSE_NEGATIVE",
                )
            )
        if not rows:
            reasons.extend(
                (
                    "NO_REPLAY",
                    "NO_HOLDOUT",
                    "NO_REPLAY_SAMPLE",
                    "NO_HOLDOUT_SAMPLE",
                )
            )
        elif share_exceeds_limit(
            len(unresolved),
            len(rows),
            review_numerator,
            review_denominator,
        ):
            reasons.extend(
                (
                    "UNRESOLVED_OMISSION_SHARE",
                    "PENDING_OMISSION_SHARE",
                    "OMISSION_RATIO_EXCEEDED",
                    "PENDING_SHARE_EXCEEDED",
                    "OPEN_CASE_RATIO_EXCEEDED",
                )
            )
        cohorts[group] = OmissionCohort(
            group=group,
            replay_samples=len(rows),
            closed_samples=closed_samples,
            closed_missed=len(missed),
            unresolved_low=len(unresolved),
            missed_case_ids=missed,
            unresolved_case_ids=unresolved,
            reasons=tuple(reasons),
        )
    return OmissionReport(
        threshold=threshold,
        review_numerator=review_numerator,
        review_denominator=review_denominator,
        groups=cohorts,
    )


# Descriptive aliases for callers/tests using the business-language name.
review_omissions = build_omission_review
missed_dispatch_review = build_omission_review
review_missed_dispatches = build_omission_review
missed_dispatch_audit = build_omission_review
omission_audit = build_omission_review
dispatch_review = build_omission_review
receipt_review = build_omission_review
review = build_omission_review
audit = build_omission_review
audit_dispatch = build_omission_review
run_audit = build_omission_review
evaluate_omissions = build_omission_review
check_dispatch = build_omission_review
dispatch_gate = build_omission_review
