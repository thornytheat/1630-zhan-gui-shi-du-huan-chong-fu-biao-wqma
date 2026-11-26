from pathlib import Path
from dataclasses import asdict, replace

from . import settings
from .display_readings.service import known_labels, sample, stage
from .buffer_signature.service import (
    encode,
    fit_audit,
    learn_bank,
    measure_sensitivity,
    ranges,
    reference_summary,
    trace,
)
from .humidity_smoother.service import fit, forecast_card
from .exhibit_holdout.service import backcheck, score_card, split
from .gallery_variance.service import decide, readiness, review, shift_alerts
from .gallery_variance.omissions import (
    PendingCase,
    build_omission_review,
    missed_dispatch_review,
    review_missed_dispatches,
)
from .climate_slots.service import (
    allocate,
    context,
    operational_check,
    quota,
    review_capacity,
    summarize_workload,
)
from .condition_card.service import compile_delivery
from .settings import (
    DEFAULT_BUDGET,
    DEFAULT_DAY,
    FIELD_BOUNDS,
    CRITICAL_FIELDS,
    GROUPS,
)

ROOT = Path(__file__).resolve().parents[2]


def plan(packet=None, *, as_of=DEFAULT_DAY, capacity=DEFAULT_BUDGET):
    if type(as_of) is not int or not 70 <= as_of <= 36_500:
        raise ValueError("快照日上午必须在第 70 日至第 36500 日之间")
    capacity = quota(capacity)
    packet = sample(ROOT) if packet is None else packet
    intake = stage(packet, as_of)
    bounds = split(as_of)
    training_snapshot = stage(packet, bounds.train_before - 1)
    bank = learn_bank(training_snapshot.observations, bounds.train_before)
    signals = [encode(row, bank) for row in intake.observations]
    history = [encode(row, bank) for row in training_snapshot.observations]
    model = fit(history, known_labels(training_snapshot, bounds.train_before - 1))
    assessment = backcheck(signals, intake, bounds, model)
    # 候选只用在快照日已入账的单据，候选结果标签不参与得分。
    ready = [
        item for item in signals if bounds.validate_before <= item.record.day <= as_of
    ]
    shifts = review(history, ready)
    current_groups = {}
    historic_groups = {}
    for row in ready:
        current_groups.setdefault(row.record.group, []).append(row)
    for row in history:
        historic_groups.setdefault(row.record.group, []).append(row)
    score_cards = {
        signal.record.case_id: score_card(model, assessment, signal)
        for signal in ready
    }
    # 当日派单只使用快照日前一日终已确认且结案的回执；快照日当天及以后一律视为迟到。
    visible_labels = known_labels(intake, as_of - 1)
    closed_cases = {
        case_id
        for case_id, label in visible_labels.items()
        if label.available < as_of and label.occurred
    }
    omission_review = build_omission_review(
        assessment.rows,
        [
            PendingCase(
                signal.record.case_id,
                signal.record.group,
                score_cards[signal.record.case_id].estimate,
                signal.record.case_id in closed_cases,
            )
            for signal in ready
        ],
        groups=GROUPS,
        threshold=settings.RELABEL_THRESHOLD,
    )
    decisions = []
    details = {}
    for signal in ready:
        case_id = signal.record.case_id
        rules = decide(signal, shifts, assessment.test_passed, history)
        estimate = score_cards[case_id]
        omission = omission_review.groups[signal.record.group]
        if omission.reasons:
            rules = replace(
                rules,
                allowed=False,
                reasons=tuple(dict.fromkeys((*rules.reasons, *omission.reasons))),
                source="incumbent",
            )
        fields = signal.record.reported
        filled = {
            key: (max(lo, 0.0) if key in CRITICAL_FIELDS else (lo + hi) / 2)
            if fields.get(key) is None
            else fields[key]
            for key, (lo, hi) in FIELD_BOUNDS.items()
        }
        operative_score = estimate.estimate if rules.allowed else estimate.prior
        operating = operational_check(filled, operative_score)
        local = context(
            signal,
            current_groups[signal.record.group],
            historic_groups.get(signal.record.group, []),
            operative_score,
        )
        if rules.allowed and (operating["requires_operator"] or local["decision"]):
            reasons = tuple(
                note for note in (operating["reason"], local["decision"]) if note
            )
            rules = replace(rules, allowed=False, reasons=reasons, source="incumbent")
        decisions.append((estimate, rules))
        omission_evidence = asdict(omission)
        omission_evidence["blocked"] = omission.blocked
        omission_evidence["unresolved_share"] = omission.unresolved_share
        details[case_id] = {
            **trace(signal),
            "trained_estimate": estimate.estimate,
            "incumbent_estimate": estimate.prior,
            "trust_reasons": list(rules.reasons),
            "used_source": rules.source,
            "omission_review": omission_evidence,
            "operational_check": operating,
            "operating_context": local,
            "sensitivity": measure_sensitivity(
                signal, bank, ("current_rh", "visiting")
            ),
        }
    omission_card = asdict(omission_review)
    for group, cohort in omission_review.groups.items():
        omission_card["groups"][group]["blocked"] = cohort.blocked
        omission_card["groups"][group]["unresolved_share"] = cohort.unresolved_share
    omission_card["blocked_groups"] = {
        group: list(reasons)
        for group, reasons in omission_review.blocked_groups.items()
    }
    late_outcomes = [
        outcome for outcome in intake.outcomes if outcome.available >= as_of
    ]
    omission_card["late_receipts"] = [
        {
            "case_id": outcome.case_id,
            "available": outcome.available,
            "reason": "LATE_RECEIPT",
            "code": "LABEL_LATE",
        }
        for outcome in late_outcomes
    ]
    omission_card["late_receipts"].extend(
        {
            "case_id": issue.case_id,
            "available": None,
            "reason": "AFTER_SNAPSHOT",
            "code": issue.code,
            "occurrences": issue.occurrences,
        }
        for issue in intake.rejections
        if issue.stream == "outcome" and issue.code == "LABEL_NOT_VISIBLE"
    )
    result = allocate(decisions, capacity, as_of)
    return compile_delivery(
        snapshot=as_of,
        plan=result,
        intake=intake,
        assessment=assessment,
        drift=shifts,
        model=forecast_card(model, ready, bank),
        signals={
            "ranges": ranges(ready),
            "dispatch_audit": omission_card,
            "omission_review": omission_card,
            "missed_dispatch_review": omission_card,
            "reference_coverage": fit_audit(ready, bank),
            "reference_scale": reference_summary(bank),
            "shift_alerts": shift_alerts(shifts),
            "shift_coverage": readiness(shifts),
            "workload_review": summarize_workload(result.decisions, details),
            "capacity_review": review_capacity(result),
        },
        details=details,
        dispatch_audit=omission_card,
    )
