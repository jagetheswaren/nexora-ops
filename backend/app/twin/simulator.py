import random
from dataclasses import dataclass


@dataclass(frozen=True)
class TwinSimulationOutput:
    before_risk: float
    after_risk: float
    cost_usd: float
    cost_delta_pct: float
    days_of_stock_before: float
    days_of_stock_after: float
    stockout_before_pct: float
    stockout_after_pct: float
    confidence: float


def monte_carlo_stockout_pct(
    *,
    on_hand: float,
    avg_daily_demand: float,
    lead_time_mean: float,
    lead_time_sd: float,
    runs: int = 1000,
    seed: int = 42,
) -> float:
    rng = random.Random(seed)
    stockouts = 0
    demand_sd = max(0.5, avg_daily_demand * 0.15)
    for _ in range(runs):
        sampled_lead = max(0.5, rng.gauss(lead_time_mean, lead_time_sd))
        sampled_demand = max(0.5, rng.gauss(avg_daily_demand, demand_sd))
        if sampled_lead * sampled_demand > on_hand:
            stockouts += 1
    return round((stockouts / max(runs, 1)) * 100.0, 1)


def compute_risk_score(
    *,
    stockout_pct: float,
    cost_usd: float,
    remaining_budget_usd: float,
    supplier_reliability: float,
    complexity_score: float = 20.0,
) -> float:
    budget_impact = min(100.0, (cost_usd / max(remaining_budget_usd, 1.0)) * 100.0)
    vendor_risk = max(0.0, min(100.0, (1.0 - supplier_reliability) * 100.0))
    raw = (
        0.4 * stockout_pct
        + 0.3 * budget_impact
        + 0.2 * vendor_risk
        + 0.1 * complexity_score
    )
    return round(max(0.0, min(100.0, raw)), 1)


def simulate_supplier_delay(
    *,
    on_hand: int,
    avg_daily_demand: float,
    unit_cost: float,
    primary_lead_mean: float,
    primary_lead_sd: float,
    primary_reliability: float,
    delay_days: float,
    backup_lead_mean: float,
    backup_lead_sd: float,
    backup_reliability: float,
    expedite_qty: int,
    proposed_cost_usd: float,
    remaining_budget_usd: float,
    seed: int = 42,
) -> TwinSimulationOutput:
    days_before = round(on_hand / max(avg_daily_demand, 0.1), 1)
    effective_on_hand_after = on_hand + expedite_qty
    days_after = round(effective_on_hand_after / max(avg_daily_demand, 0.1), 1)

    stockout_before = monte_carlo_stockout_pct(
        on_hand=float(on_hand),
        avg_daily_demand=avg_daily_demand,
        lead_time_mean=primary_lead_mean + delay_days,
        lead_time_sd=primary_lead_sd,
        seed=seed,
    )
    stockout_after = monte_carlo_stockout_pct(
        on_hand=float(effective_on_hand_after),
        avg_daily_demand=avg_daily_demand,
        lead_time_mean=backup_lead_mean,
        lead_time_sd=backup_lead_sd,
        seed=seed,
    )

    before_risk = compute_risk_score(
        stockout_pct=stockout_before,
        cost_usd=0.0,
        remaining_budget_usd=remaining_budget_usd,
        supplier_reliability=primary_reliability,
        complexity_score=30.0,
    )
    after_risk = compute_risk_score(
        stockout_pct=stockout_after,
        cost_usd=proposed_cost_usd,
        remaining_budget_usd=remaining_budget_usd,
        supplier_reliability=backup_reliability,
        complexity_score=20.0,
    )

    baseline_cost = max(1.0, expedite_qty * unit_cost)
    delta_pct = round(((proposed_cost_usd - baseline_cost) / baseline_cost) * 100.0, 1)

    return TwinSimulationOutput(
        before_risk=before_risk,
        after_risk=after_risk,
        cost_usd=round(proposed_cost_usd, 2),
        cost_delta_pct=delta_pct,
        days_of_stock_before=days_before,
        days_of_stock_after=days_after,
        stockout_before_pct=stockout_before,
        stockout_after_pct=stockout_after,
        confidence=0.91,
    )


def _monte_carlo_sla_breach_pct(
    *,
    backlog: float,
    capacity_per_hour: float,
    sla_window_hours: float = 8.0,
    runs: int = 1000,
    seed: int = 42,
) -> float:
    rng = random.Random(seed)
    breaches = 0
    for _ in range(runs):
        sampled_backlog = max(1.0, rng.gauss(backlog, max(1.0, backlog * 0.14)))
        sampled_cap = max(0.5, rng.gauss(capacity_per_hour, max(0.4, capacity_per_hour * 0.12)))
        if (sampled_backlog / sampled_cap) > sla_window_hours:
            breaches += 1
    return round((breaches / max(runs, 1)) * 100.0, 1)


def simulate_ticket_spike(
    *,
    open_tickets: int,
    spike_multiplier: float,
    staff_assigned: int,
    shift_hours: float,
    overtime_cost_usd: float,
    remaining_budget_usd: float,
    seed: int = 42,
) -> TwinSimulationOutput:
    effective_backlog = max(1.0, open_tickets * spike_multiplier)
    baseline_cap_per_hr = max(3.5, open_tickets / 9.0)
    mitigated_backlog = effective_backlog * (0.45 if staff_assigned >= 2 else 0.75)
    staffed_cap_per_hr = baseline_cap_per_hr + max(1, staff_assigned) * (shift_hours / 4.0) * 3.2

    breach_before = _monte_carlo_sla_breach_pct(
        backlog=effective_backlog, capacity_per_hour=baseline_cap_per_hr, seed=seed
    )
    breach_after = _monte_carlo_sla_breach_pct(
        backlog=mitigated_backlog, capacity_per_hour=staffed_cap_per_hr, seed=seed
    )

    before_risk = compute_risk_score(
        stockout_pct=breach_before,
        cost_usd=0.0,
        remaining_budget_usd=remaining_budget_usd,
        supplier_reliability=0.85,
        complexity_score=25.0,
    )
    after_risk = compute_risk_score(
        stockout_pct=breach_after,
        cost_usd=overtime_cost_usd,
        remaining_budget_usd=remaining_budget_usd,
        supplier_reliability=0.95,
        complexity_score=15.0,
    )

    baseline_hrs = round(effective_backlog / baseline_cap_per_hr, 1)
    staffed_hrs = round(effective_backlog / staffed_cap_per_hr, 1)
    baseline_cost = max(1.0, open_tickets * 15.0)
    delta_pct = round(((overtime_cost_usd - baseline_cost) / baseline_cost) * 100.0, 1)

    return TwinSimulationOutput(
        before_risk=before_risk,
        after_risk=after_risk,
        cost_usd=round(overtime_cost_usd, 2),
        cost_delta_pct=delta_pct,
        days_of_stock_before=baseline_hrs,
        days_of_stock_after=staffed_hrs,
        stockout_before_pct=breach_before,
        stockout_after_pct=breach_after,
        confidence=0.89,
    )
