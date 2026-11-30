from dataclasses import dataclass

from app.trust.engine import LEVEL_ORDER


@dataclass(frozen=True)
class GateEvaluation:
    verdict: str  # "AUTO_EXECUTE" | "REQUIRE_APPROVAL" | "BLOCKED"
    reason: str


def evaluate_authority_gate(
    *,
    agent_name: str,
    agent_level: str,
    spend_limit_usd: float,
    risk_limit: float,
    proposed_cost_usd: float,
    after_risk: float,
    remaining_budget_usd: float,
    max_single_order_usd: float = 25000.0,
    unresolved_objections: int = 0,
) -> GateEvaluation:
    if proposed_cost_usd > remaining_budget_usd:
        return GateEvaluation(
            verdict="BLOCKED",
            reason=(
                f"Blocked: ${proposed_cost_usd:,.0f} exceeds remaining department budget "
                f"(${remaining_budget_usd:,.0f})."
            ),
        )

    if proposed_cost_usd > max_single_order_usd:
        return GateEvaluation(
            verdict="BLOCKED",
            reason=(
                f"Blocked: ${proposed_cost_usd:,.0f} exceeds hard single-order ceiling "
                f"(${max_single_order_usd:,.0f})."
            ),
        )

    level_idx = LEVEL_ORDER.index(agent_level) if agent_level in LEVEL_ORDER else 0
    if level_idx < LEVEL_ORDER.index("L2"):
        return GateEvaluation(
            verdict="REQUIRE_APPROVAL",
            reason=(
                f"{agent_name} is {agent_level} (observe/draft only); human execution required."
            ),
        )

    if agent_level == "L2":
        return GateEvaluation(
            verdict="REQUIRE_APPROVAL",
            reason=(
                f"{agent_name} is L2 (Act with approval); ${proposed_cost_usd:,.0f} "
                f"requires manager confirmation."
            ),
        )

    if unresolved_objections > 0:
        return GateEvaluation(
            verdict="REQUIRE_APPROVAL",
            reason=f"Escalated: {unresolved_objections} unresolved debate objection(s) remain.",
        )

    if proposed_cost_usd > spend_limit_usd:
        return GateEvaluation(
            verdict="REQUIRE_APPROVAL",
            reason=(
                f"Escalated: ${proposed_cost_usd:,.0f} exceeds {agent_name} ({agent_level}) "
                f"limit (${spend_limit_usd:,.0f})."
            ),
        )

    if after_risk > risk_limit:
        return GateEvaluation(
            verdict="REQUIRE_APPROVAL",
            reason=(
                f"Escalated: post-mitigation risk {after_risk:.1f} exceeds {agent_name} "
                f"limit ({risk_limit:.1f})."
            ),
        )

    return GateEvaluation(
        verdict="AUTO_EXECUTE",
        reason=(
            f"Auto-approved: {agent_name} ({agent_level}) within ${spend_limit_usd:,.0f} spend "
            f"and {risk_limit:.0f} risk limits."
        ),
    )
