from dataclasses import replace

from vellumclimate.humidity_smoother.estimator import infer


def test_weekly_out_of_schedule_offset_decays(learning):
    *_, signals, _, model = learning
    signal = signals[-1]
    safe = {
        **model.state,
        "cabinet_offsets": {signal.record.group: (2.0, signal.record.day)},
    }
    neutral = {**safe, "cabinet_offsets": {}}
    later = replace(signal, record=replace(signal.record, day=signal.record.day + 7))
    assert (
        infer(safe, signal) - infer(neutral, signal)
        > infer(safe, later) - infer(neutral, later)
        > 0
    )
