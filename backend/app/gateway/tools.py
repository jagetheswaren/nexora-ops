from dataclasses import dataclass

from app.trust.engine import LEVEL_ORDER


class ToolPermissionError(PermissionError):
    """Raised when an agent attempts a tool outside its autonomy level or role."""


@dataclass(frozen=True)
class ToolDefinition:
    name: str
    access_mode: str  # "read" or "write"
    min_level: str
    allowed_roles: tuple[str, ...]
    description: str


TOOL_REGISTRY: dict[str, ToolDefinition] = {
    "get_inventory": ToolDefinition(
        name="get_inventory",
        access_mode="read",
        min_level="L0",
        allowed_roles=("Orchestrator", "Procurement", "Finance", "Risk/Critic"),
        description="Read current inventory levels and reorder points.",
    ),
    "list_suppliers": ToolDefinition(
        name="list_suppliers",
        access_mode="read",
        min_level="L0",
        allowed_roles=("Orchestrator", "Procurement", "Finance", "Risk/Critic"),
        description="Read vendor lead times, reliability, and price indices.",
    ),
    "get_budget": ToolDefinition(
        name="get_budget",
        access_mode="read",
        min_level="L0",
        allowed_roles=("Orchestrator", "Finance", "Procurement", "Risk/Critic"),
        description="Read department budget totals and current spend.",
    ),
    "read_tickets": ToolDefinition(
        name="read_tickets",
        access_mode="read",
        min_level="L0",
        allowed_roles=("Orchestrator", "Support", "HR/Ops", "Risk/Critic"),
        description="Read sanitized customer support ticket summaries.",
    ),
    "create_purchase_order": ToolDefinition(
        name="create_purchase_order",
        access_mode="write",
        min_level="L2",
        allowed_roles=("Procurement",),
        description="Create or submit a vendor purchase order.",
    ),
    "send_customer_reply": ToolDefinition(
        name="send_customer_reply",
        access_mode="write",
        min_level="L2",
        allowed_roles=("Support",),
        description="Send an approved outbound reply to a customer ticket.",
    ),
    "post_slack_notice": ToolDefinition(
        name="post_slack_notice",
        access_mode="write",
        min_level="L2",
        allowed_roles=("Orchestrator", "Support", "Procurement", "Finance"),
        description="Post an operational notice or approval card to Slack.",
    ),
}


def authorize_tool_call(*, tool_name: str, agent_role: str, autonomy_level: str) -> ToolDefinition:
    tool = TOOL_REGISTRY.get(tool_name)
    if not tool:
        raise ToolPermissionError(f"Unknown tool '{tool_name}'.")

    level_idx = LEVEL_ORDER.index(autonomy_level) if autonomy_level in LEVEL_ORDER else 0
    min_idx = LEVEL_ORDER.index(tool.min_level)

    # Hard enterprise invariant: write tools require at least L2 (Act with approval).
    if tool.access_mode == "write" and level_idx < LEVEL_ORDER.index("L2"):
        raise ToolPermissionError(
            f"Write tool '{tool_name}' denied for {agent_role} at {autonomy_level} (< L2)."
        )

    if level_idx < min_idx:
        raise ToolPermissionError(
            f"Tool '{tool_name}' requires {tool.min_level}; agent is {autonomy_level}."
        )

    if agent_role not in tool.allowed_roles:
        raise ToolPermissionError(
            f"Role '{agent_role}' is not permitted to invoke '{tool_name}'."
        )

    return tool
