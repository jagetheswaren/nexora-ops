from pydantic import Field
from sqlalchemy.orm import Session

from app.agents.base import AgentOutput, BaseAgent, find_precedents
from app.gateway.providers import LLMProvider
from app.models import LLMCall


class PlanOutput(AgentOutput):
    goal: str
    playbook_id: str
    acting_agent_id: str
    assigned_agents: list[str]


class FinalPlanOutput(AgentOutput):
    recommended_vendor_id: str
    recommended_vendor_name: str
    expedite_qty: int = Field(ge=0)
    standard_qty: int = Field(ge=0)
    total_cost_usd: float = Field(ge=0.0)
    unresolved_objections: int = Field(ge=0)
    executive_summary: str


class OrchestratorAgent(BaseAgent):
    agent_id = "orchestrator"
    system_prompt = (
        "You are the NEXORA OPS CEO Orchestrator. Parse the incident, select the best "
        "playbook and specialist agents, and later merge debate outputs into one concrete plan."
    )

    def create_plan(
        self,
        db: Session,
        *,
        incident_title: str,
        incident_summary: str,
        run_id: str,
        category: str = "Supply Chain",
        custom_providers: list[LLMProvider] | None = None,
    ) -> tuple[PlanOutput, LLMCall]:
        precedents = find_precedents(db, category=category, limit=2)
        prec_text = "; ".join(f"{p.id}: {p.decision}" for p in precedents) or "None"
        if category.lower() == "support":
            assignment = (
                "Use playbook_id='PB-SUP-03', acting_agent_id='support', "
                "assigned_agents=['support', 'hr-ops', 'finance', 'critic']."
            )
        else:
            assignment = (
                "Use playbook_id='PB-SUPPLY-01', acting_agent_id='procurement', "
                "assigned_agents=['procurement', 'finance', 'critic']."
            )
        prompt = (
            f"Incident ({category}): {incident_title}\nDetails: {incident_summary}\n"
            f"Past precedents: {prec_text}\n"
            f"{assignment}\n"
            "Cite exact numbers from the details in reasoning."
        )
        return self.run_structured(
            db, prompt=prompt, schema=PlanOutput, risk_score=30.0,
            complexity="low", run_id=run_id, custom_providers=custom_providers,
        )

    def merge_plan(
        self,
        db: Session,
        *,
        context_summary: str,
        run_id: str,
        custom_providers: list[LLMProvider] | None = None,
    ) -> tuple[FinalPlanOutput, LLMCall]:
        prompt = f"Merge the debate into one final supply-chain mitigation plan:\n{context_summary}"
        return self.run_structured(
            db, prompt=prompt, schema=FinalPlanOutput, risk_score=45.0,
            complexity="high", run_id=run_id, custom_providers=custom_providers,
        )
