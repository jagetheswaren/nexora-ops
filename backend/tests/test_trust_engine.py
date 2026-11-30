from app.trust.engine import confirm_promotion, evaluate_trust_transition


def test_proposes_promotion_after_20_runs_and_low_error() -> None:
    res = evaluate_trust_transition(
        current_level="L2",
        current_score=88.0,
        runs_total=19,
        approved_runs=18,
        prediction_error=3.5,
        outcome_ok=True,
        human_override=False,
    )
    assert res.promotion_proposed is True
    assert res.event_type == "promotion_proposed"
    assert res.new_level == "L2"
    assert res.runs_total == 20
    assert res.approved_runs == 19


def test_does_not_propose_below_20_runs() -> None:
    res = evaluate_trust_transition(
        current_level="L2",
        current_score=88.0,
        runs_total=18,
        approved_runs=18,
        prediction_error=1.0,
        outcome_ok=True,
        human_override=False,
    )
    assert res.promotion_proposed is False
    assert res.event_type == "calibrated"


def test_auto_demotes_on_human_override_and_clamps_l0() -> None:
    demoted = evaluate_trust_transition(
        current_level="L3",
        current_score=90.0,
        runs_total=30,
        approved_runs=28,
        prediction_error=4.0,
        outcome_ok=True,
        human_override=True,
    )
    assert demoted.event_type == "auto_demotion"
    assert demoted.new_level == "L2"
    assert demoted.new_score == 82.0

    clamped = evaluate_trust_transition(
        current_level="L0",
        current_score=5.0,
        runs_total=2,
        approved_runs=0,
        prediction_error=25.0,
        outcome_ok=False,
        human_override=False,
    )
    assert clamped.new_level == "L0"
    assert clamped.new_score == 0.0


def test_human_confirmation_promotes_one_level() -> None:
    res = confirm_promotion(
        current_level="L2",
        current_score=89.5,
        runs_total=20,
        approved_runs=19,
    )
    assert res.event_type == "human_promotion"
    assert res.new_level == "L3"
    assert res.new_label == "Act within limits"
