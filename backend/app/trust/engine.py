from dataclasses import dataclass

LEVEL_ORDER = ("L0", "L1", "L2", "L3", "L4")
LEVEL_LABELS = {
    "L0": "Observe",
    "L1": "Draft",
    "L2": "Act with approval",
    "L3": "Act within limits",
    "L4": "Autonomous",
}

PROMOTION_MIN_RUNS = 20
PROMOTION_MIN_APPROVAL_RATE = 0.90
PROMOTION_MAX_TWIN_ERROR = 10.0
DEMOTION_MAX_TWIN_ERROR = 20.0


@dataclass(frozen=True)
class TrustTransitionResult:
    previous_level: str
    new_level: str
    new_label: str
    previous_score: float
    new_score: float
    runs_total: int
    approved_runs: int
    event_type: str
    promotion_proposed: bool
    reason: str


def step_level(level: str, delta: int) -> str:
    idx = LEVEL_ORDER.index(level) if level in LEVEL_ORDER else 0
    next_idx = max(0, min(len(LEVEL_ORDER) - 1, idx + delta))
    return LEVEL_ORDER[next_idx]


def evaluate_trust_transition(
    *,
    current_level: str,
    current_score: float,
    runs_total: int,
    approved_runs: int,
    prediction_error: float,
    outcome_ok: bool,
    human_override: bool,
) -> TrustTransitionResult:
    if human_override or not outcome_ok or prediction_error > DEMOTION_MAX_TWIN_ERROR:
        next_level = step_level(current_level, -1)
        next_score = round(max(0.0, current_score - 8.0), 2)
        reason_parts = []
        if human_override:
            reason_parts.append("human override recorded")
        if not outcome_ok:
            reason_parts.append("negative execution outcome")
        if prediction_error > DEMOTION_MAX_TWIN_ERROR:
            reason_parts.append(f"Twin prediction error {prediction_error:.1f} > 20.0")
        return TrustTransitionResult(
            previous_level=current_level,
            new_level=next_level,
            new_label=LEVEL_LABELS[next_level],
            previous_score=current_score,
            new_score=next_score,
            runs_total=runs_total + 1,
            approved_runs=approved_runs,
            event_type="auto_demotion",
            promotion_proposed=False,
            reason=f"Auto-demoted from {current_level} to {next_level}: {', '.join(reason_parts)}.",
        )

    new_total = runs_total + 1
    new_approved = approved_runs + 1
    approval_rate = new_approved / max(new_total, 1)
    delta = 1.5 if prediction_error <= 5.0 else 0.5
    next_score = round(min(100.0, current_score + delta), 2)

    can_propose = (
        current_level != "L4"
        and new_total >= PROMOTION_MIN_RUNS
        and approval_rate >= PROMOTION_MIN_APPROVAL_RATE
        and prediction_error <= PROMOTION_MAX_TWIN_ERROR
    )
    if can_propose:
        target = step_level(current_level, 1)
        return TrustTransitionResult(
            previous_level=current_level,
            new_level=current_level,
            new_label=LEVEL_LABELS[current_level],
            previous_score=current_score,
            new_score=next_score,
            runs_total=new_total,
            approved_runs=new_approved,
            event_type="promotion_proposed",
            promotion_proposed=True,
            reason=(
                f"Eligible for promotion {current_level} -> {target}: "
                f"{new_approved}/{new_total} approved ({approval_rate:.0%}), "
                f"Twin error {prediction_error:.1f}."
            ),
        )

    return TrustTransitionResult(
        previous_level=current_level,
        new_level=current_level,
        new_label=LEVEL_LABELS[current_level],
        previous_score=current_score,
        new_score=next_score,
        runs_total=new_total,
        approved_runs=new_approved,
        event_type="calibrated",
        promotion_proposed=False,
        reason=f"Outcome verified (Twin error {prediction_error:.1f}); trust calibrated.",
    )


def confirm_promotion(
    *,
    current_level: str,
    current_score: float,
    runs_total: int,
    approved_runs: int,
) -> TrustTransitionResult:
    next_level = step_level(current_level, 1)
    next_score = round(min(100.0, current_score + 2.0), 2)
    return TrustTransitionResult(
        previous_level=current_level,
        new_level=next_level,
        new_label=LEVEL_LABELS[next_level],
        previous_score=current_score,
        new_score=next_score,
        runs_total=runs_total,
        approved_runs=approved_runs,
        event_type="human_promotion",
        promotion_proposed=False,
        reason=f"Human confirmed promotion from {current_level} to {next_level}.",
    )
